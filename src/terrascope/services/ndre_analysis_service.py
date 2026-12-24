"""NDRE of the vegetated pixels as an indicator of leaf chlorophyll."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import numpy as np

from terrascope.analyses.charts import INDEX_SCALES, heatmap
from terrascope.core.area import AreaLike
from terrascope.core.imagery import IndexQuery
from terrascope.services.base_service import BaseAnalysisService
from terrascope.services.coverage import require_mostly_clear
from terrascope.services.notices import MEASUREMENT_NOTICE
from terrascope.services.results import CommentedResult
from terrascope.services.vegetation import percent_of_valid, vegetated_only


@dataclass(frozen=True)
class NdreStats:
    """NDRE statistics of the vegetated pixels."""

    mean_ndre: float
    max_ndre: float
    min_ndre: float
    std_ndre: float
    valid_pixels: int
    vegetated_percent: float


def generate_ndre_commentary(stats: NdreStats, date_range: str) -> str:
    """Explain how to read NDRE; no published limit fits every crop and growth stage."""
    return "\n".join(
        [
            f"🌿 NDRE Özeti ({date_range})",
            "",
            f"Ölçülen bitkili alan: %{stats.vegetated_percent:.0f}",
            f"Ortalama NDRE: {stats.mean_ndre:.2f}",
            "",
            "NDRE yaprak klorofiliyle ilişkilidir. Değer ürüne, gelişim dönemine ve bitki "
            "örtüsünün sıklığına göre değişir. Bu yüzden tek bir sayıya bakarak azot eksikliği "
            "var veya yok denemez.",
            "",
            "Haritayı tarlayı kendi içinde karşılaştırmak için kullanın. Çevresinden düşük kalan "
            "yerleri sahada kontrol edin, gübreleme kararından önce yaprak veya toprak analizi "
            "yaptırın.",
            "",
            f"Not: {MEASUREMENT_NOTICE}",
        ]
    )


class NdreAnalysisService(BaseAnalysisService):
    def analyze(self, area: AreaLike, start: date, end: date) -> CommentedResult[NdreStats]:
        """Map NDRE of the vegetated pixels and summarise it with statistics and commentary.

        Raises:
            NoDataError: If clouds hide most of the area or nothing in it is vegetated.
        """
        ndre_2d, ndvi_2d = self._imagery.fetch_indices(
            area, [IndexQuery(start, end, index) for index in ("ndre", "ndvi")]
        )
        require_mostly_clear(ndre_2d + ndvi_2d, area)
        vegetated = vegetated_only(ndre_2d, ndvi_2d)

        stats = NdreStats(
            mean_ndre=round(float(np.nanmean(vegetated)), 4),
            max_ndre=round(float(np.nanmax(vegetated)), 4),
            min_ndre=round(float(np.nanmin(vegetated)), 4),
            std_ndre=round(float(np.nanstd(vegetated)), 4),
            valid_pixels=int(np.isfinite(vegetated).sum()),
            vegetated_percent=round(percent_of_valid(np.isfinite(vegetated), ndre_2d), 2),
        )
        return CommentedResult(
            stats=stats,
            charts={
                "ndre_heatmap": heatmap(
                    vegetated, "NDRE Haritası (Klorofil Göstergesi)", INDEX_SCALES["ndre"]
                )
            },
            commentary=generate_ndre_commentary(stats, f"{start} - {end}"),
        )
