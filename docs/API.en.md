# Interfaces: sensors, statistics and services

Deutsch: [API.md](API.md)

FinanzCheck offers three ways to get data into other systems. **There is deliberately no MQTT**: Home Assistant can forward sensors and services itself, and an extra connection would send financial data to another service for no good reason.

## 1. Sensors (totals only)
All sensors show **totals and counters only**, never single transactions. They are measurements in the HA currency (EUR), except the counters.

| Sensor (key) | Meaning |
|---|---|
| `plan_expense`, `actual_expense`, `plan_income`, `actual_income`, `plan_balance` | plan and actual of the month |
| `plan_provision`, `plan_expense_next` | savings/provision and next month's planned expenses |
| `variable_expense`, `upcoming_expense_open`, `forecast_expense` | running expenses, still open due expenses, forecast |
| `portfolio_value`, `portfolio_cost`, `portfolio_unrealized`, `portfolio_realized`, `portfolio_hist`, `portfolio_gain_all`, `portfolio_distributions` | portfolio |
| `accounts_total`, `net_worth` | accounts and net worth |
| `budget_over_count`, `budget_warn_count` | number of categories over budget / at 80 % or more |
| `item_alert_count` | number of fixed-item alerts (amount changed, missing, notice period, unexpected) |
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
| `finanzcheck:accounts_total`, `finanzcheck:net_worth` | accounts total, net worth |
| `finanzcheck:portfolio_value`, `_cost`, `_unrealized`, `_realized`, `_gain_total`, `_gain_all` | portfolio total (value, cost basis, gains) |
| `finanzcheck:depot_<id>`, `depotgain_<id>`, `depotgainall_<id>` | per depot |
| `finanzcheck:owner_<name>` | portfolio value per owner |
| `finanzcheck:account_<id>` | per account |
| `finanzcheck:plan_<direction>_month`, `actual_<direction>_month` | plan/actual per direction and month |
| `finanzcheck:variable_expense_month` | running expenses per month |

A rebuild (“Rebuild statistics” in the panel or service `rebuild_statistics`) overwrites the same points and is harmless. With demo data nothing is written.
Grafana: see [GRAFANA.en.md](GRAFANA.en.md).

## 3. Services
All services with fields and return values are listed in [SERVICES.md](SERVICES.md) (generated from `services.yaml`). Services with a response (`SupportsResponse`) can be used in
automations with `response_variable`. Services change data only through the same checks as the panel.
