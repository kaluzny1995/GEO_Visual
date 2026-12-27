"""Area configurations for the natural-phenomenon map dashboards."""

from dataclasses import dataclass
from typing import Final, Literal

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
            drawn as this map's basemap; empty shows the full world (the
            international-waters map). A non-empty basemap renders only these
            countries, so neighbouring land does not leak into the region frame.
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


#: Country/territory sets matching the regional GEO_ETL views. Keeping them
#: here drives both the country basemap and the map viewport, so every country
#: in a region (including territories and countries with no rows yet) has its
#: complete borders inside the frame and neighbours from outside the region do
#: not leak into the left/right edges.
CS_AMER_COUNTRY_CODES: Final[tuple[str, ...]] = (
    "AG",
    "AI",
    "AR",
    "AW",
    "BB",
    "BL",
    "BM",
    "BO",
    "BQ",
    "BR",
    "BS",
    "BV",
    "BZ",
    "CL",
    "CO",
    "CR",
    "CU",
    "CW",
    "DM",
    "DO",
    "EC",
    "FK",
    "GD",
    "GF",
    "GL",
    "GP",
    "GS",
    "GT",
    "GY",
    "HN",
    "HT",
    "JM",
    "KN",
    "KY",
    "LC",
    "MF",
    "MQ",
    "MS",
    "MX",
    "NI",
    "PA",
    "PE",
    "PM",
    "PR",
    "PY",
    "SR",
    "SV",
    "SX",
    "TC",
    "TT",
    "UY",
    "VC",
    "VE",
    "VG",
    "VI",
)
EUROPE_COUNTRY_CODES: Final[tuple[str, ...]] = (
    "AD",
    "AL",
    "AT",
    "AX",
    "BA",
    "BE",
    "BG",
    "BY",
    "CH",
    "CZ",
    "DE",
    "DK",
    "EE",
    "ES",
    "FI",
    "FO",
    "FR",
    "GB",
    "GG",
    "GI",
    "GR",
    "HR",
    "HU",
    "IE",
    "IM",
    "IS",
    "IT",
    "JE",
    "LI",
    "LT",
    "LU",
    "LV",
    "MC",
    "MD",
    "ME",
    "MK",
    "MT",
    "NL",
    "NO",
    "PL",
    "PT",
    "RO",
    "RS",
    "SE",
    "SI",
    "SJ",
    "SK",
    "SM",
    "UA",
    "VA",
    "XK",
)
ASIA_COUNTRY_CODES: Final[tuple[str, ...]] = (
    "AE",
    "AF",
    "AM",
    "AZ",
    "BD",
    "BH",
    "BN",
    "BT",
    "CN",
    "CY",
    "GE",
    "HK",
    "ID",
    "IL",
    "IN",
    "IQ",
    "IR",
    "JO",
    "JP",
    "KG",
    "KH",
    "KP",
    "KR",
    "KW",
    "KZ",
    "LA",
    "LB",
    "LK",
    "MM",
    "MN",
    "MO",
    "MV",
    "MY",
    "NP",
    "OM",
    "PH",
    "PK",
    "PS",
    "QA",
    "SA",
    "SG",
    "SY",
    "TH",
    "TJ",
    "TL",
    "TM",
    "TR",
    "TW",
    "UZ",
    "VN",
    "YE",
)
AFRICA_COUNTRY_CODES: Final[tuple[str, ...]] = (
    "AO",
    "BF",
    "BI",
    "BJ",
    "BW",
    "CD",
    "CF",
    "CG",
    "CI",
    "CM",
    "CV",
    "DJ",
    "DZ",
    "EG",
    "EH",
    "ER",
    "ET",
    "GA",
    "GH",
    "GM",
    "GN",
    "GQ",
    "GW",
    "IO",
    "KE",
    "KM",
    "LR",
    "LS",
    "LY",
    "MA",
    "MG",
    "ML",
    "MR",
    "MU",
    "MW",
    "MZ",
    "NA",
    "NE",
    "NG",
    "RE",
    "RW",
    "SC",
    "SD",
    "SH",
    "SL",
    "SN",
    "SO",
    "SS",
    "ST",
    "SZ",
    "TD",
    "TF",
    "TG",
    "TN",
    "TZ",
    "UG",
    "YT",
    "ZA",
    "ZM",
    "ZW",
)
AUS_OC_COUNTRY_CODES: Final[tuple[str, ...]] = (
    "AS",
    "AU",
    "CC",
    "CK",
    "CX",
    "FJ",
    "FM",
    "GU",
    "HM",
    "KI",
    "MH",
    "MP",
    "NC",
    "NF",
    "NR",
    "NU",
    "NZ",
    "PF",
    "PG",
    "PN",
    "PW",
    "SB",
    "TK",
    "TO",
    "TV",
    "UM",
    "VU",
    "WF",
    "WS",
)


MAP_CONFIGS: Final[tuple[MapConfig, ...]] = (
    MapConfig(
        key="us",
        page_path="pages/9_United_States_Map.py",
        nav_label="United States",
        title="United States phenomenon map",
        locations_title="Phenomenon locations for United States",
        icon="🇺🇸",
        scope="usa",
        projection="albers usa",
        region_field="state_province",
        region_label="Top state",
        fallback_region="United States",
        location_phrase="across the United States",
    ),
    MapConfig(
        key="ca",
        page_path="pages/10_Canada_Map.py",
        nav_label="Canada",
        title="Canada phenomenon map",
        locations_title="Phenomenon locations for Canada",
        icon="🇨🇦",
        scope="world",
        projection="natural earth",
        region_field="state_province",
        region_label="Top province",
        fallback_region="Canada",
        location_phrase="across Canada",
        lon_range=(-143.0, -50.0),
        lat_range=(26.0, 89.0),
        country_codes=("CA",),
    ),
    MapConfig(
        key="cs_amer",
        page_path="pages/11_Central_South_America_Map.py",
        nav_label="Central & South America",
        title="Central & South America phenomenon map",
        locations_title="Phenomenon locations for Central & South America",
        icon="🌎",
        scope="world",
        projection="natural earth",
        region_field="country_code",
        region_label="Top country",
        fallback_region="Central & South America",
        location_phrase="across Central & South America",
        lon_range=(-168.0, 54.0),
        lat_range=(-63.0, 87.0),
        country_codes=CS_AMER_COUNTRY_CODES,
    ),
    MapConfig(
        key="europe",
        page_path="pages/12_Europe_Map.py",
        nav_label="Europe",
        title="Europe phenomenon map",
        locations_title="Phenomenon locations for Europe",
        icon="🇪🇺",
        scope="world",
        projection="natural earth",
        region_field="country_code",
        region_label="Top country",
        fallback_region="Europe",
        location_phrase="across Europe",
        lon_range=(-39.0, 48.0),
        lat_range=(25.0, 83.5),
        country_codes=EUROPE_COUNTRY_CODES,
    ),
    MapConfig(
        key="africa",
        page_path="pages/13_Africa_Map.py",
        nav_label="Africa",
        title="Africa phenomenon map",
        locations_title="Phenomenon locations for Africa",
        icon="🌍",
        scope="world",
        projection="natural earth",
        region_field="country_code",
        region_label="Top country",
        fallback_region="Africa",
        location_phrase="across Africa",
        lon_range=(-43.0, 95.0),
        lat_range=(-53.0, 40.5),
        country_codes=AFRICA_COUNTRY_CODES,
    ),
    MapConfig(
        key="asia",
        page_path="pages/14_Asia_Map.py",
        nav_label="Asia",
        title="Asia phenomenon map",
        locations_title="Phenomenon locations for Asia",
        icon="🌏",
        scope="world",
        projection="natural earth",
        region_field="country_code",
        region_label="Top country",
        fallback_region="Asia",
        location_phrase="across Asia",
        lon_range=(23.0, 149.0),
        lat_range=(-20.5, 64.5),
        country_codes=ASIA_COUNTRY_CODES,
    ),
    MapConfig(
        key="aus_oc",
        page_path="pages/15_Australia_Oceania_Map.py",
        nav_label="Australia & Oceania",
        title="Australia & Oceania phenomenon map",
        locations_title="Phenomenon locations for Australia & Oceania",
        icon="🇦🇺",
        scope="world",
        projection="equirectangular",
        region_field="country_code",
        region_label="Top country",
        fallback_region="Australia & Oceania",
        location_phrase="across Australia & Oceania",
        lon_range=(70.0, 235.0),
        lat_range=(-72.5, 39.0),
        wrap_longitude=True,
        country_codes=AUS_OC_COUNTRY_CODES,
    ),
    MapConfig(
        key="ru",
        page_path="pages/16_Russia_Map.py",
        nav_label="Russia",
        title="Russia phenomenon map",
        locations_title="Phenomenon locations for Russia",
        icon="🇷🇺",
        scope="world",
        projection="orthographic",
        region_field="state_province",
        region_label="Top region",
        fallback_region="Russia",
        location_phrase="across Russia",
        rotation=(100.0, 60.0),
        country_codes=("RU",),
    ),
    MapConfig(
        key="waters",
        page_path="pages/17_International_Waters_Map.py",
        nav_label="International waters",
        title="International waters phenomenon map",
        locations_title="Phenomenon locations in international waters",
        icon="🌊",
        scope="world",
        projection="natural earth",
        region_field="place_location",
        region_label="Top area",
        fallback_region="International waters",
        location_phrase="in international waters",
    ),
)

MAP_CONFIGS_BY_KEY: Final[dict[str, MapConfig]] = {config.key: config for config in MAP_CONFIGS}
