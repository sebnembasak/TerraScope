"""Seasonal crop health analysis from NDVI and EVI time series."""

from datetime import date

import numpy as np

from analyses.plot_utils import plot_heatmap, plot_histogram, plot_index_series
from analyses.time_series import detect_declines, detect_trend
from analyses.time_windows import series_windows
from core.area import as_area
from core.sentinel_client import IndexQuery
from services.base_service import BaseAnalysisService

MIN_CLEAR_FRACTION = 0.5
# NDVI change per composite window below which a series counts as stable.
TREND_THRESHOLD = 0.01


def _clear_mean(index_2d: np.ndarray, inside_fraction: float = 1.0) -> float:
    """Mean of the clear pixels, or NaN when clouds hide most of the area.

    Args:
        index_2d: Index raster; pixels outside the area or under clouds are NaN.
        inside_fraction: Share of the raster covered by the area of interest.
    """
    if index_2d.size == 0:
        return float("nan")
    valid = np.isfinite(index_2d)
    if valid.mean() < MIN_CLEAR_FRACTION * inside_fraction:
        return float("nan")
    return float(index_2d[valid].mean())


def _calculate_index_ratios(index_2d, thresholds_dict):
    """Return the percentage of valid pixels in each threshold class, summing to 100."""
    if index_2d.size == 0 or np.all(np.isnan(index_2d)):
        return {key: 0.0 for key in thresholds_dict}
    valid_mask = ~np.isnan(index_2d)
    total_valid = np.sum(valid_mask)
    if total_valid == 0:
        return {key: 0.0 for key in thresholds_dict}
    ratios = {}
    keys = list(thresholds_dict.keys())
    upper_bound = thresholds_dict.get(keys[0])
    ratios[keys[0]] = np.sum(index_2d[valid_mask] <= upper_bound)
    for i in range(1, len(keys)):
        lower_bound = thresholds_dict.get(keys[i - 1])
        upper_bound = thresholds_dict.get(keys[i])
        ratios[keys[i]] = np.sum(
            (index_2d[valid_mask] > lower_bound) & (index_2d[valid_mask] <= upper_bound)
        )
    final_ratios = {k: (v / total_valid) * 100.0 for k, v in ratios.items()}
    current_sum = sum(final_ratios.values())
    if current_sum > 0:
        scaling_factor = 100.0 / current_sum
        final_ratios = {k: v * scaling_factor for k, v in final_ratios.items()}
    return final_ratios


def get_health_grade(mean_value):
    """Map a mean NDVI to a letter grade."""
    if mean_value >= 0.6:
        return "A+ (Mükemmel)"
    elif mean_value >= 0.45:
        return "A (Çok İyi)"
    elif mean_value >= 0.3:
        return "B (İyi)"
    elif mean_value >= 0.15:
        return "C (Orta Stres)"
    else:
        return "D (Yüksek Stres/Çıplak Toprak)"


def generate_advanced_recommendations(ndvi_ratios, trend_ndvi):
    """Build recommendations from the NDVI trend and the share of severely stressed area."""
    recs = []

    if trend_ndvi < -TREND_THRESHOLD:
        recs.append(
            f"📉 Negatif Trend: NDVI, analiz süresince belirgin bir düşüş (dönem başına ortalama {trend_ndvi:+.3f}) gösteriyor. Hızla kötüleşen sağlık durumu, ciddi bir soruna işaret edebilir."
        )
    elif trend_ndvi > TREND_THRESHOLD:
        recs.append(
            f"📈 Pozitif Trend: NDVI, analiz süresince belirgin bir artış (dönem başına ortalama {trend_ndvi:+.3f}) gösteriyor. Bitki sağlığınızın iyileşme yolunda olduğunu gösterir."
        )
    else:
        recs.append(
            "↔️ Sabit Trend: NDVI, analiz süresince stabil görünüyor. Önemli bir değişim sinyali yok."
        )

    if ndvi_ratios.get("severe_stress", 0) > 20:
        recs.append(
            f"🚨 Kritik UYARI: Alanın %{ndvi_ratios['severe_stress']:.1f}'si Şiddetli Stres altında. Acil saha kontrolü ve müdahale (sulama/gübre/ilaç) önerilir."
        )

    return recs


# Upper bounds of each class, in ascending order.
NDVI_THRESHOLDS_DICT = {
    "severe_stress": 0.2,
    "moderate_stress": 0.3,
    "mild_stress": 0.5,
    "healthy": 1.0,
}
EVI_THRESHOLDS_DICT = {
    "düşük_biokütle": 0.1,
    "orta_gelişim": 0.25,
    "yüksek_canlılık": 0.45,
    "çok_yüksek_gelişim": 1.0,
}
MAX_NDVI_THRESHOLDS_DICT = {
    "düşük_potansiyel": 0.3,
    "orta_potansiyel": 0.5,
    "yüksek_potansiyel": 0.7,
    "mükemmel_potansiyel": 1.0,
}


def _time_series_section(
    dates: list[date], ndvi_series: list[float], evi_series: list[float]
) -> str:
    """Build the report section with the series chart and its text equivalent."""
    heading = """
                    <h3 class="section-heading-inner" style="margin-top: 30px;"><i class="fas fa-chart-line"></i> Zaman İçinde Değişim</h3>
                    """
    if np.isfinite(ndvi_series).sum() < 2:
        return f"""{heading}
                    <p>Zaman serisi için en az iki dönemde bulutsuz gözlem gerekir. Daha uzun bir tarih aralığı seçin.</p>
                    """

    declines = detect_declines(ndvi_series)
    chart = plot_index_series(
        dates, {"NDVI": ndvi_series, "EVI": evi_series}, [i for i, _ in declines]
    )
    summary = ", ".join(
        f"{day:%d.%m.%Y}: {value:.2f}" if np.isfinite(value) else f"{day:%d.%m.%Y}: veri yok"
        for day, value in zip(dates, ndvi_series, strict=True)
    )
    notes = "".join(
        f"<li>{dates[i]:%d.%m.%Y} tarihinde biten dönemde NDVI {abs(change):.2f} düştü. Hasat veya olgunlaşma dönemi değilse sahada kontrol edin.</li>"
        for i, change in declines
    )
    return f"""{heading}
                    <img src='data:image/png;base64,{chart}' alt='NDVI dönem ortalamaları: {summary}' style="width: 100%; max-width: 900px; display: block; margin: 0 auto;">
                    <p style="font-size: 0.9em;">Her nokta, o tarihte biten dönemin alan ortalamasıdır. Çizgideki boşluk, dönemde yeterli bulutsuz gözlem olmadığını gösterir.</p>
                    <ul style="list-style-type: square; padding-left: 20px;">{notes}</ul>
                    """


class AnalysisService(BaseAnalysisService):
    def analyze(self, bbox_coords, start_date, end_date):
        windows = series_windows(date.fromisoformat(start_date), date.fromisoformat(end_date))
        dates = [last for _, last in windows]

        queries = [
            IndexQuery(first.isoformat(), last.isoformat(), index)
            for first, last in windows
            for index in ("ndvi", "evi")
        ]
        queries.append(IndexQuery(start_date, end_date, "max_ndvi"))
        *window_rasters, max_ndvi_stats_data = self.fetch_indices(bbox_coords, queries)
        ndvi_rasters, evi_rasters = window_rasters[0::2], window_rasters[1::2]

        inside = as_area(bbox_coords).inside_fraction
        ndvi_series = [_clear_mean(raster, inside) for raster in ndvi_rasters]
        evi_series = [_clear_mean(raster, inside) for raster in evi_rasters]

        trend_ndvi = detect_trend(ndvi_series)

        # The latest window already holds the most recent clear observation per pixel, so the
        # current-state statistics reuse it instead of rescanning the whole range.
        ndvi_stats_data, evi_stats_data = ndvi_rasters[-1], evi_rasters[-1]

        stats = {}
        for name, data in [
            ("NDVI", ndvi_stats_data),
            ("EVI", evi_stats_data),
            ("MAX NDVI", max_ndvi_stats_data),
        ]:
            valid_data = data[~np.isnan(data)]
            if valid_data.size == 0:
                stats[name] = {"mean": 0.0, "stddev": 0.0, "min": 0.0, "max": 0.0}
            else:
                stats[name] = {
                    "mean": np.nanmean(data),
                    "stddev": np.nanstd(data),
                    "min": np.nanmin(data),
                    "max": np.nanmax(data),
                }

        ndvi_ratios = _calculate_index_ratios(ndvi_stats_data, NDVI_THRESHOLDS_DICT)
        evi_ratios = _calculate_index_ratios(evi_stats_data, EVI_THRESHOLDS_DICT)
        max_ndvi_ratios = _calculate_index_ratios(max_ndvi_stats_data, MAX_NDVI_THRESHOLDS_DICT)

        plots = {}
        for name, data, color in [
            ("NDVI", ndvi_stats_data, "g"),
            ("EVI", evi_stats_data, "b"),
            ("MAX NDVI", max_ndvi_stats_data, "y"),
        ]:
            plots[f"{name}_histogram"] = plot_histogram(
                data, f"{name} Dağılımı", f"{name} Değeri", "Frekans", color
            )
            plots[f"{name}_heatmap"] = plot_heatmap(data, f"{name} Isı Haritası")

        recommendations = generate_advanced_recommendations(ndvi_ratios, trend_ndvi)

        ndvi_mean = stats["NDVI"]["mean"]
        evi_mean = stats["EVI"]["mean"]
        ndvi_stddev = stats["NDVI"]["stddev"]

        def get_grade_color(grade):
            if "A+" in grade:
                return "grade-A-plus"
            if "A" in grade:
                return "grade-A"
            if "B" in grade:
                return "grade-B"
            if "C" in grade:
                return "grade-C"
            return "grade-D"

        analysis_html = f"""
                <style>
                    /* Not Dereceleri */
                    .grade-box {{ display: inline-block; padding: 6px 12px; border-radius: 6px; color: var(--white); font-weight: bold; font-size: 1.1em; }}
                    .grade-A-plus {{ background-color: var(--info-color); }} /* Turkuaz */
                    .grade-A {{ background-color: var(--success-color); }} /* Yeşil */
                    .grade-B {{ background-color: var(--info-color); color: var(--text-color); }} /* Turuncu */
                    .grade-C {{ background-color: #FD7E14; }} /* Koyu Turuncu */
                    .grade-D {{ background-color: var(--danger-color); }} /* Kırmızı */

                    /* Kart Stili */
                    .stat-summary-card {{ border: 1px solid var(--border-color); border-left: 5px solid; padding: var(--spacing); border-radius: var(--border-radius); box-shadow: 0 2px 4px rgba(0, 0, 0, 0.03); }}
                    .stat-value {{ font-size: 1.3em; font-weight: bold; color: var(--primary-color); }}
                    .section-heading-inner {{ background-color: var(--light-bg); padding: 10px; border-radius: 4px; margin-top: 20px; font-size: 1.2em; color: var(--primary-color); border-bottom: 2px solid var(--border-color);}}

                    /* İstatistik/Görsel Düzeni */
                    .metric-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: var(--spacing); margin-bottom: var(--spacing); }}
                    .data-grid {{ display: flex; gap: var(--spacing); margin-top: var(--spacing); }}
                    .stat-list {{ width: 30%; }}
                    .visual-area {{ width: 70%; display: flex; gap: 10px; }}
                    .visual-area img {{ width: 50%; border-radius: 6px; border: 1px solid var(--border-color); }}
                    .alert-homogeneity {{ border: 1px solid #B8DAFF; background-color: #E8F7FF; padding: 15px; border-radius: var(--border-radius); color: #004d40; font-size: 0.95em; }}

                    h4 {{ color: var(--primary-color); margin-top: 0; margin-bottom: 10px; }}
                    h5 {{ color: var(--info-color); border-top: 1px solid var(--border-color); padding-top: 10px; margin-top: 20px; }}
                    ul {{ list-style-type: none; padding-left: 0; }}
                    li {{ margin-bottom: 5px; }}
                </style>

                <div class="analysis-report">
                    <h2 class="section-heading-inner" style="font-size: 1.5em; text-align: left;"><i class="fas fa-seedling"></i> Gelişmiş Tarımsal Analiz Raporu</h2>

                    <h3 style="color: var(--secondary-color); margin-top: 30px;"><i class="fas fa-tachometer-alt"></i> Hızlı Yönlendirme Metrikleri</h3>
                    <div class="metric-grid">
                        <div class="stat-summary-card" style="border-left-color: var(--success-color);">
                            <p>Genel Sağlık Notu (NDVI)</p>
                            <span class="grade-box {get_grade_color(get_health_grade(ndvi_mean))}">
                                {get_health_grade(ndvi_mean)}
                            </span>
                            <p style="margin-top:10px;">Ortalama: <span class="stat-value">{ndvi_mean:.3f}</span></p>
                        </div>
                        <div class="stat-summary-card" style="border-left-color: #007BFF;">
                            <p>Biokütle Gelişim Notu (EVI)</p>
                            <span class="grade-box {get_grade_color(get_health_grade(evi_mean))}">
                                {get_health_grade(evi_mean)}
                            </span>
                            <p style="margin-top:10px;">Ortalama: <span class="stat-value">{evi_mean:.3f}</span></p>
                        </div>
                        <div class="stat-summary-card alert-homogeneity">
                            <strong><i class="fas fa-arrows-alt-h"></i> Homojenlik Analizi</strong>
                            <p>Standart Sapma: <span style="font-size: 1.3em; font-weight: bold;">{ndvi_stddev:.3f}</span></p>
                            <p style="margin-top:5px;">Düşük sapma homojen (tek tip) büyümeyi işaret ederken, yüksek sapma heterojen büyümeyi gösterir.</p>
                        </div>
                    </div>

                    <h3 class="section-heading-inner" style="margin-top: 30px;"><i class="fas fa-exclamation-triangle"></i> Otomatik Uzman Önerileri</h3>
                    <ul style="list-style-type: square; padding-left: 20px;">
                    {"".join(f'<li style="margin-bottom: 10px;">{rec}</li>' for rec in recommendations)}
                    </ul>
                    {_time_series_section(dates, ndvi_series, evi_series)}
                    <h3 class="section-heading-inner" style="margin-top: 30px;"><i class="fas fa-chart-bar"></i> Genel İstatistikler ve Dağılımlar</h3>
                    """
        for name, values in stats.items():
            analysis_html += f"""
                    <div style="border: 1px solid var(--border-color); border-radius: var(--border-radius); padding: var(--spacing); margin-bottom: calc(var(--spacing) * 2); background-color: var(--white);">
                        <h4>{name} Analizi</h4>
                        <div class="data-grid">
                            <div class="stat-list">
                                <ul>
                                    <li><i class="fas fa-asterisk"></i> Ortalama: <span class="stat-value">{values["mean"]:.3f}</span></li>
                                    <li><i class="fas fa-wave-square"></i> Std. Sapma: {values["stddev"]:.3f}</li>
                                    <li><i class="fas fa-arrow-down"></i> Minimum: {values["min"]:.3f}</li>
                                    <li><i class="fas fa-arrow-up"></i> Maksimum: {values["max"]:.3f}</li>
                                </ul>
                            </div>
                            <div class="visual-area">
                                <img src='data:image/png;base64,{plots[f"{name}_histogram"]}' alt='{name} Histogram' title='{name} Değerlerinin Dağılımı'>
                                <img src='data:image/png;base64,{plots[f"{name}_heatmap"]}' alt='{name} Isı Haritası' title='{name} Değerlerinin Uzamsal Dağılımı'>
                            </div>
                        </div>
                    """
            if name == "NDVI":
                ratios = ndvi_ratios
                thresholds = NDVI_THRESHOLDS_DICT
                analysis_html += f"""
                        <h5 style="color: var(--primary-color); border-top: 1px solid var(--border-color); padding-top: 10px;">NDVI Kapsama Alanı Oranları</h5>
                        <ul style="list-style-type: circle; padding-left: 20px;">
                            <li style="color: var(--success-color);">Sağlıklı Bitki Örtüsü (> {thresholds["mild_stress"]:.1f}): <strong>{ratios["healthy"]:.2f}%</strong></li>
                            <li>Hafif Stres ({thresholds["moderate_stress"]:.1f} - {thresholds["mild_stress"]:.1f}): {ratios["mild_stress"]:.2f}%</li>
                            <li>Orta Derece Stres ({thresholds["severe_stress"]:.1f} - {thresholds["moderate_stress"]:.1f}): {ratios["moderate_stress"]:.2f}%</li>
                            <li style="color: var(--danger-color); font-weight: bold;">Şiddetli Stres (≤ {thresholds["severe_stress"]:.1f}): <strong>{ratios["severe_stress"]:.2f}%</strong></li>
                        </ul>
                        """
            elif name == "EVI":
                ratios = evi_ratios
                thresholds = EVI_THRESHOLDS_DICT
                analysis_html += f"""
                        <h5 style="color: var(--primary-color); border-top: 1px solid var(--border-color); padding-top: 10px;">EVI Büyüme Aşamaları</h5>
                        <ul style="list-style-type: circle; padding-left: 20px;">
                            <li style="color: var(--success-color);">Çok Yüksek Gelişim (> {thresholds["yüksek_canlılık"]:.2f}): {ratios["çok_yüksek_gelişim"]:.2f}%</li>
                            <li>Yüksek Canlılık ({thresholds["orta_gelişim"]:.2f} - {thresholds["yüksek_canlılık"]:.2f}): {ratios["yüksek_canlılık"]:.2f}%</li>
                            <li>Orta Gelişim ({thresholds["düşük_biokütle"]:.2f} - {thresholds["orta_gelişim"]:.2f}): {ratios["orta_gelişim"]:.2f}%</li>
                            <li style="color: var(--secondary-color);">Düşük Biokütle (≤ {thresholds["düşük_biokütle"]:.2f}): {ratios["düşük_biokütle"]:.2f}%</li>
                        </ul>
                        """
            elif name == "MAX NDVI":
                ratios = max_ndvi_ratios
                thresholds = MAX_NDVI_THRESHOLDS_DICT
                analysis_html += f"""
                        <h5 style="color: var(--primary-color); border-top: 1px solid var(--border-color); padding-top: 10px;">MAX NDVI Potansiyel Alanları</h5>
                        <ul style="list-style-type: circle; padding-left: 20px;">
                            <li style="color: var(--success-color);">Mükemmel Potansiyel (> {thresholds["yüksek_potansiyel"]:.1f}): <strong>{ratios["mükemmel_potansiyel"]:.2f}%</strong></li>
                            <li>Yüksek Potansiyel ({thresholds["orta_potansiyel"]:.1f} - {thresholds["yüksek_potansiyel"]:.1f}): {ratios["yüksek_potansiyel"]:.2f}%</li>
                            <li>Orta Potansiyel ({thresholds["düşük_potansiyel"]:.1f} - {thresholds["orta_potansiyel"]:.1f}): {ratios["orta_potansiyel"]:.2f}%</li>
                            <li style="color: var(--secondary-color);">Düşük Potansiyel (≤ {thresholds["düşük_potansiyel"]:.1f}): {ratios["düşük_potansiyel"]:.2f}%</li>
                        </ul>
                        """
            analysis_html += "</div>"
        analysis_html += "</div>"
        return analysis_html
