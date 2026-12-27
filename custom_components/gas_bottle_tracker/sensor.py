"""Sensors for Gas Bottle Tracker."""
from __future__ import annotations
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import PERCENTAGE, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from .const import DOMAIN
from .entity import GasBottleEntity

async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities):
    manager = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([
        EstimatedPercent(manager, entry), DaysInUse(manager, entry),
        PredictedEmpty(manager, entry), OrderBy(manager, entry),
        ReserveStatus(manager, entry), LastDuration(manager, entry),
        BottlesCompleted(manager, entry),
    ])

class EstimatedPercent(GasBottleEntity, SensorEntity):
    _attr_icon = "mdi:gas-cylinder"
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    def __init__(self, m, e): super().__init__(m, e, "estimated_percent_remaining", "Estimated percent remaining")
    @property
    def native_value(self): return round(self.tracker.estimated_percent(dt_util.now()))

class DaysInUse(GasBottleEntity, SensorEntity):
    _attr_icon = "mdi:calendar-clock"
    _attr_native_unit_of_measurement = UnitOfTime.DAYS
    _attr_state_class = SensorStateClass.MEASUREMENT
    def __init__(self, m, e): super().__init__(m, e, "days_in_use", "Days in use")
    @property
    def native_value(self): return round(self.tracker.days_in_use(dt_util.now()), 1)

class PredictedEmpty(GasBottleEntity, SensorEntity):
    _attr_icon = "mdi:calendar-alert"
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    def __init__(self, m, e): super().__init__(m, e, "predicted_empty_date", "Predicted empty date")
    @property
    def native_value(self): return self.tracker.predicted_empty()

class OrderBy(GasBottleEntity, SensorEntity):
    _attr_icon = "mdi:truck-delivery"
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    def __init__(self, m, e): super().__init__(m, e, "order_by_date", "Order by date")
    @property
    def native_value(self): return self.tracker.order_by()

class ReserveStatus(GasBottleEntity, SensorEntity):
    _attr_icon = "mdi:gas-cylinder-outline"
    def __init__(self, m, e): super().__init__(m, e, "reserve_status", "Reserve status")
    @property
    def native_value(self): return self.state_data.reserve_status

class LastDuration(GasBottleEntity, SensorEntity):
    _attr_icon = "mdi:history"
    _attr_native_unit_of_measurement = UnitOfTime.DAYS
    def __init__(self, m, e): super().__init__(m, e, "last_duration_days", "Last bottle duration")
    @property
    def native_value(self): return self.state_data.last_duration_days

class BottlesCompleted(GasBottleEntity, SensorEntity):
    _attr_icon = "mdi:counter"
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    def __init__(self, m, e): super().__init__(m, e, "bottles_completed", "Bottles completed")
    @property
    def native_value(self): return self.state_data.bottles_completed
