"""Current NDVI compared with the highest NDVI of an earlier period."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import numpy as np

from terrascope.analyses.charts import difference_map
from terrascope.analyses.time_windows import lookback_window
from terrascope.config.thresholds import VEGETATION_NDVI
from terrascope.core.area import AreaLike
from terrascope.core.imagery import IndexQuery
from terrascope.services.base_service import BaseAnalysisService
from terrascope.services.coverage import require_mostly_clear
from terrascope.services.notices import MEASUREMENT_NOTICE
from terrascope.services.results import CommentedResult
from terrascope.utils.errors import NoDataError


@dataclass(frozen=True)
class PeakNdviStats:
    """Means in NDVI units over the pixels that were vegetated in either period."""

    mean_current_ndvi: float
    mean_peak_ndvi: float
    mean_difference: float


def generate_peak_commentary(stats: PeakNdviStats) -> str:
    """Explain the difference without reading it as a yield loss."""
    return "\n".join(
        [
            "📈 Geçmiş Zirveyle Karşılaştırma",
            "",
            f"Güncel ortalama NDVI: {stats.mean_current_ndvi:.2f}",
            f"Geçmiş dönemin en yüksek NDVI ortalaması: {stats.mean_peak_ndvi:.2f}",
            f"Fark: {stats.mean_difference:+.2f}",
            "",
            "Fark, bitki örtüsünün seçtiğiniz geçmiş dönemdeki en yüksek düzeyinden ne kadar uzak "
            "olduğunu gösterir. Verim veya verim kaybı ölçmez.",
            "",
            "Bitki daha büyürken, olgunlaşırken ve hasattan sonra güncel değer zirvenin altında "
            "kalır. Geçmiş dönemde başka bir ürün ekiliyse fark ürün değişikliğinden de gelebilir.",
            "",
            f"Not: {MEASUREMENT_NOTICE}",
        ]
    )


class PeakNdviService(BaseAnalysisService):
    def analyze(
        self,
        area: AreaLike,
        target: date,
        historical_start: date,
        historical_end: date,
    ) -> CommentedResult[PeakNdviStats]:
        """Map how far current NDVI is from the highest NDVI of an earlier period.

        Current NDVI is the latest clear observation in the window ending on ``target``. The
        reference is the maximum clear NDVI of each pixel over the historical period.

        Raises:
            NoDataError: If most of the area is not clear in both periods or nothing in it was
                vegetated in either of them.
        """
        current_start, current_end = lookback_window(target)
        current, peak = self._imagery.fetch_indices(
            area,
            [
                IndexQuery(current_start, current_end, "ndvi"),
                IndexQuery(historical_start, historical_end, "max_ndvi"),
            ],
        )
        difference = current - peak
        require_mostly_clear(difference, area)

        vegetated = np.isfinite(difference) & (np.fmax(current, peak) >= VEGETATION_NDVI)
        if not vegetated.any():
            raise NoDataError(
                "Seçilen alanda bitki örtüsü tespit edilemedi. Lütfen tarım arazisi seçin."
            )
        stats = PeakNdviStats(
            mean_current_ndvi=round(float(current[vegetated].mean()), 4),
            mean_peak_ndvi=round(float(peak[vegetated].mean()), 4),
            mean_difference=round(float(difference[vegetated].mean()), 4),
        )
        return CommentedResult(
            stats=stats,
            charts={
                "difference_heatmap": difference_map(
                    np.where(vegetated, difference, np.nan), "Geçmiş Zirveden NDVI Farkı"
                )
            },
            commentary=generate_peak_commentary(stats),
        )
