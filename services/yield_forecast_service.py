"""Yield gap estimation against the historical NDVI maximum."""

from __future__ import annotations

from dataclasses import dataclass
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
from core.area import AreaLike
from core.sentinel_client import IndexQuery
from services.base_service import BaseAnalysisService
from services.coverage import require_mostly_clear
from services.notices import APPROXIMATE_NOTICE
from services.results import CommentedResult
from utils.errors import NoDataError


@dataclass(frozen=True)
class YieldGapStats:
    """Mean NDVI gap to the historical maximum and its short label."""

    mean_yield_gap_percent: float
    gap_label: str


def _mask_non_vegetation(ndvi: np.ndarray) -> np.ndarray:
    """Mask water, bare soil and saturated pixels."""
    if ndvi.size == 0:
        return np.full((1, 1), np.nan, dtype=np.float32)
    ndvi = ndvi.astype(np.float32)
    lowest, highest = YIELD_NDVI_RANGE
    ndvi[(ndvi < lowest) | (ndvi > highest)] = np.nan
    return ndvi


def _describe_gap(mean_gap_percent: float) -> tuple[str, str]:
    """Return a short label for the gap and a sentence that interprets it."""
    if mean_gap_percent < YIELD_GAP_SMALL_PERCENT:
        return "Düşük açık", "Düşük açık: Bitki örtüsü geçmişteki en yüksek düzeyine çok yakın."
    if mean_gap_percent < YIELD_GAP_MILD_PERCENT:
        return (
            "Hafif açık",
            "Hafif açık: Bitki örtüsü geçmişteki en yüksek düzeyinin biraz altında.",
        )
    if mean_gap_percent < YIELD_GAP_MODERATE_PERCENT:
        return (
            "Orta düzey açık",
            "Orta düzey açık: Bitkiler stres altında olabilir. Haritada açığın yüksek olduğu "
            "yerleri sahada kontrol edin.",
        )
    return (
        "Yüksek açık",
        "Yüksek açık: Bitki örtüsü geçmişteki en yüksek düzeyinin belirgin altında. Hasat veya "
        "olgunlaşma dönemi değilse sahada kontrol edin.",
    )


class YieldForecastService(BaseAnalysisService):
    def analyze_yield_gap(
        self,
        bbox: AreaLike,
        current_date: str,
        historical_start_date: str,
        historical_end_date: str,
    ) -> CommentedResult[YieldGapStats]:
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

        return CommentedResult(
            stats=YieldGapStats(
                mean_yield_gap_percent=round(mean_gap_percent, 2),
                gap_label=_describe_gap(mean_gap_percent)[0],
            ),
            charts={
                "yield_gap_heatmap": save_heatmap_base64(
                    yield_gap_map,
                    title="Potansiyel Verim Açığı Haritası (Max NDVI'a Göre)",
                    cmap="RdYlGn_r",
                )
            },
            commentary=self._generate_commentary(mean_gap_percent),
        )

    def _calculate_yield_gap(
        self, current_ndvi: np.ndarray, max_ndvi: np.ndarray
    ) -> tuple[np.ndarray, float]:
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
        return "\n".join(
            [
                "Verim Açığı Tahmini Raporu",
                "",
                f"Ortalama Potansiyel Verim Açığı: %{mean_gap_percent:.2f}",
                "",
                _describe_gap(mean_gap_percent)[1],
                "",
                "---",
                "Açık, güncel NDVI'ın geçmişteki en yüksek NDVI'a uzaklığıdır; ölçülmüş verim "
                "kaybı değildir. Olgunlaşma ve hasat döneminde NDVI'ın düşmesi beklenir.",
                "",
                f"Not: {APPROXIMATE_NOTICE}",
            ]
        )
