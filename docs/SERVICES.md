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
| [`suggest_rule`](#suggest_rule) | Suggest rule |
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
| `note` | text | Free note. |

## delete_booking

**Delete transaction** – Delete a transaction.

| Field | Type | Description |
|---|---|---|
| **`id`** | text | ID of the entry. |

## add_rule

**Add rule** – Create an assignment rule (text pattern to category or item).

| Field | Type | Description |
|---|---|---|
| **`pattern`** | text | Text that must appear in counterparty or purpose. (example: `edeka`) |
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

## post_transfers

**Post transfers** – Post transfers to own accounts into the balances (dry run by default).

| Field | Type | Description |
|---|---|---|
| `dry_run` | yes/no | Only check and report, write nothing. |

