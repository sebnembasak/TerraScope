"""Seasonal crop health analysis from NDVI and EVI time series."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

import numpy as np

from terrascope.analyses.charts import INDEX_SCALES, MapImage, heatmap, histogram, index_series
from terrascope.analyses.time_series import detect_declines, detect_trend
from terrascope.analyses.time_windows import series_windows
from terrascope.config.thresholds import (
    BARE_GROUND_ALERT_PERCENT,
    EVI_CLASSES,
    MAX_NDVI_CLASSES,
    NDVI_CLASSES,
    NDVI_GRADES,
    IndexClass,
)
from terrascope.core.area import AreaLike, as_area
from terrascope.core.imagery import IndexQuery
from terrascope.services.base_service import BaseAnalysisService
from terrascope.services.coverage import CLOUDY_MESSAGE, is_mostly_clear
from terrascope.services.results import AnalysisResult
from terrascope.utils.errors import NoDataError

MIN_SERIES_POINTS = 2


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
class NdviTrend:
    """Latest lasting NDVI move, from the season's highest or lowest period mean."""

    start: date
    end: date
    start_ndvi: float
    end_ndvi: float


@dataclass(frozen=True)
class AgriculturalStats:
    """Season overview; the NDVI and EVI summaries describe the clear window ending on
    ``latest_clear_end``."""

    periods: tuple[PeriodMean, ...]
    latest_clear_end: date
    ndvi_trend: NdviTrend | None
    declines: tuple[Decline, ...]
    ndvi_grade: Grade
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
    if not is_mostly_clear(index_2d, inside_fraction):
        return float("nan")
    return float(np.nanmean(index_2d))


def summarize_index(index_2d: np.ndarray, classes: Sequence[IndexClass]) -> IndexSummary:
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


def health_grade(mean_ndvi: float) -> Grade:
    """Map a mean NDVI to a letter grade."""
    bound = next(b for b in NDVI_GRADES if mean_ndvi >= b.lowest)
    return Grade(bound.letter, bound.label)


def _describe_trend(trend: NdviTrend | None, clear_periods: int) -> str:
    if clear_periods < MIN_SERIES_POINTS:
        return "☁️ Eğilim için en az iki bulutsuz dönem gerekir. Tarih aralığını genişletin."
    if trend is None:
        return "↔️ NDVI, analiz süresince belirgin bir artış veya düşüş eğilimi göstermiyor."

    since = f"{trend.start:%d.%m.%Y} tarihinde biten dönemde"
    if trend.end_ndvi < trend.start_ndvi:
        return (
            f"📉 NDVI, {since} en yüksek değerindeydi ({trend.start_ndvi:.2f}); sonra "
            f"{trend.end_ndvi:.2f} değerine düştü. Olgunlaşma ve hasat döneminde beklenir; "
            "değilse sahada kontrol edin."
        )
    rise = (
        f"📈 NDVI, {since} en düşük değerindeydi ({trend.start_ndvi:.2f}); sonra "
        f"{trend.end_ndvi:.2f} değerine yükseldi."
    )
    # Bare soil and water also fluctuate, which says nothing about plants.
    if trend.end_ndvi <= NDVI_CLASSES[0].upper:
        return rise
    return f"{rise} Bitki örtüsü gelişiyor olabilir."


def build_recommendations(
    bare_percent: float, trend: NdviTrend | None, clear_periods: int
) -> tuple[str, ...]:
    """Build recommendations from the NDVI trend and the share of bare or barely covered area."""
    trend_text = _describe_trend(trend, clear_periods)
    if bare_percent <= BARE_GROUND_ALERT_PERCENT:
        return (trend_text,)
    return (
        trend_text,
        f"🔎 Düşük Bitki Örtüsü: Alanın %{bare_percent:.1f} kadarı çıplak toprak veya çok seyrek "
        "bitki örtüsü. Hasat edilmiş veya nadasa bırakılmış olabilir; ekili alansa sahada "
        "kontrol edin.",
    )


def _none_if_nan(value: float) -> float | None:
    return value if np.isfinite(value) else None


class AgriculturalAnalysisService(BaseAnalysisService):
    def analyze(self, area: AreaLike, start: date, end: date) -> AnalysisResult[AgriculturalStats]:
        """Summarise crop health over the season and its latest clear state.

        Raises:
            NoDataError: If clouds hide most of the area in every window.
        """
        windows = series_windows(start, end)
        dates = [last for _, last in windows]

        queries = [
            IndexQuery(first, last, index) for first, last in windows for index in ("ndvi", "evi")
        ]
        queries.append(IndexQuery(start, end, "max_ndvi"))
        *window_rasters, max_ndvi_raster = self._imagery.fetch_indices(area, queries)
        ndvi_rasters, evi_rasters = window_rasters[0::2], window_rasters[1::2]

        inside = as_area(area).inside_fraction
        ndvi_series = [_clear_mean(raster, inside) for raster in ndvi_rasters]
        evi_series = [_clear_mean(raster, inside) for raster in evi_rasters]
        clear = np.flatnonzero(np.isfinite(ndvi_series) & np.isfinite(evi_series))
        if clear.size == 0:
            raise NoDataError(CLOUDY_MESSAGE)
        latest = int(clear[-1])
        move = detect_trend(ndvi_series)
        ndvi_trend = None
        if move is not None:
            ndvi_trend = NdviTrend(
                dates[move.start], dates[move.end], ndvi_series[move.start], ndvi_series[move.end]
            )
        clear_periods = int(np.isfinite(ndvi_series).sum())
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
            ndvi=ndvi,
            evi=evi,
            max_ndvi=summarize_index(max_ndvi_raster, MAX_NDVI_CLASSES),
            recommendations=build_recommendations(
                ndvi.classes[0].percent, ndvi_trend, clear_periods
            ),
        )

        charts: dict[str, str | MapImage] = {}
        for key, name, raster in (
            ("ndvi", "NDVI", ndvi_rasters[latest]),
            ("evi", "EVI", evi_rasters[latest]),
            ("max_ndvi", "MAX NDVI", max_ndvi_raster),
        ):
            charts[f"{key}_histogram"] = histogram(raster, f"{name} Dağılımı", f"{name} Değeri")
            charts[f"{key}_heatmap"] = heatmap(raster, f"{name} Haritası", INDEX_SCALES[key])
        if clear_periods >= MIN_SERIES_POINTS:
            charts["series"] = index_series(
                dates, {"NDVI": ndvi_series, "EVI": evi_series}, [i for i, _ in declines]
            )
        return AnalysisResult(stats, charts)
