# Interfaces: sensors, statistics and services

Deutsch: [API.md](API.md)

FinanzCheck offers three ways to get data into other systems. **There is deliberately no MQTT**: Home Assistant can forward sensors and services itself, and an extra connection would send financial data to another service for no good reason.

## 1. Sensors (totals only)
All sensors show **totals and counters only**, never single transactions. They are measurements in the HA currency (EUR), except the counters.

| Sensor (key) | Meaning |
|---|---|
| `plan_expense`, `actual_expense`, `plan_income`, `actual_income`, `plan_balance` | plan and actual of the month |
| `plan_provision`, `actual_provision`, `plan_expense_next` | savings/provision (plan and actual of the month) and next month's planned expenses |
| `variable_expense`, `upcoming_expense_open`, `forecast_expense` | running expenses, still open due expenses, forecast |
| `portfolio_value`, `portfolio_cost`, `portfolio_unrealized`, `portfolio_realized`, `portfolio_hist`, `portfolio_gain_all`, `portfolio_month_gain` (result in the current month), `portfolio_distributions` | portfolio |
| `accounts_total`, `net_worth` | accounts (after liabilities) and net worth |
| `accounts_assets`, `accounts_liabilities` | account assets and liabilities (accounts marked as liability) separately, both as positive amounts |
| `budget_over_count`, `budget_warn_count` | number of categories over budget / at 80 % or more |
| `item_alert_count` | number of fixed-item alerts (amount changed, missing, notice period, unexpected, contract expired) |
| `price_alert_count` | number of positions outside their price target |
| `pending_confirm`, `price_date` | unconfirmed bookings, date of the latest price |

### Example: notification as an automation
```yaml
automation:
  - alias: FinanzCheck alerts
    trigger:
      - platform: numeric_state
        entity_id: sensor.finanzcheck_item_alert_count
        above: 0
    action:
      - service: notify.notify
        data:
          message: "FinanzCheck: there are alerts for fixed items."
```
(The entity name depends on your installation; look for `finanzcheck` under *States* in the developer tools. The message deliberately contains no amounts.)

## 2. Long-term statistics `finanzcheck:*`
Daily values (value at end of day) and monthly values (value on the 1st) in the recorder database. Archived accounts, positions and items are excluded.

| Statistic ID | Content |
|---|---|
| `finanzcheck:accounts_total`, `finanzcheck:net_worth` | accounts total (liabilities subtracted), net worth |
| `finanzcheck:accounts_assets`, `finanzcheck:accounts_liabilities` | account assets, liabilities (positive amount), since 0.19.0 |
| `finanzcheck:portfolio_value`, `_cost`, `_unrealized`, `_realized`, `_gain_total`, `_gain_all` | portfolio total (value, cost basis, gains) |
| `finanzcheck:portfolio_distributions` | distributions received (net), cumulative |
| `finanzcheck:depot_<id>`, `depotgain_<id>`, `depotgainall_<id>` | per depot |
| `finanzcheck:owner_<name>` | portfolio value per owner |
| `finanzcheck:class_<asset_class>` | portfolio value per asset class (field “Asset class” of the position, empty = “Ohne Anlageklasse”, i.e. “No asset class”; name = lower case without special characters, e.g. `class_aktien`), since 0.19.0 |
| `finanzcheck:account_<id>` | per account |
| `finanzcheck:plan_<direction>_month`, `actual_<direction>_month` | plan/actual per direction and month |
| `finanzcheck:variable_expense_month` | running expenses per month |
| `finanzcheck:cat_<category>_month` | spending per category and month (refunds reduce, transfers do not count) |
| `finanzcheck:budget_<category>_month` | available budget (budget plus carry-over) per category and month, from the budget start (`budget_from`, otherwise the first month with spending) until today; only expense categories with a budget, not archived; same name part as `cat_<category>_month`, since 0.19.0 |

A rebuild (“Rebuild statistics” in the panel or service `rebuild_statistics`) overwrites the same points and is harmless. With demo data nothing is written.
Grafana: see [GRAFANA.en.md](GRAFANA.en.md).

## 3. Services
All services with fields and return values are listed in [SERVICES.md](SERVICES.md) (generated from `services.yaml`). Services with a response (`SupportsResponse`) can be used in
automations with `response_variable`. Services change data only through the same checks as the panel. Read-only services for explaining rules (since 0.19.0): `preview_rule` (hit list of a rule that is not saved yet), `get_rule_overview` (hits and “never applies” per rule), `explain_booking` (why a transaction is assigned as it is).

## 4. Interface for add-ons: `finanzcheck.import_transactions`
An add-on (a separate integration, e.g. a bank connector) passes transactions and balances directly as action data. Credentials stay with the add-on. Processing is the same as for file imports: duplicates, deleted transactions, rules, recurring items, import log and undo. The action never creates accounts. **The default is a dry run** (`dry_run: true`).

```yaml
action: finanzcheck.import_transactions
data:
  version: 1
  source: my-addon
  dry_run: true
  accounts:
    - iban: DE00123456780000000001
      transactions:
        - date: "2026-11-10"
          amount: -12.5
          counterparty: Test shop
          purpose: Purchase
          type: Direct debit
      balance:
        date: "2026-11-30"
        amount: 100.0
response_variable: result
```

| Field | Required | Meaning |
|---|---|---|
| `version` | yes | Interface version, currently `1` |
| `source` | yes | Name of the add-on (up to 30 characters), shown in the import log |
| `accounts` | yes | 1 to 20 of your own accounts |
| `accounts[].iban` | yes | IBAN of your own account; it must be stored as the account number in FinanzCheck |
| `accounts[].transactions` | no | Transactions, at most 5000 per call in total |
| `accounts[].balance` | no | `date`, `amount`, optional `currency` |
| `dry_run` | no | Default `true`: check and report only |
| `set_balances` | no | Default `false`: balances are only shown |

Per transaction, `date` (booking date, `YYYY-MM-DD`) and `amount` (number, expenses negative) are required. Optional: `valuta`, `currency`, `counterparty` (cut to 70 characters), `purpose` (400), `iban` of the other party, `type` (60), `status` (`booked` or `pending`). Other fields are rejected.

- Pending transactions and foreign currencies are counted and not imported.
- FinanzCheck builds the duplicate key, so an add-on should deliver the same counterparty and purpose on every fetch.
- Deliver all transactions of one day for an account together: only then are two identical ones recognised as two.
- The response includes `neu` (new), `duplikate` (duplicates), `konten` (accounts), `unbekannte_konten` (unknown accounts, last 4 characters only), `unbekannte_konten_iban` (full IBAN), `vorgemerkt_uebersprungen`, `fremdwaehrung_uebersprungen`, `staende` (balances), `staende_zu_setzen` and `protokoll_id` (only if something was written).
