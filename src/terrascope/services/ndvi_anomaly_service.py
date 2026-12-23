"""NDVI change analysis between two periods with decline anomaly detection."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date

import numpy as np

from terrascope.analyses.anomaly_detection import (
    detect_anomalies_isoforest,
    detect_anomalies_kmeans,
    detect_anomalies_threshold,
)
from terrascope.analyses.charts import class_map, difference_map, histogram
from terrascope.config.thresholds import (
    DOMINANT_CHANGE_PERCENT,
    HIGH_RISK_ANOMALY_PERCENT,
    MEDIUM_RISK_ANOMALY_PERCENT,
)
from terrascope.core.area import AreaLike
from terrascope.core.imagery import IndexQuery
from terrascope.services.base_service import BaseAnalysisService
from terrascope.services.coverage import require_mostly_clear
from terrascope.services.notices import APPROXIMATE_NOTICE
from terrascope.services.results import CommentedResult
from terrascope.utils.errors import InvalidRequestError, NoDataError

DEFAULT_METHOD = "threshold"
DEFAULT_CONTAMINATION = 0.02

_Detector = Callable[[np.ndarray, float], np.ndarray]

_DETECTORS: dict[str, _Detector] = {
    "threshold": lambda diff, _contamination: detect_anomalies_threshold(diff),
    "kmeans": lambda diff, _contamination: detect_anomalies_kmeans(diff),
    "isoforest": lambda diff, contamination: detect_anomalies_isoforest(
        diff, contamination=contamination, direction="negative"
    ),
}


@dataclass(frozen=True)
class ChangeStats:
    """NDVI change in index units; percentages refer to the valid pixels."""

    mean_difference: float
    std_difference: float
    anomaly_ratio_percent: float
    negative_change_percent: float
    mean_negative_change: float
    positive_change_percent: float
    mean_positive_change: float
    valid_pixel_count: int


def _validate_parameters(method: str, contamination: float | None) -> float:
    if method not in _DETECTORS:
        raise InvalidRequestError(
            f"Geçersiz anomali metodu: {method!r}. Geçerli seçenekler: {', '.join(_DETECTORS)}."
        )
    if contamination is None:
        return DEFAULT_CONTAMINATION
    if not 0 < contamination <= 0.5:
        raise InvalidRequestError("Anomali hassasiyeti (0, 0.5] aralığında olmalıdır.")
    return float(contamination)


def _difference_map(earlier: np.ndarray, later: np.ndarray) -> np.ndarray:
    if earlier.size == 0 or later.size == 0:
        raise NoDataError()
    if earlier.shape != later.shape:
        raise NoDataError("İki dönemin uydu görüntüleri aynı boyutta değil; analiz yapılamadı.")

    diff = np.asarray(later, dtype=np.float64) - np.asarray(earlier, dtype=np.float64)
    diff[~np.isfinite(diff)] = np.nan
    return diff


def _mean_or_zero(values: np.ndarray) -> float:
    return float(np.mean(values)) if values.size else 0.0


def compute_change_stats(diff_map: np.ndarray, anomaly_mask: np.ndarray) -> ChangeStats:
    """Summarise a difference map; every value is finite.

    Args:
        diff_map: NDVI difference map with NaN for invalid pixels.
        anomaly_mask: Anomaly mask of the same shape.
    """
    valid = np.isfinite(diff_map)
    values = diff_map[valid]
    total = values.size
    negative = values[values < 0]
    positive = values[values > 0]

    return ChangeStats(
        mean_difference=round(float(np.mean(values)), 4),
        std_difference=round(float(np.std(values)), 4),
        anomaly_ratio_percent=round(float(np.sum(anomaly_mask[valid] == 1)) / total * 100, 2),
        negative_change_percent=round(negative.size / total * 100, 2),
        mean_negative_change=round(_mean_or_zero(negative), 4),
        positive_change_percent=round(positive.size / total * 100, 2),
        mean_positive_change=round(_mean_or_zero(positive), 4),
        valid_pixel_count=total,
    )


def generate_commentary(stats: ChangeStats, start_date: str, end_date: str) -> str:
    """Build the Turkish summary shown to the user.

    Args:
        stats: Output of :func:`compute_change_stats`.
        start_date: Start of the earlier period.
        end_date: End of the later period.

    Returns:
        Multi-line commentary text.
    """
    anomaly_ratio = stats.anomaly_ratio_percent
    negative = stats.negative_change_percent
    positive = stats.positive_change_percent
    high_risk = anomaly_ratio > HIGH_RISK_ANOMALY_PERCENT

    lines = [f"Analiz Özeti ({start_date} - {end_date})", ""]

    if high_risk:
        lines.append(
            f"YÜKSEK RİSK: Taranan alanın %{anomaly_ratio:.2f}'lik kısmında belirgin NDVI düşüşü "
            "var. Hasat veya olgunlaşma dönemi değilse bu alanları sahada kontrol edin."
        )
    elif anomaly_ratio > MEDIUM_RISK_ANOMALY_PERCENT:
        lines.append(
            f"ORTA RİSK: Alanın %{anomaly_ratio:.2f}'lik kısmında belirgin NDVI düşüşü var. "
            "Lokal sulama veya besin sorunları olabilir; izlemeye devam edin."
        )
    else:
        lines.append(
            "DÜŞÜK RİSK: Belirgin NDVI düşüşü gösteren alan oranı düşüktür. "
            "Alan genel olarak stabil görünmektedir."
        )

    lines += ["", "---", ""]

    if negative > positive and negative > DOMINANT_CHANGE_PERCENT:
        lines.append(
            f"Baskın eğilim: GERİLEME. Alanın %{negative:.2f}'sinde ortalama "
            f"{stats.mean_negative_change:.4f} NDVI düşüşü görüldü. Bu, mevsimsel olgunlaşma "
            "veya yaygın strese işaret edebilir."
        )
    elif positive > negative and positive > DOMINANT_CHANGE_PERCENT:
        lines.append(
            f"Baskın eğilim: İYİLEŞME. Alanın %{positive:.2f}'sinde ortalama "
            f"{stats.mean_positive_change:.4f} NDVI artışı görüldü. Bu, sulama veya gübreleme "
            "sonrası canlanmaya işaret edebilir."
        )
    else:
        lines.append("Dengeli değişim: İyileşme ve gerileme alanları birbirine yakın.")

    lines += ["", "---", ""]

    if high_risk:
        lines.append(
            "Öneri: Saha kontrolüne düşüş haritasında işaretlenen yerlerden başlayın; sulama, "
            "besin, hastalık ve hasat durumunu ayrı ayrı değerlendirin."
        )
    else:
        lines.append(
            "Öneri: Normal tarımsal uygulamalara devam edin ve haftalık izlemeyi sürdürün."
        )

    lines += ["", f"Not: {APPROXIMATE_NOTICE}"]
    return "\n".join(lines)


class NdviAnomalyService(BaseAnalysisService):
    def analyze(
        self,
        area: AreaLike,
        earlier_start: date,
        earlier_end: date,
        later_start: date,
        later_end: date,
        method: str = DEFAULT_METHOD,
        contamination: float | None = DEFAULT_CONTAMINATION,
    ) -> CommentedResult[ChangeStats]:
        """Compare NDVI between two periods and flag pixels with a significant decline.

        Args:
            area: Area of interest.
            earlier_start: Start of the earlier period.
            earlier_end: End of the earlier period.
            later_start: Start of the later period.
            later_end: End of the later period.
            method: ``"threshold"`` (absolute decline), ``"kmeans"`` or ``"isoforest"``.
            contamination: Expected outlier share, used only by ``"isoforest"``.

        Returns:
            Change statistics with their maps, histogram and commentary.

        Raises:
            InvalidRequestError: Unknown method or contamination outside ``(0, 0.5]``.
            NoDataError: Missing or mismatched imagery, or most of the area not clear in both
                periods.
        """
        contamination = _validate_parameters(method, contamination)

        earlier, later = self._imagery.fetch_indices(
            area,
            [
                IndexQuery(earlier_start, earlier_end, "ndvi"),
                IndexQuery(later_start, later_end, "ndvi"),
            ],
        )
        diff_map = _difference_map(earlier, later)
        require_mostly_clear(diff_map, area)

        anomaly_mask = _DETECTORS[method](diff_map, contamination)
        stats = compute_change_stats(diff_map, anomaly_mask)

        display_mask = np.where(np.isfinite(diff_map), anomaly_mask, np.nan)

        return CommentedResult(
            stats=stats,
            charts={
                "difference_heatmap": difference_map(diff_map, "NDVI Fark Haritası"),
                "anomaly_heatmap": class_map(
                    display_mask,
                    "Belirgin NDVI Düşüşü",
                    [("Belirgin düşüş yok", "#D9D9D9"), ("Belirgin düşüş", "#CB181D")],
                ),
                "diff_histogram": histogram(
                    diff_map, "NDVI Fark Dağılımı", "NDVI Fark Değeri", mark_mean=True
                ),
            },
            commentary=generate_commentary(stats, earlier_start.isoformat(), later_end.isoformat()),
        )
