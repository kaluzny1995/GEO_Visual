# Earthquake metrics timeline & distribution

The earthquake dashboard follows daily earthquake metrics from the
`geo.metrics_earthquake_vw` view. Every distinct metric gets its own linear timeline
and value distribution histogram, using the same shared engine as the
[Avalanche metrics timeline](avalanche-timeline.md) and
[Drought metrics timeline](drought-timeline.md).

Open it at **<http://localhost:8501> → Earthquake**, from the dashboard
card on the welcome page, or via `pages/3_Earthquake_Timeline.py` in the source
tree.

## Data source

`geo.metrics_earthquake_vw` is built by GEO_ETL from the observed earthquake rows of
`geo.union_etl` plus the MLlib predictions for missing dates in
`geo.prediction_etl`. Earthquakes below 4 Mw are filtered out at the GEO_ETL
ETL-table level (`usgs_earthquake_etl` / `gdacs_event_etl`), so only magnitude
4 Mw and above reach this view and the phenomenon maps. It unpivots each row
into one metric observation:

| Column              | Meaning                                              |
|---------------------|------------------------------------------------------|
| `event_category`    | Always `earthquake` in this view                     |
| `event_subcategory` | The source subtype                                   |
| `metric_name`       | `magnitude`, `depth`, `nst` or another numeric earthquake metric |
| `metric_value`      | Numeric observation                                  |
| `metric_unit`       | Unit paired with the metric (`Mw`, `km`, `stations`) |
| `file_date`         | Daily snapshot date                                  |

Today the view publishes:

- `magnitude` in `Mw` (the common USGS scale); earthquakes below 4 Mw are
  filtered out in GEO_ETL at the ETL-table level, so the former sparse `mlr`
  series (still declared hidden in the dashboard configuration for older data)
  has no rows left;
- `depth` in `km`;
- `nst` in `stations`.

Each distinct `(metric_name, metric_unit)` pair gets its own chart, except for
configured sparse series such as `mlr`. The view also excludes the very rare
`mh`, `Mi`, `mun` and `ms_vx` magnitude units.

Each `file_date` is one snapshot. The dashboard aggregates in PostgreSQL and
sends only one row per `(file_date, metric_name, metric_unit, is_predicted)` to Streamlit.

## Aggregation

The **Statistic** selector changes the y-axis and is applied to every metric:

| Statistic      | SQL aggregate                                                | Meaning |
|----------------|--------------------------------------------------------------|---------|
| `Mean`         | `avg(metric_value)`                                          | Average recorded value across events in the snapshot |
| `Median`       | `percentile_cont(0.5) WITHIN GROUP (ORDER BY metric_value)`  | Median recorded value in the snapshot |
| `Maximum`      | `max(metric_value)`                                          | Highest recorded value in the snapshot |
| `Total`        | `sum(metric_value)`                                          | Sum of recorded values in the snapshot |
| `Observations` | `count(*)`                                                   | Number of rows recorded for the metric |

All statistics aggregate every recorded value. Negative `depth` values are kept
as recorded. The `Mean` view also draws a translucent observed min-max band
across the events in each snapshot.

Every chart spans the selected date range. Periods where a metric has no
observations are shaded, with their ranges listed below the chart; the grey field reaches the nearest observed snapshot on each side. A configured sparse
series such as `magnitude` in `mlr` is hidden entirely rather than rendered as
one point and months of no-data shading.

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
| `sql/earthquake_metrics_date_bounds.sql` | Date picker bounds; no bind parameters |
| `sql/earthquake_metrics_timeline.sql` | Timeline aggregates; binds `:start_date` and `:end_date` |
| `sql/metrics_distribution.sql` | Raw values for the histograms; binds `:start_date` and `:end_date` |

```sql
-- sql/earthquake_metrics_date_bounds.sql
SELECT to_char(min(file_date), 'YYYY-MM-DD') AS min_date,
       to_char(max(file_date), 'YYYY-MM-DD') AS max_date
FROM geo.metrics_earthquake_vw;

-- sql/earthquake_metrics_timeline.sql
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
FROM geo.metrics_earthquake_vw
WHERE event_category = 'earthquake'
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
- **One chart per metric and unit** — metrics are discovered from the returned
  rows, so a new numeric metric in the view appears without a code change.
  Explicitly configured sparse series are hidden from the charts and tables.
- **All recorded values** — every chart spans the selected date range; periods
  where a metric has no observations are shaded, with their ranges listed below the chart; the grey field reaches the nearest observed snapshot on each side.
- **KPIs** — snapshots, metrics, observations, predicted dates and the latest
  snapshot in the selected range.
- **Aggregated data** — an expander shows the query result and offers a CSV
  download.
- **Empty and error states** — a missing view, unconfigured Supabase or an
  empty date range produces a short message instead of a stack trace.

## Code map

| File | Role |
|------|------|
| `pages/3_Earthquake_Timeline.py` | Streamlit page entry — page config, shared sidebar, render call |
| `dashboard/earthquake_timeline.py` | Earthquake `DashboardConfig` entry loaded from `config.json` (`timeline.dashboards.earthquake`: title, icon, card text, hidden `mlr` series) and SQL |
| `dashboard/metrics_timeline.py` | Shared timeline and distribution engine, aggregation metadata and Plotly figures |
| `dashboard/catalog.py` | Dashboard metadata for the welcome cards and sidebar navigation |
| `sql/earthquake_metrics_date_bounds.sql` | Date picker bounds query |
| `sql/earthquake_metrics_timeline.sql` | Parametrized timeline aggregate query |
| `sql/metrics_distribution.sql` | Shared raw-values query for the histograms |
| `utils/sql.py` | Loads the checked-in `.sql` scripts |
| `utils/layout.py` | Shared page configuration, custom Start + collapsible Metric timelines and distributions sidebar nav (branding + Supabase status) |
| `test/dashboard/test_metrics_timeline.py` | Shared engine, aggregation, figure, gap and band tests |
| `test/dashboard/test_dashboard_configs.py` | Parametrized all eight dashboard configuration, timeline and distribution query tests |
| `test/test_metrics_pages.py` | Parametrized page rendering, KPIs, empty states and error cards via `AppTest` |
| `test/test_sql.py` | SQL file contents, bind parameters and loader behavior |

## Testing

The earthquake page is covered by the same parametrized suites as the avalanche
and drought pages: configuration and SQL loading, timeline and histogram builders, page rendering
with patched data, empty states and error cards. No live Supabase connection is
required.

```bash
pytest test/dashboard test/test_metrics_pages.py test/test_sql.py
```
