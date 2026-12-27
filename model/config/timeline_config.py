"""Metrics timeline rendering configuration (``config.json`` → ``timeline``)."""

from pydantic import BaseModel, ConfigDict, Field


class AggregationSection(BaseModel):
    """One chartable statistic of a timeline metric.

    Attributes:
        label: Human-readable statistic name.
        column: Aggregated column in the timeline SQL.
        value_format: Plotly d3 format for hover values.
        description: One-line explanation shown under the filters.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    label: str
    column: str
    value_format: str
    description: str


class TimelineDashboardSection(BaseModel):
    """Page, sidebar and welcome-card metadata for one timeline dashboard.

    Attributes:
        page_path: Streamlit page file, relative to the project root.
        nav_label: Short label used in the sidebar.
        page_title: Full dashboard title used in the page header and card.
        page_icon: Emoji shared by the card, page, sidebar and browser tab.
        description: Noun phrase used in page copy and messages, e.g.
            ``"avalanche metrics"``.
        card_description: Welcome-card description shown on the overview page.
        note_metric: Metric that must be present before ``note`` is shown.
        note: Optional caption explaining an encoded metric state.
        hidden_metrics: ``(metric_name, metric_unit)`` pairs to omit from the
            charts, KPIs and data table because they are too sparse to chart.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    page_path: str
    nav_label: str
    page_title: str
    page_icon: str
    description: str
    card_description: str
    note_metric: str | None = None
    note: str | None = None
    hidden_metrics: tuple[tuple[str, str | None], ...] = ()


class TimelineSection(BaseModel):
    """Timeline palette, metric labels, statistics and dashboard metadata.

    Attributes:
        palette: Colour cycle for metric series.
        predicted_color: Colour of ML-predicted values and segments.
        metric_name_overrides: Display names for abbreviations not title-cased.
        aggregations: Ordered statistic definitions keyed by aggregation key.
        dashboards: Dashboard metadata keyed by dashboard key (also the view
            category, e.g. ``"avalanche"`` for ``geo.metrics_avalanche_vw``).
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    palette: tuple[str, ...] = ("#2dd4bf", "#fbbf24", "#60a5fa", "#fb7185", "#a78bfa", "#38bdf8")
    predicted_color: str = "#f472b6"
    metric_name_overrides: dict[str, str] = Field(default_factory=dict)
    aggregations: dict[str, AggregationSection] = Field(default_factory=dict)
    dashboards: dict[str, TimelineDashboardSection] = Field(default_factory=dict)
