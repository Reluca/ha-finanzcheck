# Vision, roadmap and the way to a stable version

Deutsch: [ROADMAP.md](ROADMAP.md)

## Vision
FinanzCheck is a **local finance integration for Home Assistant**: an overview of household ledger, fixed costs and portfolio where you already run your home.

**Principles**
1. **Local first.** All data stays in your own Home Assistant. No cloud, account or AI required. External connections (e.g. prices) can be switched off and are documented in [Privacy](PRIVACY.md).
2. **Overview rather than completeness.** FinanzCheck shows where the money goes, what is due and how the portfolio stands. It does not aim to be a full accounting or asset-management system.
3. **Lean and understandable.** Few, well-made features. New things come in only when they are needed repeatedly and do not overload the product.
4. **Honest.** This documentation says what works, what is planned and what is deliberately not coming, including the limits (file not encrypted, sensor values readable by all HA users).
5. **Trust before speed.** Dry run before every import, export in open formats, traceable [calculation rules](CALCULATION.md), tests, migrations on updates.

**Scope:** FinanzCheck is not a replacement for a full household ledger or a full portfolio manager. The target group is private households with Home Assistant, one shared group of users, no multi-user.

## Roadmap
Ordered by benefit and demand, **with no dates promised**. A wish enters the plan when it was requested more than once, works locally without mandatory cloud, improves the overview and stays maintainable for one person.

| Area | Status |
|---|---|
| Import: CSV of any bank, PDF (German VR banks) | available |
| Import: Sparkasse (CSV and PDF statement), CAMT.053, MT940 | planned |
| Undo an import, duplicates also against deleted bookings | available |
| Edit rules, change their order, derive a rule from a correction | available |
| Local category suggestions | planned |
| Split a booking across several categories | planned (concept available) |
| Detect recurring payments, notices on deviation, budgets | planned |
| Portfolio: transaction history, distributions, return figures | planned |
| Second price source (Alpha Vantage) and notice on price outage | available |
| Clarify access protection (who sees panel and sensor values) | planned |
| Encrypted backup (password protection) | planned |
| Restore from the export (preview, backup first) | available |
| Export of all data (ZIP, JSON and CSV) | available |
| Price lookup can be switched off | available |
| FinTS bank access, local AI (optional), multi-user views, price alerts, watchlist, benchmark, crypto, further price sources, OFX/QIF/XLSX | only on demand |
| Tax calculation, loans with repayment plans, pension simulation, receipt OCR | **deliberately not** |

The project owner keeps the detailed task list in a private backlog. Please send wishes and feedback as an [issue](../../../issues) (without personal data).

## The way to a stable version
FinanzCheck is **beta**. The move to a stable version does not depend on a date but on criteria:

- [x] **Data format with a version number and migrations** proven by tests (today there are no migrations, see [Data format and backup](DATA.md)).
- [x] **Restore** from the export or a backup is documented and tested.
- [ ] **Bank formats checked** with anonymised real sample files from at least the Sparkasse and one further bank (today only invented CSV examples).
- [ ] **Access protection clarified** and documented.
- [x] **Price source with outage behaviour:** if a source fails there is a notice instead of wrong values.
- [ ] **Several testers** over a longer period without open serious errors.
- [x] **Tests and checks** are green for every version (automatically on GitHub); every version has a tag, changelog and version number.

What has been reached is shown in this list and in the [changelog](../CHANGELOG.md).

## Maintenance and collaboration
FinanzCheck is maintained by **one person** and developed with the help of Claude Code (see the [blog post](https://blog.reluca-ha-v8.de/finanzcheck-integration/), in German). There are no promises about response times or dates. Contributions are welcome, especially **bank formats (anonymised sample files)** and **translations**: [CONTRIBUTING.md](../CONTRIBUTING.md).
