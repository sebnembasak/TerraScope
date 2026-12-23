"""Result type shared by analysis services."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class AnalysisResult[StatsT]:
    """Outcome of an analysis, free of any presentation markup.

    Attributes:
        stats: Service-specific dataclass holding the numeric results.
        charts: Base64-encoded PNG images keyed by the name the report template uses.
    """

    stats: StatsT
    charts: Mapping[str, str]


@dataclass(frozen=True)
class CommentedResult[StatsT](AnalysisResult[StatsT]):
    """Outcome of an analysis that is explained in plain text instead of a report template.

    Attributes:
        commentary: Multi-line Turkish summary of the statistics.
    """

    commentary: str
