"""
core/sentinel_client.py

İki ayrı veri yolunu tek çatı altında birleştirir:
  fetch()      → 512×512, evalscript bazlı (eski fetch_data)
  fetch_cube() → native 10m, SCL maskeli çok bantlı küp (eski SentinelMultiSpectralEngine)
"""

from __future__ import annotations

import datetime
from collections.abc import Sequence

import numpy as np
from sentinelhub import (
    CRS,
    BBox,
    DataCollection,
    MimeType,
    MosaickingOrder,
    SentinelHubRequest,
    bbox_to_dimensions,
)

from analyses.evalscript_utils import get_evalscript
from sentinel_hub_config import get_sentinel_hub_config
from utils.normalizer import normalize

BBoxCoords = Sequence[float]

# SCL piksel sınıfları: 3=bulut gölgesi, 8-11=düşük/orta/yüksek bulut, kar
_CLOUD_SCL_CLASSES = {3, 8, 9, 10, 11}

# NDRE için B8A (865nm dar NIR) kullanılıyor — B08 (842nm geniş NIR) değil.
_CUBE_EVALSCRIPT = """
//VERSION=3
function setup() {
  return {
    input: ["B04", "B05", "B8A", "B11", "SCL"],
    output: { bands: 6, sampleType: "FLOAT32" }
  };
}
function evaluatePixel(sample) {
  if ([3, 8, 9, 10, 11].includes(sample.SCL)) {
    return [NaN, NaN, NaN, NaN, NaN, NaN];
  }
  let ndvi = (sample.B8A - sample.B04) / (sample.B8A + sample.B04);
  let ndre = (sample.B8A - sample.B05) / (sample.B8A + sample.B05);
  let ndmi = (sample.B8A - sample.B11) / (sample.B8A + sample.B11);
  let ccci = (ndvi > 0.1) ? (ndre / ndvi) : 0;
  return [ndvi, ndre, ndmi, ccci, sample.B8A, sample.B04];
}
"""


def _as_bbox_tuple(coords: BBoxCoords) -> tuple[float, float, float, float]:
    min_lon, min_lat, max_lon, max_lat = (float(value) for value in coords)
    return min_lon, min_lat, max_lon, max_lat


class SentinelClient:
    """Sentinel Hub veri çekme istemcisi.

    Tek seferlik config yüklemesiyle iki farklı istek türünü destekler.
    """

    def __init__(self) -> None:
        self._config = get_sentinel_hub_config()

    def fetch(
        self,
        bbox_coords: BBoxCoords,
        start_date: str,
        end_date: str,
        mode: str,
        size: tuple[int, int] = (512, 512),
    ) -> np.ndarray:
        """Evalscript bazlı tek görüntü çeker.

        Args:
            bbox_coords: (lon_min, lat_min, lon_max, lat_max)
            start_date:  'YYYY-MM-DD'
            end_date:    'YYYY-MM-DD'
            mode:        evalscript_utils'deki mod adı ('ndvi', 'nbr', …)
            size:        çıktı piksel boyutu (genişlik, yükseklik)

        Returns:
            numpy array (H, W) veya (H, W, C)
        """
        bbox = BBox(bbox=_as_bbox_tuple(bbox_coords), crs=CRS.WGS84)
        request = SentinelHubRequest(
            evalscript=get_evalscript(mode),
            input_data=[
                SentinelHubRequest.input_data(
                    data_collection=DataCollection.SENTINEL2_L2A,
                    time_interval=(start_date, end_date),
                )
            ],
            responses=[SentinelHubRequest.output_response("default", MimeType.TIFF)],
            bbox=bbox,
            size=size,
            config=self._config,
        )
        data = request.get_data()
        return data[0] if data else np.array([])

    def fetch_cube(
        self,
        bbox_coords: BBoxCoords,
        target_date: str,
        lookback_days: int = 20,
    ) -> dict | None:
        """SCL maskeli çok bantlı küp çeker.

        target_date'ten geriye lookback_days kadar gidilerek en güncel
        bulutsuz görüntü seçilir (mostRecent mosaicking).

        Returns:
            {ndvi, ndre, ndmi, ccci, nir, red} dict'i veya None (veri yoksa)
        """
        bbox = BBox(bbox=_as_bbox_tuple(bbox_coords), crs=CRS.WGS84)
        size = bbox_to_dimensions(bbox, resolution=10)

        date_obj = datetime.datetime.strptime(target_date, "%Y-%m-%d")
        start_date = (date_obj - datetime.timedelta(days=lookback_days)).strftime("%Y-%m-%d")

        request = SentinelHubRequest(
            evalscript=_CUBE_EVALSCRIPT,
            input_data=[
                SentinelHubRequest.input_data(
                    data_collection=DataCollection.SENTINEL2_L2A,
                    time_interval=(start_date, target_date),
                    mosaicking_order=MosaickingOrder.MOST_RECENT,
                )
            ],
            responses=[SentinelHubRequest.output_response("default", MimeType.TIFF)],
            bbox=bbox,
            size=size,
            config=self._config,
        )

        data = request.get_data()
        if not data:
            return None

        img = data[0]
        if np.all(np.isnan(img[..., 0])):
            return None

        return {
            "ndvi": img[..., 0],
            "ndre": img[..., 1],
            "ndmi": img[..., 2],
            "ccci": img[..., 3],
            "nir": img[..., 4],
            "red": img[..., 5],
        }


# Servisler için modül seviyesi yardımcı — eski fetch_data ile aynı imza
_default_client: SentinelClient | None = None


def fetch_data(
    bbox_coords: BBoxCoords,
    start_date: str,
    end_date: str,
    mode: str,
) -> np.ndarray:
    """analyses.analysis_functions.fetch_data ile birebir uyumlu sarmalayıcı.

    Lazy singleton pattern: config yalnızca ilk çağrıda yüklenir.
    """
    global _default_client
    if _default_client is None:
        _default_client = SentinelClient()
    return _default_client.fetch(bbox_coords, start_date, end_date, mode)


def fetch_index(
    bbox_coords: BBoxCoords,
    start_date: str,
    end_date: str,
    index: str,
) -> np.ndarray:
    """Sentinel Hub'dan tek indeks çeker, normalize eder ve 2D array döner.

    Servislerde tekrar eden:
        raw    = fetch_data(bbox, start, end, index)
        data   = normalize(raw, index)
        data2d = data[..., 0] if data.ndim == 3 else data
    şablonunu tek çağrıya indirger.
    """
    raw = fetch_data(bbox_coords, start_date, end_date, index)
    if isinstance(raw, np.ndarray) and raw.size == 0:
        return raw
    data = normalize(raw, index)
    return data[..., 0] if data.ndim == 3 else data
