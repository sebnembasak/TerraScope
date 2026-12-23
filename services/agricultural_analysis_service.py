"""Seasonal crop health analysis from NDVI and EVI time series."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

import numpy as np

from analyses.plot_utils import plot_heatmap, plot_histogram, plot_index_series
from analyses.time_series import detect_declines, detect_trend
from analyses.time_windows import series_windows
from core.area import AreaLike, as_area
from core.sentinel_client import IndexQuery
from services.base_service import BaseAnalysisService
from services.results import AnalysisResult
from utils.errors import NoDataError

MIN_CLEAR_FRACTION = 0.5
MIN_SERIES_POINTS = 2
# NDVI change per composite window below which a series counts as stable.
TREND_THRESHOLD = 0.01
SEVERE_STRESS_ALERT_PERCENT = 20

# (label, upper bound) of each class, in ascending order.
NDVI_CLASSES = (
    ("Şiddetli Stres", 0.2),
    ("Orta Derece Stres", 0.3),
    ("Hafif Stres", 0.5),
    ("Sağlıklı Bitki Örtüsü", 1.0),
)
EVI_CLASSES = (
    ("Düşük Biokütle", 0.1),
    ("Orta Gelişim", 0.25),
    ("Yüksek Canlılık", 0.45),
    ("Çok Yüksek Gelişim", 1.0),
)
MAX_NDVI_CLASSES = (
    ("Düşük Potansiyel", 0.3),
    ("Orta Potansiyel", 0.5),
    ("Yüksek Potansiyel", 0.7),
    ("Mükemmel Potansiyel", 1.0),
)

# (lowest mean, letter, label), best first.
_GRADES = (
    (0.6, "A+", "Mükemmel"),
    (0.45, "A", "Çok İyi"),
    (0.3, "B", "İyi"),
    (0.15, "C", "Orta Stres"),
)
_LOWEST_GRADE = ("D", "Yüksek Stres/Çıplak Toprak")


@dataclass(frozen=True)
class ClassShare:
    """Share of the clear pixels in ``(lower, upper]``; the lowest class has no lower bound."""

    label: str
    lower: float | None
    upper: float
    percent: float


@dataclass(frozen=True)
class IndexSummary:
    """Pixel statistics of one index raster, with its classes in ascending order."""

    mean: float
    stddev: float
    min: float
    max: float
    classes: tuple[ClassShare, ...]


@dataclass(frozen=True)
class Grade:
    letter: str
    label: str


@dataclass(frozen=True)
class PeriodMean:
    """Area means of the window ending on ``end``; ``None`` when clouds hide most of it."""

    end: date
    ndvi: float | None
    evi: float | None


@dataclass(frozen=True)
class Decline:
    """Sharp NDVI drop from the previous clear window to the one ending on ``end``."""

    end: date
    change: float


@dataclass(frozen=True)
class AgriculturalStats:
    """Season overview; the NDVI and EVI summaries describe the clear window ending on
    ``latest_clear_end``."""

    periods: tuple[PeriodMean, ...]
    latest_clear_end: date
    ndvi_trend: float
    declines: tuple[Decline, ...]
    ndvi_grade: Grade
    evi_grade: Grade
    ndvi: IndexSummary
    evi: IndexSummary
    max_ndvi: IndexSummary
    recommendations: tuple[str, ...]


def _clear_mean(index_2d: np.ndarray, inside_fraction: float = 1.0) -> float:
    """Mean of the clear pixels, or NaN when clouds hide most of the area.

    Args:
        index_2d: Index raster; pixels outside the area or under clouds are NaN.
        inside_fraction: Share of the raster covered by the area of interest.
    """
    if index_2d.size == 0:
        return float("nan")
    valid = np.isfinite(index_2d)
    if valid.mean() < MIN_CLEAR_FRACTION * inside_fraction:
        return float("nan")
    return float(index_2d[valid].mean())


def summarize_index(index_2d: np.ndarray, classes: Sequence[tuple[str, float]]) -> IndexSummary:
    """Summarise the clear pixels of a raster and their distribution over ``classes``.

    Raises:
        NoDataError: If no pixel is clear.
    """
    valid = index_2d[np.isfinite(index_2d)]
    if valid.size == 0:
        raise NoDataError()
    bounds = [upper for _, upper in classes]
    # In float64 a float32 pixel of exactly 0.2 exceeds 0.2 and would land in the next class.
    inner_bounds = np.array(bounds[:-1], dtype=valid.dtype)
    counts = np.bincount(np.digitize(valid, inner_bounds, right=True), minlength=len(classes))
    percents = counts / valid.size * 100
    shares = tuple(
        ClassShare(label, lower, upper, float(percent))
        for (label, upper), lower, percent in zip(
            classes, [None, *bounds[:-1]], percents, strict=True
        )
    )
    return IndexSummary(
        float(valid.mean()), float(valid.std()), float(valid.min()), float(valid.max()), shares
    )


def health_grade(mean_value: float) -> Grade:
    """Map a mean index value to a letter grade."""
    for lowest, letter, label in _GRADES:
        if mean_value >= lowest:
            return Grade(letter, label)
    return Grade(*_LOWEST_GRADE)


def build_recommendations(severe_stress_percent: float, ndvi_trend: float) -> tuple[str, ...]:
    """Build recommendations from the NDVI trend and the share of severely stressed area."""
    if ndvi_trend < -TREND_THRESHOLD:
        trend = (
            "📉 Negatif Trend: NDVI, analiz süresince belirgin bir düşüş (dönem başına ortalama "
            f"{ndvi_trend:+.3f}) gösteriyor. Hızla kötüleşen sağlık durumu, ciddi bir soruna "
            "işaret edebilir."
        )
    elif ndvi_trend > TREND_THRESHOLD:
        trend = (
            "📈 Pozitif Trend: NDVI, analiz süresince belirgin bir artış (dönem başına ortalama "
            f"{ndvi_trend:+.3f}) gösteriyor. Bitki sağlığınızın iyileşme yolunda olduğunu gösterir."
        )
    else:
        trend = (
            "↔️ Sabit Trend: NDVI, analiz süresince stabil görünüyor. "
            "Önemli bir değişim sinyali yok."
        )
    if severe_stress_percent <= SEVERE_STRESS_ALERT_PERCENT:
        return (trend,)
    return (
        trend,
        f"🚨 Kritik UYARI: Alanın %{severe_stress_percent:.1f}'si Şiddetli Stres altında. "
        "Acil saha kontrolü ve müdahale (sulama/gübre/ilaç) önerilir.",
    )


def _none_if_nan(value: float) -> float | None:
    return value if np.isfinite(value) else None


class AgriculturalAnalysisService(BaseAnalysisService):
    def analyze(
        self, bbox_coords: AreaLike, start_date: date, end_date: date
    ) -> AnalysisResult[AgriculturalStats]:
        """Summarise crop health over the season and its latest clear state.

        Raises:
            NoDataError: If clouds hide most of the area in every window.
        """
        windows = series_windows(start_date, end_date)
        dates = [last for _, last in windows]

        queries = [
            IndexQuery(first.isoformat(), last.isoformat(), index)
            for first, last in windows
            for index in ("ndvi", "evi")
        ]
        queries.append(IndexQuery(start_date.isoformat(), end_date.isoformat(), "max_ndvi"))
        *window_rasters, max_ndvi_raster = self.fetch_indices(bbox_coords, queries)
        ndvi_rasters, evi_rasters = window_rasters[0::2], window_rasters[1::2]

        inside = as_area(bbox_coords).inside_fraction
        ndvi_series = [_clear_mean(raster, inside) for raster in ndvi_rasters]
        evi_series = [_clear_mean(raster, inside) for raster in evi_rasters]
        clear = np.flatnonzero(np.isfinite(ndvi_series) & np.isfinite(evi_series))
        if clear.size == 0:
            raise NoDataError(
                "Seçilen tarihlerde alanın yeterince bulutsuz bir görüntüsü yok. "
                "Tarih aralığını genişletip tekrar deneyin."
            )
        latest = int(clear[-1])
        ndvi_trend = float(detect_trend(ndvi_series))
        declines = detect_declines(ndvi_series)

        # Each window holds its most recent clear observation per pixel, so the current-state
        # statistics reuse the latest clear one instead of rescanning the whole range.
        ndvi = summarize_index(ndvi_rasters[latest], NDVI_CLASSES)
        evi = summarize_index(evi_rasters[latest], EVI_CLASSES)

        stats = AgriculturalStats(
            periods=tuple(
                PeriodMean(day, _none_if_nan(ndvi_mean), _none_if_nan(evi_mean))
                for day, ndvi_mean, evi_mean in zip(dates, ndvi_series, evi_series, strict=True)
            ),
            latest_clear_end=dates[latest],
            ndvi_trend=ndvi_trend,
            declines=tuple(Decline(dates[i], change) for i, change in declines),
            ndvi_grade=health_grade(ndvi.mean),
            evi_grade=health_grade(evi.mean),
            ndvi=ndvi,
            evi=evi,
            max_ndvi=summarize_index(max_ndvi_raster, MAX_NDVI_CLASSES),
            recommendations=build_recommendations(ndvi.classes[0].percent, ndvi_trend),
        )

        charts = {}
        for key, name, raster, color in (
            ("ndvi", "NDVI", ndvi_rasters[latest], "g"),
            ("evi", "EVI", evi_rasters[latest], "b"),
            ("max_ndvi", "MAX NDVI", max_ndvi_raster, "y"),
        ):
            charts[f"{key}_histogram"] = plot_histogram(
                raster, f"{name} Dağılımı", f"{name} Değeri", "Frekans", color
            )
            charts[f"{key}_heatmap"] = plot_heatmap(raster, f"{name} Isı Haritası")
        if np.isfinite(ndvi_series).sum() >= MIN_SERIES_POINTS:
            charts["series"] = plot_index_series(
                dates, {"NDVI": ndvi_series, "EVI": evi_series}, [i for i, _ in declines]
            )
        return AnalysisResult(stats, charts)
