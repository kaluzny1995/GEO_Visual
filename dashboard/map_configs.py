"""Area configurations for the natural-phenomenon map dashboards.

The metadata, projections, viewports and country basemap sets live in the
``maps.areas`` block of ``config.json`` (see :class:`model.config.maps_config.MapsSection`);
this module turns them into the immutable :class:`MapConfig` objects pages use.
"""

from dataclasses import dataclass
from typing import Final, Literal

from model.config.app_config import AppConfig

RegionField = Literal["country_code", "state_province", "place_location"]


@dataclass(frozen=True)
class MapConfig:
    """Metadata and geographic settings for one area map.

    Attributes:
        key: Area key used in the view name and SQL template.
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

    key: str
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

    @property
    def view_name(self) -> str:
        """The GEO view queried by this map."""
        return f"geo.phenomenons_{self.key}_vw"

    @property
    def description(self) -> str:
        """Welcome-card and page description."""
        return (
            f"Interactive map of natural-phenomenon locations {self.location_phrase} "
            f"from `{self.view_name}`. Filter by event date range and phenomenon, "
            "review per-phenomenon summary cards, and use the emoji markers whose size "
            "shows the main metric; hover reveals the event, location, metric value, "
            "danger rating and dates."
        )


_MAPS_CONFIG = AppConfig.from_json().maps
MAP_CONFIGS: Final[tuple[MapConfig, ...]] = tuple(
    MapConfig(key=key, **area.model_dump()) for key, area in _MAPS_CONFIG.areas.items()
)
MAP_CONFIGS_BY_KEY: Final[dict[str, MapConfig]] = {config.key: config for config in MAP_CONFIGS}
