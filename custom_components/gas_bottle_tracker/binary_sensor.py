"""Binary sensors for Gas Bottle Tracker."""
from __future__ import annotations
from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from .const import DOMAIN
from .entity import GasBottleEntity

async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities):
    manager = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([OrderNeeded(manager, entry), UndoAvailable(manager, entry)])

class OrderNeeded(GasBottleEntity, BinarySensorEntity):
    _attr_icon = "mdi:cart-alert"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    def __init__(self, m, e): super().__init__(m, e, "order_needed", "Order needed")
    @property
    def is_on(self): return self.tracker.order_needed

class UndoAvailable(GasBottleEntity, BinarySensorEntity):
    _attr_icon = "mdi:undo"
    def __init__(self, m, e): super().__init__(m, e, "undo_available", "Undo switch available")
    @property
    def is_on(self): return self.tracker.undo_live(dt_util.now())
