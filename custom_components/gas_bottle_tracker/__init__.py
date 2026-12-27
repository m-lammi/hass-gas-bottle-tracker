"""Gas Bottle Tracker integration.

Manual twin-bottle LPG tracking: tap when you switch bottles, when you
order a replacement, and when it arrives. The tracker learns typical
bottle duration and predicts empty / order-by dates. Ships a visual
Lovelace card (``custom:gas-bottle-card``).
"""

from __future__ import annotations

import logging
from datetime import time as dt_time
from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_call_later, async_track_time_change
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    CONF_ACTIVE_BOTTLE,
    CONF_APPROX_PERCENT,
    CONF_LAST_DELIVERY,
    CONF_NOTIFY_SERVICE,
    CONF_ORDER_LEAD_DAYS,
    CONF_TYPICAL_DAYS,
    DOMAIN,
    FRONTEND_URL,
    SERVICE_MARK_ORDERED,
    SERVICE_MARK_REFILLED,
    SERVICE_SWITCH_BOTTLES,
    SERVICE_UNDO_SWITCH,
    UNDO_WINDOW_MINUTES,
    VERSION,
)
from .tracker import GasBottleTracker, TrackerState, seed_initial_state

_LOGGER = logging.getLogger(__name__)

PLATFORMS = ["sensor", "binary_sensor", "button", "select", "number", "datetime", "switch"]
SIGNAL_UPDATE = f"{DOMAIN}_update"
STORAGE_VERSION = 1

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


class GasBottleManager:
    """Owns the tracker state, persistence and notifications."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.tracker = GasBottleTracker()
        self._store = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}")
        self._undo_unsub = None

    @property
    def state(self) -> TrackerState:
        return self.tracker.state

    async def async_load(self) -> None:
        data = await self._store.async_load()
        if data:
            self.tracker = GasBottleTracker(TrackerState.from_dict(data))
        else:
            opts = {**self.entry.data, **self.entry.options}
            last_delivery = None
            if opts.get(CONF_LAST_DELIVERY):
                last_delivery = dt_util.parse_datetime(str(opts[CONF_LAST_DELIVERY]))
            approx = opts.get(CONF_APPROX_PERCENT)
            self.tracker = GasBottleTracker(
                seed_initial_state(
                    active=str(opts.get(CONF_ACTIVE_BOTTLE, "Left")),
                    typical_days=float(opts.get(CONF_TYPICAL_DAYS, 60)),
                    order_lead_days=float(opts.get(CONF_ORDER_LEAD_DAYS, 7)),
                    now=dt_util.now(),
                    last_delivery=last_delivery,
                    approx_percent=float(approx) if approx is not None else None,
                )
            )
            await self._async_save()

    async def _async_save(self) -> None:
        await self._store.async_save(self.state.to_dict())

    @callback
    def _notify_listeners(self) -> None:
        async_dispatcher_send(self.hass, SIGNAL_UPDATE)

    async def _async_changed(self) -> None:
        await self._async_save()
        self._notify_listeners()

    async def async_notify(self, title: str, message: str) -> None:
        """Persistent notification always; configured notify service too."""
        await self.hass.services.async_call(
            "persistent_notification",
            "create",
            {"title": title, "message": message, "notification_id": DOMAIN},
            blocking=False,
        )
        notify = {**self.entry.data, **self.entry.options}.get(CONF_NOTIFY_SERVICE)
        if notify and "." in str(notify):
            domain, service = str(notify).split(".", 1)
            if self.hass.services.has_service(domain, service):
                await self.hass.services.async_call(
                    domain, service, {"title": title, "message": message}, blocking=False
                )

    # -- actions -------------------------------------------------------
    async def async_switch(self) -> None:
        message = self.tracker.switch_bottles(dt_util.now())
        if self._undo_unsub:
            self._undo_unsub()
        self._undo_unsub = async_call_later(
            self.hass, UNDO_WINDOW_MINUTES * 60, self._async_expire_undo
        )
        await self._async_changed()
        await self.async_notify("Gas bottles switched", message)

    async def _async_expire_undo(self, _now) -> None:
        if self.tracker.expire_undo():
            await self._async_changed()

    async def async_undo(self) -> None:
        message = self.tracker.undo_switch(dt_util.now())
        if message:
            await self._async_changed()
            await self.async_notify("Gas bottle switch undone", message)

    async def async_ordered(self) -> None:
        message = self.tracker.mark_ordered(dt_util.now())
        await self._async_changed()
        await self.async_notify("Gas bottle ordered", message)

    async def async_refilled(self) -> None:
        message = self.tracker.mark_refilled(dt_util.now())
        await self._async_changed()
        await self.async_notify("Gas bottle refilled", message)

    async def async_daily_check(self, _now=None) -> None:
        alert = self.tracker.daily_alert(dt_util.now())
        if alert:
            await self.async_notify(*alert)

    async def async_set_field(self, field: str, value) -> None:
        setattr(self.state, field, value)
        await self._async_changed()


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Gas Bottle Tracker from a config entry."""
    manager = GasBottleManager(hass, entry)
    await manager.async_load()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = manager

    # Serve the bundled card and register it with the frontend.
    frontend_dir = Path(__file__).parent / "frontend"
    await hass.http.async_register_static_paths(
        [StaticPathConfig(FRONTEND_URL, str(frontend_dir), cache_headers=False)]
    )
    add_extra_js_url(hass, f"{FRONTEND_URL}/gas-bottle-card.js?v={VERSION}")

    async def _service(call: ServiceCall) -> None:
        action = {
            SERVICE_SWITCH_BOTTLES: manager.async_switch,
            SERVICE_MARK_ORDERED: manager.async_ordered,
            SERVICE_MARK_REFILLED: manager.async_refilled,
            SERVICE_UNDO_SWITCH: manager.async_undo,
        }[call.service]
        await action()

    for service in (
        SERVICE_SWITCH_BOTTLES,
        SERVICE_MARK_ORDERED,
        SERVICE_MARK_REFILLED,
        SERVICE_UNDO_SWITCH,
    ):
        hass.services.async_register(DOMAIN, service, _service)

    entry.async_on_unload(
        async_track_time_change(hass, manager.async_daily_check, hour=9, minute=0, second=0)
    )
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_options_updated(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        hass.data[DOMAIN].pop(entry.entry_id, None)
        for service in (
            SERVICE_SWITCH_BOTTLES,
            SERVICE_MARK_ORDERED,
            SERVICE_MARK_REFILLED,
            SERVICE_UNDO_SWITCH,
        ):
            hass.services.async_remove(DOMAIN, service)
    return unloaded
