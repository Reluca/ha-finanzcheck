# Services (actions)

All services are in the `finanzcheck` domain and can be called in Home Assistant under Developer tools → Actions (name = `finanzcheck.<service>`). Required fields are **bold**. This page is generated from `services.yaml` and the translations; do not edit by hand.

| Service | Purpose |
|---|---|
| [`add_category`](#add_category) | Add category |
| [`update_category`](#update_category) | Update category |
| [`delete_category`](#delete_category) | Delete category |
| [`merge_categories`](#merge_categories) | Merge categories |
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
| [`add_distribution`](#add_distribution) | Record distribution |
| [`delete_distribution`](#delete_distribution) | Delete distribution |
| [`get_position_history`](#get_position_history) | Get position history |
| [`get_returns`](#get_returns) | Get returns |
| [`get_benchmark`](#get_benchmark) | Compare portfolio with benchmark |
| [`get_allocation`](#get_allocation) | Get allocation and price alerts |
| [`get_year_analysis`](#get_year_analysis) | Get yearly analysis |
| [`set_tax_relevant`](#set_tax_relevant) | Mark transaction as tax relevant (shortcut) |
| [`export_tax_year`](#export_tax_year) | Export tax year |
| [`get_tax_report`](#get_tax_report) | Get tax year report |
| [`save_tax_type`](#save_tax_type) | Create or rename tax type |
| [`delete_tax_type`](#delete_tax_type) | Delete tax type |
| [`set_tax_link`](#set_tax_link) | Assign item or category to a tax type |
| [`set_booking_tax`](#set_booking_tax) | Set tax data of a transaction |
| [`get_outlook`](#get_outlook) | Get calendar, forecast and outliers |
| [`set_budget`](#set_budget) | Set budget |
| [`get_budgets`](#get_budgets) | Get budgets |
| [`suggest_fixed_items`](#suggest_fixed_items) | Detect recurring payments |
| [`get_item_alerts`](#get_item_alerts) | Get fixed item alerts |
| [`get_depot_history`](#get_depot_history) | Get depot history by year |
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
| [`split_booking`](#split_booking) | Split transaction |
| [`get_collective_split`](#get_collective_split) | Propose collective debit split |
| [`end_item_at_contract_end`](#end_item_at_contract_end) | End item at contract end |
| [`ignore_contract_end`](#ignore_contract_end) | Ignore expired contract |
| [`set_contract_end_auto`](#set_contract_end_auto) | End items automatically at contract end |
| [`unsplit_booking`](#unsplit_booking) | Remove split |
| [`add_rule`](#add_rule) | Add rule |
| [`update_rule`](#update_rule) | Update rule |
| [`delete_rule`](#delete_rule) | Delete rule |
| [`suggest_rule`](#suggest_rule) | Suggest rule |
| [`preview_rule`](#preview_rule) | Preview rule |
| [`get_rule_overview`](#get_rule_overview) | Rule overview |
| [`explain_booking`](#explain_booking) | Explain assignment |
| [`suggest_categories`](#suggest_categories) | Suggest categories |
| [`suggest_transfers`](#suggest_transfers) | Suggest transfers |
| [`suggest_plans`](#suggest_plans) | Suggest savings plans |
| [`set_learn_threshold`](#set_learn_threshold) | Threshold for category suggestions |
| [`set_default_account`](#set_default_account) | Default account for bookings |
| [`assign_bookings`](#assign_bookings) | Assign category to bookings |
| [`assign_booking_account`](#assign_booking_account) | Assign account to bookings |
| [`add_partial_payment`](#add_partial_payment) | Record partial payment |
| [`undo_partial_payment`](#undo_partial_payment) | Undo partial payment |
| [`move_rule`](#move_rule) | Move rule |
| [`rename_csv_profile`](#rename_csv_profile) | Rename CSV profile |
| [`delete_csv_profile`](#delete_csv_profile) | Delete CSV profile |
| [`apply_rules`](#apply_rules) | Apply rules |
| [`import_prices`](#import_prices) | Import prices (CSV) |
| [`set_default_rules`](#set_default_rules) | Default rules |
| [`set_online_prices`](#set_online_prices) | Online price lookup |
| [`export_data`](#export_data) | Export data |
| [`apply_starter_pack`](#apply_starter_pack) | Create starter pack |
| [`set_demo_data`](#set_demo_data) | Demo data |
| [`dismiss_onboarding`](#dismiss_onboarding) | Hide first steps |
| [`undo_import`](#undo_import) | Undo import |
| [`forget_deleted_bookings`](#forget_deleted_bookings) | Forget deleted transactions |
| [`import_bookings`](#import_bookings) | Import transactions |
| [`import_transactions`](#import_transactions) | Import transactions from an add-on |
| [`import_amazon`](#import_amazon) | Import Amazon orders |
| [`amazon_groups`](#amazon_groups) | Amazon product groups |
| [`set_amazon_groups`](#set_amazon_groups) | Set categories of Amazon product groups |
| [`amazon_learn`](#amazon_learn) | Suggest Amazon item rules |
| [`add_amazon_rules`](#add_amazon_rules) | Create Amazon item rules |
| [`clear_amazon`](#clear_amazon) | Remove Amazon data |
| [`import_depot_statements`](#import_depot_statements) | Import securities statements |
| [`post_transfers`](#post_transfers) | Post transfers |

## add_category

**Add category** – Create a category for items and transactions.

| Field | Type | Description |
|---|---|---|
| `auto_actual` | yes/no | Count the planned amount as actual from the due date. |
| **`name`** | text | Name of the entry. |
| **`direction`** | text | expense, income, saving or provision. (example: `expense`) |
| `group` | text | Optional group name. |
| `icon` | icon | Icon, for example mdi:home. |
| `color` | text | Optional color of the category. |
| `extra_fields` | object (JSON/YAML) | Names of additional fields for items of this category. |

## update_category

**Update category** – Change name, icon or archive state of a category.

| Field | Type | Description |
|---|---|---|
| `auto_actual` | yes/no | Count the planned amount as actual from the due date. |
| **`id`** | text | ID of the entry. |
| `name` | text | Name of the entry. |
| `group` | text | Optional group name. |
| `icon` | icon | Icon, for example mdi:home. |
| `color` | text | Optional color of the category. |
| `extra_fields` | object (JSON/YAML) | Names of additional fields for items of this category. |
| `archived` | yes/no | Archive the entry (hidden, history is kept). |

## delete_category

**Delete category** – Deletes a category that is not used anywhere (no bookings, items, rules or budget).

| Field | Type | Description |
|---|---|---|
| **`id`** | text | ID of the category. |

## merge_categories

**Merge categories** – Moves all bookings, items and rules of one category to another category of the same direction and deletes the first. Preview by default.

| Field | Type | Description |
|---|---|---|
| **`source`** | text | Category that is merged and then deleted. |
| **`target`** | text | Category that receives everything. |
| `dry_run` | yes/no | Only count what would change. |

## add_item

**Add item** – Create a recurring income or expense item with amount, rhythm and due day.

| Field | Type | Description |
|---|---|---|
| `auto_actual` | yes/no | Count the planned amount as actual from the due date. |
| **`name`** | text | Name of the entry. |
| **`category`** | text | ID or name of the category. |
| **`amount`** | number | Amount in the configured currency. |
| **`amount_from`** | text | Month (YYYY-MM) from which the amount applies. (example: `2026-01`) |
| **`rhythm`** | object (JSON/YAML) | Rhythm, for example monthly or every N months. (example: `{"every": 1}`) |
| `due_day` | text | Day of the month (1–31) or end for the end of the month. (example: `1`) |
| `direction` | text | expense, income, saving or provision. |
| `start` | text | First month or date. |
| `end` | text | Last month or date (optional). |
| `extra` | object (JSON/YAML) | Free additional fields such as contract number. |
| `note` | text | Free note. |

## update_item

**Update item** – Change an item (name, category, rhythm, due day, validity).

| Field | Type | Description |
|---|---|---|
| `auto_actual` | yes/no | Count the planned amount as actual from the due date. |
| `due_day` | text | Day of the month (1–31) or end for the end of the month. (example: `1`) |
| **`id`** | text | ID of the entry. |
| `name` | text | Name of the entry. |
| `category` | text | ID or name of the category. |
| `rhythm` | object (JSON/YAML) | Rhythm, for example monthly or every N months. |
| `start` | text | First month or date. |
| `end` | text | Last month or date (optional). |
| `extra` | object (JSON/YAML) | Free additional fields such as contract number. |
| `note` | text | Free note. |
| `archived` | yes/no | Archive the entry (hidden, history is kept). |

## set_amount

**Set amount** – Set a new planned amount from a month on (earlier months stay unchanged).

| Field | Type | Description |
|---|---|---|
| **`id`** | text | ID of the entry. |
| **`amount_from`** | text | Month (YYYY-MM) from which the amount applies. (example: `2026-07`) |
| **`amount`** | number | Amount in the configured currency. |

## set_actual

**Set actual** – Enter or remove the actual amount of an item for a month.

| Field | Type | Description |
|---|---|---|
| **`id`** | text | ID of the entry. |
| **`month`** | text | Month (YYYY-MM). (example: `2026-11`) |
| `amount` | number | Amount in the configured currency. |

## get_month

**Get month** – Return plan and actual per item for a month.

| Field | Type | Description |
|---|---|---|
| **`month`** | text | Month (YYYY-MM). (example: `2026-11`) |

## list_data

**List data** – Return categories, items, depots, positions, plans and accounts.

No fields.

## add_depot

**Add depot** – Create a securities depot with owners.

| Field | Type | Description |
|---|---|---|
| **`name`** | text | Name of the entry. |
| **`owners`** | object (JSON/YAML) | List of owners. (example: `["Anna", "Ben"]`) |
| `number` | text | Account or depot number. |
| `bank` | text | Name of the bank. |
| `kind` | text | Type of the entry. |

## update_depot

**Update depot** – Change or archive a depot.

| Field | Type | Description |
|---|---|---|
| **`id`** | text | ID of the entry. |
| `name` | text | Name of the entry. |
| `owners` | object (JSON/YAML) | List of owners. |
| `number` | text | Account or depot number. |
| `bank` | text | Name of the bank. |
| `kind` | text | Type of the entry. |
| `archived` | yes/no | Archive the entry (hidden, history is kept). |

## add_position

**Add position** – Create a position (fund, ETF, stock), optionally with ISIN and depot.

| Field | Type | Description |
|---|---|---|
| `depot` | text | ID of the depot. |
| `ud` | text | Sub-depot number. |
| `group` | text | Optional group name. |
| `hist_pnl` | number | Gain or loss until the start date of the gain calculation. |
| `units` | number | Optional: current holding. Creates a first buy booking together with buy price and date. |
| `buy_price` | number | Price per unit of the first buy booking (required with units). |
| `buy_date` | date | Date of the first buy booking (default: today). |
| **`name`** | text | Name of the entry. |
| `isin` | text | ISIN for automatic price lookup. |
| `asset_class` | text | For example fund, ETF or stock. |
| `owner` | text | Owner of the entry. |

## update_position

**Update position** – Change or archive a position.

| Field | Type | Description |
|---|---|---|
| `depot` | text | ID of the depot. |
| `ud` | text | Sub-depot number. |
| `group` | text | Optional group name. |
| `hist_pnl` | number | Gain or loss until the start date of the gain calculation. |
| `symbol` | text | Symbol used for price lookup. |
| **`id`** | text | ID of the entry. |
| `name` | text | Name of the entry. |
| `isin` | text | ISIN for automatic price lookup. |
| `asset_class` | text | For example fund, ETF or stock. |
| `alert_low` | number | Alert when the latest price reaches or falls below this value (empty = off) |
| `alert_high` | number | Alert when the latest price reaches or exceeds this value (empty = off) |
| `owner` | text | Owner of the entry. |
| `archived` | yes/no | Archive the entry (hidden, history is kept). |

## set_price

**Set price** – Set the price of a position for a day by hand.

| Field | Type | Description |
|---|---|---|
| **`position`** | text | ID of the position. |
| **`date`** | text | Date (YYYY-MM-DD). (example: `2026-11-28`) |
| **`price`** | number | Price per unit. |

## add_transaction

**Add booking** – Record a buy or sell of a position (no order is placed).

| Field | Type | Description |
|---|---|---|
| **`position`** | text | ID of the position. |
| **`date`** | text | Date (YYYY-MM-DD). (example: `2026-01-15`) |
| **`side`** | choice | buy or sell. |
| **`units`** | number | Number of units. |
| **`price`** | number | Price per unit. |
| `fees` | number | Fees in the configured currency. |
| `tax` | number | Taxes settled (information only). |
| `note` | text | Free note. |

## update_transaction

**Update booking** – Correct a booking.

| Field | Type | Description |
|---|---|---|
| **`id`** | text | ID of the entry. |
| `date` | text | Date (YYYY-MM-DD). |
| `units` | number | Number of units. |
| `price` | number | Price per unit. |
| `fees` | number | Fees in the configured currency. |
| `note` | text | Free note. |
| `recompute_pair` | yes/no | Recalculate the buy part of a switch. |

## add_distribution

**Record distribution** – Records a distribution or dividend of a position (net amount credited to the account). It counts in the position history and performance but does not change holdings, cost basis or total gain/loss.

| Field | Type | Description |
|---|---|---|
| **`position`** | text | ID of the position |
| **`date`** | date | Payment date |
| **`amount`** | number | Amount credited |
| `tax` | number | Taxes withheld, information only |
| `note` | text | Free text |

## delete_distribution

**Delete distribution** – Removes a recorded distribution.

| Field | Type | Description |
|---|---|---|
| **`position`** | text | ID of the position |
| **`id`** | text | ID of the distribution |

## get_position_history

**Get position history** – Returns all transactions and distributions of a position in chronological order with running holdings, plus invested amount, proceeds, income and performance.

| Field | Type | Description |
|---|---|---|
| **`position`** | text | ID of the position |

## get_returns

**Get returns** – Returns per position the money-weighted (IRR/XIRR, % p.a.) and time-weighted return (TWR), plus the money-weighted return of all positions together. Values that cannot be computed are empty (never 0).

No fields.

## get_benchmark

**Compare portfolio with benchmark** – Compares the portfolio return with the price development of a position (e.g. a world ETF on the watchlist) since the first purchase.

| Field | Type | Description |
|---|---|---|
| **`position`** | text | Position ID with prices. |
| `from` | text | YYYY-MM-DD; default: first booking of the portfolio. |

## get_allocation

**Get allocation and price alerts** – Returns the split of the portfolio value by asset class, depot and provider and positions with a triggered price alert. Changes nothing.

No fields.

## get_year_analysis

**Get yearly analysis** – Returns for a year income, expenses and balance per month, fixed cost share, spending per category and the projection.

| Field | Type | Description |
|---|---|---|
| `year` | number | Default: current year |

## set_tax_relevant

**Mark transaction as tax relevant (shortcut)** – Shortcut kept from earlier versions: on = tax type "Other" set by hand, off = remove the mark (with an assignment: no tax type). Use set_booking_tax for all options.

| Field | Type | Description |
|---|---|---|
| **`id`** | text | ID of the transaction |
| **`value`** | yes/no | On or off |

## export_tax_year

**Export tax year** – Returns the tax year (expenses with a tax type, booking date in the calendar year) as CSV text (semicolon) or as PDF (Base64), with gross, share and deductible amount per transaction.

| Field | Type | Description |
|---|---|---|
| **`year`** | number | Calendar year |
| `format` | choice | csv (default) or pdf |

## get_tax_report

**Get tax year report** – Returns the evaluation of a calendar year: totals per tax type, single transactions, hints (unmarked candidates, items without payment this year) and the tax types and assignments. Changes nothing.

| Field | Type | Description |
|---|---|---|
| **`year`** | number | Calendar year |

## save_tax_type

**Create or rename tax type** – Creates a tax type for the tax year (without id) or renames an existing one. Names must be unique.

| Field | Type | Description |
|---|---|---|
| `id` | text | ID of the tax type to rename (empty = create new) |
| **`name`** | text | Name of the tax type |

## delete_tax_type

**Delete tax type** – Deletes a tax type that is no longer used (no assignment, no marked transaction).

| Field | Type | Description |
|---|---|---|
| **`id`** | text | ID of the tax type |

## set_tax_link

**Assign item or category to a tax type** – Marks all transactions of an item or category (also future ones) with a tax type; without a tax type the assignment is removed. A single mark on a transaction has priority.

| Field | Type | Description |
|---|---|---|
| **`kind`** | choice | item or category |
| **`target`** | text | ID of the item or category |
| `type` | text | ID of the tax type (empty = remove assignment) |
| `share` | number | 0 to 100, default 100 |

## set_booking_tax

**Set tax data of a transaction** – Sets the tax type of a single transaction (mode type), removes it even if an assignment applies (mode off) or returns to the assignment (mode auto). Also the own share deductible and the receipt note. Omitted values stay unchanged.

| Field | Type | Description |
|---|---|---|
| **`id`** | text | ID of the transaction |
| `mode` | choice | auto, type or off |
| `type` | text | ID of the tax type (for mode type) |
| `share` | number | 0 to 100 only for this transaction; empty = share of the assignment |
| `note` | text | Free text, e.g. where the receipt is filed (empty = delete) |

## get_outlook

**Get calendar, forecast and outliers** – Returns for a month the payment calendar of fixed items, the forecast of monthly spending and categories with unusually high spending. Changes nothing.

| Field | Type | Description |
|---|---|---|
| `month` | text | YYYY-MM, default: current month |

## set_budget

**Set budget** – Sets the monthly budget of an expense category (0 removes it). Optionally carries unspent budget over to the next month.

| Field | Type | Description |
|---|---|---|
| **`category`** | text | ID of the category |
| **`amount`** | number | 0 removes the budget |
| `carry` | yes/no | Carry unspent budget over to the next month |
| `from` | text | YYYY-MM, default: current month |

## get_budgets

**Get budgets** – Returns per category with a budget: budget, carry-over, spent, remaining, percent, status (ok / warning from 80 % / over) and the last 12 months.

| Field | Type | Description |
|---|---|---|
| `month` | text | YYYY-MM, default: current month |

## suggest_fixed_items

**Detect recurring payments** – Detects recurring payments (monthly, quarterly, yearly) in the booking history and suggests them as fixed items. Changes nothing.

No fields.

## get_item_alerts

**Get fixed item alerts** – Reports changed amounts and missing payments of fixed items. Changes nothing.

No fields.

## get_depot_history

**Get depot history by year** – Returns per year deposits (of which savings plans), proceeds, distributions, year-end value and the pure price gain. Optionally for a single position.

| Field | Type | Description |
|---|---|---|
| `position` | text | ID of the position (empty = all) |

## delete_transaction

**Delete booking** – Delete a booking.

| Field | Type | Description |
|---|---|---|
| **`id`** | text | ID of the entry. |

## add_plan

**Add plan** – Create a savings plan, one-time buy/sell or switch.

| Field | Type | Description |
|---|---|---|
| **`kind`** | choice | Type of the entry. |
| **`position`** | text | ID of the position. |
| `to_position` | text | Target of a switch. |
| **`size`** | object (JSON/YAML) | Amount, number of units or percent. (example: `{"amount": 150}`) |
| `date` | text | Date (YYYY-MM-DD). |
| `rhythm` | object (JSON/YAML) | Rhythm, for example monthly or every N months. (example: `{"every": 1}`) |
| `day` | number | Day of the month. |
| `start` | text | First month or date. |
| `end` | text | Last month or date (optional). |
| `price_mode` | choice | Which price a plan uses. |
| `overrides` | object (JSON/YAML) | Individual dates that deviate from the plan. |
| `fees` | number | Fees in the configured currency. |

## update_plan

**Update plan** – Change or archive a plan.

| Field | Type | Description |
|---|---|---|
| **`id`** | text | ID of the entry. |
| `size` | object (JSON/YAML) | Amount, number of units or percent. |
| `to_position` | text | Target of a switch. |
| `date` | text | Date (YYYY-MM-DD). |
| `rhythm` | object (JSON/YAML) | Rhythm, for example monthly or every N months. |
| `day` | number | Day of the month. |
| `start` | text | First month or date. |
| `end` | text | Last month or date (optional). |
| `price_mode` | choice | Which price a plan uses. |
| `overrides` | object (JSON/YAML) | Individual dates that deviate from the plan. |
| `fees` | number | Fees in the configured currency. |
| `archived` | yes/no | Archive the entry (hidden, history is kept). |

## run_plans

**Run plans** – Create the bookings of all plans that are due.

| Field | Type | Description |
|---|---|---|
| `upto` | text | Calculate up to this date. (example: `2026-12-01`) |

## get_portfolio

**Get portfolio** – Return portfolio value, cost basis and gain/loss per position and depot.

No fields.

## refresh_prices

**Refresh prices** – Fetch current prices (Yahoo, optionally Alpha Vantage).

| Field | Type | Description |
|---|---|---|
| `position` | text | ID of the position. |

## add_account

**Add account** – Create an account, optionally with its current balance.

| Field | Type | Description |
|---|---|---|
| **`name`** | text | Name of the entry. |
| `bank` | text | Name of the bank. |
| `number` | text | Account or depot number. |
| `owner` | text | Owner of the entry. |
| `kind` | text | Type of the entry. (example: `Sparkonto`) |
| `liability` | yes/no | The balance is a debt and counts negatively in the total |
| `rate` | number | The balance increases automatically by this amount at the turn of the month |
| `cap` | number | The rate raises the balance at most up to this value (for example building society sum) |
| `interest` | number | Interest rate for balances, booked monthly onto the balance (not for debts). |
| `balance` | number | Balance in the configured currency. |
| `date` | text | Date (YYYY-MM-DD). |

## update_account

**Update account** – Change or archive an account.

| Field | Type | Description |
|---|---|---|
| **`id`** | text | ID of the entry. |
| `name` | text | Name of the entry. |
| `bank` | text | Name of the bank. |
| `number` | text | Account or depot number. |
| `owner` | text | Owner of the entry. |
| `kind` | text | Type of the entry. |
| `liability` | yes/no | The balance is a debt and counts negatively in the total |
| `rate` | number | The balance increases automatically by this amount at the turn of the month |
| `cap` | number | The rate raises the balance at most up to this value (for example building society sum) |
| `interest` | number | Interest rate for balances, booked monthly onto the balance (not for debts). |
| `archived` | yes/no | Archive the entry (hidden, history is kept). |

## set_balance

**Set balance** – Enter a new balance of an account (history is kept).

| Field | Type | Description |
|---|---|---|
| **`account`** | text | ID of the account. |
| **`balance`** | number | Balance in the configured currency. |
| `date` | text | Date (YYYY-MM-DD). (example: `2026-11-29`) |

## delete_balance

**Delete balance** – Delete one balance from the history of an account.

| Field | Type | Description |
|---|---|---|
| **`account`** | text | ID of the account. |
| **`date`** | text | Date (YYYY-MM-DD). |

## get_accounts

**Get accounts** – Return accounts with balance and history.

| Field | Type | Description |
|---|---|---|
| `upto` | text | Calculate up to this date. |

## rebuild_statistics

**Rebuild statistics** – Recalculate and import the long-term statistics (finanzcheck:*).

No fields.

## import_plan

**Import plan** – Import initial data from finanzcheck_import/import_plan.json (dry run by default).

| Field | Type | Description |
|---|---|---|
| `dry_run` | yes/no | Only check and report, write nothing. |
| `delete_file` | yes/no | Delete the import file after a successful import. |

## set_pnl_start

**Set gain calculation start** – Set the start date of the gain/loss calculation (recalculates everything).

| Field | Type | Description |
|---|---|---|
| **`date`** | text | Date (YYYY-MM-DD). (example: `2026-11-29`) |

## add_booking

**Add transaction** – Record an expense or income by hand.

| Field | Type | Description |
|---|---|---|
| **`description`** | text | Short description of the transaction. (example: `Einkaufen Edeka`) |
| **`amount`** | number | Amount in the configured currency. |
| **`date`** | text | Date (YYYY-MM-DD). (example: `2026-11-20`) |
| `direction` | choice | expense, income, saving or provision. |
| `category` | text | ID or name of the category. |
| `note` | text | Free note. |
| `own_account` | text | Account the booking belongs to (optional). |

## update_booking

**Update transaction** – Change category, item, type, account or note of a transaction.

| Field | Type | Description |
|---|---|---|
| **`id`** | text | ID of the entry. |
| `description` | text | Short description of the transaction. |
| `amount` | number | Amount in the configured currency. |
| `direction` | choice | expense, income, saving or provision. |
| `date` | text | Date (YYYY-MM-DD). |
| `category` | text | ID or name of the category. |
| `item` | text | ID of the fixed item. |
| `kind` | choice | Type of the entry. |
| `account` | text | ID of the account. |
| `own_account` | text | Account the booking belongs to (empty = none). Does not change any balance. |
| `note` | text | Free note. |

## delete_booking

**Delete transaction** – Delete a transaction.

| Field | Type | Description |
|---|---|---|
| **`id`** | text | ID of the entry. |

## split_booking

**Split transaction** – Split a transaction across several categories (2 to 20 parts, the sum must equal the amount).

| Field | Type | Description |
|---|---|---|
| **`id`** | text | ID of the transaction. |
| **`parts`** | object (JSON/YAML) | List of category (category ID), amount (signed like the transaction) and optional note, item (fixed item ID) and contract (contract number). |
| `collective` | yes/no | Allows the transaction to have a fixed item already; it is replaced by the items of the parts. |

## get_collective_split

**Propose collective debit split** – Detects a collective debit (several contract numbers with amounts in the purpose, sum equal to the amount) and returns the proposed parts; changes nothing.

| Field | Type | Description |
|---|---|---|
| **`id`** | text | ID of the transaction. |

## end_item_at_contract_end

**End item at contract end** – Sets the end of a fixed item to the month of its contract end (field contract end). The plan stops after that month; remove the end in the item to undo.

| Field | Type | Description |
|---|---|---|
| **`id`** | text | ID of the fixed item. |

## ignore_contract_end

**Ignore expired contract** – Hides the alert "contract expired" for the current contract end of a fixed item. A changed contract end reports again.

| Field | Type | Description |
|---|---|---|
| **`id`** | text | ID of the fixed item. |

## set_contract_end_auto

**End items automatically at contract end** – Switches on or off that fixed items with an expired contract end get their end set automatically (default off).

| Field | Type | Description |
|---|---|---|
| **`enabled`** | yes/no | True: end items automatically at contract end. |

## unsplit_booking

**Remove split** – Remove the split of a transaction; it is categorised like a new transaction.

| Field | Type | Description |
|---|---|---|
| **`id`** | text | ID of the transaction. |

## add_rule

**Add rule** – Create an assignment rule (text pattern to category or item).

| Field | Type | Description |
|---|---|---|
| **`pattern`** | text | Text that must appear in counterparty or purpose. (example: `edeka`) |
| `pattern_in` | choice | Where the pattern is searched: both (counterparty and purpose, default), counterparty or purpose. |
| `and_pattern` | text | Optional second text; the rule only applies if the pattern and this text both occur. | separates alternatives. |
| `and_in` | choice | both, counterparty or purpose (default both). |
| `not_pattern` | text | Optional text; the rule does not apply if it occurs. | separates several. |
| `not_in` | choice | both, counterparty or purpose (default both). |
| `category` | text | ID or name of the category. |
| `item` | text | ID of the fixed item. |
| `sign` | choice | out = expenses only, in = income only. |
| `fallback` | yes/no | Apply the rule only if no fixed item matches. |

## update_rule

**Update rule** – Change or archive a rule.

| Field | Type | Description |
|---|---|---|
| **`id`** | text | ID of the entry. |
| `pattern` | text | Text that must appear in counterparty or purpose. |
| `pattern_in` | choice | Where the pattern is searched: both (counterparty and purpose, default), counterparty or purpose. |
| `and_pattern` | text | Optional second text; the rule only applies if the pattern and this text both occur. | separates alternatives. |
| `and_in` | choice | both, counterparty or purpose (default both). |
| `not_pattern` | text | Optional text; the rule does not apply if it occurs. | separates several. |
| `not_in` | choice | both, counterparty or purpose (default both). |
| `category` | text | ID or name of the category. |
| `item` | text | ID of the fixed item. |
| `sign` | choice | out = expenses only, in = income only. |
| `fallback` | yes/no | Apply the rule only if no fixed item matches. |
| `archived` | yes/no | Archive the entry (hidden, history is kept). |

## delete_rule

**Delete rule** – Delete a rule.

| Field | Type | Description |
|---|---|---|
| **`id`** | text | ID of the entry. |

## suggest_rule

**Suggest rule** – Suggests a rule for a transaction you assigned by hand (applies to similar transactions of the same counterparty). Changes nothing.

| Field | Type | Description |
|---|---|---|
| **`id`** | text | ID of the entry. |

## preview_rule

**Preview rule** – Shows which transactions a rule (not yet saved) would hit, how many it would change on "Apply rules again" and warnings (hits many transactions assigned otherwise, rule never reached). Changes nothing.

| Field | Type | Description |
|---|---|---|
| `id` | text | ID of the rule being edited; leave empty for a new rule. |
| **`pattern`** | text | Text that must appear. | separates alternatives. |
| `pattern_in` | choice | both, counterparty or purpose (default both). |
| `and_pattern` | text | Optional second text. |
| `and_in` | choice | both, counterparty or purpose (default both). |
| `not_pattern` | text | Optional exclusion text. |
| `not_in` | choice | both, counterparty or purpose (default both). |
| `sign` | choice | out = expenses, in = income, empty = all. |
| `category` | text | ID of the category (only shown in the examples). |
| `item` | text | ID of the fixed item. |
| `limit` | number | Maximum number of example transactions (1 to 25, default 8). |

## get_rule_overview

**Rule overview** – Per active rule: how many transactions match, in how many it is the first matching rule, and which rule or fixed item covers it. A rule with matches but no wins can never apply. Changes nothing.

No fields.

## explain_booking

**Explain assignment** – Explains why a transaction is assigned as it is: own rule (with the text that matched), fixed item (contract number, name or words and amount), default rule or own account. Changes nothing.

| Field | Type | Description |
|---|---|---|
| **`id`** | text | ID of the entry. |

## suggest_categories

**Suggest categories** – Suggests rules from earlier assignments: same counterparty assigned the same way several times while more transactions are still open. Changes nothing.

No fields.

## suggest_transfers

**Suggest transfers** – Finds possible transfers between your own accounts (same amount with opposite sign, a few days apart). Changes nothing.

No fields.

## suggest_plans

**Suggest savings plans** – Finds regular purchases or sales per position (same amount at even intervals) that could be a savings plan. Changes nothing.

No fields.

## set_learn_threshold

**Threshold for category suggestions** – How often a counterparty must be assigned the same way before a suggestion appears (2 to 50). 0 turns suggestions off.

| Field | Type | Description |
|---|---|---|
| **`threshold`** | number | Number of equal assignments, 0 = off |

## set_default_account

**Default account for bookings** – Account preselected in the Bookings tab (empty = all accounts).

| Field | Type | Description |
|---|---|---|
| `account` | text | Account ID or empty. |

## assign_bookings

**Assign category to bookings** – Assigns a category to several bookings at once (like a manual assignment: the bookings are locked against rules). Bookings with a split are skipped.

| Field | Type | Description |
|---|---|---|
| **`ids`** | object (JSON/YAML) | List of booking IDs. |
| `category` | text | Category ID (empty removes the assignment). |

## assign_booking_account

**Assign account to bookings** – Assigns bookings to an account afterwards (selection, all of an import or all without account). Changes no amounts and no balance.

| Field | Type | Description |
|---|---|---|
| `account` | text | Account ID; empty clears the assignment. |
| `ids` | object (JSON/YAML) | List of booking IDs. |
| `import_id` | text | All bookings of this import. |
| `only_unassigned` | yes/no | Do not change bookings that have an account. |

## add_partial_payment

**Record partial payment** – Records a partial payment for an item in a month; the actual amount is the sum of the partial payments.

| Field | Type | Description |
|---|---|---|
| **`id`** | text | Item ID. |
| **`month`** | text | YYYY-MM. (example: `2026-12`) |
| **`amount`** | number | Amount of the partial payment. |
| `date` | text | Payment date (optional). |

## undo_partial_payment

**Undo partial payment** – Undoes the last partial payment of an item in a month.

| Field | Type | Description |
|---|---|---|
| **`id`** | text | Item ID. |
| **`month`** | text | YYYY-MM. (example: `2026-12`) |

## move_rule

**Move rule** – Moves a rule one place up or down. The first matching rule applies.

| Field | Type | Description |
|---|---|---|
| **`id`** | text | ID of the entry. |
| **`direction`** | choice | up (checked earlier) or down (checked later). |

## rename_csv_profile

**Rename CSV profile** – Gives a remembered CSV column mapping a name of your choice.

| Field | Type | Description |
|---|---|---|
| **`id`** | text | ID of the profile (shown in the panel data). |
| **`name`** | text | New name. |

## delete_csv_profile

**Delete CSV profile** – Forgets a remembered CSV column mapping; the next file with these columns is detected automatically again.

| Field | Type | Description |
|---|---|---|
| **`id`** | text | ID of the profile (shown in the panel data). |

## apply_rules

**Apply rules** – Re-apply all rules to existing transactions. With dry run only list what would change; with ids only change those transactions.

| Field | Type | Description |
|---|---|---|
| `dry_run` | yes/no | Only report which transactions would change, change nothing. |
| `ids` | object (JSON/YAML) | Only change these transaction IDs (default: all). |
| `date_from` | text | Only transactions from this day (YYYY-MM-DD, inclusive). |
| `date_to` | text | Only transactions up to this day (YYYY-MM-DD, inclusive). |

## import_prices

**Import prices (CSV)** – Import prices of a position from CSV text (dry run by default).

| Field | Type | Description |
|---|---|---|
| **`position`** | text | ID of the position. |
| **`csv`** | text | Content of the CSV file. |
| `dry_run` | yes/no | Only check and report, write nothing. |
| `date_col` | number | Index of the date column (starting at 0); detected automatically if empty. |
| `price_col` | number | Index of the price column (starting at 0); detected automatically if empty. |
| `date_order` | choice | dmy = day.month.year, mdy = month/day/year. |

## set_default_rules

**Default rules** – Switch the built-in assignment rules for German merchants on or off.

| Field | Type | Description |
|---|---|---|
| **`enabled`** | yes/no | Switch on or off. |

## set_online_prices

**Online price lookup** – Switch the online price lookup (Yahoo, OpenFIGI, optionally Alpha Vantage) on or off. When off, nothing is sent to the internet.

| Field | Type | Description |
|---|---|---|
| **`enabled`** | yes/no | Switch on or off. |

## export_data

**Export data** – Writes all FinanzCheck data as a ZIP (JSON and one CSV per table) to the folder finanzcheck_export in the Home Assistant configuration and returns the file name. The file is not encrypted.

No fields.

## apply_starter_pack

**Create starter pack** – Create the common starter categories (German or English names).

| Field | Type | Description |
|---|---|---|
| `names` | object (JSON/YAML) | Only these starter categories (empty = all). (example: `["Lebensmittel", "Gehalt"]`) |
| `language` | text | de or en: language of the names that are created. (example: `en`) |

## set_demo_data

**Demo data** – Load or remove made-up demo data (only in an empty installation).

| Field | Type | Description |
|---|---|---|
| **`enabled`** | yes/no | Switch on or off. |
| `language` | text | de or en: language of the names that are created. (example: `en`) |

## dismiss_onboarding

**Hide first steps** – Hide or show the “First steps” checklist.

| Field | Type | Description |
|---|---|---|
| `dismissed` | yes/no | true hides the checklist, false shows it again. |

## undo_import

**Undo import** – Removes exactly the transactions of one import and restores the manual entries that were merged into it (dry run by default). The import ID is shown in the import log.

| Field | Type | Description |
|---|---|---|
| **`id`** | text | ID of the import from the import log. |
| `dry_run` | yes/no | Only check and report, change nothing. |

## forget_deleted_bookings

**Forget deleted transactions** – Forgets the remembered deleted bank transactions. They come back with the next import of the same file.

No fields.

## import_bookings

**Import transactions** – Import transactions from finanzcheck_import/bookings.json (dry run by default).

| Field | Type | Description |
|---|---|---|
| `dry_run` | yes/no | Only check and report, write nothing. |
| `delete_file` | yes/no | Delete the import file after a successful import. |
| `account` | text | Account ID for all files of this import (otherwise detected via the own IBAN, or file_accounts). |
| `file_accounts` | object (JSON/YAML) | Mapping file name → account ID. |
| `without_account` | yes/no | Deliberately import without account assignment when no account is known for files. |
| `set_balances` | yes/no | Also enter the closing balance of each statement as the account balance on the statement date (can be undone with the import). |

## import_transactions

**Import transactions from an add-on** – Takes transactions and balances from an add-on integration (dry run by default). Never creates accounts.

| Field | Type | Description |
|---|---|---|
| **`version`** | number | Version of the interface, currently 1. (example: `1`) |
| **`source`** | text | Name of the add-on, shown in the import log. (example: `mein-addon`) |
| **`accounts`** | object (JSON/YAML) | Per own account: IBAN, transactions and optional balance. See the API documentation. |
| `dry_run` | yes/no | Only check and report, write nothing. |
| `set_balances` | yes/no | Also store the supplied account balances. |

## import_amazon

**Import Amazon orders** – Reads Amazon orders (Order History.csv from the data export, optionally Refund Details.csv, or the copied text of the order page) and assigns them to bookings with an order number (dry run by default).

| Field | Type | Description |
|---|---|---|
| `dry_run` | yes/no | Only check and report, write nothing. |
| `orders_csv` | text | Content of the file Order History.csv from the Amazon data export. |
| `refunds_csv` | text | Content of the file Refund Details.csv from the Amazon data export (optional). |
| `page_text` | text | Copied text of the Amazon page Your Orders (optional). |

## amazon_groups

**Amazon product groups** – Lists the product groups of the stored Amazon orders with counts, chosen category and suggestion.

No fields.

## set_amazon_groups

**Set categories of Amazon product groups** – Saves the category for each Amazon product group (empty = none).

| Field | Type | Description |
|---|---|---|
| **`groups`** | object (JSON/YAML) | Product group and category id. |

## amazon_learn

**Suggest Amazon item rules** – Suggests rules on item names learned from your own assignments (preview only).

| Field | Type | Description |
|---|---|---|
| `threshold` | number | Minimum number of equal assignments. |

## add_amazon_rules

**Create Amazon item rules** – Creates several rules that search the item names of Amazon orders.

| Field | Type | Description |
|---|---|---|
| **`rules`** | object (JSON/YAML) | List of search text and category. |

## clear_amazon

**Remove Amazon data** – Removes the stored Amazon orders and the assignments on bookings; automatic splits are undone (dry run by default).

| Field | Type | Description |
|---|---|---|
| `dry_run` | yes/no | Only report, change nothing. |

## import_depot_statements

**Import securities statements** – Imports purchases, reinvestments and sales from the uploaded securities statements (PDF) in finanzcheck_import/depot_statements.json (dry run by default).

| Field | Type | Description |
|---|---|---|
| `dry_run` | yes/no | Only check and report, write nothing. |
| `delete_file` | yes/no | Delete the import file after a successful import. |
| `create_positions` | yes/no | Creates positions for unknown ISINs in the sub-depot (otherwise these entries are skipped). |

## post_transfers

**Post transfers** – Post transfers to own accounts into the balances (dry run by default).

| Field | Type | Description |
|---|---|---|
| `dry_run` | yes/no | Only check and report, write nothing. |

