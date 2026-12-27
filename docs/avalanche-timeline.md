# Avalanche metrics timeline & distribution

The first GEO_Visual dashboard follows daily avalanche metrics from the
`geo.metrics_avalanche_vw` view. Every distinct metric gets its own linear timeline
and value distribution histogram, so a change in `danger_level` is never mixed into the line for
avalanche `size` or any future metric. It uses the shared
`dashboard/metrics_timeline.py` engine; the drought and earthquake dashboards
use the same engine with their own configurations and SQL files.

Open it at **<http://localhost:8501> → Avalanche**, from the
dashboard card on the welcome page, or via `pages/1_Avalanche_Timeline.py` in
the source tree.

## Data source

`geo.metrics_avalanche_vw` is built by GEO_ETL from the observed avalanche rows of
`geo.union_etl` plus the MLlib predictions for missing dates in
`geo.prediction_etl`. It unpivots each row into one metric observation:

| Column              | Meaning                                              |
|---------------------|------------------------------------------------------|
| `event_category`    | Always `avalanche` in this view                      |
| `event_subcategory` | The source subtype (`avalanche` for this source)     |
| `metric_name`       | `danger_level`, `size` or another numeric avalanche metric |
| `metric_value`      | Numeric observation                                  |
| `metric_unit`       | Unit paired with the metric (`NAPADS level`, `destructive size class`) |
| `file_date`         | Daily snapshot date                                 |
| `is_predicted`      | `FALSE` for observed rows, `TRUE` for MLlib estimates |

Each `file_date` is one forecast snapshot. The view contains many rows per
snapshot (one per zone and metric), so the dashboard aggregates before
charting. Aggregation happens in PostgreSQL; only one row per
`(file_date, metric_name, metric_unit)` crosses the network.

## Aggregation

The **Statistic** selector changes the y-axis and is applied to every metric:

| Statistic    | SQL aggregate                          | Meaning |
|--------------|----------------------------------------|---------|
| `Mean`       | `avg(metric_value)`                    | Average recorded value across zones in the snapshot |
| `Median`     | `percentile_cont(0.5) WITHIN GROUP (ORDER BY metric_value)` | Median recorded value in the snapshot |
| `Maximum`    | `max(metric_value)`                    | Highest recorded value in the snapshot |
| `Total`      | `sum(metric_value)`                    | Sum of recorded values in the snapshot |
| `Observations` | `count(*)`                           | Number of rows recorded for the metric |

All four statistics use every row in the snapshot. Avalanche reports use
`danger_level = -1` for *no rating* (off-season or an unrated zone). That is an
encoded state in the source feed, not a missing measurement, so it stays in the
aggregates. Keeping it is what makes the September–October part of the timeline
visible instead of leaving a two-month gap before the first rated snapshot.

The dashboard also shows a short caption explaining the `-1` convention. Because
`-1` is an encoded state, the `Mean` of `danger_level` is a trend of the whole
feed (rated and unrated zones), not a meteorological average; `Median`,
`Maximum` and `Observations` are useful alternatives.

The `Mean` view draws a translucent observed min-max band across the zones in
each snapshot. Days without a snapshot are reindexed as gaps instead of being
connected with a straight line. When a metric has no observations for one or
more snapshots, the real timeline is still shown: the empty period is shaded
and labelled with its date range (for example, `size` before 2026-10-31).

## Distribution

Each timeline has a value distribution histogram on its right. The histogram
uses every raw `metric_value` row for the visible metric series in the selected date range, grouped by
`(metric_name, metric_unit)`, with 20 equal-width bins. It is independent of
the selected Statistic. All dashboards share the parameterized
`sql/metrics_distribution.sql` query; the dashboard configuration supplies the
view name.

## Predictions

The view also contains PySpark MLlib predictions (`is_predicted = TRUE`) for
dates where the metric has no observation. The dashboard draws them as pink
diamond markers joined by dashed segments, keeps the observed series in the
metric colour, and overlays predicted values as a second histogram series. A
**Show predicted values** checkbox above the charts hides or shows them.

Predicted dates never inflate the **Observations** KPI; a separate **Predicted
dates** KPI reports how many dates are model estimates. While predictions are
shown, shaded gaps only mark dates missing from both series; hiding predictions
restores the observed-only gap shading. Predicted rows are excluded from the
**Aggregated data** series label (`series = Predicted` / `Observed`).

## Query

The dashboard runs three guarded queries through
`utils.database.cached_query()`. All three live in the `sql/` folder and are
loaded by `utils.sql.load_sql()`:

| File | Purpose |
|------|---------|
| `sql/avalanche_metrics_date_bounds.sql` | Date picker bounds; no bind parameters |
| `sql/avalanche_metrics_timeline.sql` | Timeline aggregates; binds `:start_date` and `:end_date` |
| `sql/metrics_distribution.sql` | Raw values for the histograms; binds `:start_date` and `:end_date` |

```sql
-- sql/avalanche_metrics_date_bounds.sql
SELECT to_char(min(file_date), 'YYYY-MM-DD') AS min_date,
       to_char(max(file_date), 'YYYY-MM-DD') AS max_date
FROM geo.metrics_avalanche_vw;

-- sql/avalanche_metrics_timeline.sql
SELECT file_date::date AS file_date,
       metric_name,
       metric_unit,
       is_predicted,
       count(*) AS observation_count,
       avg(metric_value) AS mean_value,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY metric_value) AS median_value,
       max(metric_value) AS max_value,
       min(metric_value) AS min_value,
       sum(metric_value) AS sum_value
FROM geo.metrics_avalanche_vw
WHERE event_category = 'avalanche'
  AND file_date >= CAST(:start_date AS date)
  AND file_date < CAST(:end_date AS date) + INTERVAL '1 day'
GROUP BY file_date, metric_name, metric_unit, is_predicted
ORDER BY file_date, metric_name, metric_unit;
```

All three queries are bounded chart-sized results and are cached by
`cached_query()` for `database.cache_ttl_seconds` (300 seconds by default).
The page follows the [views-only contract](performance.md): it never reads
GEO_ETL's base or `_etl` tables.

## Page behaviour

- **Snapshot range** — defaults to the full range in the view; the start and
  end dates are inclusive.
- **One timeline and histogram per metric** — metrics are discovered from the
  returned rows, so a new numeric metric in the view appears without a code
  change, with its own timeline and value distribution histogram. `danger_level`
  and `size` are the current avalanche metrics.
- **All recorded values** — `danger_level = -1` (no rating) is plotted as a
  real state, so the full September–November snapshot range is visible. Every
  chart spans the selected date range; periods where a metric has no
  observations are shaded, with their ranges listed in a compact caption below
  the chart. Avalanche `size`, for example, is shaded before its first value
  instead of showing an unexplained empty lead-in.
- **KPIs** — snapshots, metrics, observations, predicted dates and the latest
  snapshot in the selected range.
- **Aggregated data** — an expander shows the query result and offers a CSV
  download.
- **Empty and error states** — a missing view, unconfigured Supabase or an
  empty date range produces a short message instead of a stack trace.

## Code map

| File | Role |
|------|------|
| `pages/1_Avalanche_Timeline.py` | Streamlit page entry — page config, shared sidebar, render call |
| `dashboard/avalanche_timeline.py` | Avalanche `DashboardConfig` entry loaded from `config.json` (`timeline.dashboards.avalanche`: title, icon, card text, no-rating note) and SQL |
| `dashboard/metrics_timeline.py` | Shared timeline and distribution engine, aggregation metadata and Plotly figures |
| `dashboard/catalog.py` | Dashboard metadata for the welcome cards and sidebar navigation |
| `sql/avalanche_metrics_date_bounds.sql` | Date picker bounds query |
| `sql/avalanche_metrics_timeline.sql` | Parametrized timeline aggregate query |
| `sql/metrics_distribution.sql` | Shared raw-values query for the histograms |
| `utils/sql.py` | Loads the checked-in `.sql` scripts |
| `utils/layout.py` | Shared page configuration, custom Start + collapsible Metric timelines and distributions sidebar nav (branding + Supabase status) |
| `test/dashboard/test_metrics_timeline.py` | Parametrized aggregation, figure, gap and band tests |
| `test/dashboard/test_dashboard_configs.py` | Parametrized all eight dashboard configuration, timeline and distribution query tests |
| `test/test_metrics_pages.py` | Parametrized page rendering, KPIs, empty states and error cards via `AppTest` |
| `test/test_sql.py` | SQL file contents, bind parameters and loader behavior |

## Testing

The dashboard is fully testable without Supabase. `AppTest` renders the real
page with `load_date_bounds` and `load_metric_timeline` patched; parametrized
chart tests cover every statistic (mean, median, maximum, total and
observations), all aggregation columns and the shared min–max band. Further
parametrized cases cover missing days, a late metric with a shaded no-data
period, an all-missing metric, empty/error page states and the SQL loader. A
query guard test prevents the `metric_value` filter that previously hid
September and October from being reintroduced.

```bash
pytest test/dashboard test/test_avalanche_page.py
```
