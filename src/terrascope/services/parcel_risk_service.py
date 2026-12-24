"""Crop- and growth-stage-aware parcel risk report."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from typing import Literal

import numpy as np

from terrascope.analyses.charts import INDEX_SCALES, MapImage, difference_map, heatmap
from terrascope.config.crops import CROP_CALENDAR_TR, REGION_LABELS, STAGE_LABELS
from terrascope.config.thresholds import HIGH_RISK_SCORE, MEDIUM_RISK_SCORE
from terrascope.core.area import AreaLike
from terrascope.services.base_service import BaseAnalysisService
from terrascope.services.coverage import require_mostly_clear
from terrascope.services.crop_analytics import assess_crop
from terrascope.services.results import AnalysisResult
from terrascope.utils.errors import NoDataError

RiskLevel = Literal["low", "medium", "high"]

# The page asks for a single date, so there is no range to widen.
_CLOUDY_MESSAGE = (
    "Seçilen tarihten önceki haftalarda parselin yeterince bulutsuz bir görüntüsü yok. "
    "Başka bir tarih deneyin."
)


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


class ParcelRiskService(BaseAnalysisService):
    def analyze(
        self, area: AreaLike, crop_type: str, analysis_date: date
    ) -> AnalysisResult[ParcelRiskStats]:
        """Assess the parcel for ``crop_type`` on ``analysis_date``.

        Raises:
            NoDataError: If clouds hide most of the parcel in the weeks before the date.
        """
        cube = self._imagery.fetch_cube(area, analysis_date)
        if cube is None:
            raise NoDataError(_CLOUDY_MESSAGE)
        require_mostly_clear(cube["ndvi"], area, _CLOUDY_MESSAGE)

        assessment = assess_crop(crop_type, cube, analysis_date)
        stats = ParcelRiskStats(
            crop=assessment.crop,
            analysis_date=analysis_date,
            stage=assessment.stage,
            stage_label=STAGE_LABELS[assessment.stage],
            calendar_region=REGION_LABELS[CROP_CALENDAR_TR[crop_type]["region_default"]],
            risk_score=assessment.score,
            risk_level=_risk_level(assessment.score),
            diagnosis=assessment.diagnosis,
            findings=assessment.findings,
            index_means={f"{name}_mean": mean for name, mean in assessment.index_means.items()},
        )
        return AnalysisResult(stats, self._render_maps(crop_type, cube))

    def _render_maps(self, crop_type: str, cube: Mapping[str, np.ndarray]) -> dict[str, MapImage]:
        """Render the crop's most diagnostic index and a supporting map."""

        def index_map(index: str, title: str) -> MapImage | None:
            raster = cube[index]
            return (
                heatmap(raster, title, INDEX_SCALES[index]) if np.isfinite(raster).any() else None
            )

        if crop_type in _CROP_MAPS:
            primary, secondary = (index_map(*view) for view in _CROP_MAPS[crop_type])
        else:
            primary = index_map("ndvi", "Bitki Sağlığı (NDVI)")
            secondary = difference_map(
                cube["ndvi"] - np.nanmean(cube["ndvi"]), "Parsel Ortalamasından Fark (NDVI)"
            )
        maps = {"primary": primary, "secondary": secondary}
        return {name: image for name, image in maps.items() if image is not None}
