"""Config-Flow: Einrichtung und Optionen (freigegebene Benutzer)."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import selector
import voluptuous as vol

from .const import CONF_ALLOWED_USERS, CONF_ALPHAVANTAGE_KEY, DOMAIN, allowed_user_ids


class FinanzCheckConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return FinanzCheckOptionsFlow()

    async def async_step_user(self, user_input=None) -> ConfigFlowResult:
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        if user_input is not None:
            return self.async_create_entry(title="FinanzCheck", data={})
        return self.async_show_form(step_id="user")


class FinanzCheckOptionsFlow(OptionsFlow):
    """Welche Benutzer ohne Admin-Konto FinanzCheck nutzen dürfen (Admins immer)."""

    async def async_step_init(self, user_input=None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(
                data={
                    CONF_ALLOWED_USERS: sorted(user_input[CONF_ALLOWED_USERS]),
                    CONF_ALPHAVANTAGE_KEY: (user_input.get(CONF_ALPHAVANTAGE_KEY) or "").strip(),
                }
            )
        users = [
            u for u in await self.hass.auth.async_get_users() if u.is_active and not u.system_generated and not u.is_admin
        ]
        options = [selector.SelectOptionDict(value=u.id, label=u.name or u.id) for u in users]
        known = {o["value"] for o in options}
        current = [uid for uid in allowed_user_ids(self.hass) if uid in known]
        schema = vol.Schema(
            {
                vol.Required(CONF_ALLOWED_USERS, default=current): selector.SelectSelector(
                    selector.SelectSelectorConfig(options=options, multiple=True, mode=selector.SelectSelectorMode.LIST)
                ),
                vol.Optional(
                    CONF_ALPHAVANTAGE_KEY, description={"suggested_value": self.config_entry.options.get(CONF_ALPHAVANTAGE_KEY, "")}
                ): selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
