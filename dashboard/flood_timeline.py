"""Flood metrics timeline dashboard configuration."""

from dashboard.metrics_timeline import load_dashboard, render_dashboard

DASHBOARD = load_dashboard("flood")

PAGE_TITLE = DASHBOARD.page_title
PAGE_ICON = DASHBOARD.page_icon


def render() -> None:
    """Render the flood metrics timeline page."""
    render_dashboard(DASHBOARD)
