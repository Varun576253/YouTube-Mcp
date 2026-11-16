"""Versioned analysis output shapes published through the official MCP SDK."""

from typing import Any, Literal, NotRequired

from typing_extensions import TypedDict

SCHEMA_VERSION = "1.1"


class ChannelCount(TypedDict):
    channel_id: str
    channel_title: str
    video_count: int
