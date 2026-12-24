"""Urban and land-cover analyses: barren soil, landslides, forest loss and green space."""

from dataclasses import dataclass
from datetime import date

from terrascope.analyses.charts import rgb_map
from terrascope.core.area import AreaLike, as_area
from terrascope.services.base_service import BaseAnalysisService
from terrascope.services.results import AnalysisResult

# Each mode's evalscript returns a ready-made RGB visualisation, so the report shows the
# rendered map rather than statistics over colour values.
_MODES: dict[str, tuple[str, str]] = {
    "barren_soil": ("Çorak Toprak Analizi", "Çıplak ve çorak toprak alanları vurgulanır."),
    "landslide": (
        "Heyelan Bölgesi Analizi",
        "BSI, NDVI ve NDWI ile heyelan izi olabilecek yerler vurgulanır.",
    ),
    "forest_cut": ("Ormansızlaşma Analizi", "Bitki örtüsü kaybı (NDVI) vurgulanır."),
    "greencity": ("Yeşil Şehir Analizi", "Green City Index ile kentsel yeşil alanlar gösterilir."),
}


@dataclass(frozen=True)
class LandCoverStats:
    """Description of a rendered land-cover visualisation."""

    mode: str
    title: str
    description: str
    area_km2: float


class GreenCityService(BaseAnalysisService):
    def analyze(
        self, area: AreaLike, start: date, end: date, mode: str
    ) -> AnalysisResult[LandCoverStats]:
        """Render the visualisation selected by ``mode``."""
        title, description = _MODES[mode]
        image = rgb_map(self._imagery.fetch_image(area, start, end, mode), title)
        stats = LandCoverStats(mode, title, description, as_area(area).area_km2)
        return AnalysisResult(stats, {"map": image})
