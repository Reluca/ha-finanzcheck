# Calculation rules

How FinanzCheck calculates. Deutsch: [RECHENREGELN.md](RECHENREGELN.md). All amounts use the currency configured in Home Assistant.
Taxes, partial exemptions and advance lump sums are **not** taken into account.

## Items, rhythm and plan

- An **item** belongs to a category whose direction is *expense*, *income*, *saving* or *provision*.
- **Rhythm:** `{"every": n, "from": "YYYY-MM"}` = every *n* months starting at month *from* (1 = monthly, 3 = quarterly, 12 = yearly;
  *from* is required for *n* > 1), or `{"months": [2, 5, 8, 11]}` = fixed months every year.
- **Amount:** Every item has an amount history. For a month the latest amount with "valid from" ≤ month applies, so older months keep their old amount.
- **Plan** of a month = the amount if the item is due in that month and active (start/end), otherwise 0. The **contract end** (extra field) does not end the item by itself; only "Valid until month" (`end`) does. If the contract end is in the past and the item has no end, FinanzCheck reports "Contract expired" (alert, sensor `item_alert_count`); "End at contract end" sets `end` to the month of the contract end (since 0.19.0). After `end` the item no longer counts in month view, calendar and forecast; booked transactions stay assigned.
- **Due day:** 1–31 or "end of month"; default is the 1st. Days beyond the end of a short month are capped to its last day.

## Actual amount (priority from top to bottom)

1. **Entered by hand** (panel or the `set_actual` service).
2. **From assigned bank bookings** (sum of the bookings assigned to the item; expense items count as positive spending).
3. **Automatic** ("actual automatic" on the item or its category): from the due day on, actual = plan.

If none applies the actual is empty (not 0).

### Status in the Month tab (display only, since 0.19.0)
The status does not change the actual; it is derived per item from plan, actual and today's date:

- **Automatic:** the actual comes from "actual automatic" (point 3 above).
- **Booked:** there is an actual and it is at least as high as the plan. **Partial:** the actual is lower than the plan; the remainder is plan minus actual.
- No actual (or the remainder of a partially booked item): in future months **Expected**. In the current month **Overdue** if the due day is **before** today (on the due day itself still expected), otherwise expected. In past months **Overdue**, otherwise **Not booked**.
- **Only items with a due day** (or a days rhythm) that are due at most monthly can be overdue. Items without a due day and rhythms longer than a month (quarterly, yearly, month list) are never overdue.
- Totals split per direction: **booked** = actual of the "booked" and "partial" rows; **automatic** = actual of the automatic rows; **expected**, **overdue**, **not booked** = open remainder (plan minus actual) by status. Booked plus automatic gives the actual of the totals table.

## Assigning bank bookings

Each imported booking is checked in this order; the first hit wins:

0. **Transfer:** the booking's IBAN is the number of one of your own (non-archived) accounts → transfer, not counted as spending. Your rules and fixed items still apply; without them the transfer gets the category "Private transfers", never a default rule.
1. **Your rules** (without "only if no item matches"). A rule matches if the **pattern** (alternatives separated by `|` = OR) occurs in the chosen area ("search in": counterparty and purpose together = default, counterparty only, purpose only), an optional **AND text** occurs too (with its own area) and an optional **exclusion text** does not occur (with its own area); the **direction** must also fit (expenses, income or all). Case, umlauts and special characters do not matter; the search is for text fragments (not whole words only). Rules without these fields (from earlier versions) count as "counterparty and purpose", without AND text and without exclusion. The order of the rules still decides: the first match wins. The hit list in the rule form, the “never applies” marking and the “Why?” explanation on a transaction (T-125) use exactly this check (shared function `_first_rule`); the hit list also uses `classify` like “Re-apply rules”, and transactions set by hand stay untouched in it.
2. **Fixed items:** contract number in the text or the complete item name in the text (neither needs an amount check); otherwise the item's name words **only together with a matching amount** (±15 % of one of the item's planned amounts). Only for an **unambiguous** match.
3. **Your rules** with "only if no item matches", then the **default rules** (can be switched off with the `set_default_rules` service; they only match at word boundaries, not inside word parts).
4. Otherwise **"Other expenses"** (amount < 0) or **"Other income"**.

Assignments you set by hand (lock) are never overwritten by a later re-assignment (`apply_rules`). Manually entered bookings without a chosen category, however, are assigned by the rules (when added and on “Re-apply rules”); if you choose a category when adding, it counts as set by hand. “Re-apply rules” can be limited to a period and shows a preview first; saving a rule does not change existing bookings.
A negative amount is spending. Refunds reduce the category's spending.

**Duplicates:** A booking has a key made of date, amount, type, counterparty and purpose. Keys that already exist are skipped on import;
identical bookings on the same day are numbered. CSV imports have no balance check.

## Portfolio and gain/loss (FIFO)

- Gains and losses use **FIFO**: sales consume the oldest purchases first. Cost = units × price + fees; for sales, fees reduce the proceeds.
- **Value** = units held × last known price. **Unrealized** = value − cost basis of the holding. **Historic** = realized gain from sales.
- **Gain calculation start date** (`set_pnl_start` service): the holding on the start date counts as bought at that day's price, so the gain starts at 0.
  Purchases and sales before it are ignored. If there is no price for the start date, the real costs are used. Without a start date everything counts from the first purchase.
- If more is sold than was held, the excess is reported as "oversold".
- **Plans and savings plans** (buy, sell, switch) book due dates automatically and catch up missed ones (idempotent). A date on a weekend moves to the next
  business day (public holidays are not considered). Price mode: close of the same day, of the previous day, or the latest known price. Size per date: units,
  amount or percent of the holding; single dates can be skipped or overridden. Automatic bookings have the status "auto" until you confirm or correct them.
- **No real orders** are placed; everything is just an entry in FinanzCheck.

## Prices

- **Yahoo Finance** (unofficial): the ISIN is resolved to a ticker (German exchanges first, the currency has to match), with OpenFIGI as a fallback.
  Only the ISIN and ticker are sent.
- **Alpha Vantage** (optional, own free key in the options): fallback when Yahoo returns nothing. The daily quota is small (25 calls).
- **CSV import per position:** columns are detected (date, price/redemption price/closing price …), decimal comma and point both work; a dry run shows
  new and changed days before importing.
- **Manual:** the `set_price` service.

## Accounts

Balances are stored with a date; older balances are kept for the history. The account number is shortened in the UI (last 4 characters).
Transfers to your own accounts can be posted to the balance (`post_transfers`).

## Collective debits and contract numbers (since 0.19.0)

- **Detection:** The purpose is searched for pairs `<number> <MM/YYYY> <amount>` (number made of digits with dots, hyphens or slashes, at least 6 digits, not a date; amount in German format with comma, optional thousands dot and minus). Words such as EREF, MREF, CRED, KREF, IBAN, BIC before it and parts of the own IBAN do not count. At least 2 and at most 20 pairs.
- **Splittable** only if the sum of the amounts, in whole cents, equals either the transaction amount (without sign) or the signed transaction amount, and no amount is 0. The parts get the sign of the transaction (a minus in the text counts against the direction).
- **Part and item:** The part's contract number is compared with the contract numbers of active items of the same direction (letters and digits only; equal, or one contained in the other, at least 6 characters); only a **unique** hit sets the item. The part's category is the item's, otherwise the transaction's. A part with an item counts like a transaction with that item for actuals, payment calendar, alerts (missing, amount changed), forecast and the split into variable and fixed expenses; monthly totals stay the same.
- **Tax type per part:** assignment of the part's item, otherwise of the part's category; a mark on the transaction applies to all parts.

## Tax year (since 0.19.0)

- **Tax type of a transaction** (priority from top to bottom): "no tax type" set by hand > single mark set by hand > assignment of the **item** > assignment of the **category** (per part for split transactions). Single marks are never changed by "Re-apply rules".
- **What counts:** expenses (negative amounts) with a booking date in the calendar year, no transfers. Income (including refunds) is not netted. Split transactions count per part.
- **Share deductible** (0 to 100 %): the share on the transaction, otherwise the share of the assignment, otherwise 100 %. **Deductible = gross × share**, rounded to whole cents per transaction (per part), half cents up. Totals are the sums of the rounded amounts (not the rounded sum), so totals and single transactions agree.
- **Candidate hint:** unmarked expenses of the year whose counterparty, purpose, category or item contains a typical word of a tax type; manually removed ones are not suggested. **Hint without payment:** items (otherwise category for category assignments, otherwise counterparty) that had a tax type last year and have no such booking in the chosen year.
- No tax calculation, no check whether something is deductible.

## Sensors and statistics

- **Sensors** only provide totals: planned/actual expenses and income of the month, balance, planned savings, running (variable) expenses, portfolio value,
  cost basis, gain/loss (unrealized, historic, total), account total (liabilities subtracted), account assets and liabilities separately, net worth (accounts + portfolio), unconfirmed bookings, date of the latest price.
- **Long-term statistics** `finanzcheck:<key>`: daily series (account total, assets, liabilities, portfolio value, net worth; value at end of day, holding × last known price)
  and monthly series (plan and actual per direction, value on the 1st of the month). Archived accounts, positions and items are excluded. A rebuild
  (`rebuild_statistics`) overwrites the same points and is harmless.
