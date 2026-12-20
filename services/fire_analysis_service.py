"""Burn severity mapping from pre- and post-fire NBR."""

from datetime import datetime

import numpy as np
import pandas as pd

from analyses.analysis_functions import calculate_area_size
from analyses.plot_utils import generate_image, plot_heatmap
from core.sentinel_client import fetch_data
from services.base_service import BaseAnalysisService
from utils.normalizer import normalize_nbr


class FireAnalysisService(BaseAnalysisService):
    def analyze(self, bbox_coords, fire_date):
        """Map dNBR around ``fire_date`` and return the burnt area as an HTML report."""
        baseline_start = datetime.strptime(fire_date, "%Y-%m-%d") - pd.DateOffset(months=3)
        baseline_end = datetime.strptime(fire_date, "%Y-%m-%d") - pd.DateOffset(days=3)
        post_fire_start = datetime.strptime(fire_date, "%Y-%m-%d")
        post_fire_end = datetime.strptime(fire_date, "%Y-%m-%d") + pd.DateOffset(days=3)

        baseline_nbr = fetch_data(
            bbox_coords,
            baseline_start.strftime("%Y-%m-%d"),
            baseline_end.strftime("%Y-%m-%d"),
            "nbr",
        )
        post_nbr = fetch_data(
            bbox_coords,
            post_fire_start.strftime("%Y-%m-%d"),
            post_fire_end.strftime("%Y-%m-%d"),
            "nbr",
        )

        baseline_nbr_normalized = normalize_nbr(baseline_nbr)
        post_nbr_normalized = normalize_nbr(post_nbr)
        delta_nbr = baseline_nbr_normalized - post_nbr_normalized
        threshold = np.mean(delta_nbr) + np.std(delta_nbr)
        burnt_mask = delta_nbr > threshold

        dNBR_img = generate_image(delta_nbr, "dNBR Haritası", True, cmap="RdBu_r", vmin=-1, vmax=1)
        burnt_mask_img = generate_image(
            burnt_mask, "Yanmış Alan Maskelemesi", True, cmap="Reds", vmin=0, vmax=1
        )

        burned_area_data = fetch_data(
            bbox_coords,
            post_fire_start.strftime("%Y-%m-%d"),
            post_fire_end.strftime("%Y-%m-%d"),
            "burned_area",
        )
        # The burned-area evalscript paints burnt pixels pure red over a true-colour image.
        burned_area_img = generate_image(burned_area_data, "Yanmış Alan Haritalaması")

        if burned_area_data.ndim == 3 and burned_area_data.shape[2] >= 3:
            red = burned_area_data[..., 0].astype(np.float32)
            green = burned_area_data[..., 1].astype(np.float32)
            # UINT8 responses arrive in 0-255.
            if np.nanmax(red) > 1.5:
                red = red / 255.0
                green = green / 255.0
            burnt_mask_pixel = (red >= 0.95) & (green < 0.10)
            burnt_pixel_count = int(np.sum(burnt_mask_pixel))
            total_pixel_count = red.size
        else:
            burnt_pixel_count = int(np.sum(burnt_mask))
            total_pixel_count = burnt_mask.size
        burnt_area_percentage = (burnt_pixel_count / total_pixel_count) * 100

        total_area = calculate_area_size(bbox_coords)
        burnt_area = burnt_area_percentage * total_area / 100

        heatmap_img = plot_heatmap(delta_nbr, "dNBR Heatmap")
        analysis_html = f"""
            <h3>Yangın Analizi</h3>

            <h4>Yanmış Alan Görüntüsü</h4>
            <img src='data:image/png;base64,{burned_area_img}' alt='Yanmış Alan Görüntüsü'>

            <h4>Yanmış Alan Maskelemesi</h4>
            <img src='data:image/png;base64,{burnt_mask_img}' alt='Yanmış Alan Maskesi'>

            <h4>dNBR Görüntüsü</h4>
            <img src='data:image/png;base64,{dNBR_img}' alt='dNBR Görüntüsü'>

            <h4>dNBR Heatmap</h4>
            <img src='data:image/png;base64,{heatmap_img}' alt='dNBR Heatmap'>

            <h4>Yanmış Alan Analizi</h4>
            <p>Toplam Alan: {total_area:.2f} km²</p>
            <p>Yanmış Alan: {burnt_area:.2f} km²</p>
            <p>Yanmış Alan Yüzdesi: {burnt_area_percentage:.2f}%</p>
        """
        return analysis_html
