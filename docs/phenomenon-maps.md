# Phenomenon maps

The **Phenomenon maps** sidebar group contains nine natural-phenomenon POI
dashboards. Each map reads one area view from the `geo` schema and shares the
same date filter, summary cards, emoji markers, per-phenomenon size scale, map
frame and hover tooltip.

| Page | View | Icon |
|------|------|------|
| United States | `geo.phenomenons_us_vw` | 🇺🇸 |
| Canada & Greenland | `geo.phenomenons_ca_vw` | 🇨🇦 |
| Central & South America | `geo.phenomenons_cs_amer_vw` | 🌎 |
| Europe | `geo.phenomenons_europe_vw` | 🇪🇺 |
| Africa | `geo.phenomenons_africa_vw` | 🌍 |
| Asia | `geo.phenomenons_asia_vw` | 🌏 |
| Australia & Oceania | `geo.phenomenons_aus_oc_vw` | 🇦🇺 |
| Russia | `geo.phenomenons_ru_vw` | 🇷🇺 |
| International waters | `geo.phenomenons_waters_vw` | 🌊 |

Open them at **<http://localhost:8501> → Phenomenon maps**, from the collapsible
welcome-page map cards, or from the page files in `pages/9_*` through
`pages/17_*`.

## Data source

Every area view is a point-location view written by GEO_ETL from
`geo.union_etl` and shares the same columns:

| Column | Meaning |
|--------|---------|
| `event_category` / `event_subcategory` | Phenomenon type and subtype |
| `event_ndesc` | Event name plus description |
| `latitude` / `longitude` | Point location |
| `country_code` / `state_province` / `place_location` | Country, state and place labels |
| `danger_rating` | Shared severity label (`no_rating` … `extreme`) |
| `metric_name` / `metric_value` / `metric_unit` | Main metric and unit |
| `other_metrics` | Additional metrics as a compact string |
| `event_start_date` / `event_end_date` | Event dates |

The views contain daily snapshot duplicates. The map query keeps **one POI per
event**, choosing the row with the highest main metric value for each
`event_ndesc` + location (volcanoes are grouped by `place_location` + location
because their descriptions change between snapshots). Events that only carry a
secondary metric stay on the map with no main-metric value, so no location is
lost.

The nine area views filter `geo.union_etl` by their complete geographic
country-code sets (see GEO_ETL's [phenomenon views](../../GEO_ETL/docs/etl_jobs/view/phenomenon-views.md));
the sets include countries and territories with no rows yet, and rows located
in a country's coastal/territorial waters carry that country's `country_code`
so they appear on the matching regional map. `dashboard/region_names.py` maps
the full ISO 3166-1 alpha-2 set (plus `XK` and `ZZ`) to display names, not only
the codes currently present in the database, so new countries and territories
render with full names immediately.

## Page layout

From top to bottom every map page shows:

1. the area icon and dashboard title, plus the view description
2. **Phenomenon locations for &lt;area&gt;** as a heading directly above the filters
3. the event date range and phenomenon multi-select
4. one summary card per phenomenon
5. the framed area map
6. the emoji marker-size and text-colour legend below the map
7. the size caption

The Plotly figure itself has no title; the locations heading above the filters
takes that role.

### Summary cards

Each selected phenomenon gets a card above the map containing:

- **POI count** — deduplicated events in the selected date range and filters
- **Mean main metric** — the mean of the phenomenon's main metric with its unit
- **Top region** — the configured geographic column with the highest POI count:
  - United States: `state_province` (label **Top state**)
  - Canada & Greenland: `state_province` (label **Top province**)
  - Russia: `state_province` (label **Top region**)
  - Central & South America, Europe, Africa, Asia and Australia & Oceania:
    `country_code` (label **Top country**)
  - International waters: `place_location` (label **Top area**)

When the configured column is empty, the card falls back to the area name. Region
values always use full ISO country and first-level region names — for example
**United States - California**, **Canada - Alberta** or
**Mozambique - Zambézia** — never raw codes such as `US - CA`. The cards use
responsive CSS grid columns with larger count figures and smaller labels and
detail rows.

### Emoji size legend

The size legend sits **under the map**. For every phenomenon it shows:

- the phenomenon emoji rendered at that phenomenon's minimum marker size,
  followed by the lowest observed main-metric value
- an arrow
- the same emoji rendered at the phenomenon's maximum marker size, followed by
  the highest observed main-metric value
- the main metric name and unit
- a small gradient bar and **Text colour: low → high** label

The legend uses emoji sizes rather than dots, so the encoding matches the map
markers exactly. The numeric values use each metric's text colour scale: the
minimum value is shown in the scale's low colour and the maximum in its high
colour. Phenomena without any main-metric values show `no values` at the
minimum emoji size.

## Main metric and marker style

| Emoji | Phenomenon | Main metric | Unit | Emoji size range |
|-------|------------|-------------|------|------------------|
| ❄️ | Avalanche | `size` | destructive size class | 10–20 px |
| 🌵 | Drought | `area` | km² | 12–22 px |
| 🏚️ | Earthquake | `magnitude` | Mw | 6–14 px |
| 🔥 | Fire | `area` | km² | 9–18 px |
| 🌊 | Flood | `discharge` | m³/s | 10–21 px |
| 🧊 | Iceberg | `surface` | N/m² | 13–23 px |
| ⛈️ | Storm | `wind speed` | km/h | 11–21 px |
| 🌋 | Volcano | `vei` | VEI | 12–24 px |

The ranges are configured individually per phenomenon in
`config.json` (`maps.phenomena.<phenomenon>.min_size` / `max_size`), so
dense layers such as earthquakes can use smaller emojis while icebergs and
volcanoes remain prominent.

## Size scale

Metric units differ between phenomena, so size cannot use one global numeric
range. Each phenomenon's main metric is normalised to **0–1 within that
phenomenon**:

- 0 = lowest observed main metric value in the current selection
- 1 = highest observed main metric value in the current selection

**Marker size is the intensity indicator**: small emoji = low, large emoji =
high. Each phenomenon maps that 0–1 intensity onto its own configured emoji
size range. Emojis identify the phenomenon and keep their native colours.

### Text colour scale

Each main metric also has its own three-stop text colour scale, tuned for the
dark theme. The scale is applied to text, not to the emoji glyphs:

- tooltip text for each point, coloured precisely from that point's metric
  value
- the mean metric value in each summary card
- the minimum and maximum metric values in the size legend, plus the gradient
  bar

Because every metric has its own normalisation, the same 0–1 position uses the
same palette within a metric. The palettes are defined in
`config.json` (`maps.phenomena.<phenomenon>.colors`):

| Phenomenon | Low | Middle | High |
|------------|-----|--------|------|
| Avalanche | `#e0f2fe` | `#38bdf8` | `#2563eb` |
| Drought | `#fef3c7` | `#fbbf24` | `#d97706` |
| Earthquake | `#ede9fe` | `#a78bfa` | `#7c3aed` |
| Fire | `#fef9c3` | `#fb923c` | `#ef4444` |
| Flood | `#cffafe` | `#22d3ee` | `#3b82f6` |
| Iceberg | `#ecfeff` | `#67e8f9` | `#06b6d4` |
| Storm | `#ccfbf1` | `#2dd4bf` | `#0d9488` |
| Volcano | `#fde68a` | `#fb923c` | `#f43f5e` |

Points without a main metric value — for example unrated avalanche zones or
volcanoes without VEI — are shown with the same emoji at that phenomenon's
minimum size and reduced opacity, with neutral tooltip text.

## Filters

- **Event date range** — defaults its start to `maps.default_start_date` in
  `config.json` (**2026-09-01**, clamped to the area view's available bounds)
  and its end to the latest event start date in the view. Both dates are
  inclusive. The map query includes every event whose event period overlaps
  the range: `event_start_date` must be on or before the end, and
  `event_end_date` (or `event_start_date` when the end is empty, for
  instantaneous events) must be on or after the start. Events wholly outside
  the selected range are never returned.
- **Phenomena** — multi-select containing only the categories present in that
  area view. The date-bounds query also returns the available categories, so no
  empty series appear in the selector.

Earthquakes below **4 Mw** are filtered out at the ETL table level in GEO_ETL
(`usgs_earthquake_etl` / `gdacs_event_etl`), so there is no client-side
earthquake-magnitude slider; the Earthquake layer starts at 4 Mw.

The map query is capped at 50,000 POIs.

## Geographic projections and basemaps

Each area defines its Plotly scope, projection, viewport and country set in
`config.json` under `maps.areas`; `dashboard/map_configs.py` exposes those
entries as immutable `MapConfig` objects. Regional maps draw **only their own
countries and territories** as a 50 m-resolution basemap (the same complete ISO
country sets as the GEO_ETL views), with padded longitude/latitude bounds
around every country's full borders. Neighbouring countries/areas outside the
region are not drawn, so their cut-off land does not spill into the left/right
edges of the frame; the map frame itself is hidden in favour of the shared
outer border. The Canada & Greenland map (`ca` key / `phenomenons_ca_vw`)
covers both `CA` and `GL`.

| Area | Scope / projection | Viewport |
|------|--------------------|----------|
| United States | `usa` / `albers usa` (USA-only scope) | automatic |
| Canada & Greenland | `world` / `natural earth` | `lon (-146, -8)`, `lat (26, 89)` |
| Central & South America | `world` / `natural earth` | `lon (-138, 24)`, `lat (-63, 48)` |
| Europe | `world` / `natural earth` | `lon (-39, 48)`, `lat (25, 83.5)` |
| Africa | `world` / `natural earth` | `lon (-43, 95)`, `lat (-53, 40.5)` |
| Asia | `world` / `natural earth` | `lon (23, 149)`, `lat (-20.5, 64.5)` |
| Australia & Oceania | `world` / `equirectangular`, dateline-wrapped | `lon (70, 235)`, `lat (-72.5, 39)` |
| Russia | `world` / `orthographic`, centred on Russia | automatic |
| International waters | `world` / `natural earth`, full world basemap | automatic |

Every map adds a visible rectangle around the map area, drawn with a
`xref="paper"` / `yref="paper"` Plotly shape in a contrasting slate outline.

## Hover tooltip

Hovering a point shows:

- emoji and event title, with embedded country/region codes replaced by full
  names
- the place plus full country and first-level region names, for example
  **Forest A · United States - California**
- the main metric as **&lt;Metric&gt;: &lt;value&gt; &lt;unit&gt;**, for example
  **Area: 10 km²**
- every secondary metric on its own line, with underscores replaced by spaces
  and field names capitalised
- event dates

Danger rating, alert level and colour code are not shown, and percentile metrics
(`*_p50`, `*_p90`, `*_p95`, `*_p99`, `threshold_percentile`) plus any
danger-related secondary metric are filtered out of tooltips.

## Query

Both shared scripts use a `{view_name}` placeholder filled from the area
configuration. The date-bounds query returns the first and last event date plus
the available categories:

```sql
SELECT to_char(min(event_start_date), 'YYYY-MM-DD') AS min_date,
       to_char(max(event_start_date), 'YYYY-MM-DD') AS max_date,
       array_agg(DISTINCT event_category ORDER BY event_category) AS categories
FROM {view_name}
WHERE latitude IS NOT NULL
  AND longitude IS NOT NULL
  AND event_start_date IS NOT NULL;
```

The map query from `sql/phenomenons_map.sql` binds `:start_date` and
`:end_date`, includes events whose `[event_start_date, event_end_date]`
interval overlaps the selected range (a NULL end date falls back to the start
date for instantaneous events), and is capped at 50,000 rows:

```sql
WITH main_metric AS (
    SELECT event_category,
           event_subcategory,
           event_ndesc,
           split_part(event_ndesc, E'\n\n', 1) AS event_title,
           latitude,
           longitude,
           country_code,
           state_province,
           place_location,
           metric_name,
           metric_value,
           metric_unit,
           other_metrics,
           event_start_date,
           event_end_date,
           CASE event_category
               WHEN 'Avalanche' THEN metric_name = 'size'
               WHEN 'Drought' THEN metric_name = 'area'
               WHEN 'Earthquake' THEN metric_name = 'magnitude' AND metric_unit = 'Mw'
               WHEN 'Fire' THEN metric_name = 'area'
               WHEN 'Flood' THEN metric_name = 'discharge'
               WHEN 'Iceberg' THEN metric_name = 'surface'
               WHEN 'Storm' THEN metric_name = 'wind speed'
               WHEN 'Volcano' THEN metric_name = 'vei'
               ELSE FALSE
           END AS is_main_metric
    FROM {view_name}
    WHERE latitude IS NOT NULL
      AND longitude IS NOT NULL
      AND event_start_date < CAST(:end_date AS date) + INTERVAL '1 day'
      AND COALESCE(event_end_date, event_start_date) >= CAST(:start_date AS date)
),
ranked AS (
    SELECT main_metric.*,
           row_number() OVER (
               PARTITION BY event_category,
                            CASE
                                WHEN event_category = 'Volcano' THEN place_location
                                ELSE event_ndesc
                            END,
                            latitude,
                            longitude
               ORDER BY is_main_metric DESC,
                        metric_value DESC NULLS LAST,
                        event_start_date DESC NULLS LAST
           ) AS row_number
    FROM main_metric
)
SELECT event_category,
       event_subcategory,
       event_title,
       latitude,
       longitude,
       country_code,
       state_province,
       place_location,
       CASE WHEN is_main_metric THEN metric_name END AS metric_name,
       CASE WHEN is_main_metric THEN metric_value END AS metric_value,
       CASE WHEN is_main_metric THEN metric_unit END AS metric_unit,
       other_metrics,
       event_start_date,
       event_end_date
FROM ranked
WHERE row_number = 1
  AND (
      event_category <> 'Earthquake'
      OR is_main_metric
  )
ORDER BY event_category, event_start_date DESC NULLS LAST;
```

The query selects only the columns needed for the map, tooltip and cards and
follows the [views-only contract](performance.md).

## Code map

| File | Role |
|------|------|
| `pages/9_United_States_Map.py` … `pages/17_International_Waters_Map.py` | One thin Streamlit page per area |
| `config.json` (`maps` section) | Map layout colours/resolutions, default date-range start (`maps.default_start_date`), phenomenon styles, labels, abbreviations and per-area metadata/viewports/country basemap sets |
| `model/config/maps_config.py` | Pydantic models for the `maps` config section |
| `dashboard/map_configs.py` | Builds the immutable `MapConfig` objects from `config.json` |
| `dashboard/region_names.py` | Full ISO 3166-1 country names (all codes, incl. territories) and first-level region names used in cards and tooltips |
| `dashboard/phenomenon_map.py` | Shared map query, normalisation, cards, text colour scales, size legend, hover text and Plotly figure |
| `dashboard/catalog.py` | Builds `MAPS` cards from the area configurations |
| `sql/phenomenons_map.sql` | Shared deduplicated POI query |
| `sql/phenomenons_map_date_bounds.sql` | Shared date/category metadata query |
| `utils/layout.py` | Shared page config and collapsible **Phenomenon maps** navigation |
| `test/test_phenomenon_map.py` | Metadata, SQL, sizes, cards, legend, projections and all nine pages |

## Testing

The maps are covered without a live database:

```bash
pytest test/test_phenomenon_map.py test/test_sql.py test/test_app.py
```

Tests cover metadata loading and category ordering, per-area SQL formatting,
query parameter forwarding, full country/region names for every ISO 3166-1
code and territory, regional country basemaps and padded viewports for every
map, per-phenomenon intensity and emoji size ranges, text colour
scales, structured tooltip formatting,
percentile/danger filtering, summary-card region fields, the emoji size legend,
map frames and projections, dateline wrapping, missing-metric markers, empty
states, the page date filter and every area page through Streamlit's `AppTest`.
