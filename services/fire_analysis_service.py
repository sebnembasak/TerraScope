"""Burn severity mapping from pre- and post-fire NBR."""

from datetime import date, timedelta

from matplotlib.colors import ListedColormap

from analyses.burn_severity import SEVERITY_CLASSES, classify, summarize
from analyses.plot_utils import generate_image
from core.area import as_area
from core.sentinel_client import IndexQuery, fetch_data
from services.base_service import BaseAnalysisService
from utils.errors import NoDataError

PRE_FIRE_DAYS = 90
POST_FIRE_DAYS = 15

_SEVERITY_CMAP = ListedColormap([c.color for c in SEVERITY_CLASSES])


def fire_windows(fire_date: date) -> tuple[tuple[date, date], tuple[date, date]]:
    """Return the inclusive pre-fire and post-fire acquisition windows around ``fire_date``.

    Each window composites the most recent clear observation per pixel, so the pre-fire window
    ends the day before the fire and the post-fire window spans several Sentinel-2 revisits.
    """
    pre = (fire_date - timedelta(days=PRE_FIRE_DAYS), fire_date - timedelta(days=1))
    post = (fire_date, fire_date + timedelta(days=POST_FIRE_DAYS - 1))
    return pre, post


class FireAnalysisService(BaseAnalysisService):
    def analyze(self, bbox_coords, fire_date):
        """Classify burn severity around ``fire_date`` and return an HTML report."""
        (pre_start, pre_end), (post_start, post_end) = fire_windows(date.fromisoformat(fire_date))
        pre_nbr, post_nbr = self.fetch_indices(
            bbox_coords,
            [
                IndexQuery(pre_start.isoformat(), pre_end.isoformat(), "nbr"),
                IndexQuery(post_start.isoformat(), post_end.isoformat(), "nbr"),
            ],
        )
        if pre_nbr.size == 0 or post_nbr.size == 0:
            raise NoDataError("Yangın öncesi veya sonrası için uydu görüntüsü bulunamadı.")

        delta_nbr = pre_nbr - post_nbr
        summary = summarize(delta_nbr)
        if summary.valid_fraction == 0:
            raise NoDataError(
                "Seçilen dönemlerde bulutsuz gözlem bulunamadı. Farklı bir tarih deneyin."
            )

        area = as_area(bbox_coords)
        total_area = area.area_km2
        analysed_area = area.bbox_area_km2 * summary.valid_fraction
        burned_area = analysed_area * summary.burned_fraction

        dnbr_img = generate_image(delta_nbr, "dNBR Haritası", True, cmap="RdBu_r", vmin=-1, vmax=1)
        severity_img = generate_image(
            classify(delta_nbr),
            "Yangın Şiddeti (USGS dNBR sınıfları)",
            cmap=_SEVERITY_CMAP,
            vmin=-0.5,
            vmax=len(SEVERITY_CLASSES) - 0.5,
        )
        burned_area_img = generate_image(
            fetch_data(bbox_coords, post_start.isoformat(), post_end.isoformat(), "burned_area"),
            "Yanmış Alan Görünümü",
        )

        rows = "".join(
            f"<tr><td><span style='display:inline-block;width:12px;height:12px;"
            f"background:{cls.color};margin-right:6px'></span>{cls.label}</td>"
            f"<td>%{share * 100:.2f}</td><td>{analysed_area * share:.2f} km²</td></tr>"
            for cls, share in zip(SEVERITY_CLASSES, summary.class_fractions, strict=True)
        )

        return f"""
            <h3>Yangın Analizi</h3>
            <p>Yangın öncesi: {pre_start:%d.%m.%Y} – {pre_end:%d.%m.%Y} ·
               Yangın sonrası: {post_start:%d.%m.%Y} – {post_end:%d.%m.%Y}</p>

            <h4>Yangın Şiddeti</h4>
            <img src='data:image/png;base64,{severity_img}' alt='Yangın şiddeti haritası'>
            <table>
                <tr><th>Sınıf</th><th>Pay</th><th>Alan</th></tr>
                {rows}
            </table>

            <h4>dNBR Haritası</h4>
            <img src='data:image/png;base64,{dnbr_img}' alt='dNBR haritası'>

            <h4>Yanmış Alan Görünümü</h4>
            <img src='data:image/png;base64,{burned_area_img}' alt='Yanmış alan görünümü'>

            <h4>Özet</h4>
            <p>Toplam alan: {total_area:.2f} km²</p>
            <p>Bulutsuz analiz edilen alan: {analysed_area:.2f} km²
               (%{min(100.0, analysed_area / total_area * 100):.1f})</p>
            <p>Yanmış alan (dNBR ≥ 0.1): {burned_area:.2f} km²
               (%{summary.burned_fraction * 100:.2f})</p>
        """
