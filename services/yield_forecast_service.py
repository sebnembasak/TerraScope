"""Yield gap estimation against the historical NDVI maximum."""

from datetime import date

import numpy as np

from analyses.plot_utils import save_heatmap_base64
from analyses.time_windows import lookback_window
from config.thresholds import (
    YIELD_GAP_MILD_PERCENT,
    YIELD_GAP_MODERATE_PERCENT,
    YIELD_GAP_SMALL_PERCENT,
    YIELD_NDVI_RANGE,
)
from core.sentinel_client import IndexQuery
from services.base_service import BaseAnalysisService
from services.coverage import require_mostly_clear
from utils.errors import NoDataError


def _mask_non_vegetation(ndvi: np.ndarray) -> np.ndarray:
    """Mask water, bare soil and saturated pixels."""
    if ndvi.size == 0:
        return np.full((1, 1), np.nan, dtype=np.float32)
    ndvi = ndvi.astype(np.float32)
    lowest, highest = YIELD_NDVI_RANGE
    ndvi[(ndvi < lowest) | (ndvi > highest)] = np.nan
    return ndvi


class YieldForecastService(BaseAnalysisService):
    def analyze_yield_gap(self, bbox, current_date, historical_start_date, historical_end_date):
        """Compare current NDVI with the historical per-pixel maximum to estimate a yield gap.

        Current NDVI is the latest clear observation in the window ending on ``current_date``;
        the reference is the maximum clear NDVI over the historical period.

        Raises:
            NoDataError: If most of the area is not clear in both periods or nothing in it is
                vegetated.
        """
        current_start, current_end = lookback_window(date.fromisoformat(current_date))
        current_ndvi, max_ndvi = self.fetch_indices(
            bbox,
            [
                IndexQuery(current_start.isoformat(), current_end.isoformat(), "ndvi"),
                IndexQuery(historical_start_date, historical_end_date, "max_ndvi"),
            ],
        )

        if current_ndvi.ndim != 2 or max_ndvi.ndim != 2:
            raise ValueError(
                "Beklenen 2D NDVI haritaları, ancak şekiller: "
                f"{current_ndvi.shape} ve {max_ndvi.shape}"
            )

        require_mostly_clear(current_ndvi + max_ndvi, bbox)
        current_ndvi = _mask_non_vegetation(current_ndvi)
        max_ndvi = _mask_non_vegetation(max_ndvi)
        if not np.isfinite(current_ndvi + max_ndvi).any():
            raise NoDataError(
                "Seçilen alanda bitki örtüsü tespit edilemedi. Lütfen tarım arazisi seçin."
            )

        yield_gap_map, mean_gap_percent = self._calculate_yield_gap(current_ndvi, max_ndvi)

        heatmap_b64 = save_heatmap_base64(
            yield_gap_map,
            title="Potansiyel Verim Açığı Haritası (Max NDVI'a Göre)",
            cmap="RdYlGn_r",
        )

        return {
            "mean_yield_gap_percent": float(round(mean_gap_percent, 2)),
            "yield_gap_heatmap": heatmap_b64,
            "commentary": self._generate_commentary(mean_gap_percent),
        }

    def _calculate_yield_gap(self, current_ndvi: np.ndarray, max_ndvi: np.ndarray):
        """Return the per-pixel gap to the maximum in percent and its mean."""
        valid = (~np.isnan(current_ndvi)) & (~np.isnan(max_ndvi))
        cur = current_ndvi[valid]
        maxv = np.maximum(max_ndvi[valid], cur)  # The current value can exceed the reference.
        denom = np.maximum(maxv, 0.001)
        gap = np.clip((maxv - cur) / denom * 100, 0, 100)

        full_map = np.full(current_ndvi.shape, np.nan)
        full_map[valid] = gap
        return full_map, float(np.nanmean(gap))

    def _generate_commentary(self, mean_gap_percent: float) -> str:
        c = (
            "Verim Açığı Tahmini Raporu\n\n"
            f"Ortalama Potansiyel Verim Açığı: %{mean_gap_percent:.2f}\n\n"
        )
        if mean_gap_percent < YIELD_GAP_SMALL_PERCENT:
            c += "Mükemmel: Araziniz geçmişteki en iyi performansına çok yakın."
        elif mean_gap_percent < YIELD_GAP_MILD_PERCENT:
            c += "Hafif açık: Sulama ve gübreleme optimizasyonu önerilir."
        elif mean_gap_percent < YIELD_GAP_MODERATE_PERCENT:
            c += "Orta düzey açık: Bitkiler stres altında olabilir. Alan bazlı müdahale önerilir."
        else:
            c += "Yüksek açık: Kritik düzeyde verim kaybı. Acil müdahale gerekebilir."
        c += "\n\n---\nBu analiz, NDVI geçmiş maksimum değerine göre normalize edilmiştir."
        return c
