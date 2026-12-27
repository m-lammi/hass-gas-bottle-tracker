"""Buttons for Gas Bottle Tracker."""
from __future__ import annotations
from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from .const import DOMAIN
from .entity import GasBottleEntity

async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities):
    manager = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([
        ActionButton(manager, entry, "switch_bottles", "Switch bottles", "mdi:swap-horizontal", manager.async_switch),
        ActionButton(manager, entry, "mark_ordered", "Mark ordered", "mdi:cart-check", manager.async_ordered),
        ActionButton(manager, entry, "mark_refilled", "Mark refilled", "mdi:gas-cylinder", manager.async_refilled),
        ActionButton(manager, entry, "undo_switch", "Undo switch", "mdi:undo", manager.async_undo),
    ])

class ActionButton(GasBottleEntity, ButtonEntity):
    def __init__(self, m, e, key, name, icon, action):
        super().__init__(m, e, key, name)
        self._attr_icon = icon
        self._action = action
    async def async_press(self): await self._action()
