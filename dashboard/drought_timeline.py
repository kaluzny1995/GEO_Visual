"""Drought metrics timeline dashboard configuration."""

from dashboard.metrics_timeline import load_dashboard, render_dashboard

DASHBOARD = load_dashboard("drought")

PAGE_TITLE = DASHBOARD.page_title
PAGE_ICON = DASHBOARD.page_icon


def render() -> None:
    """Render the drought metrics timeline page."""
    render_dashboard(DASHBOARD)
