"""Chlorophyll and nitrogen status assessment from NDRE."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import numpy as np

from terrascope.analyses.charts import INDEX_SCALES, heatmap
from terrascope.config.thresholds import NDRE_ADEQUATE, NDRE_HIGH
from terrascope.core.area import AreaLike
from terrascope.core.imagery import IndexQuery
from terrascope.services.base_service import BaseAnalysisService
from terrascope.services.coverage import require_mostly_clear
from terrascope.services.notices import APPROXIMATE_NOTICE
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
    """Interpret the mean NDRE in terms of chlorophyll and nitrogen supply."""
    comment = f"🟢 Klorofil ve Besin Analiz Özeti ({date_range})\n\n"

    mean_ndre = stats.mean_ndre

    comment += f"🌱 Değerlendirilen bitkili alan: %{stats.vegetated_percent:.0f}\n"
    comment += f"🌿Ortalama NDRE Değeri: {mean_ndre:.4f}\n"

    if mean_ndre >= NDRE_HIGH:
        comment += (
            "🟢 Yüksek Klorofil Göstergesi: NDRE yüksek. Azot eksikliği belirtisi görülmüyor.\n"
        )
        comment += "👨‍🌾 Öneri: Rutin izlemeye devam edin.\n"
    elif mean_ndre >= NDRE_ADEQUATE:
        comment += "🟡 Orta Klorofil Göstergesi: Büyüme aşamasına bağlı olarak azot ihtiyacı başlayabilir.\n"
        comment += "👨‍🌾 Öneri: Hızlı büyüme dönemindeyseniz gübreleme planını yaprak veya toprak analiziyle gözden geçirin.\n"
    else:
        comment += "🔴 Düşük Klorofil Göstergesi: Azot veya başka bir besin eksikliği olabilir. Seyrek bitki örtüsü, erken gelişim ve olgunlaşma da NDRE'yi düşürür.\n"
        comment += "👨‍🌾 Öneri: Gübreleme kararından önce yaprak veya toprak analizi yaptırın.\n"

    comment += "\n---\n"
    comment += "NDRE (Kırmızı Kenar İndeksi), klorofil konsantrasyonunu NDVI'dan daha iyi yansıtır. Yüksek değerler, yoğun klorofil ve kalın yaprak yapısına işaret eder."
    comment += f"\n\nNot: {APPROXIMATE_NOTICE}"

    return comment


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
                    vegetated, "NDRE Haritası (Klorofil Yoğunluğu)", INDEX_SCALES["ndre"]
                )
            },
            commentary=generate_ndre_commentary(stats, f"{start} - {end}"),
        )
