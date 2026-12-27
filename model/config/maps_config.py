"""Map rendering and area configuration (``config.json`` → ``maps``)."""

import datetime as dt
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

RegionField = Literal["country_code", "state_province", "place_location"]


class PhenomenonStyleSection(BaseModel):
    """Display style for one map phenomenon.

    Attributes:
        emoji: Emoji shown in the legend, hover text, selector and map.
        metric_name: Main metric used for marker size and colour.
        metric_unit: Unit of the main metric.
        min_size: Emoji font size for the lowest observed main metric value.
        max_size: Emoji font size for the highest observed main metric value.
        colors: Low, middle and high colours for the metric's colour scale.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    emoji: str
    metric_name: str
    metric_unit: str
    min_size: int = Field(ge=1)
    max_size: int = Field(ge=1)
    colors: tuple[str, str, str]

    @model_validator(mode="after")
    def _validate_size_range(self) -> "PhenomenonStyleSection":
        if self.min_size >= self.max_size:
            raise ValueError("min_size must be smaller than max_size")
        return self


class MapAreaSection(BaseModel):
    """Metadata and geographic settings for one area map.

    Attributes:
        page_path: Streamlit page file, relative to the project root.
        nav_label: Short label used in the sidebar and welcome card.
        title: Full dashboard title used in the page header.
        locations_title: Heading shown above the map filter controls.
        icon: Emoji shared by the card, page, sidebar and browser tab.
        scope: Plotly geo scope.
        projection: Plotly geo projection type.
        region_field: Column used for the top-region summary card.
        region_label: Label for the top-region card row.
        fallback_region: Region label used when the configured column is empty.
        location_phrase: Natural-language place phrase used in the description.
        lon_range: Optional Plotly longitude axis range.
        lat_range: Optional Plotly latitude axis range.
        wrap_longitude: Whether negative longitudes should be shifted by 360°.
        rotation: Optional ``(longitude, latitude)`` projection centre.
        country_codes: ISO 3166-1 alpha-2 codes of the countries/territories
            drawn as this map's basemap; empty shows the full world.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    page_path: str
    nav_label: str
    title: str
    locations_title: str
    icon: str
    scope: str
    projection: str
    region_field: RegionField
    region_label: str
    fallback_region: str
    location_phrase: str
    lon_range: tuple[float, float] | None = None
    lat_range: tuple[float, float] | None = None
    wrap_longitude: bool = False
    rotation: tuple[float, float] | None = None
    country_codes: tuple[str, ...] = ()

    @field_validator("country_codes")
    @classmethod
    def _validate_country_codes(cls, codes: tuple[str, ...]) -> tuple[str, ...]:
        if not codes:
            return codes
        if len(set(codes)) != len(codes):
            raise ValueError("country_codes must be unique")
        if list(codes) != sorted(codes):
            raise ValueError("country_codes must be sorted")
        if any(len(code) != 2 or not code.isascii() or not code.isalpha() or not code.isupper() for code in codes):
            raise ValueError("country_codes must be two-letter upper-case ISO 3166-1 alpha-2 codes")
        return codes


class MapsSection(BaseModel):
    """Map rendering settings, phenomenon styles and per-area map configs.

    Attributes:
        resolution: Topojson resolution for regional country basemaps.
        world_resolution: Topojson resolution for the full-world maps.
        height: Plotly figure height in pixels.
        margin: Figure margin in pixels.
        land_color: Country fill colour.
        ocean_color: Ocean/background colour.
        country_line_color: Country/coastline border colour.
        subunit_color: Subnational border colour used by the full basemap.
        frame_color: Outer map frame colour.
        frame_width: Outer map frame line width.
        frame_inset: Outer map frame position inset from the figure edge.
        font_family: Figure font family.
        font_size: Figure font size.
        font_color: Figure text colour.
        hover_bgcolor: Hover label background colour.
        hover_border_color: Hover label border colour.
        modebar_bgcolor: Plotly modebar background colour.
        modebar_color: Plotly modebar icon colour.
        modebar_active_color: Plotly active modebar icon colour.
        default_start_date: Default start date of the map event date-range
            control (clamped to the area view's available date bounds).
        phenomenon_order: Canonical phenomenon ordering.
        phenomena: Per-phenomenon display styles.
        default_style: Fallback phenomenon display style.
        field_labels: Human labels for secondary metric keys.
        place_abbreviations: Abbreviation replacements in event titles/places.
        areas: Area map configurations keyed by area key.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    resolution: int = Field(default=50, ge=1)
    world_resolution: int = Field(default=110, ge=1)
    height: int = Field(default=680, gt=0)
    margin: int = Field(default=10, ge=0)
    land_color: str = "#1e293b"
    ocean_color: str = "#0f172a"
    country_line_color: str = "#475569"
    subunit_color: str = "#334155"
    frame_color: str = "#64748b"
    frame_width: float = Field(default=1.5, gt=0)
    frame_inset: float = Field(default=0.002, ge=0, lt=0.5)
    font_family: str = "sans serif"
    font_size: int = Field(default=13, gt=0)
    font_color: str = "#e2e8f0"
    hover_bgcolor: str = "#1e293b"
    hover_border_color: str = "#334155"
    modebar_bgcolor: str = "rgba(0,0,0,0)"
    modebar_color: str = "#94a3b8"
    modebar_active_color: str = "#2dd4bf"
    default_start_date: dt.date = dt.date(2026, 9, 1)
    phenomenon_order: tuple[str, ...] = ()
    phenomena: dict[str, PhenomenonStyleSection] = Field(default_factory=dict)
    default_style: PhenomenonStyleSection = PhenomenonStyleSection(
        emoji="📍",
        metric_name="metric",
        metric_unit="",
        min_size=8,
        max_size=18,
        colors=("#cbd5e1", "#94a3b8", "#475569"),
    )
    field_labels: dict[str, str] = Field(default_factory=dict)
    place_abbreviations: dict[str, str] = Field(default_factory=dict)
    areas: dict[str, MapAreaSection] = Field(default_factory=dict)
