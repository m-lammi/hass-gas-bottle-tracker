"""Base entity for Gas Bottle Tracker."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import DeviceInfo, Entity

from . import SIGNAL_UPDATE, GasBottleManager
from .const import DOMAIN


class GasBottleEntity(Entity):
    """Entity bound to the tracker manager, refreshed on state changes."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, manager: GasBottleManager, entry: ConfigEntry, key: str, name: str) -> None:
        self.manager = manager
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_name = name
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Gas Bottle Tracker",
            manufacturer="hass-gas-bottle-tracker",
        )

    @property
    def tracker(self):
        return self.manager.tracker

    @property
    def state_data(self):
        return self.manager.state

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            async_dispatcher_connect(self.hass, SIGNAL_UPDATE, self._handle_update)
        )

    @callback
    def _handle_update(self) -> None:
        self.async_write_ha_state()
