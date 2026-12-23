"""Urban and land-cover analyses: barren soil, landslides, forest loss and green space."""

from dataclasses import dataclass

from analyses.plot_utils import generate_image
from core.area import AreaLike, as_area
from core.sentinel_client import fetch_data
from services.base_service import BaseAnalysisService
from services.results import AnalysisResult

# Each mode's evalscript returns a ready-made RGB visualisation, so the report shows the
# rendered map rather than statistics over colour values.
_MODES: dict[str, tuple[str, str]] = {
    "barren_soil": ("Çorak Toprak Analizi", "Çıplak ve çorak toprak alanları vurgulanır."),
    "landslide": (
        "Heyelan Bölgesi Analizi",
        "BSI, NDVI ve NDWI ile potansiyel heyelan alanları vurgulanır.",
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
        self, bbox_coords: AreaLike, start_date: str, end_date: str, mode: str
    ) -> AnalysisResult[LandCoverStats]:
        """Render the visualisation selected by ``mode``."""
        title, description = _MODES[mode]
        image = generate_image(fetch_data(bbox_coords, start_date, end_date, mode), title)
        stats = LandCoverStats(mode, title, description, as_area(bbox_coords).area_km2)
        return AnalysisResult(stats, {"map": image})
