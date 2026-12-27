"""Config flow for Gas Bottle Tracker."""

from __future__ import annotations

from datetime import date, datetime, time

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.util import dt as dt_util

from .const import (
    CONF_ACTIVE_BOTTLE,
    CONF_APPROX_PERCENT,
    CONF_LAST_DELIVERY,
    CONF_NOTIFY_SERVICE,
    CONF_ORDER_LEAD_DAYS,
    CONF_START_MODE,
    CONF_TYPICAL_DAYS,
    DEFAULT_ORDER_LEAD_DAYS,
    DEFAULT_TYPICAL_DAYS,
    DOMAIN,
    SIDES,
    START_MODE_DATE,
    START_MODE_PERCENT,
)


def _settings_schema(defaults: dict) -> vol.Schema:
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

    def __init__(self) -> None:
        self._data: dict = {}

    async def async_step_user(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        if user_input is not None:
            self._data.update(user_input)
            return await self.async_step_state()
        return self.async_show_form(step_id="user", data_schema=_settings_schema({}))

    async def async_step_state(self, user_input=None):
        """Ask for the current bottle state so estimates start from reality."""
        errors: dict[str, str] = {}
        if user_input is not None:
            mode = user_input[CONF_START_MODE]
            if mode == START_MODE_DATE and not user_input.get(CONF_LAST_DELIVERY):
                errors[CONF_LAST_DELIVERY] = "delivery_date_required"
            elif mode == START_MODE_PERCENT and user_input.get(CONF_APPROX_PERCENT) is None:
                errors[CONF_APPROX_PERCENT] = "percent_required"
            else:
                self._data.update(user_input)
                # Normalise the date selector value to an ISO datetime.
                raw = self._data.get(CONF_LAST_DELIVERY)
                if raw:
                    delivered = (
                        raw if isinstance(raw, date) else date.fromisoformat(str(raw))
                    )
                    local = datetime.combine(delivered, time.min)
                    self._data[CONF_LAST_DELIVERY] = dt_util.as_utc(
                        dt_util.as_local(local.replace(tzinfo=dt_util.DEFAULT_TIME_ZONE))
                    ).isoformat()
                return self.async_create_entry(title="Gas Bottle Tracker", data=self._data)
        schema = vol.Schema(
            {
                vol.Required(CONF_ACTIVE_BOTTLE, default="Left"): selector.SelectSelector(
                    selector.SelectSelectorConfig(options=SIDES, mode="list")
                ),
                vol.Required(CONF_START_MODE, default=START_MODE_DATE): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=[
                            selector.SelectOptionDict(
                                value=START_MODE_DATE, label="Date of last delivery"
                            ),
                            selector.SelectOptionDict(
                                value=START_MODE_PERCENT, label="Approximate level %"
                            ),
                        ],
                        mode="list",
                    )
                ),
                vol.Optional(CONF_LAST_DELIVERY): selector.DateSelector(),
                vol.Optional(CONF_APPROX_PERCENT): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=0, max=100, step=1, mode="slider", unit_of_measurement="%"
                    )
                ),
            }
        )
        return self.async_show_form(step_id="state", data_schema=schema, errors=errors)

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
        return self.async_show_form(step_id="init", data_schema=_settings_schema(defaults))
