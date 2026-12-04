# Calculation rules

How FinanzCheck calculates. Deutsch: [RECHENREGELN.md](RECHENREGELN.md). All amounts use the currency configured in Home Assistant.
Taxes, partial exemptions and advance lump sums are **not** taken into account.

## Items, rhythm and plan

- An **item** belongs to a category whose direction is *expense*, *income*, *saving* or *provision*.
- **Rhythm:** `{"every": n, "from": "YYYY-MM"}` = every *n* months starting at month *from* (1 = monthly, 3 = quarterly, 12 = yearly;
  *from* is required for *n* > 1), or `{"months": [2, 5, 8, 11]}` = fixed months every year.
- **Amount:** Every item has an amount history. For a month the latest amount with "valid from" ≤ month applies, so older months keep their old amount.
- **Plan** of a month = the amount if the item is due in that month and active (start/end), otherwise 0.
- **Due day:** 1–31 or "end of month"; default is the 1st. Days beyond the end of a short month are capped to its last day.

## Actual amount (priority from top to bottom)

1. **Entered by hand** (panel or the `set_actual` service).
2. **From assigned bank bookings** (sum of the bookings assigned to the item; expense items count as positive spending).
3. **Automatic** ("actual automatic" on the item or its category): from the due day on, actual = plan.

If none applies the actual is empty (not 0).

## Assigning bank bookings

Each imported booking is checked in this order; the first hit wins:

0. **Transfer:** the booking's IBAN is the number of one of your own (non-archived) accounts → transfer, not counted as spending.
1. **Your rules** (without "only if no item matches").
2. **Fixed items:** contract number in the text, otherwise the item's name words (together with the amount). Only for an **unambiguous** match.
3. **Your rules** with "only if no item matches", then the **default rules** (can be switched off with the `set_default_rules` service).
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

## Sensors and statistics

- **Sensors** only provide totals: planned/actual expenses and income of the month, balance, planned savings, running (variable) expenses, portfolio value,
  cost basis, gain/loss (unrealized, historic, total), account total, net worth (accounts + portfolio), unconfirmed bookings, date of the latest price.
- **Long-term statistics** `finanzcheck:<key>`: daily series (account total, portfolio value, net worth; value at end of day, holding × last known price)
  and monthly series (plan and actual per direction, value on the 1st of the month). Archived accounts, positions and items are excluded. A rebuild
  (`rebuild_statistics`) overwrites the same points and is harmless.
