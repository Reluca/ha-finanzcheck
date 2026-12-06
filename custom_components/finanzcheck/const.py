"""Konstanten für FinanzCheck."""

DOMAIN = "finanzcheck"
STORAGE_KEY = "finanzcheck.data"
STORAGE_VERSION = 1

DEFAULT_CURRENCY = "EUR"


def currency(hass) -> str:
    """Währung der Auswertung: die in Home Assistant eingestellte (Einstellungen > System > Allgemein), sonst EUR."""
    return str(getattr(getattr(hass, "config", None), "currency", None) or DEFAULT_CURRENCY).upper()


# Richtungen sind Vorschläge, weitere frei vergebbare Werte sind erlaubt.
DEFAULT_DIRECTIONS = ("expense", "income", "saving", "provision")

# Version der Panel-JS (bei Änderungen an frontend/panel.js erhöhen, damit der Browser neu lädt)
PANEL_VERSION = "0.18.0"

CONF_ALPHAVANTAGE_KEY = "alphavantage_key"
CONF_ALLOWED_USERS = "allowed_users"


def allowed_user_ids(hass) -> frozenset:
    """Freigegebene Benutzer-IDs (zusätzlich zu den Admins): Auswahl in den Optionen der Integration, sonst niemand."""
    for entry in hass.config_entries.async_entries(DOMAIN):
        return frozenset(entry.options.get(CONF_ALLOWED_USERS, ()))
    return frozenset()


def user_allowed(hass, user) -> bool:
    """Administratoren und die in den Optionen freigegebenen Benutzer."""
    return user is not None and (user.is_admin or user.id in allowed_user_ids(hass))
