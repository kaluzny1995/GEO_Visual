"""Tests for the area phenomenon map dashboards."""

import datetime as dt
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from dashboard import phenomenon_map
from dashboard.catalog import MAPS
from dashboard.map_configs import MAP_CONFIGS, MAP_CONFIGS_BY_KEY, MapConfig
from dashboard.region_names import COUNTRY_ISO3, COUNTRY_NAMES, country_name, region_name, subdivision_name

START_DATE = dt.date(2026, 11, 1)
END_DATE = dt.date(2026, 11, 3)
US_CONFIG = MAP_CONFIGS_BY_KEY["us"]
AFRICA_CONFIG = MAP_CONFIGS_BY_KEY["africa"]
WATERS_CONFIG = MAP_CONFIGS_BY_KEY["waters"]


def raw_map_frame() -> pd.DataFrame:
    """A small raw frame shaped like the area map SQL result."""
    return pd.DataFrame(
        {
            "event_category": ["Avalanche", "Avalanche", "Fire", "Fire", "Volcano", "Iceberg"],
            "event_subcategory": ["Avalanche", "Avalanche", "Wildfire", "Wildfire", "Volcano", "Iceberg"],
            "event_title": ["Avalanche zone A", "Avalanche zone B", "Fire A", "Fire B", "Volcano A", "Iceberg A"],
            "latitude": [39.0, 40.0, 34.0, 35.0, 19.42, -72.69],
            "longitude": [-106.0, -111.0, -118.0, -119.0, -155.29, -75.80],
            "country_code": ["US", "US", "US", "US", "US", "AQ"],
            "state_province": ["CO", "UT", "CA", "CA", "HI", None],
            "place_location": ["Zone A", "Zone B", "Forest A", "Forest B", "Kilauea", "Southern Ocean"],
            "danger_rating": ["low", "no_rating", "no_rating", "no_rating", "low", "no_rating"],
            "metric_name": ["size", "size", "area", "area", "vei", "surface"],
            "metric_value": [2.0, None, 10.0, 30.0, 4.0, 30.0],
            "metric_unit": ["destructive size class", None, "km²", "km²", "VEI", "N/m²"],
            "other_metrics": [
                None,
                None,
                "percent_contained: 50 %; threshold_exceeded: false",
                None,
                "alert: watch",
                None,
            ],
            "event_start_date": pd.to_datetime(
                ["2026-11-01", "2026-11-01", "2026-11-02", "2026-11-02", "2026-11-03", "2026-11-03"]
            ),
            "event_end_date": [pd.NaT, pd.NaT, pd.NaT, pd.NaT, pd.NaT, pd.NaT],
        }
    )


def single_earthquake_frame() -> pd.DataFrame:
    """A minimal raw frame with one earthquake."""
    return pd.DataFrame(
        {
            "event_category": ["Earthquake"],
            "event_subcategory": ["Earthquake"],
            "event_title": ["Earthquake A"],
            "latitude": [35.0],
            "longitude": [-120.0],
            "country_code": ["US"],
            "state_province": ["CA"],
            "place_location": ["Near A"],
            "danger_rating": ["no_rating"],
            "metric_name": ["magnitude"],
            "metric_value": [4.0],
            "metric_unit": ["Mw"],
            "other_metrics": [None],
            "event_start_date": pd.to_datetime(["2026-11-02"]),
            "event_end_date": [pd.NaT],
        }
    )


def raw_metadata_frame() -> pd.DataFrame:
    """A small raw frame shaped like the metadata SQL result."""
    return pd.DataFrame(
        {
            "min_date": ["2026-11-01"],
            "max_date": ["2026-11-03"],
            "categories": [["Volcano", "Fire", "Unknown", "Avalanche"]],
        }
    )


def load_frame(config: MapConfig = US_CONFIG) -> pd.DataFrame:
    """Load the raw frame through the real map preparation."""
    with patch.object(phenomenon_map, "cached_query", return_value=raw_map_frame()):
        return phenomenon_map.load_map_data(config, START_DATE, END_DATE)


class TestMapConfigs:
    """Tests for the area map configuration metadata."""

    def test_every_view_has_one_config_and_catalog_card(self) -> None:
        """All nine area views are represented consistently on the overview."""
        cards = {card.page_path: card for card in MAPS}

        assert len(MAP_CONFIGS) == 9
        assert len({config.key for config in MAP_CONFIGS}) == len(MAP_CONFIGS)
        assert len({config.page_path for config in MAP_CONFIGS}) == len(MAP_CONFIGS)
        assert all(config.view_name.startswith("geo.phenomenons_") for config in MAP_CONFIGS)
        for config in MAP_CONFIGS:
            card = cards[config.page_path]
            assert card.nav_label == config.nav_label
            assert card.title == config.title
            assert card.icon == config.icon
            assert card.description == config.description

    def test_united_states_titles_and_description(self) -> None:
        """The US map keeps the requested locations heading."""
        assert US_CONFIG.locations_title == "Phenomenon locations for United States"
        assert US_CONFIG.title == "United States phenomenon map"
        assert "geo.phenomenons_us_vw" in US_CONFIG.description

    def test_canada_and_greenland_map_metadata(self) -> None:
        """The Canadian map is labelled Canada & Greenland and covers both countries."""
        config = MAP_CONFIGS_BY_KEY["ca"]

        assert config.nav_label == "Canada & Greenland"
        assert config.title == "Canada & Greenland phenomenon map"
        assert config.locations_title == "Phenomenon locations for Canada & Greenland"
        assert config.fallback_region == "Canada & Greenland"
        assert "across Canada & Greenland" in config.description
        assert config.country_codes == ("CA", "GL")
        assert "GL" not in MAP_CONFIGS_BY_KEY["cs_amer"].country_codes

    def test_every_region_map_defines_its_country_set_for_the_basemap(self) -> None:
        """Region maps carry the full ISO-2 country set, including territories."""
        expected_counts = {
            "ca": 2,
            "cs_amer": 54,
            "europe": 51,
            "africa": 60,
            "asia": 51,
            "aus_oc": 29,
            "ru": 1,
        }

        for key, expected_count in expected_counts.items():
            config = MAP_CONFIGS_BY_KEY[key]
            assert len(config.country_codes) == expected_count
            assert len(set(config.country_codes)) == expected_count
            assert all(code in COUNTRY_ISO3 for code in config.country_codes)

        # US uses Plotly's USA-only scope; waters keeps the full world basemap.
        assert MAP_CONFIGS_BY_KEY["us"].country_codes == ()
        assert WATERS_CONFIG.country_codes == ()

    @pytest.mark.parametrize(
        ("key", "lon_range", "lat_range"),
        [
            pytest.param("ca", (-146.0, -8.0), (26.0, 89.0), id="canada-greenland"),
            pytest.param("cs_amer", (-138.0, 24.0), (-63.0, 48.0), id="cs-amer"),
            pytest.param("europe", (-39.0, 48.0), (25.0, 83.5), id="europe"),
            pytest.param("africa", (-43.0, 95.0), (-53.0, 40.5), id="africa"),
            pytest.param("asia", (23.0, 149.0), (-20.5, 64.5), id="asia"),
            pytest.param("aus_oc", (70.0, 235.0), (-72.5, 39.0), id="aus-oc"),
        ],
    )
    def test_region_viewports_frame_every_country_with_padding(
        self, key: str, lon_range: tuple[float, float], lat_range: tuple[float, float]
    ) -> None:
        """Each regional viewport covers the complete country set with margins."""
        config = MAP_CONFIGS_BY_KEY[key]

        assert config.scope == "world"
        assert config.lon_range == lon_range
        assert config.lat_range == lat_range
        assert config.lon_range[0] < config.lon_range[1]
        assert config.lat_range[0] < config.lat_range[1]

    @pytest.mark.parametrize(
        ("key", "latitude", "longitude"),
        [
            pytest.param("ca", 83.1, -141.0, id="canada-northwest"),
            pytest.param("ca", 47.5, -52.6, id="newfoundland"),
            pytest.param("ca", 83.6, -30.0, id="greenland"),
            pytest.param("cs_amer", 32.7, -117.1, id="mexico-northwest"),
            pytest.param("cs_amer", 14.5, -86.7, id="central-america"),
            pytest.param("cs_amer", -55.9, -67.4, id="south-america-south"),
            pytest.param("europe", 39.0, -31.3, id="azores"),
            pytest.param("europe", 27.7, -18.2, id="canary-islands"),
            pytest.param("europe", 80.8, 20.0, id="svalbard"),
            pytest.param("europe", 48.0, 40.2, id="ukraine-east"),
            pytest.param("africa", 14.8, -25.4, id="cape-verde"),
            pytest.param("africa", -49.7, 77.6, id="french-southern-territories"),
            pytest.param("asia", 35.8, 26.0, id="turkey-west"),
            pytest.param("asia", 45.5, 145.8, id="japan-east"),
            pytest.param("asia", -10.9, 141.0, id="indonesia-south-east"),
            pytest.param("aus_oc", -53.2, 73.3, id="heard-mcdonald"),
            pytest.param("aus_oc", -25.1, -130.1, id="pitcairn"),
        ],
    )
    def test_region_viewports_contain_country_extremes(self, key: str, latitude: float, longitude: float) -> None:
        """Every regional viewport includes the country borders on all four sides."""
        config = MAP_CONFIGS_BY_KEY[key]
        longitude = longitude + 360.0 if config.wrap_longitude and longitude < 0 else longitude

        assert config.lon_range is not None and config.lat_range is not None
        assert config.lon_range[0] < longitude < config.lon_range[1]
        assert config.lat_range[0] < latitude < config.lat_range[1]


class TestLoadMapMetadata:
    """Tests for :func:`phenomenon_map.load_map_metadata`."""

    def test_loads_dates_and_orders_categories(self) -> None:
        """The metadata query is view-specific and categories follow the shared order."""
        with patch.object(phenomenon_map, "cached_query", return_value=raw_metadata_frame()) as query:
            metadata = phenomenon_map.load_map_metadata(US_CONFIG)

        sent_query = query.call_args.args[0]
        assert "geo.phenomenons_us_vw" in sent_query
        assert "{view_name}" not in sent_query
        assert metadata == phenomenon_map.MapMetadata(
            min_date=START_DATE,
            max_date=END_DATE,
            categories=("Avalanche", "Fire", "Volcano", "Unknown"),
        )

    def test_returns_none_for_an_empty_view(self) -> None:
        """An empty view leaves the page without a date range."""
        with patch.object(phenomenon_map, "cached_query", return_value=pd.DataFrame()):
            assert phenomenon_map.load_map_metadata(US_CONFIG) is None

    def test_returns_none_when_the_view_has_no_dated_events(self) -> None:
        """Missing dates or categories are treated as no data."""
        missing_dates = pd.DataFrame({"min_date": [None], "max_date": [None], "categories": [None]})
        with patch.object(phenomenon_map, "cached_query", return_value=missing_dates):
            assert phenomenon_map.load_map_metadata(US_CONFIG) is None

        missing_categories = pd.DataFrame({"min_date": ["2026-11-01"], "max_date": ["2026-11-03"], "categories": [[]]})
        with patch.object(phenomenon_map, "cached_query", return_value=missing_categories):
            assert phenomenon_map.load_map_metadata(US_CONFIG) is None


class TestLoadMapData:
    """Tests for :func:`phenomenon_map.load_map_data`."""

    def test_forwards_the_view_and_filters_and_normalises_intensity(self) -> None:
        """The query is view-specific and each phenomenon is scaled to 0-1."""
        with patch.object(phenomenon_map, "cached_query", return_value=raw_map_frame()) as query:
            frame = phenomenon_map.load_map_data(US_CONFIG, START_DATE, END_DATE)

        sent_query = query.call_args.args[0]
        assert "geo.phenomenons_us_vw" in sent_query
        assert "{view_name}" not in sent_query
        assert ":min_magnitude" not in sent_query
        query.assert_called_once_with(
            sent_query,
            (
                ("start_date", "2026-11-01"),
                ("end_date", "2026-11-03"),
            ),
            max_rows=phenomenon_map.MAP_MAX_ROWS,
        )
        fire = frame[frame["event_category"] == "Fire"].sort_values("metric_value")
        assert fire["intensity"].tolist() == [0.0, 1.0]
        assert fire["text_size"].tolist() == [9.0, 18.0]
        assert fire["hover_color"].tolist() == [
            phenomenon_map.PHENOMENA["Fire"].colors[0],
            phenomenon_map.PHENOMENA["Fire"].colors[2],
        ]
        assert pd.isna(frame[frame["metric_value"].isna()]["intensity"]).all()
        assert frame[frame["metric_value"].isna()]["hover_color"].tolist() == ["#cbd5e1"]

    def test_missing_main_metric_uses_the_phenomenon_minimum_size(self) -> None:
        """Unrated avalanche points use avalanche's own minimum emoji size."""
        frame = load_frame()
        unrated = frame[frame["event_title"] == "Avalanche zone B"]

        assert unrated["text_size"].tolist() == [10.0]

    def test_builds_emoji_hover_text_with_the_main_metric(self) -> None:
        """Hover text uses full region names and the requested metric format."""
        frame = load_frame()
        hover = frame[frame["event_title"] == "Fire A"]["hover_text"].iloc[0]

        assert "🔥 Fire A" in hover
        assert "Forest A · United States - California" in hover
        assert "Area: 10 km²" in hover
        assert "Percent contained: 50 %" in hover
        assert "Threshold exceeded: False" in hover
        assert "Main metric" not in hover
        assert "Danger" not in hover
        assert "danger" not in hover

    def test_hover_hides_percentiles_and_danger_metrics(self) -> None:
        """Secondary metrics are split into lines without percentiles or danger fields."""
        frame = pd.DataFrame(
            [
                {
                    "event_category": "Flood",
                    "event_title": "Flood A",
                    "country_code": "US",
                    "state_province": "CA",
                    "place_location": "River A",
                    "metric_name": "discharge",
                    "metric_value": 12.5,
                    "metric_unit": "m³/s",
                    "other_metrics": (
                        "depth: 10 (km); nst: 12 (stations); discharge_p95: 2.02 (m³/s); "
                        "threshold_percentile: 0.95; danger_level: 3; alert_level: advisory; "
                        "color_code: yellow"
                    ),
                    "event_start_date": pd.NaT,
                    "event_end_date": pd.NaT,
                }
            ]
        )
        hover = phenomenon_map._hover_text(next(frame.itertuples(index=False)))

        assert "Discharge: 12.5 m³/s" in hover
        assert "Depth: 10 (km)" in hover
        assert "Stations: 12 (stations)" in hover
        assert "Depth: 10 (km)<br>Stations: 12 (stations)" in hover
        assert "discharge_p95" not in hover
        assert "percentile" not in hover.lower()
        assert "danger" not in hover.lower()
        assert "alert" not in hover.lower()
        assert "color" not in hover.lower()

    def test_hover_replaces_codes_in_titles_and_places(self) -> None:
        """Event titles and places replace country/region codes with full names."""
        frame = pd.DataFrame(
            [
                {
                    "event_category": "Earthquake",
                    "event_title": "Earthquake - US:",
                    "country_code": "US",
                    "state_province": None,
                    "place_location": "Colorado - USA",
                    "metric_name": "magnitude",
                    "metric_value": 4.2,
                    "metric_unit": "Mw",
                    "other_metrics": None,
                    "event_start_date": pd.NaT,
                    "event_end_date": pd.NaT,
                }
            ]
        )
        hover = phenomenon_map._hover_text(next(frame.itertuples(index=False)))

        assert "Earthquake - United States" in hover
        assert "Colorado - United States" in hover
        assert "US:" not in hover
        assert "USA" not in hover

    def test_hover_replaces_trailing_place_codes(self) -> None:
        """A trailing state code in a place label is replaced with its full name."""
        frame = pd.DataFrame(
            [
                {
                    "event_category": "Earthquake",
                    "event_title": "Earthquake - United States",
                    "country_code": "US",
                    "state_province": "NC",
                    "place_location": "9 km N of Covelo, CA",
                    "metric_name": "magnitude",
                    "metric_value": 2.5,
                    "metric_unit": "Mw",
                    "other_metrics": None,
                    "event_start_date": pd.NaT,
                    "event_end_date": pd.NaT,
                }
            ]
        )
        hover = phenomenon_map._hover_text(next(frame.itertuples(index=False)))

        assert "9 km N of Covelo, California · United States" in hover
        assert "Covelo, CA" not in hover

    def test_hover_falls_back_for_missing_metric_metadata(self) -> None:
        """A fallback row without metric metadata uses the phenomenon's main metric."""
        frame = pd.DataFrame(
            [
                {
                    "event_category": "Volcano",
                    "event_title": "Eruption  Kanlaon",
                    "country_code": "PH",
                    "state_province": None,
                    "place_location": "Philippines",
                    "metric_name": float("nan"),
                    "metric_value": float("nan"),
                    "metric_unit": float("nan"),
                    "other_metrics": None,
                    "event_start_date": pd.NaT,
                    "event_end_date": pd.NaT,
                }
            ]
        )
        hover = phenomenon_map._hover_text(next(frame.itertuples(index=False)))

        assert "Eruption Kanlaon" in hover
        assert "VEI: No value" in hover
        assert "Nan" not in hover


class TestRegionNames:
    """Tests for the full country and region name lookup."""

    def test_maps_codes_to_full_names(self) -> None:
        """Country and first-level region codes are converted to display names."""
        assert country_name("US") == "United States"
        assert country_name("ZZ") == "International waters"
        assert subdivision_name("US", "CA") == "California"
        assert subdivision_name("CA", "AB") == "Alberta"
        assert subdivision_name("RU", "SAK") == "Sakhalin Oblast"
        assert region_name("US", "CA") == "United States - California"
        assert region_name("CA", "AB") == "Canada - Alberta"
        assert region_name("MZ", "Q") == "Mozambique - Zambézia"

    def test_unknown_codes_are_omitted_instead_of_leaking_codes(self) -> None:
        """Unknown subdivision codes do not leak into the UI."""
        assert subdivision_name("US", "ZZ") == ""
        assert region_name("US", "ZZ") == "United States"
        assert region_name("ZZ", None) == "International waters"
        assert country_name(None) == ""
        assert country_name("XX") == ""

    @pytest.mark.parametrize(
        ("code", "expected"),
        [
            ("IE", "Ireland"),
            ("CI", "Côte d'Ivoire"),
            ("DZ", "Algeria"),
            ("FK", "Falkland Islands"),
            ("GA", "Gabon"),
            ("MA", "Morocco"),
            ("RS", "Serbia"),
            ("TG", "Togo"),
            ("TM", "Turkmenistan"),
            ("BV", "Bouvet Island"),
            ("GS", "South Georgia and the South Sandwich Islands"),
            ("HM", "Heard Island and McDonald Islands"),
            ("UM", "United States Minor Outlying Islands"),
            ("TF", "French Southern Territories"),
            ("XK", "Kosovo"),
            ("PS", "Palestine"),
        ],
        ids=[
            "ireland",
            "cote-divoire",
            "algeria",
            "falklands",
            "gabon",
            "morocco",
            "serbia",
            "togo",
            "turkmenistan",
            "bouvet",
            "south-georgia",
            "heard-mcdonald",
            "us-minor-outlying-islands",
            "french-southern-territories",
            "kosovo",
            "palestine",
        ],
    )
    def test_country_names_cover_all_regions_and_territories(self, code: str, expected: str) -> None:
        """Countries and territories not in the current data still have full display names."""
        assert country_name(code) == expected

    def test_country_names_cover_the_full_iso_alpha2_set(self) -> None:
        """The name lookup is not limited to the countries currently available in the database."""
        assert len(COUNTRY_NAMES) == 251  # 249 ISO 3166-1 alpha-2 codes + XK + ZZ
        assert all(len(code) == 2 and code.isascii() and code.isupper() for code in COUNTRY_NAMES)
        assert all(name.strip() for name in COUNTRY_NAMES.values())
        assert len(set(COUNTRY_NAMES.values())) == len(COUNTRY_NAMES)

    def test_iso3_lookup_covers_every_mappable_country(self) -> None:
        """Every named country except the international-waters marker has an ISO-3 code."""
        assert set(COUNTRY_ISO3) == set(COUNTRY_NAMES) - {"ZZ"}
        assert all(len(code) == 3 and code.isascii() and code.isupper() for code in COUNTRY_ISO3.values())


class TestMapStyles:
    """Tests for per-phenomenon marker sizes and the legend content."""

    def test_text_colours_are_scaled_per_metric(self) -> None:
        """Text colours interpolate across each metric's own dark-theme scale."""
        fire = phenomenon_map.PHENOMENA["Fire"]

        assert phenomenon_map._metric_text_color(fire, 0.0) == fire.colors[0]
        assert phenomenon_map._metric_text_color(fire, 0.5) == fire.colors[1]
        assert phenomenon_map._metric_text_color(fire, 1.0) == fire.colors[2]
        assert phenomenon_map._metric_text_color(fire, float("nan")) == "#cbd5e1"
        assert len({style.colors for style in phenomenon_map.PHENOMENA.values()}) == len(phenomenon_map.PHENOMENA)

    def test_marker_size_ranges_are_configured_per_phenomenon(self) -> None:
        """Every phenomenon has its own explicit emoji size range."""
        ranges = {category: (style.min_size, style.max_size) for category, style in phenomenon_map.PHENOMENA.items()}

        assert len(set(ranges.values())) == len(ranges)
        assert all(minimum < maximum for minimum, maximum in ranges.values())
        assert ranges["Earthquake"] == (6, 14)
        assert ranges["Iceberg"] == (13, 23)

    def test_size_legend_uses_emoji_sizes_and_actual_ranges(self) -> None:
        """The legend shows values, text colours and correctly sized emojis."""
        legend = phenomenon_map._size_legend_html(load_frame())
        fire = phenomenon_map.PHENOMENA["Fire"]

        assert 'style="font-size:9px">🔥' in legend
        assert 'style="font-size:18px">🔥' in legend
        assert 'style="font-size:13px">🧊' in legend
        assert 'style="font-size:23px">🧊' in legend
        assert "10" in legend
        assert "30" in legend
        assert f'style="color:{fire.colors[0]}"' in legend
        assert f'style="color:{fire.colors[2]}"' in legend
        assert "linear-gradient(90deg,#fef9c3,#fb923c,#ef4444)" in legend
        assert "Area · km²" in legend
        assert "Surface · N/m²" in legend
        assert "Text colour: low → high" in legend
        assert "●" not in legend

    def test_summary_cards_use_the_configured_region_field(self) -> None:
        """US cards use states, other areas use countries and waters use areas."""
        frame = load_frame()
        us_cards = phenomenon_map._summary_cards_html(frame, US_CONFIG)
        africa_cards = phenomenon_map._summary_cards_html(frame, AFRICA_CONFIG)
        waters_cards = phenomenon_map._summary_cards_html(frame, WATERS_CONFIG)

        assert '<div class="area-map-card-count">2</div>' in us_cards
        assert "Mean area" in us_cards
        assert "20 km²" in us_cards
        assert "Top state" in us_cards
        assert "United States - California · 2" in us_cards
        assert "CA · 2" not in us_cards
        assert f'style="color:{phenomenon_map.PHENOMENA["Fire"].colors[1]}"' in us_cards
        assert "Top country" in africa_cards
        assert "United States · 2" in africa_cards
        assert "Top area" in waters_cards
        assert "Southern Ocean · 1" in waters_cards

    def test_summary_and_size_legend_are_empty_for_no_data(self) -> None:
        """No cards or legend items are rendered without map data."""
        empty = pd.DataFrame()

        assert phenomenon_map._summary_cards_html(empty, US_CONFIG) == ""
        assert phenomenon_map._size_legend_html(empty) == ""


class TestBuildMapFigure:
    """Tests for :func:`phenomenon_map.build_map_figure`."""

    def test_builds_one_trace_per_phenomenon_with_emoji_text_and_a_frame(self) -> None:
        """The map uses emoji text markers and a visible rectangle frame."""
        figure = phenomenon_map.build_map_figure(load_frame(), US_CONFIG)

        names = [trace.name for trace in figure.data]
        assert "❄️ Avalanche" in names
        assert "🔥 Fire" in names
        assert "🧊 Iceberg" in names
        assert figure.data[0].mode == "text"
        assert figure.data[0].text[0] == "❄️"
        assert figure.data[0].textfont.size[0] == 15.0
        assert figure.layout.title.text is None
        assert figure.layout.geo.scope == "usa"
        fire = next(trace for trace in figure.data if trace.name == "🔥 Fire")
        assert tuple(fire.hoverlabel.font.color) == (
            phenomenon_map.PHENOMENA["Fire"].colors[0],
            phenomenon_map.PHENOMENA["Fire"].colors[2],
        )
        shapes = list(figure.layout.shapes)
        assert len(shapes) == 1
        assert shapes[0].type == "rect"
        assert shapes[0].line.color == "#64748b"

    def test_applies_area_projection_and_zoom_settings(self) -> None:
        """Different areas use their configured projection and viewport."""
        canada = phenomenon_map.build_map_figure(load_frame(), MAP_CONFIGS_BY_KEY["ca"])
        russia = phenomenon_map.build_map_figure(load_frame(), MAP_CONFIGS_BY_KEY["ru"])
        europe = phenomenon_map.build_map_figure(load_frame(), MAP_CONFIGS_BY_KEY["europe"])

        assert canada.layout.geo.scope == "world"
        assert tuple(canada.layout.geo.lonaxis.range) == (-146.0, -8.0)
        assert tuple(canada.layout.geo.lataxis.range) == (26.0, 89.0)
        assert russia.layout.geo.projection.type == "orthographic"
        assert russia.layout.geo.projection.rotation.lon == 100.0
        assert russia.layout.geo.projection.rotation.lat == 60.0
        assert europe.layout.geo.scope == "world"
        assert tuple(europe.layout.geo.lonaxis.range) == (-39.0, 48.0)
        assert europe.layout.geo.showframe is False

    def test_region_map_draws_only_its_own_countries_as_basemap(self) -> None:
        """The basemap trace contains only the region's countries, hiding neighbours."""
        config = MAP_CONFIGS_BY_KEY["europe"]
        figure = phenomenon_map.build_map_figure(load_frame(), config)

        basemap = figure.data[-1]
        assert basemap.type == "choropleth"
        assert basemap.locationmode == "ISO-3"
        assert set(basemap.locations) == {COUNTRY_ISO3[code] for code in config.country_codes}
        assert basemap.hoverinfo == "skip"
        assert basemap.showscale is False
        assert figure.layout.geo.showland is False
        assert figure.layout.geo.showcountries is False
        assert figure.layout.geo.showcoastlines is False
        assert figure.layout.geo.resolution == phenomenon_map.MAP_RESOLUTION

    def test_waters_map_keeps_the_full_world_basemap(self) -> None:
        """The international-waters map still shows the whole world land layer."""
        figure = phenomenon_map.build_map_figure(load_frame(), WATERS_CONFIG)

        assert all(trace.type != "choropleth" for trace in figure.data)
        assert figure.layout.geo.showland is True
        assert figure.layout.geo.showcountries is True
        assert figure.layout.geo.resolution == phenomenon_map.WORLD_MAP_RESOLUTION

    def test_wraps_longitudes_for_dateline_projections(self) -> None:
        """Australia & Oceania points east of the dateline stay on one map."""
        part = pd.DataFrame({"longitude": [-179.0, 150.0]})
        wrapped = phenomenon_map._plot_longitudes(part, MAP_CONFIGS_BY_KEY["aus_oc"])

        assert wrapped.tolist() == [181.0, 150.0]

    def test_marks_points_without_a_main_metric_smaller(self) -> None:
        """Unrated avalanche zones stay visible at the smallest emoji size."""
        figure = phenomenon_map.build_map_figure(load_frame(), US_CONFIG)
        unrated = [trace for trace in figure.data if trace.name == "❄️ Avalanche (no main metric)"]

        assert len(unrated) == 1
        assert unrated[0].mode == "text"
        assert unrated[0].textfont.size == 10
        assert unrated[0].opacity == 0.35
        assert unrated[0].showlegend is False

    def test_empty_frame_gets_an_annotation(self) -> None:
        """An empty filtered map explains why it has no points."""
        figure = phenomenon_map.build_map_figure(pd.DataFrame(), US_CONFIG)

        assert not figure.data
        assert any("No phenomena" in annotation.text for annotation in figure.layout.annotations)


@contextmanager
def page_patches(config: MapConfig, raw_frame: pd.DataFrame, categories: tuple[str, ...]) -> Iterator[None]:
    """Replace the map queries with deterministic sample data."""
    metadata = phenomenon_map.MapMetadata(min_date=START_DATE, max_date=END_DATE, categories=categories)
    with (
        patch.object(phenomenon_map, "load_map_metadata", return_value=metadata),
        patch.object(phenomenon_map, "cached_query", return_value=raw_frame),
    ):
        yield


def run_page(config: MapConfig) -> AppTest:
    """Render one map page with the database replaced by sample data."""
    with page_patches(config, raw_map_frame(), ("Fire",)):
        return AppTest.from_file(str(Path(__file__).resolve().parents[1] / config.page_path), default_timeout=60).run()


@pytest.mark.parametrize("config", MAP_CONFIGS, ids=lambda config: config.key)
class TestEveryMapPage:
    """Parametrized page tests for all area dashboards."""

    def test_page_renders_filters_cards_legend_and_map(self, config: MapConfig) -> None:
        """Every map page has its title, heading, filters, cards and map."""
        at = run_page(config)

        assert not at.exception
        assert at.main.title[0].value == f"{config.icon} {config.title}"
        assert at.main.subheader[0].value == config.locations_title
        assert config.description in [markdown.value for markdown in at.main.markdown]
        assert [control.label for control in at.main.date_input] == ["Event date range"]
        assert at.main.date_input[0].value == (START_DATE, END_DATE)
        assert [control.label for control in at.main.multiselect] == ["Phenomena"]
        assert at.main.multiselect[0].value == ["Fire"]
        assert not at.main.slider
        assert len(at.get("plotly_chart")) == 1
        markdown_values = [markdown.value for markdown in at.main.markdown]
        assert any("area-map-cards" in value for value in markdown_values)
        assert any("area-map-size-legend" in value for value in markdown_values)
        assert not at.main.dataframe
        assert any("Marker size shows" in caption.value for caption in at.caption)

    def test_page_reports_missing_metadata(self, config: MapConfig) -> None:
        """A view without dated events gets a friendly empty state."""
        with patch.object(phenomenon_map, "load_map_metadata", return_value=None):
            at = AppTest.from_file(
                str(Path(__file__).resolve().parents[1] / config.page_path), default_timeout=60
            ).run()

        assert not at.exception
        assert any(f"{config.view_name} yet" in info.value for info in at.main.info)


class TestUnitedStatesPage:
    """Additional interaction tests on the US map page."""

    def test_page_has_no_earthquake_magnitude_slider(self) -> None:
        """Earthquake maps no longer expose a client-side magnitude slider."""
        with page_patches(US_CONFIG, single_earthquake_frame(), ("Earthquake",)):
            at = AppTest.from_file(
                str(Path(__file__).resolve().parents[1] / US_CONFIG.page_path), default_timeout=60
            ).run()

        assert not at.exception
        assert not at.main.slider
        assert not any("Minimum earthquake magnitude" in control.label for control in at.main.selectbox)
        assert not any("hidden by the slider" in caption.value for caption in at.caption)

    def test_page_passes_the_selected_date_range_to_the_map_query(self) -> None:
        """Changing the date picker forwards the chosen range to the map query."""
        prepared = load_frame()
        metadata = phenomenon_map.MapMetadata(min_date=START_DATE, max_date=END_DATE, categories=("Fire",))
        with (
            patch.object(phenomenon_map, "load_map_metadata", return_value=metadata),
            patch.object(phenomenon_map, "load_map_data", return_value=prepared) as load,
        ):
            at = AppTest.from_file(
                str(Path(__file__).resolve().parents[1] / US_CONFIG.page_path), default_timeout=60
            ).run()
            selected = dt.date(2026, 11, 2)
            at.main.date_input[0].set_value((selected, selected)).run()

        assert not at.exception
        load.assert_called_with(US_CONFIG, selected, selected)

    @pytest.mark.parametrize(
        ("min_date", "max_date", "expected_start"),
        [
            pytest.param(
                dt.date(2026, 8, 1),
                dt.date(2026, 12, 27),
                dt.date(2026, 9, 1),
                id="configured-default",
            ),
            pytest.param(
                dt.date(2026, 11, 1),
                dt.date(2026, 11, 3),
                dt.date(2026, 11, 1),
                id="clamped-to-view-min",
            ),
            pytest.param(
                dt.date(2026, 8, 1),
                dt.date(2026, 8, 15),
                dt.date(2026, 8, 15),
                id="clamped-to-view-max",
            ),
        ],
    )
    def test_page_defaults_the_date_range_start_to_the_configured_date(
        self, min_date: dt.date, max_date: dt.date, expected_start: dt.date
    ) -> None:
        """The map date control defaults to maps.default_start_date within view bounds."""
        metadata = phenomenon_map.MapMetadata(min_date=min_date, max_date=max_date, categories=("Fire",))
        with (
            patch.object(phenomenon_map, "load_map_metadata", return_value=metadata),
            patch.object(phenomenon_map, "cached_query", return_value=raw_map_frame()),
        ):
            at = AppTest.from_file(
                str(Path(__file__).resolve().parents[1] / US_CONFIG.page_path), default_timeout=60
            ).run()

        assert not at.exception
        assert at.main.date_input[0].value == (expected_start, max_date)

    def test_page_empty_filter_state(self) -> None:
        """Removing every phenomenon leaves a friendly empty state."""
        with page_patches(US_CONFIG, raw_map_frame(), ("Fire",)):
            at = AppTest.from_file(
                str(Path(__file__).resolve().parents[1] / US_CONFIG.page_path), default_timeout=60
            ).run()
            at.main.multiselect[0].set_value([]).run()

        assert not at.exception
        assert any("Select at least one phenomenon" in info.value for info in at.main.info)
