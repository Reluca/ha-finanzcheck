# View in Home Assistant

Deutsch: [DASHBOARD.md](DASHBOARD.md)

After installing, the **“FinanzCheck” panel in the sidebar** works right away, no further setup needed. If you also want the figures on your own Home Assistant
dashboard you can use the bundled template. Grafana is another optional route ([GRAFANA.en.md](GRAFANA.en.md)).

| View | Effort | Requirements |
|---|---|---|
| **Sidebar panel** | none | Integration installed; access for administrators and the users chosen in the options |
| **Own HA dashboard** (template) | 2 minutes, paste once | see table below; **nothing from HACS needed** |
| **Grafana** | more effort | Grafana, MariaDB/MySQL as recorder database, the ready-made file `grafana/FinanzCheck-Grafana.json` |

## Dashboard template

1. In the panel open the **Prices & import** tab, section **View in Home Assistant** → **Show dashboard template**.
   The template is generated there with the **real entity IDs of your installation** (the IDs depend on the language used at installation time) and labelled in
   your user's language. That is why there is no fixed file in the repository.
2. **Copy to clipboard**.
3. Settings → Dashboards → **Add dashboard** → *New dashboard from scratch*, name it “FinanzCheck”. Do **not** edit the “Overview” page: its pencil only opens the display settings of the automatic page, there is no raw editor.
4. Open the new dashboard → pencil (edit) → ⋮ → **Raw configuration editor** → replace the whole content with the template → Save. If the item is missing, turn on **Advanced mode** in your user profile (bottom left).

For an **existing** dashboard only insert the block starting at `- title: FinanzCheck` under `views:`.

### Cards used and their requirements

| Card | Kind | Requirement |
|---|---|---|
| `custom:finanzcheck-month-card` (spending by category, page through months) | custom card **of this integration** | None. The integration loads it itself, **no resource and no HACS frontend package** is needed. Only an **administrator** sees the data. |
| `entities` (month and net-worth values) | Home Assistant standard | None. Shows the integration's sensors; before any data is entered they show 0 or empty values. |
| `statistics-graph` (net worth history, plan/actual per month) | Home Assistant standard | The **recorder** is active (default) and **long-term statistics from real data** exist. They are created automatically shortly after each change; otherwise use “Rebuild statistics” in the panel. While **demo data** is active no statistics are written, so the history charts stay empty. Works with any recorder database (including SQLite). |

No third-party cards (Mushroom, ApexCharts, Mini-Graph etc.) are used. If you prefer them you can use the sensors and the statistic IDs `finanzcheck:*`
(overview in [CALCULATION.md](CALCULATION.md), section “Sensors and statistics”) in them yourself.

### If something is missing
- **“Entities not found”** below the template: the entities do not exist yet or were renamed. Check Settings → Devices & services → FinanzCheck → Entities and adjust the IDs in the template.
- **Empty charts**: see the `statistics-graph` row above.
- **Month card says “Not available to you”**: the signed-in user is not an administrator.
