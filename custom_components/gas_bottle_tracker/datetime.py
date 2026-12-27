"""Datetime entities for Gas Bottle Tracker."""
from __future__ import annotations
from datetime import datetime
from homeassistant.components.datetime import DateTimeEntity
from homeassistant.core import HomeAssistant
from .const import DOMAIN
from .entity import GasBottleEntity

async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities):
    manager = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([
        FieldDateTime(manager, entry, "active_since", "Active since", "active_since"),
        FieldDateTime(manager, entry, "ordered_on", "Ordered on", "ordered_on"),
    ])

class FieldDateTime(GasBottleEntity, DateTimeEntity):
    _attr_icon = "mdi:calendar-clock"
    def __init__(self, m, e, key, name, field):
        super().__init__(m, e, key, name)
        self._field = field
    @property
    def native_value(self):
        raw = getattr(self.state_data, self._field)
        return datetime.fromisoformat(raw) if raw else None
    async def async_set_value(self, value):
        await self.manager.async_set_field(self._field, value.isoformat())
