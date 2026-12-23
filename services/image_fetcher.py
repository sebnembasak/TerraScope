"""Rendering of Sentinel-2 visualisation evalscripts as PNG images."""

from analyses.charts import raster_image
from core.area import AreaLike
from core.sentinel_client import fetch_data
from utils.errors import NoDataError


class ImageFetcher:
    def fetch_image(self, bbox_coords: AreaLike, start_date: str, end_date: str, mode: str) -> str:
        """Render ``mode`` over the area as a base64 PNG."""
        image = fetch_data(bbox_coords, start_date, end_date, mode)
        if image.size == 0:
            raise NoDataError("Belirtilen bölge ve tarih için uydu görüntüsü bulunamadı.")
        return raster_image(image, mode)
