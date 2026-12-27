"""Tests for the application configuration (``config.json``)."""

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from model.config.app_config import AppConfig
from model.config.maps_config import MapAreaSection, MapsSection, PhenomenonStyleSection
from model.config.timeline_config import AggregationSection, TimelineDashboardSection, TimelineSection

VALID_CONFIG = {
    "app": {
        "title": "GEO Visual",
        "subtitle": "Interactive dashboards for the GEO geographic-data pipeline",
        "page_icon": "🌍",
        "layout": "wide",
        "version": "0.1.0",
    },
    "database": {
        "db_schema": "geo",
        "connect_timeout": 10,
        "pool_size": 5,
        "max_overflow": 5,
    },
}

DEFAULT_DATABASE = {
    "db_schema": "geo",
    "connect_timeout": 10,
    "pool_size": 5,
    "max_overflow": 5,
    "pool_recycle_seconds": 300,
    "max_rows": 50_000,
    "statement_timeout_ms": 30_000,
    "cache_ttl_seconds": 300,
    "cache_max_entries": 32,
    "connection_status_ttl_seconds": 60,
    "distribution_max_rows": 250_000,
    "map_max_rows": 50_000,
}

CUSTOM_DATABASE = {
    "db_schema": "geo",
    "connect_timeout": 7,
    "pool_size": 3,
    "max_overflow": 2,
    "pool_recycle_seconds": 120,
    "max_rows": 1_000,
    "statement_timeout_ms": 5_000,
    "cache_ttl_seconds": 60,
    "cache_max_entries": 8,
    "connection_status_ttl_seconds": 15,
    "distribution_max_rows": 10_000,
    "map_max_rows": 5_000,
}

DATABASE_CASES = [
    pytest.param({"db_schema": "geo"}, DEFAULT_DATABASE, id="defaults"),
    pytest.param(CUSTOM_DATABASE, CUSTOM_DATABASE, id="custom"),
]


class TestAppConfig:
    """Tests for :class:`AppConfig`."""

    def test_from_json(self, tmp_path: Path) -> None:
        """``from_json`` reads the app and database sections."""
        path = tmp_path / "config.json"
        path.write_text(json.dumps(VALID_CONFIG))
        cfg = AppConfig.from_json(path=str(path))
        assert cfg.app.title == "GEO Visual"
        assert cfg.app.layout == "wide"
        assert cfg.database.db_schema == "geo"
        assert cfg.database.connect_timeout == 10

    def test_frozen(self, tmp_path: Path) -> None:
        """The config model is immutable (frozen)."""
        path = tmp_path / "config.json"
        path.write_text(json.dumps(VALID_CONFIG))
        cfg = AppConfig.from_json(path=str(path))
        with pytest.raises(ValidationError):
            cfg.app.title = "other"

    @pytest.mark.parametrize("database_settings, expected", DATABASE_CASES)
    def test_database_settings(
        self,
        tmp_path: Path,
        database_settings: dict[str, object],
        expected: dict[str, object],
    ) -> None:
        """Database settings load from ``config.json`` and fall back to defaults."""
        config = {"app": VALID_CONFIG["app"], "database": database_settings}
        path = tmp_path / "config.json"
        path.write_text(json.dumps(config))
        cfg = AppConfig.from_json(path=str(path))
        for field, value in expected.items():
            assert getattr(cfg.database, field) == value

    @pytest.mark.parametrize("layout", ["fullscreen", "sidebar", ""])
    def test_unsupported_layout_is_rejected(self, tmp_path: Path, layout: str) -> None:
        """Only Streamlit's supported layouts are accepted."""
        config = json.loads(json.dumps(VALID_CONFIG))
        config["app"]["layout"] = layout
        path = tmp_path / "config.json"
        path.write_text(json.dumps(config))
        with pytest.raises(ValidationError):
            AppConfig.from_json(path=str(path))

    def test_project_config_json_is_valid(self) -> None:
        """The project's ``config.json`` parses into a valid config."""
        cfg = AppConfig.from_json()
        assert cfg.app.title == "GEO Visual"
        assert cfg.database.db_schema == "geo"
        assert cfg.app.version
        assert cfg.maps.resolution == 50
        assert cfg.maps.world_resolution == 110
        assert cfg.maps.default_start_date.isoformat() == "2026-09-01"
        assert len(cfg.maps.areas) == 9
        assert len(cfg.maps.phenomena) == 8
        assert cfg.timeline.palette
        assert list(cfg.timeline.aggregations) == ["mean", "median", "max", "sum", "count"]
        assert list(cfg.timeline.dashboards) == [
            "avalanche",
            "drought",
            "earthquake",
            "fire",
            "flood",
            "iceberg",
            "storm",
            "volcano",
        ]
        assert cfg.timeline.dashboards["earthquake"].hidden_metrics == (("magnitude", "mlr"),)

    def test_maps_and_timeline_default_when_omitted(self, tmp_path: Path) -> None:
        """The maps and timeline sections are optional in a minimal config."""
        path = tmp_path / "config.json"
        path.write_text(json.dumps(VALID_CONFIG))
        cfg = AppConfig.from_json(path=str(path))

        assert cfg.maps.areas == {}
        assert cfg.maps.phenomena == {}
        assert cfg.maps.default_style.emoji == "📍"
        assert cfg.maps.default_start_date.isoformat() == "2026-09-01"
        assert cfg.timeline.metric_name_overrides == {}
        assert cfg.timeline.aggregations == {}
        assert cfg.timeline.dashboards == {}

    def test_project_config_moves_greenland_to_canada_and_greenland(self) -> None:
        """Greenland belongs to the Canada & Greenland map, not Central & South America."""
        cfg = AppConfig.from_json()
        ca = cfg.maps.areas["ca"]
        cs_amer = cfg.maps.areas["cs_amer"]

        assert ca.nav_label == "Canada & Greenland"
        assert ca.title == "Canada & Greenland phenomenon map"
        assert ca.page_path == "pages/10_Canada_Greenland_Map.py"
        assert ca.country_codes == ("CA", "GL")
        assert "GL" not in cs_amer.country_codes
        assert len(cs_amer.country_codes) == 54

    def test_map_area_section_validates_country_codes(self) -> None:
        """Country basemap codes must be sorted, unique ISO 3166-1 alpha-2 codes."""
        valid = {
            "page_path": "pages/x.py",
            "nav_label": "X",
            "title": "X map",
            "locations_title": "Locations",
            "icon": "🌍",
            "scope": "world",
            "projection": "natural earth",
            "region_field": "country_code",
            "region_label": "Top country",
            "fallback_region": "X",
            "location_phrase": "across X",
            "country_codes": ["CA", "GL"],
        }
        assert MapAreaSection(**valid).country_codes == ("CA", "GL")
        for bad_codes in (["GL", "CA"], ["CA", "CA"], ["ca"], ["CAN"]):
            with pytest.raises(ValidationError):
                MapAreaSection(**{**valid, "country_codes": bad_codes})

    def test_phenomenon_style_section_validates_size_range(self) -> None:
        """A phenomenon's maximum marker size must exceed its minimum."""
        valid = {
            "emoji": "🔥",
            "metric_name": "area",
            "metric_unit": "km²",
            "min_size": 9,
            "max_size": 18,
            "colors": ("#fef9c3", "#fb923c", "#ef4444"),
        }
        assert PhenomenonStyleSection(**valid).max_size == 18
        with pytest.raises(ValidationError):
            PhenomenonStyleSection(**{**valid, "min_size": 18, "max_size": 18})
        assert MapsSection().world_resolution == 110
        assert TimelineSection().predicted_color == "#f472b6"
        assert (
            AggregationSection(label="Mean", column="mean_value", value_format=".3g", description="Mean").column
            == "mean_value"
        )
        dashboard = TimelineDashboardSection(
            page_path="pages/1_Avalanche_Timeline.py",
            nav_label="Avalanche",
            page_title="Avalanche metrics timeline & distribution",
            page_icon="❄️",
            description="avalanche metrics",
            card_description="Daily snapshots",
            hidden_metrics=[("magnitude", "mlr")],
        )
        assert dashboard.hidden_metrics == (("magnitude", "mlr"),)
        assert dashboard.note is None
