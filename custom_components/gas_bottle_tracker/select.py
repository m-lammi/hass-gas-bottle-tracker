"""Selects for Gas Bottle Tracker (manual state correction)."""
from __future__ import annotations
from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from .const import DOMAIN, SIDES, STATUSES
from .entity import GasBottleEntity

async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities):
    manager = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([
        FieldSelect(manager, entry, "active", "Active bottle", SIDES, "active"),
        FieldSelect(manager, entry, "left_status", "Left bottle status", STATUSES, "left_status"),
        FieldSelect(manager, entry, "right_status", "Right bottle status", STATUSES, "right_status"),
    ])

class FieldSelect(GasBottleEntity, SelectEntity):
    _attr_icon = "mdi:gas-cylinder"
    def __init__(self, m, e, key, name, options, field):
        super().__init__(m, e, key, name)
        self._attr_options = options
        self._field = field
    @property
    def current_option(self): return getattr(self.state_data, self._field)
    async def async_select_option(self, option):
        await self.manager.async_set_field(self._field, option)
