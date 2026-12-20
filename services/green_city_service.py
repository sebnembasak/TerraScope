"""Urban and land-cover analyses: barren soil, landslides, forest loss and green space."""

from analyses.analysis_functions import calculate_area_size
from analyses.plot_utils import generate_image
from core.sentinel_client import fetch_data
from services.base_service import BaseAnalysisService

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


class GreenCityService(BaseAnalysisService):
    def analyze(self, bbox_coords, start_date, end_date, mode):
        """Render the visualisation selected by ``mode`` and return its HTML report."""
        title, description = _MODES[mode]
        image = generate_image(fetch_data(bbox_coords, start_date, end_date, mode), title)
        area_size = calculate_area_size(bbox_coords)
        return f"""
    <h3>{title}</h3>
    <p>{description}</p>
    <p><b>Analiz Alanı:</b> {area_size:.2f} km²</p>
    <img src="data:image/png;base64,{image}" alt="{title}">
    """
