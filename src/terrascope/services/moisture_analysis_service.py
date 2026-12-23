"""Canopy moisture assessment and moisture anomaly detection from NDMI."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import numpy as np

from terrascope.analyses.anomaly_detection import detect_anomalies_isoforest
from terrascope.analyses.charts import INDEX_SCALES, class_map, heatmap
from terrascope.config.thresholds import NDMI_DRY, NDMI_WET
from terrascope.core.area import AreaLike
from terrascope.core.imagery import IndexQuery
from terrascope.services.base_service import BaseAnalysisService
from terrascope.services.coverage import require_mostly_clear
from terrascope.services.notices import APPROXIMATE_NOTICE
from terrascope.services.results import CommentedResult
from terrascope.services.vegetation import percent_of_valid, vegetated_only


@dataclass(frozen=True)
class MoistureStats:
    """NDMI statistics of the vegetated pixels."""

    mean_ndmi: float
    std_ndmi: float
    dry_area_percent: float
    wet_area_percent: float
    vegetated_percent: float


def generate_moisture_commentary(stats: MoistureStats, date_range: str) -> str:
    """Interpret the mean NDMI and the dry and wet shares for the user."""
    mean_ndmi = stats.mean_ndmi

    if mean_ndmi < NDMI_DRY:
        assessment = "🔥 Olası Su Stresi: Ortalama NDMI düşük. Seyrek bitki örtüsü de NDMI'yı düşürür; toprak nemini sahada kontrol edin."
    elif mean_ndmi > NDMI_WET:
        assessment = "🌊 Yüksek Nem Göstergesi: Ortalama NDMI yüksek. Bu çoğunlukla yoğun ve su stresi olmayan bitki örtüsüdür; göllenme görüyorsanız drenajı kontrol edin."
    else:
        assessment = "✅ Orta Nem Göstergesi: Ortalama NDMI beklenen aralıkta."

    return "\n".join(
        [
            f"💧 Tarımsal Su Durumu Analiz Özeti ({date_range})",
            "",
            f"🌱 Değerlendirilen bitkili alan: %{stats.vegetated_percent:.0f}",
            f"💦 Ortalama NDMI Değeri: {mean_ndmi:.4f}",
            assessment,
            "",
            "---",
            f"🔥 Düşük nem göstergeli alan (NDMI < {NDMI_DRY}): %{stats.dry_area_percent:.2f}",
            f"🌊 Yüksek nem göstergeli alan (NDMI > {NDMI_WET}): %{stats.wet_area_percent:.2f}",
            "",
            "💧 Aksiyon: Uç değerler haritasındaki kırmızı bölgeler tarlanın geri kalanından en çok "
            "ayrışan yerlerdir; saha kontrolüne buralardan başlayın. Bu bölgelerin büyüklüğünü "
            "seçtiğiniz hassasiyet belirler, tek başına sorun olduğunu göstermez.",
            "",
            f"Not: {APPROXIMATE_NOTICE}",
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
        """Map NDMI of the vegetated pixels, its dry and wet shares and its extreme pixels.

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

        # Both tails matter: very dry (under-irrigation) and very wet (poor drainage).
        extremes = detect_anomalies_isoforest(vegetated, contamination=contamination)

        stats = MoistureStats(
            mean_ndmi=round(float(np.nanmean(vegetated)), 4),
            std_ndmi=round(float(np.nanstd(vegetated)), 4),
            dry_area_percent=round(percent_of_valid(vegetated < NDMI_DRY, vegetated), 2),
            wet_area_percent=round(percent_of_valid(vegetated > NDMI_WET, vegetated), 2),
            vegetated_percent=round(percent_of_valid(np.isfinite(vegetated), ndmi_2d), 2),
        )
        return CommentedResult(
            stats=stats,
            charts={
                "ndmi_heatmap": heatmap(
                    vegetated, "NDMI Haritası (Nem İçeriği)", INDEX_SCALES["ndmi"]
                ),
                "anomaly_heatmap": class_map(
                    np.where(np.isfinite(vegetated), extremes, np.nan),
                    "En Uç Nem Değerleri",
                    [("Diğer bitkili alan", "#D9D9D9"), ("Uç değer", "#CB181D")],
                ),
            },
            commentary=generate_moisture_commentary(stats, f"{start} - {end}"),
        )
