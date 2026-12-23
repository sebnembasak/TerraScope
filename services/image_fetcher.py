"""Rendering of Sentinel-2 visualisation evalscripts as PNG images."""

from datetime import date

from analyses.charts import raster_image
from core.area import AreaLike
from services.base_service import BaseAnalysisService
from utils.errors import NoDataError


class ImageFetcher(BaseAnalysisService):
    def fetch_image(self, area: AreaLike, start: date, end: date, mode: str) -> str:
        """Render ``mode`` over the area as a base64 PNG."""
        image = self._imagery.fetch_image(area, start, end, mode)
        if image.size == 0:
            raise NoDataError("Belirtilen bölge ve tarih için uydu görüntüsü bulunamadı.")
        return raster_image(image, mode)
