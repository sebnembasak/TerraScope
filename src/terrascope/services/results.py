"""Result type shared by analysis services."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from terrascope.analyses.charts import MapImage


@dataclass(frozen=True)
class AnalysisResult[StatsT]:
    """Outcome of an analysis, free of any presentation markup.

    Attributes:
        stats: Service-specific dataclass holding the numeric results.
        charts: Maps and base64-encoded PNG charts keyed by the name the page uses.
    """

    stats: StatsT
    charts: Mapping[str, str | MapImage]


@dataclass(frozen=True)
class CommentedResult[StatsT](AnalysisResult[StatsT]):
    """Outcome of an analysis that is explained in plain text instead of a report template.

    Attributes:
        commentary: Multi-line Turkish summary of the statistics.
    """

    commentary: str
