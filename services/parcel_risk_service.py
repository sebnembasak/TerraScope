"""Crop- and growth-stage-aware parcel risk report."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from typing import Literal

import numpy as np

from analyses.charts import INDEX_SCALES, difference_map, heatmap
from config.crops import CROP_CALENDAR_TR, REGION_LABELS, STAGE_LABELS
from config.thresholds import HIGH_RISK_SCORE, MEDIUM_RISK_SCORE
from core.area import AreaLike
from core.sentinel_client import SentinelClient
from services.base_service import BaseAnalysisService
from services.crop_analytics import crop_analyzer_factory
from services.results import AnalysisResult
from utils.errors import NoDataError

RiskLevel = Literal["low", "medium", "high"]


@dataclass(frozen=True)
class ParcelRiskStats:
    """Rule-based risk assessment of one parcel.

    Attributes:
        calendar_region: Region whose crop calendar set the stage, not the parcel's location.
        risk_score: 0 to 100, or ``None`` when no rule covers the growth stage.
    """

    crop: str
    analysis_date: date
    stage: str
    stage_label: str
    calendar_region: str
    risk_score: int | None
    risk_level: RiskLevel | None
    diagnosis: str
    findings: tuple[str, ...]
    index_means: Mapping[str, float]


# Index and title of the primary and supporting maps. Other crops show NDVI and its deviation
# from the parcel mean.
_CROP_MAPS = {
    "pamuk": (("ndre", "NDRE (Azot/Klorofil Haritası)"), ("ndvi", "Referans NDVI Haritası")),
    "aycicegi": (("ndmi", "NDMI (Nem İçeriği Haritası)"), ("ndvi", "Vejetasyon Haritası (NDVI)")),
}


def _risk_level(score: int | None) -> RiskLevel | None:
    if score is None:
        return None
    if score > HIGH_RISK_SCORE:
        return "high"
    return "medium" if score > MEDIUM_RISK_SCORE else "low"


class AdvancedParcelRiskService(BaseAnalysisService):
    def __init__(self):
        self.client = SentinelClient()

    def analyze(
        self, bbox: AreaLike, crop_type: str, analysis_date: date
    ) -> AnalysisResult[ParcelRiskStats]:
        """Assess the parcel for ``crop_type`` on ``analysis_date``.

        Raises:
            NoDataError: If no pixel has a clear observation before the date.
        """
        day = analysis_date.isoformat()
        cube = self.client.fetch_cube(bbox, day)
        if cube is None:
            raise NoDataError(
                "Belirtilen bölge ve tarih için uygun uydu görüntüsü bulunamadı "
                "(bulutluluk yüksek olabilir)."
            )

        assessment = crop_analyzer_factory(crop_type, cube, day).analyze()
        index_means = dict(assessment["stats"])
        stage = index_means.pop("stage")
        stats = ParcelRiskStats(
            crop=assessment["crop"],
            analysis_date=analysis_date,
            stage=stage,
            stage_label=STAGE_LABELS[stage],
            calendar_region=REGION_LABELS[CROP_CALENDAR_TR[crop_type]["region_default"]],
            risk_score=assessment["score"],
            risk_level=_risk_level(assessment["score"]),
            diagnosis=assessment["diagnosis"],
            findings=tuple(assessment["details"]),
            index_means=index_means,
        )
        return AnalysisResult(stats, self._render_maps(crop_type, cube, index_means))

    def _render_maps(
        self, crop_type: str, cube: Mapping[str, np.ndarray], index_means: Mapping[str, float]
    ) -> dict[str, str]:
        """Render the crop's most diagnostic index and a supporting map."""

        def index_map(index: str, title: str) -> str | None:
            raster = cube[index]
            return (
                heatmap(raster, title, INDEX_SCALES[index]) if np.isfinite(raster).any() else None
            )

        if crop_type in _CROP_MAPS:
            primary, secondary = (index_map(*view) for view in _CROP_MAPS[crop_type])
        else:
            primary = index_map("ndvi", "Bitki Sağlığı (NDVI)")
            secondary = difference_map(
                cube["ndvi"] - index_means["ndvi_mean"], "Parsel Ortalamasından Fark (NDVI)"
            )
        maps = {"primary": primary, "secondary": secondary}
        return {name: image for name, image in maps.items() if image is not None}
