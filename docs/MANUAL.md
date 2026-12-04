# FinanzCheck – User manual

**English** · [Deutsch](HANDBUCH.md)

This manual explains **what you can do where in the panel** and what each button is for. How the numbers are calculated is described in the [Calculation rules](CALCULATION.md); all actions for automations are listed under [Services](SERVICES.md).

**Contents**
1. [The idea in three minutes](#1-the-idea-in-three-minutes)
2. [First start](#2-first-start)
3. [Overview tab](#3-overview-tab)
4. [Items tab (the plan)](#4-items-tab-the-plan)
5. [Month tab (plan and actual)](#5-month-tab-plan-and-actual)
6. [Transactions tab (account movements)](#6-transactions-tab-account-movements)
7. [Accounts tab](#7-accounts-tab)
8. [Portfolio tab](#8-portfolio-tab)
9. [Import and Settings tabs](#9-import-and-settings-tabs)
10. [Integration options](#10-integration-options)
11. [Typical workflows](#11-typical-workflows)
12. [FAQ and troubleshooting](#12-faq-and-troubleshooting)

---

## 1. The idea in three minutes

FinanzCheck answers three questions:

| Question | Where in the panel |
|---|---|
| **What do I own?** Accounts and securities, and the total net worth. | Accounts, Portfolio, Overview |
| **What is planned and what actually happened?** Fixed income and expenses (rent, salary, insurance) as the plan, plus what really left the account. | Items, Month, Transactions |
| **How is it developing?** Histories as sensors, charts and optionally in Grafana. | Overview, dashboard |

Key terms:

- **Category:** a group such as *Groceries*, *Energy* or *Salary*. Every category is an **expense**, **income**, **savings** or **provision**.
- **Item:** a fixed, recurring amount in a category, e.g. *Rent 850 € monthly on the 1st*. Items make up the **plan**.
- **Transaction (booking on an account):** a single account movement, either from a bank statement (bank) or entered by hand.
- **Actual:** the amount really paid for an item in a month. It comes from an assigned transaction, from your entry, or automatically from the due date.
- **Account:** checking account, savings, cash … with balance and history.
- **Portfolio, position, booking:** a securities account, the funds/ETFs/shares in it, and the purchases and sales.

**Important:** FinanzCheck **never** accesses your bank account and never places an order. You enter data yourself or upload bank statements. Everything stays local in Home Assistant.

## 2. First start

1. After installation **FinanzCheck** appears in the sidebar. The first time, press **Ctrl+F5** once so the browser loads the new interface.
2. On an empty installation the **Overview** shows a welcome card with four ways to start:

| Button | What happens |
|---|---|
| **Start guided setup** | The assistant walks you through six steps: categories, accounts, portfolio, positions with opening balance, fixed items, bank transactions. Every step can be **skipped**; **Quit assistant** stops at any time. |
| **Create starter pack** | Creates common categories (groceries, energy, salary …). Existing ones are not changed. |
| **Load demo data** | Made-up sample data to try things out. A banner at the top offers **Remove demo data**, which deletes only the demo entries. While demo data is active, no long-term statistics are written. |
| **Start on my own** | Hides the card; you create everything yourself. |

3. The **“First steps” checklist** on the Overview then shows what is still missing; **Open** jumps to the right tab. **Hide** closes it; under *Settings* you can show it again.

> **Tip:** If you are unsure, start with the **demo data**, click through all tabs, remove the demo data again and then begin with the guided setup.

## 3. Overview tab

View only. Key figures are shown as tiles at the top:

- **Total net worth** = portfolio value + account balances
- **Portfolio value, cost basis, account balances**
- **Gain/loss unrealized, realized, historic, total since purchase** (explained in the [calculation rules](CALCULATION.md#portfolio-and-gainloss-fifo))
- **Planned and actual expenses/income (month)**, **planned balance**, **planned savings/provision**, **running expenses**
- **Bookings to confirm:** portfolio bookings created automatically by plans that you should check

Below: **net worth history** (chart), **portfolio by owner** and **by portfolio**. Positions without a price are listed under **No price**; set their price by hand in the Portfolio tab.

At the bottom you see the date of the last price. For shares and ETFs this can be an intraday value.

Top right on every tab: **↻ Reload** re-reads all data.

## 4. Items tab (the plan)

Here you create **categories** and **fixed items**. The items make up the plan for every month.

| Button | Purpose |
|---|---|
| **+ New item** | Create a new fixed amount (form below). |
| **+ New category** | Create a new group: name, direction (expense/income/savings/provision), optional icon (e.g. `mdi:home`). The checkbox “amounts count as actual automatically from the due date” is meant for salary, pension and standing orders. |
| **Show archived** | Shows archived items and categories. |
| **Edit category** (on each category) | Name, icon, automatic actual, archive. |
| **Edit** (on an item) | Name, category, validity, rhythm, due day, note. |
| **Change amount** | New amount **from a month onwards**. Earlier months keep the old amount. Use this for price increases instead of overwriting the item. |
| **Archive / Activate** | Hide an item without losing its history. |

**“New item” form:**
- **Name** and **category** (“+ New category …” is available there too)
- **Amount per due date** and **valid from month**
- **Rhythm:** every N months, optionally with a start month (monthly, quarterly, yearly …)
- **Due day:** 1–31 or `end` for the end of the month
- **Actual automatic:** *yes* = the amount counts as paid from the due date (salary, standing order); *no* = you enter the actual yourself or it comes from a transaction; *like category* = setting of the category
- Optional: **Who**, **contract number**, **note**

## 5. Month tab (plan and actual)

The month view compares plan and actual per item.

- Change the month with **◀ Previous month**, **Current month**, **Next month ▶** or the month field.
- A table at the top summarizes plan and actual per direction.
- Each row of the item list has an **actual field**: type an amount and press **Enter** or **Tab** to save. **Saving an empty field** deletes your own value.
- The tag next to the value shows its origin: **Bank** (from an assigned transaction), **automatic** (from the due date). **Your own value always takes precedence.**

## 6. Transactions tab (account movements)

All individual account movements end up here, from bank statements or entered by hand.

### Top: month, filter, key figures
- Change the **month** as in the Month tab.
- **View:** *All*, *Open (unassigned)*, *Running expenses*, *Fixed items*, *Transfers*, *Income*, *Entered manually*.
- Tiles: running expenses, fixed items (bank), transfers, other income, **Open** (not yet assigned).

### Entering an expense or income by hand
Enter description, amount (always positive), date, category and expense/income, then **Add**. Good for cash payments.

### The transaction table
- Click a **column header** to sort; click again to reverse.
- In the **Category / item** column you choose the category directly from the list (“+ New category …” creates it immediately). Rows with a **fixed item** show its name.
- **Rule suggestion:** If you change the category or fixed item of a transaction by hand (selection field in the list or “Edit”) and there are more transactions with the same counterparty, FinanzCheck asks whether to create a **rule for similar transactions**. The window says how many transactions there are and how many of them would be assigned differently (ones set by hand never), and shows up to three examples. “Create rule” opens the rule form with the suggestion (editable); after saving, “Re-apply rules” opens with period and preview. Nothing changes until you confirm. No suggestion if there are no other transactions of that counterparty or the same rule already exists.
- The **origin** tags: *Bank*, *manual*, *open*, *transfer* and, when a rule assigned it, *Rule: <search text>* (your rule), *Default: <category>* (built-in default rule) or *by hand* (set by you, never overwritten).

| Button in the row | Purpose |
|---|---|
| **Rule** | Turn this transaction into a **rule**: “if the text contains …, assign category/item …”. The form explains in if-then wording what happens. The rule applies to future imports right away; **it does not change existing transactions** — use “Re-apply rules” (Settings tab) for that. |
| **Edit** | Change category, fixed item, note. For **manual** transactions also amount, date, description. **Bank transactions stay unchanged** (only assignment and note). Here you can also mark a **transfer to one of your own accounts**. |
| **Delete** | Remove the transaction. A bank transaction comes back when the same file is read again. |

Bank statement import, rules and maintenance are in the **Import** and **Settings** tabs (section 9).

Rules also apply to **manually entered** transactions as long as you do not pick a category when adding them (rule text = description). If you pick a category, the transaction counts as set by hand.

## 7. Accounts tab

One row per account with bank, owner, type, balance, date, change and a small history chart. The **total** is at the top right.

| Button | Purpose |
|---|---|
| **+ New account** | Name, bank, IBAN/number, owner, type, **current balance** and date. |
| **New balance** | Enter a new balance for a date. The old balance stays in the history. This is the normal upkeep, e.g. once a month. |
| **History** | All previous balances; single ones can be deleted. |
| **Edit** | Change master data. |
| **Archive** | The account no longer counts in totals and histories. |

## 8. Portfolio tab

Three levels: **portfolio** (e.g. at a bank) → **position** (fund, ETF, share) → **booking** (purchase, sale, switch).

### Bar at the top
- **+ New portfolio**, **+ New position**, **+ New booking**, **+ New plan**
- **Show archived**, **Hide positions with 0 units**
- **Gain calculation from:** the cut-off date from which gains and losses are counted. The holding on that day counts as cost basis. Changing it recalculates everything.

### Portfolios
Table with value, gain/loss unrealized and total. **Edit** changes name, owners (comma-separated), number, bank or archives it.

### Positions
- With an **ISIN** FinanzCheck fetches the price automatically. Without one you set prices yourself.
- Positions with a **group** are shown together; click the group to expand it.
- Buttons per position:

| Button | Purpose |
|---|---|
| **Price** | Set a price by hand for a date. |
| **Prices (CSV)** | Load a price history from a CSV file (e.g. redemption prices from a fund company). You see a preview first and assign the date and price columns. |
| **Booking** | New booking for this position. |
| **Bookings** | Filters the booking table to this position. |
| **Edit** | Name, ISIN, portfolio, sub-portfolio, group, historic gain/loss, price symbol, archive. |

### Bookings
Purchases, sales and switches with date, units, price, fee, tax. **Important:** this is only an entry in FinanzCheck, **nothing is triggered at your bank or broker**. **Correct** and **Delete** per row; **Show all bookings** removes the limit of the latest 60.

### Plans (savings plans, switches)
A plan creates bookings automatically on the due day, e.g. “100 € monthly into fund X on the 1st”. You choose the type (purchase, sale, switch), the size (amount, units or percent), one-off or recurring, and the price (e.g. the closing price of the same day). Automatically created bookings are listed on the Overview under **Bookings to confirm** until you check them.

## 9. Import and Settings tabs

### Import tab
| Section | Button | Purpose |
|---|---|---|
| **Import bank statement** | **Upload bank statement (PDF or CSV)** | The main way in for transactions. See [Importing a bank statement](#importing-a-bank-statement). |
| | **Import log** | Every import with time, **file(s)**, new transactions, duplicates and ones you deleted. **Undo …** removes exactly the transactions of one import (preview first, then confirmation). The “File(s)” column names the source files; **Details** shows format (CSV, PDF with the detected layout), period and count per file. Imports from earlier versions show “unknown”. |
| **Prices** | **Fetch prices now** | Fetches prices immediately. Otherwise this runs every 3 hours by itself. Both only work if the **online price lookup** (Settings tab) is switched on (off at first on new installations; when off, nothing goes to the internet). You set up a second source (Alpha Vantage) in the [options](#10-integration-options). |
| | **Prices from CSV file …** | Load a price history from a CSV file; you choose the position, see a preview and map the date and price columns. |
| **Import** | **Dry run / Import** | For advanced users: reads an import file `finanzcheck_import/import_plan.json` in the HA configuration folder. Not needed day to day. |

### Settings tab
| Section | Button | Purpose |
|---|---|---|
| **Rules** | **New rule** | Creates a rule by hand: “IF the transaction text contains … (several terms with `\|` for OR), THEN assign it to this category or fixed item”, for expenses, income or all. Saving does **not change existing transactions**. |
| | **Up / Down** (per rule) | Changes the **order**: the rules are numbered and **the first matching rule applies**. If a general rule (“market”) sits before a more specific one (“edeka market”), move the specific one up. After that come your fixed items, then the default rules. Also available as service `move_rule`. The order affects new imports and “Re-apply rules”. |
| | **Edit / Delete** (per rule) | Change or remove a rule. Your rules take precedence over the default rules. |
| | **Re-apply rules** | First choose the **period** (presets such as Today, Current month, Last year, All transactions, or **Custom** with two calendars and “Apply”), then **Run**. A **preview** follows with current and new assignment per transaction and a checkbox (all ticked at first); **Change selected** applies only the ticked ones. Transactions you set by hand are never changed. |
| | Checkbox **Use default rules for German merchants** | Turns the bundled assignment rules (REWE, Aldi, …) on or off. Turn it off if you are not in Germany or want only your own rules. |
| **CSV profiles** | **Rename** / **Delete** | Shows the remembered CSV mappings (name, columns, last used; at most 10). The name starts as the file name and can be changed freely. **Delete** forgets a mapping that is no longer right; the next file with these columns is detected automatically again. |
| **Online price lookup** | Checkbox **Use online price lookup** | Switches every internet price lookup on or off. |
| **Setup** | **Guided setup** | Starts the assistant again (only creates new entries). |
| | **Create starter pack (categories)** | Adds missing default categories. |
| | **Load / Remove demo data** | Only possible on an empty installation. |
| | **Show “First steps” checklist** | Brings back the hidden checklist. |
| **Export data** | **Export all data (ZIP)** | Downloads all data as a ZIP: `finanzcheck.json` (everything) and one CSV file per table (semicolon, UTF-8). Not encrypted, keep it safe. The same for automations: service `export_data` (writes to `finanzcheck_export/` in the HA configuration folder). |
| | **Restore from export …** | Preview first, then confirmation; replaces all data, the current state is backed up first. See [Data format](DATA.md). |
| **View in Home Assistant** | **Show dashboard template** | Ready-made dashboard configuration to copy. See [Dashboard](DASHBOARD.en.md). |
| | **Set up Grafana** | Instructions for Grafana. See [Grafana](GRAFANA.en.md). |
| **Maintenance** | **Post transfers to accounts …** | Transfers (e.g. checking → savings) change account balances. The dry run shows what would be posted; “included” means the amount is already part of the entered balance. |
| | **Rebuild statistics** | Rewrites the long-term statistics. Otherwise this runs automatically shortly after every change. |

In every window the buttons are at the bottom right in one row: the action, and “Cancel” or “Close” at the far right.

## 10. Integration options

Settings → Devices & services → **FinanzCheck** → **Configure**:

- **Allowed users:** administrators always have access. Here you additionally select normal users who may use the panel, the services and the upload (e.g. a spouse). Users who are not selected see nothing.
- **Alpha Vantage API key (optional):** second price source for when Yahoo returns no price. Free key from alphavantage.co (25 requests per day).

## 11. Typical workflows

### Importing a bank statement
1. **Import** tab → **Upload bank statement (PDF or CSV)** and choose one or more files (either only PDF or only CSV).
2. **PDF (known layouts only: VR banks, Sparkasse with separate debit/credit columns):** PDF statements are built differently from bank to bank and even between branches of the same bank; we cannot guarantee that your PDF is read. **Your PDF is not read?** Send us an anonymised sample as an issue (all names, IBANs, account numbers, amounts and payment purposes replaced, layout and columns unchanged, never a real statement); we will then build the reader for an upcoming version. If it is not recognised, use the CSV (export in online banking) or convert the PDF to CSV with a converter. FinanzCheck strictly checks that the balances add up and that statements follow each other without gaps. On any deviation **nothing** is saved and the reason is shown.
3. **CSV (any bank):** the dialog **CSV import: map columns** opens. Check the preview of the first rows and the automatically detected mapping (date, amount, counterparty, purpose …). Correct wrong columns, set **Date format** and **Reverse sign** if needed, click **Check again**, then **Create import file + dry run**. Below, **Detected transactions** lists all transactions of the file (up to 300) with date, amount and text before anything is written. The mapping is remembered for future files with the same column headers (manage it under Settings → **CSV profiles**). Sparkasse (CSV-CAMT, CSV-MT940) and VR bank exports are usually detected without any changes. Rows marked as pending (not yet booked) are not imported; the message gives their number, and they are included once booked in the next export. If the counterparty IBAN is missing but account number and bank code exist, the IBAN is built from them (only used to match your own accounts).
4. The **dry run** shows how many transactions are new. FinanzCheck detects duplicates itself, even when the same transaction comes from another export variant (different spelling, reference in only one file, counterparty inside the purpose). Similar but uncertain cases (same amount, date at most 3 days apart, similar text) are **imported** and listed as **possible duplicates** in the dry run and in the import log; if one is a duplicate, delete it under “Transactions” (or undo the whole import). Only **Import now** saves.
5. Afterwards, in the Transactions tab with the **Open** filter, go through the unassigned transactions: pick a category or create a permanent assignment with **Rule** (for existing transactions afterwards use Settings → **Re-apply rules**).

### Adding a new fixed item (e.g. a streaming subscription)
Items → **+ New item** → name, category, amount, rhythm, due day → Save. It appears in the plan immediately from the chosen month.

### Price increase on a contract
Items → **Change amount** on the item → new amount and the month from which it applies.

### Checking actual amounts for a month
Month → pick the month → look at rows with deviations → enter the actual if needed, or in the Transactions tab assign the matching transaction to the item (transaction → **Edit** → fixed item).

### Keeping account balances up to date
Accounts → **New balance** on the account. Once a month is enough.

### Setting up a portfolio with an opening balance
Portfolio → **+ New portfolio**; **+ New position** (with ISIN); **+ New booking** as a purchase with units and the price of the cut-off day. For gain calculation starting today use today's price as cost basis; enter an earlier result on the position as **historic gain/loss**. **Current value:** In the assistant (positions step) and with **+ New position** you can enter the **current price per unit**; in the assistant alternatively the **current total value** of the position (divided by the number of units), with a date. Without input the entry price counts as the current price; with an ISIN FinanzCheck fetches the price automatically, otherwise you can add it any time with **Set price** (which also accepts a price per unit or a total value).

### Setting up a savings plan
Portfolio → **+ New plan** → type *Purchase*, position, amount, recurring, day of month.

## 12. FAQ and troubleshooting

**The panel shows the old interface or stays empty.** Press Ctrl+F5; if that does not help after an update, restart Home Assistant.

**I do not see FinanzCheck in the sidebar.** You are not an administrator and not selected under *Configure → Allowed users*.

**My PDF statement is rejected.** The check is deliberately strict (balances, continuity with the previous statement). The message gives the reason. If a statement in between is missing, upload it first. PDF is only read for known layouts (VR banks, Sparkasse with separate debit/credit columns); otherwise use the CSV from online banking or convert the PDF to CSV with a converter.

**A column is detected wrongly during CSV import.** Pick the right column in the dialog and click **Check again**. If expenses are positive in the file, tick **Reverse sign**.

**A fund has no price.** It is listed on the Overview under *No price*. In the Portfolio tab use **Price** (by hand) or **Prices (CSV)** on the position, or enter the ISIN.

**Values in Grafana or on the dashboard are wrong.** Go to *Settings* → **Rebuild statistics**. No statistics are written while demo data is active.

**I deleted or changed something by mistake.** Bank transactions can be restored by uploading the file again. For everything else only a backup helps. The data export (*Settings* → *Export all data*) is **not** a backup to restore from, but a readable copy of your data (e.g. for a spreadsheet or to switch programs). **Make a copy of `/config/.storage/finanzcheck.data` before larger changes.**

**Where is my data?** Only locally in `/config/.storage/finanzcheck.data`. Nothing is sent to a server, except price lookups (ISIN/symbol to Yahoo, OpenFIGI or Alpha Vantage). The data is not encrypted; details, limits and recommendations: [Privacy](PRIVACY.md).
