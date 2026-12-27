"""Numbers for Gas Bottle Tracker."""
from __future__ import annotations
from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import UnitOfTime
from homeassistant.core import HomeAssistant
from .const import DOMAIN
from .entity import GasBottleEntity

async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities):
    manager = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([
        FieldNumber(manager, entry, "typical_days", "Typical days per bottle", "typical_days", 7, 365),
        FieldNumber(manager, entry, "order_lead_days", "Order lead days", "order_lead_days", 0, 60),
    ])

class FieldNumber(GasBottleEntity, NumberEntity):
    _attr_icon = "mdi:calendar-range"
    _attr_native_unit_of_measurement = UnitOfTime.DAYS
    _attr_mode = NumberMode.BOX
    _attr_native_step = 1
    def __init__(self, m, e, key, name, field, lo, hi):
        super().__init__(m, e, key, name)
        self._field = field
        self._attr_native_min_value = lo
        self._attr_native_max_value = hi
    @property
    def native_value(self): return getattr(self.state_data, self._field)
    async def async_set_native_value(self, value):
        await self.manager.async_set_field(self._field, float(value))
