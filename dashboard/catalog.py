"""Dashboard metadata shared by the welcome page and the sidebar."""

from dataclasses import dataclass
from typing import Final

from dashboard.map_configs import MAP_CONFIGS
from model.config.app_config import AppConfig


@dataclass(frozen=True)
class DashboardCard:
    """One dashboard entry shown on the welcome page and in the sidebar.

    Attributes:
        page_path: Streamlit page file, relative to the project root.
        nav_label: Short label used in the sidebar.
        title: Full dashboard title used on the welcome card.
        icon: Emoji shared by the card, page and sidebar.
        description: Short welcome-page description.
    """

    page_path: str
    nav_label: str
    title: str
    icon: str
    description: str


_DASHBOARDS_CONFIG = AppConfig.from_json().timeline.dashboards

DASHBOARDS: Final[tuple[DashboardCard, ...]] = tuple(
    DashboardCard(
        page_path=section.page_path,
        nav_label=section.nav_label,
        title=section.page_title,
        icon=section.page_icon,
        description=section.card_description,
    )
    for section in _DASHBOARDS_CONFIG.values()
)

MAPS: Final[tuple[DashboardCard, ...]] = tuple(
    DashboardCard(
        page_path=config.page_path,
        nav_label=config.nav_label,
        title=config.title,
        icon=config.icon,
        description=config.description,
    )
    for config in MAP_CONFIGS
)
