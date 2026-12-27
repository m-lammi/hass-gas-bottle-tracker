"""Config flow for Gas Bottle Tracker."""

from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_NOTIFY_SERVICE,
    CONF_ORDER_LEAD_DAYS,
    CONF_TYPICAL_DAYS,
    DEFAULT_ORDER_LEAD_DAYS,
    DEFAULT_TYPICAL_DAYS,
    DOMAIN,
)


def _schema(defaults: dict) -> vol.Schema:
    return vol.Schema(
        {
            vol.Optional(
                CONF_NOTIFY_SERVICE, default=defaults.get(CONF_NOTIFY_SERVICE, "")
            ): selector.TextSelector(),
            vol.Required(
                CONF_TYPICAL_DAYS,
                default=defaults.get(CONF_TYPICAL_DAYS, DEFAULT_TYPICAL_DAYS),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(min=7, max=365, step=1, mode="box")
            ),
            vol.Required(
                CONF_ORDER_LEAD_DAYS,
                default=defaults.get(CONF_ORDER_LEAD_DAYS, DEFAULT_ORDER_LEAD_DAYS),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(min=0, max=60, step=1, mode="box")
            ),
        }
    )


class GasBottleConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Gas Bottle Tracker."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        if user_input is not None:
            return self.async_create_entry(title="Gas Bottle Tracker", data=user_input)
        return self.async_show_form(step_id="user", data_schema=_schema({}))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return GasBottleOptionsFlow(config_entry)


class GasBottleOptionsFlow(config_entries.OptionsFlow):
    """Options: notify service and starting estimates."""

    def __init__(self, config_entry) -> None:
        self._entry = config_entry

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        defaults = {**self._entry.data, **self._entry.options}
        return self.async_show_form(step_id="init", data_schema=_schema(defaults))
