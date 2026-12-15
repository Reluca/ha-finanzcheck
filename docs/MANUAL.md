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
| **Load demo data** | Made-up sample data to try things out, for the previous and the current year (until today): two accounts with transactions and transfers, an investment account and a loan with balances over 24 months, items in every state (booked, partial, expected, overdue, automatic, without transactions, expired and future contract end), a collective debit (older ones are already split), rules with “counterparty only”, AND and exclusion plus a rule that never applies, open transactions across both years, the tax year (assignments, 50 % share, single mark, receipt note, candidate, item without payment), budgets in red, yellow and green, a portfolio with equity, bond, commodity and money market funds (group with sub-depot, reinvestment, sale), watchlist and price alert. The demo funds carry made-up ISINs; FinanzCheck never looks them up online. A banner at the top offers **Remove demo data**, which deletes only the demo entries. While demo data is active, no long-term statistics are written. |
| **Start on my own** | Hides the card; you create everything yourself. |

![Welcome card](images/welcome.png)

![Guided setup](images/wizard.png)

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

![Overview tab](images/overview.png)

Top right on every tab: **↻ Reload** re-reads all data.

## 4. Items tab (the plan)

Here you create **categories** and **fixed items**. The items make up the plan for every month.

**Two-part list (since 0.19.0):** At the top, **With assignments (n)** lists items that had at least one transaction assigned in the last 12 months, planned items (start in the current or next month) and items set to "Actual automatic" (on the item or its category, e.g. salary, pension). Below it, collapsed, **Still without transactions (n)** holds everything else (templates, legacy items, empty categories); click the arrow to expand or collapse, the choice is kept until you reload the page. Both sections are grouped by category and have the same buttons. The assignment is not stored but derived from your transactions each time the tab is shown: when a transaction is assigned to a lower item (import, rule, by hand) it moves to the top the next time the tab is shown; when the last assignment is removed or older than 12 months it moves back down. The **search field** searches item, category, "Who" and contract number in both sections (confirm with Enter); if there are matches below, that section opens. **Show archived** adds archived items, which follow the same split.

| Button | Purpose |
|---|---|
| **+ New item** | Create a new fixed amount (form below). |
| **+ New category** | Create a new group: name, direction (expense/income/savings/provision), optional icon: **Choose icon …** opens a picker with search (e.g. “house”) and a grid; you can also type the name (e.g. `mdi:home`) by hand. The checkbox “amounts count as actual automatically from the due date” is meant for salary, pension and standing orders. |
| **Show archived** | Shows archived items and categories. |
| **Edit category** (on each category) | Name, icon, automatic actual, archive. **Delete** removes a category that is no longer used anywhere; if transactions, items, rules or a budget still use it, FinanzCheck names the numbers and deletes nothing. **Merge …** moves transactions, items, rules and budget into another category (preview first, then confirmation) and deletes the old one. |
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

**New item and earlier transactions:** After saving a new item (also from “Detect & alerts”), FinanzCheck asks **Assign earlier transactions?** if already imported transactions match the item. The list shows date, counterparty and amount; **Assign** applies them, **Close** leaves everything unchanged. Transactions you set by hand are not touched. The sign must match the direction: an “expense” item does not take income.

![Items](images/items.png)

![Choose icon](images/icon-picker.png)

![Edit category](images/category-edit.png)

![Merge category](images/category-merge.png)

![Assign earlier transactions](images/assign-items.png)

## 5. Month tab (plan and actual)

The month view compares plan and actual per item.

- Change the month with **◀ Previous month**, **Current month**, **Next month ▶** or the month field.
- A table at the top summarizes plan and actual per direction and splits the actual: **Of which booked** (bank, entry, partial payments), **Of which automatic**, **Still expected** (due date not yet passed) and **Overdue** (due date passed, no booking); past months add **Not booked**. A legend counts the items per status.
- The **Status** column shows where each item stands, always with a **symbol and text** plus a colour (readable with colour blindness and in print): **✓ Booked** (green), **◐ Partial, … remaining** (yellow), **○ Expected** (grey, plan in italics), **! Overdue for n days** (orange), **⟳ Automatic** (blue, counts as actual from the due date without a bank booking), **– Not booked** (grey, dashed, past months only). Items without a due day and rhythms longer than a month (quarterly, yearly) are never overdue. Future months show everything as expected.
- **Show open only** hides booked and automatic items (the totals above still count all). The status is only a display; FinanzCheck calculates the actual unchanged.
- Each row of the item list has an **actual field**: type an amount and press **Enter** or **Tab** to save. **Saving an empty field** deletes your own value.
- The tag next to the value shows its origin: **Bank** (from an assigned transaction), **automatic** (from the due date). **Your own value always takes precedence.**

![Month with partial payment](images/month.png)

## 6. Transactions tab (account movements)

All individual account movements end up here, from bank statements or entered by hand.

![Transactions](images/bookings.png)

### Top: month, filter, key figures
- Change the **month** as in the Month tab.
- **View:** *All*, *Open (unassigned)*, *Running expenses*, *Fixed items*, *Transfers*, *Income*, *Entered manually*.
- Tiles in three groups: **Income** (fixed income such as salary or pension, other, total), **Expenses** (running, fixed items, total) and **Balance** (income minus expenses, transfers between your own accounts kept apart, “Balance after transfers” as the change of the account), plus **Open** (not yet assigned). Below, “Income by source” shows where the income comes from.

### Entering an expense or income by hand
Enter description, amount (always positive), date, category, optionally a **fixed item** (e.g. salary: type and category adjust, the transaction then counts as fixed income or a fixed item) and expense/income, then **Add**. Good for cash payments. If there is no suitable fixed item yet, create it first in the Items tab.

### The transaction table
- Click a **column header** to sort; click again to reverse.
- In the **Category / item** column you choose the category directly from the list (“+ New category …” creates it immediately). Rows with a **fixed item** show its name.
- **Rule suggestion:** If you change the category or fixed item of a transaction by hand (selection field in the list or “Edit”) and there are more transactions with the same counterparty, FinanzCheck asks whether to create a **rule for similar transactions**. The window says how many transactions there are and how many of them would be assigned differently (ones set by hand never), and shows up to three examples. “Create rule” opens the rule form with the suggestion (editable); after saving, “Re-apply rules” opens with period and preview. Nothing changes until you confirm. No suggestion if there are no other transactions of that counterparty or the same rule already exists.
- The **origin** tags: *Bank*, *manual*, *open*, *transfer* and, when a rule assigned it, *Rule: <search text>* (your rule), *Default: <category>* (built-in default rule; it only applies at word boundaries, "Umbuchung" does not count as "Buch"; transfers between your own accounts get "Private transfers") or *by hand* (set by you, never overwritten). **Why?** (since 0.19.0) explains the assignment with today's rules: for a rule its number, plain-language sentence and the **text that matched** (which search term, in counterparty or purpose, and the AND text if any); for a fixed item the reason (contract number, item name, or words of the name with a matching amount); default rule, transfer and by hand are explained as well. **Go to rule** jumps to the highlighted row in the rules table, **Edit rule** opens it. If the stored assignment differs from today's calculation (for example rules were changed), a note says so and “Re-apply rules” aligns it.

| Button in the row | Purpose |
|---|---|
| **Rule** | Turn this transaction into a **rule**: “if the text contains …, assign category/item …”. The form explains in if-then wording what happens. The rule applies to future imports right away; **it does not change existing transactions** — use “Re-apply rules” (Settings tab) for that. |
| **Split** | Distribute the transaction across **several categories** (see below). Not for transactions with a fixed item or transfers. |
| **Edit** | Change category, fixed item, note. For **manual** transactions also amount, date, description. **Bank transactions stay unchanged** (only assignment and note). Here you can also mark a **transfer to one of your own accounts**. |
| **Delete** | Remove the transaction. A bank transaction comes back when the same file is read again. |

![Why this assignment?](images/booking-why.png)

#### Assigning Amazon orders (since 0.21.0)
On the bank statement Amazon shows only the payment service and an order number, not **what** was bought. With the order data every Amazon transaction gets its items and thus the right category. Everything runs **locally**: FinanzCheck never signs in to Amazon, needs no cookies or browser extension and sends nothing to the internet. You get the order data from Amazon yourself:
- **Data export (recommended):** At Amazon, under “Request my data”, request the data about your orders; it usually takes a few days. You need `Order History.csv` (required) and `Refund Details.csv` (optional, for refunds). They contain item names, price per item and product groups.
- **Page text (quick):** Open the page “Your orders” (choose the period), select everything with Ctrl+A, copy with Ctrl+C and choose **Paste order page text …** in the panel. The text holds only item names and the total per order, **no single prices and no product groups**, so automatic splitting is not possible. If export data arrives later it replaces the page text, never the other way round.

**Flow (Import tab, section “Assign Amazon orders”):** **Choose Amazon file(s) …** (or pasting the text) first shows a **dry run**: how many orders were read, how many transactions will be matched (sure, unsure, without order), which categories change and for which items a rule is still missing. Only **Assign now** writes.
- **Matching:** A transaction with Amazon as counterparty and an order number (`123-1234567-1234567`) in the booking text belongs to that order. For a debit FinanzCheck first looks for the shipment with the same ship date, then any subset of items whose sum fits the amount; otherwise the amount is spread proportionally and the transaction is marked **unsure**. Refunds are matched to a subset in the same way. Cancelled items do not count. Manual transactions stay unchanged.
- **Display:** The transaction carries the tag **Amazon: n items**; the item names are in the tooltip.
- **Categories by item names:** A rule with **Search in: Amazon items** checks the item names of the order. If you choose **Rule** on an Amazon transaction, FinanzCheck suggests a word from the item name (not the payment service) and shows how many transactions it would hit. The rule applies to new matches at once; **Reassign orders** or **Re-apply rules** changes existing transactions.
- **Assign product groups …:** Amazon puts every item into a product group (column “Department”). The dialog lists the groups with the number of items and affected transactions; you choose a category per group (preselected is a suggestion from your categories). Hover over the item count to see the items of the group. Groups with a saved category and groups without transactions are hidden (**Show assigned groups** shows them for changes); “– none –” leaves a group open. **Save and reassign** shows the dry run. Your own item rules take precedence over the product group; categories you set by hand stay.
- **Splitting:** If the items of a transaction belong to different categories and the export has prices, the transaction is **split automatically** (rule text “Amazon split”; the sum is exact to the cent). Splits you made or locked stay.
- **Suggest rules …:** FinanzCheck counts locally (no AI) which words in item names you assigned the same way at least 3 times and at least 80 % of the time, and suggests rules for them if other transactions contain that word. **Create selected rules** creates rules with “Search in: Amazon items”; the dry run follows. Suggestions only appear once you have assigned a few Amazon transactions by hand.
- **Remove data:** **Remove Amazon data** deletes the stored orders and removes the matching and the automatic splits; categories set by hand stay.

**Limits:** The export was only tested with a German Amazon account; Amazon may change the format, missing columns are reported. “Misc.” and “Not Available” have no product group. A product group is coarse (e.g. “Tools & Home Improvement”); item rules separate finer. Vouchers and gift cards can shift amounts (then “unsure”).

Bank statement import, rules and maintenance are in the **Import** and **Settings** tabs (section 9).

#### Splitting a transaction
A shop purchase with groceries and drugstore items can be spread over several categories: **Split** on the row opens the “Split transaction” dialog. For each row choose a category, an amount (without sign) and an optional note; **Rest** puts the amount still open into that row, **Distribute evenly** divides the amount equally (leftover cents go to the first rows in order), **+ Add row** and ✕ change the number of rows (2 to 20). The **Rest** display must be 0 before **Save** is possible. A discount or deposit can be entered with a minus. The list then shows *split (n)* instead of the category (hover for the parts); monthly overview, category totals and the month card count each part, and the overall totals stay the same. Rules and “Re-apply rules” never change a split transaction; its amount cannot be changed. **Remove split** (same dialog, button “Split” on the row) undoes it and the transaction is categorised like a new one.

![Split a transaction](images/split.png)

#### Collective debits and contract numbers (since 0.19.0)
Some insurers debit several contracts with **one** transaction. The purpose then lists, per contract, a pair of **contract number, period (MM/YYYY) and amount**, for example `1.2345678.90 12/2025 319,69 3.9876543.21 12/2025 1.438,01`. FinanzCheck recognises this pattern and checks whether the sum of the amounts equals the transaction amount **exactly, to the cent**.
- **Sum matches:** The row shows the tag *Collective debit: n contracts* and the button **Split collective debit**. It opens the split window as a **preview** with one part per contract (amount, contract number, period as the note). Only **Save** splits; **Remove split** undoes it (like any split).
- **Assignment per part:** If the contract number belongs to a fixed item (field *Contract number* on the item), the part gets that item and its category; otherwise the category of the transaction applies. If the category is missing, choose it in the window. If the transaction already had a fixed item, it is replaced by the items of the parts (a note in the window says so). The item's actual (month, calendar, alerts) then comes from the part. The **tax type** applies per part through the assignment of the part's item or category (Tax year tab).
- **Sum does not match** (or fewer than two pairs): The row shows *Not split: sum does not match* or nothing; the transaction stays unchanged. FinanzCheck never guesses.
- **Contract number:** Wherever FinanzCheck recognises a contract number (pairs as above, entries such as "Vertragsnummer: …", "Versicherungsnummer", "Policennummer", and the contract number of the assigned item if it appears in the text), the transaction list shows the tag *Contract: …*, the “Why?” and “Edit transaction” windows name it, and it is a column **Contract number** in the tax year evaluation (table, CSV, PDF) and in the CSV table `bookings` of the data export (`contract_numbers`). The **search** above the transaction list also finds contract numbers (with or without dots, from 4 characters). IBAN, EREF, MREF, CRED, BIC and dates never count as a contract number; numbers have at least 6 digits.
- Only this one pattern (number, period, amount) is recognised on purpose. Other providers' formats stay unchanged and can be added later.


Rules also apply to **manually entered** transactions as long as you do not pick a category when adding them (rule text = description). If you pick a category, the transaction counts as set by hand.

![Bundled direct debit](images/split-bundle.png)

## 7. Accounts tab

One row per account with bank, owner, type, balance, date, change and a small history chart. The **total** is at the top right.

| Button | Purpose |
|---|---|
| **+ New account** | Name, bank, IBAN/number, owner, type, **current balance** and date. |
| **New balance** | Enter a new balance for a date. The old balance stays in the history. This is the normal upkeep, e.g. once a month. |
| **History** | All previous balances; single ones can be deleted. |
| **Edit** | Change master data. |
| **Archive** | The account no longer counts in totals and histories. |

![Accounts](images/accounts.png)

## 8. Portfolio tab

Three levels: **portfolio** (e.g. at a bank) → **position** (fund, ETF, share) → **booking** (purchase, sale, switch).

![Portfolio](images/depot.png)

![Position history](images/position-history.png)

### Bar at the top
- **+ New portfolio**, **+ New position**, **+ New booking**, **+ New plan**, **Import securities statement …** (see below; the same function as on the Import tab)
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
| **History** | Opens the position **history**: all bookings and distributions in chronological order with cash flow, holdings after and "net invested", above it the key figures: **invested** (purchases incl. fees), **proceeds** from sales, **distributions** (net), current **value**, **price gain** (value + proceeds − invested), **performance** (incl. distributions) and **return** on the invested amount. Here you also record **distributions** (dividends; net amount, taxes for information only) and delete them again. A distribution changes neither holdings, cost basis nor "total G/L", but counts in the history. The history covers all recorded bookings, "total G/L" in the depot starts at the profit calculation date. Services `get_position_history`, `add_distribution`, `delete_distribution`. |
| **Edit** | Name, ISIN, portfolio, sub-portfolio, group, historic gain/loss, price symbol, archive. |

With **+ New position** you can optionally enter the existing **holding** (units), the **buy price** and the **buy date** right away; FinanzCheck then creates the first buy booking (a holding without a buy price is rejected). Without these fields you add the quantity later with **Booking**.

### Bookings
Purchases, sales and switches with date, units, price, fee, tax. **Important:** this is only an entry in FinanzCheck, **nothing is triggered at your bank or broker**. **Correct** and **Delete** per row; **Show all bookings** removes the limit of the latest 60.

### Importing a securities statement (PDF) (since 0.19.0)
**Import securities statement …** (bar at the top; the same flow as **Upload securities statement (PDF)** on the [Import tab](#import-tab), since 0.19.0) reads the statements of a fund company and creates the purchases, reinvestments and sales as bookings. **Exactly one layout** is supported (statements with “UnionDepot”, “Unterdepot-Nr.” and the table booking/price date, transaction type, amount, sales charge, price, units); other providers, quarterly statements and holdings overviews are reported with a reason and nothing is imported. Reading the PDF needs the same extra package as the bank statement import (installed on first use).

1. **Create the depot:** The depot must exist with its **depot number** (the eight digits after “UnionDepot”), otherwise nothing is imported for that statement and the dry run names the number. The sub-depot number is the depot number plus two digits; these two digits are the **sub-depot** (UD) of the position.
2. **Upload:** Click the button and choose one or more PDF files. A **dry run** appears with one row per booking (date, status, depot, sub-depot, position, type, units, price, amount, fee, tax, note). Nothing is saved until you click **Import now**; closing discards the uploaded files.
3. **Matching:** Depot by depot number, position by sub-depot and ISIN. If no position with this ISIN exists yet it is created (**Create unknown positions: Yes**, marked “new position” in the dry run); with **No** these bookings are skipped.
4. **Transaction types:** *Anlage* becomes a **purchase**, *Wiederanlage* (reinvestment) a **purchase** with the note “Wiederanlage (Ertragsausschüttung)” (as distributions were treated before: not a plan purchase; it counts like any purchase in the yearly development), *Verkauf*, *Verkauf mit Kauf* and *Umschichtung Verkauf* a **sale**; the matching purchase of a switch gets the note “Kauf mit Verkauf (Umschichtung)”. The **price** is the issue price and already contains a sales charge; it is therefore not entered again as a fee on the booking, only shown for information in the dry run and in the note. For a reinvestment, **withholding tax (including solidarity surcharge) and church tax** are stored as a sum in the booking’s **Tax** field (information only, no tax calculation). The booking **date** is the booking date of the statement (not the price date). Other transaction types make the file be rejected.
5. **Duplicates:** A booking counts as present if it has the same key as the import from a table (depot, sub-depot, ISIN, date, direction, units) or if the same position has an identical booking (same direction, same units) within 5 days of date difference, as earlier manual entries may have; it is not created again and the dry run names the reason. The same file twice (also the copy “(1)”) is read once; if the same booking is in two different files it counts once.
6. **Comparison:** Below the dry run a table compares the latest **holdings according to the statement** (“Bestand am …”) per position with the holdings in FinanzCheck after the import. A deviation is only a hint (usually older statements or an opening balance are missing).
7. **Undo:** The import appears in the **import log** (Import tab, marked “Depot”). **Undo …** removes exactly its bookings and the positions created with it (positions that are used elsewhere by now stay).

Deliberately not included: a group savings plan and linking the debit on the account with the depot. The service `import_depot_statements` (dry run by default) works with the file `finanzcheck_import/depot_statements.json` created by the upload.

![Securities statement checked](images/depot-pdf-import.png)

![Securities statement imported](images/depot-pdf-done.png)

### Plans (savings plans, switches)
A plan creates bookings automatically on the due day, e.g. “100 € monthly into fund X on the 1st”. You choose the type (purchase, sale, switch), the size (amount, units or percent), one-off or recurring, and the price (e.g. the closing price of the same day). Automatically created bookings are listed on the Overview under **Bookings to confirm** until you check them.

## 9. Import and Settings tabs

![Import tab](images/import.png)

### Import tab
| Section | Button | Purpose |
|---|---|---|
| **Import bank statement** | **Upload bank statement or transaction export (PDF, CSV, CAMT or MT940)** | The main way in for transactions. See [Importing a bank statement](#importing-a-bank-statement). |
| **Import securities statement** | **Upload securities statement (PDF)** | Reads the PDF statements of a fund company (several files possible) and creates purchases, reinvestments and sales in the portfolio. The hint text names the supported layout; for an unknown layout, a quarterly statement or holdings that do not add up the file is reported and nothing is imported. The dry run with the “Holdings on …” comparison follows; nothing is imported until you confirm. The same flow as the shortcut **Import securities statement …** on the Depot tab, described under [Importing a securities statement (PDF)](#importing-a-securities-statement-pdf-since-0190). |
| **Assign Amazon orders** | **Choose Amazon file(s) …**, **Paste order page text …**, **Reassign orders**, **Assign product groups …**, **Suggest rules …**, **Remove Amazon data** | Enriches Amazon transactions with the items of the order and so assigns them to the right category; with dry run, entirely local. Flow: [Assigning Amazon orders](#assigning-amazon-orders-since-0210). |
| | **Import log** | Every import with time, **file(s)**, new transactions, duplicates and ones you deleted. **Undo …** removes exactly the transactions of one import (preview first, then confirmation). The “File(s)” column names the source files; **Details** shows format (CSV, PDF with the detected layout), period and count per file. Imports from earlier versions show “unknown”. |
| **Prices** | **Fetch prices now** | Fetches prices immediately. Otherwise this runs every 3 hours by itself. Both only work if the **online price lookup** (Settings tab) is switched on (off at first on new installations; when off, nothing goes to the internet). You set up a second source (Alpha Vantage) in the [options](#10-integration-options). |
| | **Prices from CSV file …** | Load a price history from a CSV file; you choose the position, see a preview and map the date and price columns. |
| **Import** | **Dry run / Import** | For advanced users: reads an import file `finanzcheck_import/import_plan.json` in the HA configuration folder. Not needed day to day. |

### Settings tab
| Section | Button | Purpose |
|---|---|---|
| **Rules** | **New rule** | Creates a rule by hand: “IF the text contains … (several terms with `\|` for OR), THEN assign it to this category or fixed item”. The form has these fields: **Search in** (*counterparty and purpose* as before, *counterparty only* or *purpose only*), optional **AND also contains** (the rule only applies if this text occurs too, with its own “search in”, e.g. counterparty contains `paypal` and purpose contains `fressnapf`), optional **Does NOT contain** (exclusion: if the text occurs the rule does not apply; several with `\|`) and the **direction** (*All transactions*, *Expenses only*, *Income only*). The rules table shows direction (↓ Expenses, ↑ Income, ↕ All), pattern, search area, AND text and exclusion in separate columns. Earlier rules keep working unchanged as “counterparty and purpose” without AND text and without exclusion. An amount as a filter is not provided. Saving does **not change existing transactions**. **Easier to understand (since 0.19.0):** the table has an **In words** column with one sentence per rule (“Applies to expenses if the counterparty contains “edeka” and the purpose does not contain “tankstelle”. Result: category …”); the same sentence appears in the form and follows your typing. Below the form the **hit list** shows how many existing transactions the rule would hit (date, counterparty, amount, current assignment, effect; the newest 8 as examples): how many would be reassigned by “Re-apply rules”, how many are already assigned that way, set by hand (they stay) or covered by an earlier rule or a fixed item. It uses the same check as “Re-apply rules”, so it matches that preview. Warnings: **many hits are currently assigned by hand or differently**, **very broad search text** (200 hits or more, or 30 or more if that is at least a third of all transactions) and **the rule would never apply** (everything is already covered by an earlier rule or a fixed item; new rules are added at the bottom, move them up with “Up”). When editing, it also names the transactions the new version no longer hits and that would therefore change. |
| | **Up / Down** (per rule) | Changes the **order**: the rules are numbered and **the first matching rule applies**. If a general rule (“market”) sits before a more specific one (“edeka market”), move the specific one up. After that come your fixed items, then the default rules. Also available as service `move_rule`. The order affects new imports and “Re-apply rules”. Rules where everything that matches is already covered by an earlier rule or a fixed item are marked **never applies** (with the covering rule), rules without any existing hit are marked **no match**; a note below the table gives the order (rules in the list, then fixed items, then rules “only after fixed items”, then default rules). |
| | **Edit / Delete** (per rule) | Change or remove a rule. Your rules take precedence over the default rules. |
| | **Re-apply rules** | First choose the **period** (presets such as Today, Current month, Last year, All transactions, or **Custom** with two calendars and “Apply”), then **Run**. A **preview** follows with current and new assignment per transaction and a checkbox (all ticked at first); **Change selected** applies only the ticked ones. Transactions you set by hand are never changed. |
| | **Suggestions from assignments** | Counts locally (no AI, no internet) how often you assigned the same counterparty the same way. From the **threshold** (default 3 equal assignments, making up at least 80 % of all assignments of that counterparty) and if there are still **open** transactions for it, a suggestion appears with the number of earlier hits and open transactions. Nothing is ever applied automatically: **Create rule** opens the normal rule form, then check in **Re-apply rules** with a preview what would change. Set the threshold (2 to 10, or **Off**) in the same dialog; services `suggest_categories`, `set_learn_threshold`. A transaction that only landed in “Other expenses/income” automatically (rule “no rule”) without you assigning it by hand also counts as open; it does not count as an assignment. Transfers, split transactions and manually locked transactions are not counted. |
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

![Suggestions from assignments](images/learn.png)

![Settings](images/settings.png)

![Rules](images/rules.png)

![Edit a rule with hit list](images/rule-form.png)

In every window the buttons are at the bottom right in one row: the action, and “Cancel” or “Close” at the far right.

## 10. Integration options

Settings → Devices & services → **FinanzCheck** → **Configure**:

- **Allowed users:** administrators always have access. Here you additionally select normal users who may use the panel, the services and the upload (e.g. a spouse). Users who are not selected see nothing.
- **Alpha Vantage API key (optional):** second price source for when Yahoo returns no price. Free key from alphavantage.co (25 requests per day).

## 11. Typical workflows

### Viewing bookings per account
In the Bookings tab choose the **account** next to the month: **All accounts**, a single account or **no account**. List, income/expenses, balance and categories of the month then apply to this selection only. With “All accounts” the table shows an **Account** column. The **default account for bookings** (Settings tab, Rules area) is preselected; if none is set, “All accounts”. The choice in the tab applies to the session and does not change the setting. Only the Bookings tab is filtered; Month, Overview, budgets, year analysis, sensors and statistics use all accounts.
**Assign account …** assigns existing bookings afterwards: all without account, the shown ones or all of an import. Single bookings: dialog **Edit** (“Account of the booking”). Amounts and balances never change. You create accounts in the Accounts tab; an account with bookings can be archived.

### Importing a bank statement
1. **Import** tab → **Upload bank statement or transaction export (PDF, CSV, CAMT or MT940)** and choose one or more files (one format per upload).
2. **PDF (known layouts only: VR banks, Sparkasse with separate debit/credit columns):** PDF statements are built differently from bank to bank and even between branches of the same bank; we cannot guarantee that your PDF is read. **Your PDF is not read?** Send us an anonymised sample as an issue (all names, IBANs, account numbers, amounts and payment purposes replaced, layout and columns unchanged, never a real statement); we will then build the reader for an upcoming version. If it is not recognised, use the CSV (export in online banking) or convert the PDF to CSV with a converter. FinanzCheck strictly checks that the balances **within each statement** add up. If a statement does not add up, **nothing** is saved and the reason is shown. If a statement is missing between two statements of an account (opening balance does not match the previous closing balance), that is only a **note** (column Continuity "GAP", also after the import): the statements you have are imported, and you upload the missing one later; no duplicates are created.
2a. **CAMT.053 (XML) and MT940 (text; extensions .xml, .sta, .mt940, .940 or .txt):** the standardised formats offered by many banks (online banking: "Export" → "CAMT" or "MT940"). They contain opening and closing balances, so the **strict balance check** applies as for PDF: if a statement does not add up to the cent, nothing is saved and the difference is shown. If the balances are missing the file is imported with a note. Pending (not yet booked) transactions are skipped, reversals are taken over with the opposite sign. There is no mapping dialog. For security, XML files with a document type declaration are rejected and the size is limited to 10 MB. Duplicates are recognised as with the other formats.
3. **CSV (any bank):** the dialog **CSV import: map columns** opens. Check the preview of the first rows and the automatically detected mapping (date, amount, counterparty, purpose …). Correct wrong columns, set **Date format** and **Reverse sign** if needed, click **Check again**, then **Create import file + dry run**. Below, **Detected transactions** lists all transactions of the file (up to 300) with date, amount and text before anything is written. The mapping is remembered for future files with the same column headers (manage it under Settings → **CSV profiles**). Sparkasse (CSV-CAMT, CSV-MT940) and VR bank exports are usually detected without any changes. Rows marked as pending (not yet booked) are not imported; the message gives their number, and they are included once booked in the next export. If the counterparty IBAN is missing but account number and bank code exist, the IBAN is built from them (only used to match your own accounts).
4. The **dry run** shows how many transactions are new. FinanzCheck detects duplicates itself, even when the same transaction comes from another export variant (different spelling, reference in only one file, counterparty inside the purpose). Similar but uncertain cases (same amount, date at most 3 days apart, similar text) are **imported** and listed as **possible duplicates** in the dry run and in the import log; if one is a duplicate, delete it under “Transactions” (or undo the whole import). Only **Import now** saves.
4a. **Unreadable files:** If you upload several files together and one of them is not a bank statement (for example a notice from the bank as PDF), it is **skipped** and marked in the check window with “no known statement layout”; the readable files are checked and imported as usual. If all files are unreadable, nothing is imported. The balances of the readable statements are still checked strictly.

**Cancelled upload:** If you close the check window without importing, the uploaded import file is discarded; a new upload always starts empty (nothing from an earlier attempt is added). Choose several files together in **one** upload.

![Skipped file](images/import-skipped.png)

5a. **Account of the bookings (since 0.18.0):** The dry run shows the **account** per file. For CAMT.053 and MT940 FinanzCheck detects it via the own IBAN in the statement (the account number/IBAN must be stored on the account), otherwise you choose it per file from the list, also **+ Create new account …**. Without an account the button only offers **Import without account**. **Importing again:** if the bookings are already stored without an account they are not created twice but get the account; category, note and assignment stay. The account does not change any balance.
![Statement checked with account of the transactions](images/import-konto.png)

![Gap in the statement chain](images/import-gap.png)

![Set balance](images/import-balances.png)

5c. **Several files, accounts and balance (since 0.19.0):** With several files, select files in the check window (checkboxes, **All**, **None**, **All without account**), choose an account and click **Assign account**; then the next group. PDF statements (VR bank) and exports detect the account through their own IBAN, and the continuity check runs **per account**: statements of several accounts may be imported together in any order. Under **Balance** choose **Set balance: Yes/No**; the switch is **set to Yes by default** as soon as the statements have a closing balance and an account is known (for CSV without balance it stays No), and you can switch to No; with Yes the closing balance of every statement with an account is entered as the account balance on the statement date (liabilities with reversed sign); **Undo** in the import log reverts the balances. If a statement is already imported (no new transactions), **Set balance: Yes** with new or differing balances still offers the button **Apply balances**; if all balances already exist, only the note "The balances already exist" is shown. The import log shows the last 3 imports; older ones via **Show older**.

5d. **Transaction exports instead of statements (since 0.19.0):** The transactions of an account for any period (online banking: transactions → export) can be uploaded as **CAMT.052** (XML), **MT940**, **CSV** or **PDF (transaction list)**. The account is detected through the IBAN (for MT940 computed from bank code and account number). The check does not need a connection to statements: opening balance + transactions = closing balance; for CSV line by line through the “balance after booking” column (deviation = note). A later statement creates no duplicates: same day, same amount and similar text count as the same transaction (counted as “same day and amount, similar text” in the dry run). Upload only one format per account and period, otherwise the transactions appear twice.

5e. **Suggestions and transfers (since 0.19.0):** In the check window, **Suggestions for new transactions** lists new, still unassigned transactions by counterparty, with a suggestion from earlier assignments (also refunds and recurring items) or as a question. **Create rule** creates the rule for this and future imports; existing transactions are not changed. In the Transactions tab, **Open transactions** shows all open transactions across months with filters, multi-select and **Assign category**. In the Import tab, **Find possible transfers** finds equal amounts with opposite sign on two of your accounts (at most 3 days apart). In the Depot tab, **Detect savings plans** finds even purchases and sales per position and creates a plan on click.

5f. **Tables and windows (since 0.19.0):** Every table scrolls on its own in both directions with a limited height; the header row stays at the top and the horizontal scroll bar sits at the bottom edge of the visible area. The important columns are on the left (amount, category, actions); long texts (counterparty, purpose, names) are shortened and can be read in full by hovering; extra columns such as ISIN, bank or origin are on the right. Action buttons wrap on narrow screens. For all data-rich tables **Show table large** enlarges the table to the whole screen: Month (totals and items table), Transactions (transaction list, income by source, categories), Tax year (individual bookings per tax type, hints), Portfolio (depots, positions, watchlist, bookings, plans), Accounts, Rules, import log and long item lists. Only small summaries (Overview, tax year summary, CSV profiles) do not have the button. Entries (e.g. actual amount, partial payment) and buttons work in full screen as in the tab; **Shrink** or **Esc** puts it back, so does switching tabs. Windows with tables have a **Large** / **Normal** button at the top right; the choice is remembered per window in the browser, entries and selections are kept when switching, and **Esc** closes the window. On small screens (below about 760 pixels) windows are full width anyway and the buttons are hidden.

![Show table large](images/table-large.png)

5g. **Import result and open transactions (since 0.19.0):** The **Import successful** window is narrow at first: the summary and any warnings (possible duplicates, gap in the chain, files not read) are shown right away; the **import details** are collapsed and widen the window only when opened. In **Open transactions**, **Year** (only years that have open transactions, newest first) and, once a year is chosen, **Month** narrow the list; the filter applies to the list, the counter, **All filtered** and the counterparty overview, and is kept while paging and assigning. The category selector sits right after date, counterparty and amount.

![Open transactions](images/open-bookings.png)


5b. **Import details and success message:** In the check window the **Import details** section is collapsed (new transactions, duplicates, categories of the new transactions; **Technical details** only when needed). After **Import now** the message **Import successful** shows the number of new transactions.

![Import successful](images/import-done.png)

5. Afterwards, in the Transactions tab with the **Open** filter, go through the unassigned transactions: pick a category or create a permanent assignment with **Rule** (for existing transactions afterwards use Settings → **Re-apply rules**).

### Portfolio: returns, yearly development, realised gains
- **G/L columns:** *Total G/L* = *historic G/L* + *realised G/L* (sold units) + *open G/L* (held units at the latest price). The **Income** column shows recorded distributions (net) in addition; they are not part of *Total G/L*.
- **Returns:** The **Returns** button shows per position the **money-weighted return** (internal rate of return, XIRR, % per year; takes into account when you paid money in, including distributions) and the **time-weighted return** (TWR; adjusted for deposits and withdrawals, shows the development of the price itself, "p.a." only from one year), plus the money-weighted return of all positions together. If a price is missing "–" is shown (never 0). Very short periods give mathematically high values that are not meaningful. The position **History** shows the same figures. Service `get_returns`.
- **Yearly development:** The **Yearly development** button shows per year deposits (of which savings plan), proceeds, distributions, year-end value and the **gain from prices** (end value − start value − deposits + proceeds). It shows how much of the growth comes from your money (savings plan, extra purchases) and how much from prices. Service `get_depot_history`.

![Returns](images/returns.png)

### Recurring payments, alerts and budgets
- **Detect & alerts** (Items tab): finds recurring payments in your transactions without a fixed item (same counterparty, amount ±7.5 %, regular interval: monthly and quarterly from 3, yearly from 2 payments, not ended) and suggests them as fixed items. **Create as item** opens the form prefilled for review; nothing changes automatically. If an active fixed item already exists for the counterparty, no suggestion appears any more; after creating it the entry disappears from the list and FinanzCheck offers to assign matching earlier transactions. Above it are **alerts** for existing fixed items: *Amount changed* (last payment deviates by more than 5 % from the plan) and *Payment missing* (due last month, nothing booked, grace period plus 7 days elapsed). Services `suggest_fixed_items`, `get_item_alerts`.
- **Budgets** (Items tab): monthly budget per expense category with spent, remaining, percent and traffic light (*80 % used*, *over budget*) plus a chart of the last 12 months. With **carry-over**, unspent budget is carried to the next month; an overspend is not deducted from the next month. The month follows the month selection. Services `set_budget`, `get_budgets`; fields `budget`, `budget_carry`, `budget_from` on the category (no migration).

![Detect & alerts](images/recurring.png)

![Budgets](images/budgets.png)

### Templates, notice periods and unexpected payments
- **From template …** (Items tab) prefills the “New item” form with name and rhythm for typical fixed costs (insurance, electricity, water, sewage, waste, property tax, club fee, vehicle tax and insurance, internet, mobile phone, streaming). You enter amount and due date yourself; nothing is created until you save.
- On an item you can enter a **contract end** and a **notice period in days**. Under **Detect & alerts** the alert **Notice period** appears 30 days before the deadline (it stays visible afterwards until you change the contract end).
- **Contract expired (since 0.19.0):** If the **contract end** is in the past and the item has **no end** yet ("Valid until month"), it would otherwise keep planning every month (month view "Expected" or "Overdue", calendar, forecast). Therefore the alert **Contract expired: end the item?** appears at the top of the Items tab and under **Detect & alerts** (it also counts in the `item_alert_count` sensor). **End at contract end** sets "Valid until month" to the month of the contract end; afterwards the item no longer plans (month view, forecast, calendar). Transactions already booked stay assigned to the item, including a one-off payment at the contract end (e.g. a remaining term paid in advance); the confirmation says so. **Ignore** hides the alert for this contract end (a changed contract end reports again). **Undo:** clear **Valid until month** in the item; the alert then returns until you ignore it.
- **End automatically (optional, default off):** The checkbox **End items automatically at contract end** in the Items tab sets the end by itself once a contract end has passed (checked hourly). Only once per contract end: if you remove the end in the item again, the item stays active. The form then notes that the end was set automatically.
- **Contract end as a date:** The form field is a date field (**YYYY-MM-DD**). On saving, the spelling **DD.MM.YYYY** (from imports or earlier entries) is accepted too and stored as YYYY-MM-DD; text that cannot be read stays in the item but the form marks it as "not readable".
- **Unexpected payment:** a booking belongs to an item in a month in which it is not due according to its rhythm (last 45 days).
- **Notifications:** FinanzCheck sends nothing itself. The sensor `item_alert_count` (and `budget_over_count`, `price_alert_count`) can be used in a Home Assistant automation, example in [API.en.md](API.en.md).

![Item with contract end and notice period](images/item-contract-end.png)

### Calendar, forecast and year analysis
- **Calendar & forecast** (Items tab): preview of the coming months from fixed items, their rhythm and the history of running expenses, with the balance per month. It is a calculation from your data, not a prediction by the bank.
- **Year analysis** (Bookings tab): months with income, expenses and balance, fixed-cost share, projection and categories; switch the year with ◀/▶. **Open tax year** jumps to the Tax year tab (see there); the table gives count, gross and deductible amount of the marked expenses.

![Calendar and forecast](images/outlook.png)

![Year analysis](images/year.png)

### Portfolio: watchlist, benchmark, crypto, foreign currency
- **Watchlist:** **+ Add to watchlist** creates a watched value without holdings (name, ISIN or price symbol). It appears in its own **Watchlist** section, does not count towards the portfolio value and has price targets (price alert, sensor `price_alert_count`). **Take into holdings** turns it into a normal position, **Remove** archives it.
- **Benchmark:** in the **Returns** dialog choose a position with prices (e.g. a world ETF on the watchlist) and **Compare with portfolio**: price development of the benchmark since the first purchase in the portfolio, per year, against the money-weighted return (IRR) of the portfolio. Simplified and not investment advice.
- **Crypto:** asset class “Crypto” and the Yahoo symbol as **price symbol**, e.g. `BTC-EUR`; no ISIN needed. Unit counts may have up to 6 decimal places.
- **Foreign currency:** enter the **currency of the price source** (e.g. USD) on the position. The price is converted into the home currency at Yahoo's daily exchange rate (`USDEUR=X`) and stored that way; earlier prices keep their exchange rate of that time. Purchases, sales and prices you enter by hand are entered in the home currency. If there is no exchange rate nothing is stored and the retrieval report says so.

### Portfolio: allocation, price targets, cost methods
- **Allocation & price alerts** (Portfolio tab): shares of the portfolio value by **asset class** (field on the position, e.g. stock, ETF, bond), by depot and by owner.
- **Price targets:** enter a lower and upper limit on the position; if the latest price is outside, the sensor `price_alert_count` shows the number and the panel shows a note.
- **Position history** additionally shows a comparison of **FIFO, LIFO, HIFO** and **average cost** (for information only), the **internal rate of return (IRR)** and the **time-weighted return (TWR)**. Both are approximations from your bookings and known prices, not a tax calculation.

![Allocation and price alerts](images/allocation.png)

### Weekly and 14-day payments, partial payment, interest
- **Rhythm “weekly / every 14 / 28 days”** (create or edit an item): you enter the **first date**; the amount is due on **every date**, i.e. 2 to 5 times a month. Plan, calendar & forecast and the actual amount (sum of the item's bookings) use this. The item's due day does not apply; the dates do.
- **Partial payment** (Month tab): the **Partial payment** button records a partial amount; the actual amount is the sum, the **remainder** is shown next to it. **Undo** takes back the last partial payment. A value entered manually before counts as the first partial payment; a new manual value replaces all partial payments.
- **Interest on savings accounts:** enter the **interest rate in % per year** on the account. At the turn of the month FinanzCheck books interest on the previous month's balance (compounded monthly), then the savings rate; the maximum balance still applies. No interest is booked on debts. This is an approximation, not a bank calculation; enter actual credits as a new balance.

### Accounts: debts and savings rate
On an account you can enter **debt** (e.g. a loan; the balance counts negative), a monthly **savings rate**, an **interest rate** and a **maximum balance**. The savings rate is carried forward once per month until the maximum is reached. Net worth shows **assets** and **debts** separately.

### Tax year: expenses for your tax return
The **Tax year** tab (in the tab bar right after **Accounts**) collects the expenses you need for your tax return (insurance, private pension, tax advisor, donations …) and exports them. FinanzCheck **does not calculate tax** and does not check whether something is deductible; that is for you to judge.

![Tax year with summary](images/steuerjahr.png)

- **Tax types:** button **Tax types …**. The list is pre-filled (health and long-term care insurance, other insurance, retirement provision, tax advice, donations, church tax, tradespeople and household services, work-related expenses and equipment, further training, support and childcare, other), independent of the expense categories. You can rename, add your own and delete unused ones.
- **Assign:** button **Assignments …** > **New assignment**: an item or a category gets a tax type (and optionally a share, see below). All its transactions, including future and earlier ones, then count automatically; **Remove** undoes it. The assignment applies to all years. An item takes priority over its category.
- **Single mark:** in the Transactions tab use **Tax** on the transaction (or **Edit** in the evaluation): choose a tax type, **Automatic (by assignment)** or **No tax type (even with an assignment)**. The single mark takes priority over the assignment and **is kept when you “Re-apply rules”**. The transaction shows the tag *Tax: name*.
- **Share deductible in %:** 0 to 100, default 100, on the assignment (e.g. 50 for a phone that is half business use) and optionally per transaction; the value on the transaction takes priority. The evaluation shows **Gross**, **Share** and **Deductible**. The deductible amount is rounded to the cent per transaction; the totals are the sums of the rounded values.
- **Receipt note:** free text per transaction (e.g. “receipt available, folder 3”), no file. It appears in the evaluation and in the export.
- **Evaluation:** choose the year (the previous year is preselected). At the top the overview per tax type with the grand total, below it the single transactions per tax type (date, counterparty, purpose, gross, share, deductible, receipt note, origin). The **booking date** (payment day) counts, not the invoice date. **Expenses only** count (refunds booked as income are not deducted) and **only the household total**; **transfers do not count**. Split transactions count per part.
- **Hints:** *expenses that look like a tax type but are not marked* (search for typical words, e.g. tax advice, liability; **Mark** takes the suggestion) and *paid last year, no booking this year* (items or counterparties that belonged to a tax type last year).
- **Export:** **Export as PDF** (an overview page, then one page per tax type with total and single transactions, with continuation pages for many transactions, as a document for your tax advisor) and **Export as CSV** (one row per transaction: tax type, year, date, account, counterparty, purpose, category, item, gross, share in percent, deductible, receipt note, origin; semicolon, decimal point). PDF and CSV contain the same numbers as the evaluation. Also available as the `export_tax_year` service (format `csv` or `pdf`).
- **From the old tick:** if you marked transactions as “tax relevant” before, you find them as a single mark with the tax type **Other**; assign them to a suitable tax type there.

![Tax types and assignments](images/steuerjahr-arten.png)

![Tax type on a transaction](images/steuerjahr-umsatz.png)

### Password-protected backup
Settings → **Export encrypted (.fcbak)** (password at least 8 characters, entered twice) creates a `.fcbak` file. When restoring, FinanzCheck asks for the password. **The password is not stored; if you forget it, the data is gone.** Keep it apart from the backup.

![Encrypted export](images/export-enc.png)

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

**My PDF statement is rejected.** The balance check is deliberately strict (every statement must add up to the cent). The message gives the reason. A statement missing in between is only a note ("gap"): the statements you have are imported and you can import the missing one later. PDF is only read for known layouts (VR banks, Sparkasse with separate debit/credit columns); otherwise use the CSV from online banking or convert the PDF to CSV with a converter.

**A column is detected wrongly during CSV import.** Pick the right column in the dialog and click **Check again**. If expenses are positive in the file, tick **Reverse sign**.

**A fund has no price.** It is listed on the Overview under *No price*. In the Portfolio tab use **Price** (by hand) or **Prices (CSV)** on the position, or enter the ISIN.

**Values in Grafana or on the dashboard are wrong.** Go to *Settings* → **Rebuild statistics**. No statistics are written while demo data is active.

**I deleted or changed something by mistake.** Bank transactions can be restored by uploading the file again. For everything else only a backup helps. The data export (*Settings* → *Export all data*) is **not** a backup to restore from, but a readable copy of your data (e.g. for a spreadsheet or to switch programs). **Make a copy of `/config/.storage/finanzcheck.data` before larger changes.**

**Where is my data?** Only locally in `/config/.storage/finanzcheck.data`. Nothing is sent to a server, except price lookups (ISIN/symbol to Yahoo, OpenFIGI or Alpha Vantage). The data is not encrypted; details, limits and recommendations: [Privacy](PRIVACY.md).
