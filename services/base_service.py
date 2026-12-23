"""Base class for analysis services."""

from core.imagery import ImagerySource


class BaseAnalysisService:
    """Hold the imagery source an analysis reads from."""

    def __init__(self, imagery: ImagerySource) -> None:
        self._imagery = imagery
