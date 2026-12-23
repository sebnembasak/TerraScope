"""Rendering of Sentinel-2 visualisation evalscripts as PNG images."""

import base64
from io import BytesIO

import matplotlib.pyplot as plt
import numpy as np

from core.sentinel_client import fetch_data
from utils.errors import NoDataError


class ImageFetcher:
    def fetch_image(self, bbox_coords, start_date, end_date, mode):
        """Render ``mode`` over the area as a base64 PNG."""
        image = fetch_data(bbox_coords, start_date, end_date, mode)
        if image.size == 0:
            raise NoDataError("Belirtilen bölge ve tarih için uydu görüntüsü bulunamadı.")

        buffered = BytesIO()
        # An unmasked NaN would spoil colour scaling and blank out the whole image.
        plt.imsave(
            buffered, np.ma.masked_invalid(image) if image.ndim == 2 else image, format="png"
        )
        return base64.b64encode(buffered.getvalue()).decode()
