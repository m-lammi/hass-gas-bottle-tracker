"""Switches for Gas Bottle Tracker."""
from __future__ import annotations
from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from .const import DOMAIN
from .entity import GasBottleEntity

async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities):
    manager = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([LearnSwitch(manager, entry)])

class LearnSwitch(GasBottleEntity, SwitchEntity):
    _attr_icon = "mdi:school"
    def __init__(self, m, e): super().__init__(m, e, "learn_from_current", "Learn from current bottle")
    @property
    def is_on(self): return self.state_data.learn_from_current
    async def async_turn_on(self, **kwargs):
        await self.manager.async_set_field("learn_from_current", True)
    async def async_turn_off(self, **kwargs):
        await self.manager.async_set_field("learn_from_current", False)
