"""Crop- and growth-stage-aware parcel risk report."""

import base64
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from io import BytesIO
from typing import Literal

import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns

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


@dataclass(frozen=True)
class _IndexMap:
    index: str
    style: tuple[str, str, float, float]


_NDVI_MAP = _IndexMap("ndvi", ("Bitki Sağlığı (NDVI)", "RdYlGn", 0.0, 1.0))
# Crops without an entry show NDVI and its deviation from the parcel mean.
_CROP_MAPS = {
    "pamuk": (
        _IndexMap("ndre", ("NDRE (Azot/Klorofil Haritası)", "YlGn", 0.2, 0.6)),
        _IndexMap("ndvi", ("Referans NDVI Haritası", "RdYlGn", 0.0, 1.0)),
    ),
    "aycicegi": (
        _IndexMap("ndmi", ("NDMI (Nem İçeriği Haritası)", "RdBu", -0.2, 0.4)),
        _IndexMap("ndvi", ("Vejetasyon Haritası (NDVI)", "RdYlGn", 0.0, 1.0)),
    ),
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

    def _generate_heatmap_b64(self, data, title, cmap="RdYlGn", vmin=0, vmax=1):
        """Render a heatmap as a base64 PNG, or return ``None`` when there is no data."""
        if data is None or np.all(np.isnan(data)):
            return None

        plt.figure(figsize=(6, 5))
        sns.heatmap(
            data,
            cmap=cmap,
            vmin=vmin,
            vmax=vmax,
            cbar=True,
            square=True,
            xticklabels=False,
            yticklabels=False,
        )
        plt.title(title, fontsize=12)
        plt.tight_layout()

        buf = BytesIO()
        plt.savefig(buf, format="png", bbox_inches="tight", dpi=100)
        plt.close()
        return base64.b64encode(buf.getvalue()).decode("utf-8")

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
        primary, secondary = _CROP_MAPS.get(crop_type, (_NDVI_MAP, None))
        maps = {"primary": self._generate_heatmap_b64(cube[primary.index], *primary.style)}
        if secondary is not None:
            maps["secondary"] = self._generate_heatmap_b64(cube[secondary.index], *secondary.style)
        else:
            maps["secondary"] = self._generate_heatmap_b64(
                cube["ndvi"] - index_means["ndvi_mean"],
                "Varyasyon/Anomali Haritası",
                "bwr",
                -0.2,
                0.2,
            )
        return {name: image for name, image in maps.items() if image is not None}
