# Services (actions)

All services are in the `finanzcheck` domain and can be called in Home Assistant under Developer tools → Actions (name = `finanzcheck.<service>`). Required fields are **bold**. This page is generated from `services.yaml` and the translations; do not edit by hand.

| Service | Purpose |
|---|---|
| [`add_category`](#add_category) | Add category |
| [`update_category`](#update_category) | Update category |
| [`add_item`](#add_item) | Add item |
| [`update_item`](#update_item) | Update item |
| [`set_amount`](#set_amount) | Set amount |
| [`set_actual`](#set_actual) | Set actual |
| [`get_month`](#get_month) | Get month |
| [`list_data`](#list_data) | List data |
| [`add_depot`](#add_depot) | Add depot |
| [`update_depot`](#update_depot) | Update depot |
| [`add_position`](#add_position) | Add position |
| [`update_position`](#update_position) | Update position |
| [`set_price`](#set_price) | Set price |
| [`add_transaction`](#add_transaction) | Add booking |
| [`update_transaction`](#update_transaction) | Update booking |
| [`delete_transaction`](#delete_transaction) | Delete booking |
| [`add_plan`](#add_plan) | Add plan |
| [`update_plan`](#update_plan) | Update plan |
| [`run_plans`](#run_plans) | Run plans |
| [`get_portfolio`](#get_portfolio) | Get portfolio |
| [`refresh_prices`](#refresh_prices) | Refresh prices |
| [`add_account`](#add_account) | Add account |
| [`update_account`](#update_account) | Update account |
| [`set_balance`](#set_balance) | Set balance |
| [`delete_balance`](#delete_balance) | Delete balance |
| [`get_accounts`](#get_accounts) | Get accounts |
| [`rebuild_statistics`](#rebuild_statistics) | Rebuild statistics |
| [`import_plan`](#import_plan) | Import plan |
| [`set_pnl_start`](#set_pnl_start) | Set gain calculation start |
| [`add_booking`](#add_booking) | Add transaction |
| [`update_booking`](#update_booking) | Update transaction |
| [`delete_booking`](#delete_booking) | Delete transaction |
| [`add_rule`](#add_rule) | Add rule |
| [`update_rule`](#update_rule) | Update rule |
| [`delete_rule`](#delete_rule) | Delete rule |
| [`apply_rules`](#apply_rules) | Apply rules |
| [`import_prices`](#import_prices) | Import prices (CSV) |
| [`set_default_rules`](#set_default_rules) | Default rules |
| [`apply_starter_pack`](#apply_starter_pack) | Create starter pack |
| [`set_demo_data`](#set_demo_data) | Demo data |
| [`dismiss_onboarding`](#dismiss_onboarding) | Hide first steps |
| [`import_bookings`](#import_bookings) | Import transactions |
| [`post_transfers`](#post_transfers) | Post transfers |

## add_category

**Add category** – Create a category for items and transactions.

No fields.

## update_category

**Update category** – Change name, icon or archive state of a category.

No fields.

## add_item

**Add item** – Create a recurring income or expense item with amount, rhythm and due day.

No fields.

## update_item

**Update item** – Change an item (name, category, rhythm, due day, validity).

No fields.

## set_amount

**Set amount** – Set a new planned amount from a month on (earlier months stay unchanged).

No fields.

## set_actual

**Set actual** – Enter or remove the actual amount of an item for a month.

No fields.

## get_month

**Get month** – Return plan and actual per item for a month.

No fields.

## list_data

**List data** – Return categories, items, depots, positions, plans and accounts.

No fields.

## add_depot

**Add depot** – Create a securities depot with owners.

No fields.

## update_depot

**Update depot** – Change or archive a depot.

No fields.

## add_position

**Add position** – Create a position (fund, ETF, stock), optionally with ISIN and depot.

No fields.

## update_position

**Update position** – Change or archive a position.

No fields.

## set_price

**Set price** – Set the price of a position for a day by hand.

No fields.

## add_transaction

**Add booking** – Record a buy or sell of a position (no order is placed).

No fields.

## update_transaction

**Update booking** – Correct a booking.

No fields.

## delete_transaction

**Delete booking** – Delete a booking.

No fields.

## add_plan

**Add plan** – Create a savings plan, one-time buy/sell or switch.

No fields.

## update_plan

**Update plan** – Change or archive a plan.

No fields.

## run_plans

**Run plans** – Create the bookings of all plans that are due.

No fields.

## get_portfolio

**Get portfolio** – Return portfolio value, cost basis and gain/loss per position and depot.

No fields.

## refresh_prices

**Refresh prices** – Fetch current prices (Yahoo, optionally Alpha Vantage).

No fields.

## add_account

**Add account** – Create an account, optionally with its current balance.

No fields.

## update_account

**Update account** – Change or archive an account.

No fields.

## set_balance

**Set balance** – Enter a new balance of an account (history is kept).

No fields.

## delete_balance

**Delete balance** – Delete one balance from the history of an account.

No fields.

## get_accounts

**Get accounts** – Return accounts with balance and history.

No fields.

## rebuild_statistics

**Rebuild statistics** – Recalculate and import the long-term statistics (finanzcheck:*).

No fields.

## import_plan

**Import plan** – Import initial data from finanzcheck_import/import_plan.json (dry run by default).

No fields.

## set_pnl_start

**Set gain calculation start** – Set the start date of the gain/loss calculation (recalculates everything).

No fields.

## add_booking

**Add transaction** – Record an expense or income by hand.

No fields.

## update_booking

**Update transaction** – Change category, item, type, account or note of a transaction.

No fields.

## delete_booking

**Delete transaction** – Delete a transaction.

No fields.

## add_rule

**Add rule** – Create an assignment rule (text pattern to category or item).

No fields.

## update_rule

**Update rule** – Change or archive a rule.

No fields.

## delete_rule

**Delete rule** – Delete a rule.

No fields.

## apply_rules

**Apply rules** – Re-apply all rules to existing transactions.

No fields.

## import_prices

**Import prices (CSV)** – Import prices of a position from CSV text (dry run by default).

No fields.

## set_default_rules

**Default rules** – Switch the built-in assignment rules for German merchants on or off.

No fields.

## apply_starter_pack

**Create starter pack** – Create the common starter categories (German or English names).

No fields.

## set_demo_data

**Demo data** – Load or remove made-up demo data (only in an empty installation).

No fields.

## dismiss_onboarding

**Hide first steps** – Hide or show the “First steps” checklist.

No fields.

## import_bookings

**Import transactions** – Import transactions from finanzcheck_import/bookings.json (dry run by default).

No fields.

## post_transfers

**Post transfers** – Post transfers to own accounts into the balances (dry run by default).

No fields.

