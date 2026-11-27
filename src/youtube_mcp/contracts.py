"""Versioned analysis output shapes published through the official MCP SDK."""

from typing import Any, Literal, NotRequired

from typing_extensions import TypedDict

SCHEMA_VERSION = "1.1"


class ChannelCount(TypedDict):
    channel_id: str
    channel_title: str
    video_count: int


class PeriodComparison(TypedDict):
    status: Literal["available", "insufficient_history"]
    unknown_dates: int
    top_channels: list[list[ChannelCount]]
    before: NotRequired[int]
    on_or_after: NotRequired[int]
    intervals: NotRequired[list[dict[str, str]]]
    boundaries: NotRequired[str]
    counts: NotRequired[list[int]]
    absolute_change: NotRequired[int]
    percentage_change: NotRequired[float | None]
    top_categories: NotRequired[list[list[tuple[str, int]]]]
    coverage_warning: NotRequired[str]


class LibraryAnalysis(TypedDict):
    sample_size: int
    sources: list[str]
    provenance: dict[str, list[str]]
    coverage: str
    bounded_sample: bool
    source_coverage: dict[str, dict[str, Any]]
    subscription_channel_count: int | None
    top_channels: list[ChannelCount]
    top_categories: list[tuple[str, int]]
    mean_duration_seconds: float | None
    median_duration_seconds: float | int | None
    known_duration_count: int
    duration_bins: dict[str, int]
    unknown_duration_count_in_accepted_sample: int
    excluded_unavailable_or_unknown_duration_count: int | None
    sample_semantics: str
    timestamp_basis: str
    trends: dict[str, Any]
    period_comparison: NotRequired[PeriodComparison]


class AnalysisResponse(TypedDict):
    schema_version: Literal["1.1"]
    request_id: str
    status: Literal["ok", "partial"]
    data: LibraryAnalysis
    warnings: list[str]
    provenance: dict[str, Any]
    quota: dict[str, Any]
