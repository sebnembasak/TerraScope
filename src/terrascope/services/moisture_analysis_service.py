"""NDMI of the vegetated pixels as an indicator of canopy water, with its extreme values."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import numpy as np

from terrascope.analyses.anomaly_detection import detect_anomalies_isoforest
from terrascope.analyses.charts import INDEX_SCALES, class_map, heatmap
from terrascope.core.area import AreaLike
from terrascope.core.imagery import IndexQuery
from terrascope.services.base_service import BaseAnalysisService
from terrascope.services.coverage import require_mostly_clear
from terrascope.services.notices import MEASUREMENT_NOTICE
from terrascope.services.results import CommentedResult
from terrascope.services.vegetation import percent_of_valid, vegetated_only


@dataclass(frozen=True)
class MoistureStats:
    """NDMI statistics of the vegetated pixels."""

    mean_ndmi: float
    std_ndmi: float
    vegetated_percent: float


def generate_moisture_commentary(stats: MoistureStats, date_range: str) -> str:
    """Explain how to read NDMI; no published limit marks water stress in general."""
    return "\n".join(
        [
            f"💧 NDMI Özeti ({date_range})",
            "",
            f"Ölçülen bitkili alan: %{stats.vegetated_percent:.0f}",
            f"Ortalama NDMI: {stats.mean_ndmi:.2f}",
            "",
            "NDMI hem yapraklardaki sudan hem de bitki örtüsünün sıklığından etkilenir. Seyrek "
            "veya yeni çıkmış bir bitkide su eksikliği olmadan da düşük çıkar. Bu yüzden tek bir "
            "sayıya bakarak su stresi var veya yok denemez.",
            "",
            "Uç değerler haritasındaki kırmızı yerler tarlanın geri kalanından en çok ayrışan "
            "yerlerdir. Saha kontrolüne buralardan başlayın. Ne kadar yerin işaretleneceğini "
            "seçtiğiniz hassasiyet belirler, işaret tek başına sorun olduğunu göstermez.",
            "",
            f"Not: {MEASUREMENT_NOTICE}",
        ]
    )


class MoistureAnalysisService(BaseAnalysisService):
    def analyze(
        self,
        area: AreaLike,
        start: date,
        end: date,
        contamination: float = 0.05,
    ) -> CommentedResult[MoistureStats]:
        """Map NDMI of the vegetated pixels and highlight its extreme values.

        Args:
            area: Area of interest.
            start: First day of the range.
            end: Last day of the range.
            contamination: Share of pixels highlighted as extremes.

        Raises:
            NoDataError: If clouds hide most of the area or nothing in it is vegetated.
        """
        ndmi_2d, ndvi_2d = self._imagery.fetch_indices(
            area, [IndexQuery(start, end, index) for index in ("ndmi", "ndvi")]
        )
        require_mostly_clear(ndmi_2d + ndvi_2d, area)
        vegetated = vegetated_only(ndmi_2d, ndvi_2d)

        # Both tails matter: a place can stand out as drier or as wetter than the rest.
        extremes = detect_anomalies_isoforest(vegetated, contamination=contamination)

        stats = MoistureStats(
            mean_ndmi=round(float(np.nanmean(vegetated)), 4),
            std_ndmi=round(float(np.nanstd(vegetated)), 4),
            vegetated_percent=round(percent_of_valid(np.isfinite(vegetated), ndmi_2d), 2),
        )
        return CommentedResult(
            stats=stats,
            charts={
                "ndmi_heatmap": heatmap(
                    vegetated, "NDMI Haritası (Su İçeriği Göstergesi)", INDEX_SCALES["ndmi"]
                ),
                "anomaly_heatmap": class_map(
                    np.where(np.isfinite(vegetated), extremes, np.nan),
                    "En Uç Nem Değerleri",
                    [("Diğer bitkili alan", "#D9D9D9"), ("Uç değer", "#CB181D")],
                ),
            },
            commentary=generate_moisture_commentary(stats, f"{start} - {end}"),
        )
