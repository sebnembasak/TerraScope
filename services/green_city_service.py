"""Urban and land-cover analyses: barren soil, landslides, forest loss and green space."""

from analyses.analysis_functions import calculate_area_size
from analyses.plot_utils import generate_image, plot_heatmap, plot_histogram
from core.sentinel_client import fetch_data
from services.base_service import BaseAnalysisService


class GreenCityService(BaseAnalysisService):
    def analyze(self, bbox_coords, start_date, end_date, mode):
        """Run the analysis selected by ``mode`` and return its HTML report."""
        if mode == "barren_soil":
            return analyze_barren_soil(bbox_coords, start_date, end_date)
        elif mode == "landslide":
            return analyze_landslide(bbox_coords, start_date, end_date)
        elif mode == "forest_cut":
            return analyze_forest_cut(bbox_coords, start_date, end_date)
        elif mode == "greencity":
            return analyze_greencity(bbox_coords, start_date, end_date)
        return ""


def analyze_barren_soil(bbox_coords, start_date, end_date):
    barren_data = fetch_data(bbox_coords, start_date, end_date, "barren_soil")
    barren_img = generate_image(
        barren_data, "Barren Soil Haritası", True, cmap="Reds", vmin=-1, vmax=1
    )
    barren_heatmap = plot_heatmap(barren_data, "heatmap")
    return f"""
    <h3>Barren Soil Analysis</h3>
    <img src='data:image/png;base64,{barren_img}' alt='Barren Soil Haritası'>
    <img src='data:image/png;base64,{barren_heatmap}' alt='Barren Soil Heatmap'>
    """


def analyze_landslide(bbox_coords, start_date, end_date):
    data = fetch_data(bbox_coords, start_date, end_date, "landslide")
    area_size = calculate_area_size(bbox_coords)
    return f"""
    <h3>Landslide Detection Analysis</h3>
    <p>Bu analiz BSI, NDVI ve NDWI kullanarak potansiyel heyelan alanlarını tespit eder.</p>
    <p><b>Analiz Alanı:</b> {area_size:.2f} km²</p>
    <img src="data:image/png;base64,{plot_histogram(data, "Landslide Detection Indicators", "Index Value", "Frequency", "orange")}" alt="Landslide Histogram">
    <img src="data:image/png;base64,{plot_heatmap(data, "Landslide Heatmap")}" alt="Landslide Heatmap">
    """


def analyze_forest_cut(bbox_coords, start_date, end_date):
    data = fetch_data(bbox_coords, start_date, end_date, "forest_cut")
    area_size = calculate_area_size(bbox_coords)
    return f"""
    <h3>Forest Cut Detection Analysis</h3>
    <p>Bitki örtüsü kaybı (NDVI) ile orman kesimi tespiti.</p>
    <p><b>Analiz Alanı:</b> {area_size:.2f} km²</p>
    <img src="data:image/png;base64,{plot_histogram(data, "Vegetation Loss Distribution", "Loss Index", "Frequency", "green")}" alt="Vegetation Loss Histogram">
    <img src="data:image/png;base64,{plot_heatmap(data, "Forest Cut Heatmap")}" alt="Forest Cut Heatmap">
    """


def analyze_greencity(bbox_coords, start_date, end_date):
    data = fetch_data(bbox_coords, start_date, end_date, "greencity")
    area_size = calculate_area_size(bbox_coords)
    return f"""
    <h3>Green City Analysis</h3>
    <p>Green City Index (GCI) ile kentsel yeşil alan analizi.</p>
    <p><b>Analiz Alanı:</b> {area_size:.2f} km²</p>
    <img src="data:image/png;base64,{plot_histogram(data, "Green City Index Distribution", "GCI", "Frequency", "green")}" alt="Green City Histogram">
    <img src="data:image/png;base64,{plot_heatmap(data, "Green City Heatmap")}" alt="Green City Heatmap">
    """
