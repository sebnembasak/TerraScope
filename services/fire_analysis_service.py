"""Burn severity mapping from pre- and post-fire NBR."""

from dataclasses import dataclass
from datetime import date, timedelta

from matplotlib.colors import ListedColormap

from analyses.burn_severity import SEVERITY_CLASSES, classify, summarize
from analyses.plot_utils import generate_image
from core.area import AreaLike, as_area
from core.sentinel_client import IndexQuery, fetch_data
from services.base_service import BaseAnalysisService
from services.results import AnalysisResult
from utils.errors import NoDataError

PRE_FIRE_DAYS = 90
POST_FIRE_DAYS = 15

_SEVERITY_CMAP = ListedColormap([c.color for c in SEVERITY_CLASSES])


@dataclass(frozen=True)
class DateWindow:
    """Inclusive acquisition window."""

    start: date
    end: date


@dataclass(frozen=True)
class SeverityShare:
    """Share of the analysed area that falls into one burn severity class."""

    label: str
    color: str
    percent: float
    area_km2: float


@dataclass(frozen=True)
class FireStats:
    """Burn statistics; percentages of burned area refer to the cloud-free analysed area."""

    pre_fire: DateWindow
    post_fire: DateWindow
    total_area_km2: float
    analysed_area_km2: float
    analysed_percent: float
    burned_area_km2: float
    burned_percent: float
    severity: tuple[SeverityShare, ...]


def fire_windows(fire_date: date) -> tuple[DateWindow, DateWindow]:
    """Return the inclusive pre-fire and post-fire acquisition windows around ``fire_date``.

    Each window composites the most recent clear observation per pixel, so the pre-fire window
    ends the day before the fire and the post-fire window spans several Sentinel-2 revisits.
    """
    pre = DateWindow(fire_date - timedelta(days=PRE_FIRE_DAYS), fire_date - timedelta(days=1))
    post = DateWindow(fire_date, fire_date + timedelta(days=POST_FIRE_DAYS - 1))
    return pre, post


class FireAnalysisService(BaseAnalysisService):
    def analyze(self, bbox_coords: AreaLike, fire_date: date) -> AnalysisResult[FireStats]:
        """Classify burn severity around ``fire_date``.

        Raises:
            NoDataError: If either window has no imagery or no pixel is clear in both.
        """
        pre, post = fire_windows(fire_date)
        pre_nbr, post_nbr = self.fetch_indices(
            bbox_coords,
            [
                IndexQuery(pre.start.isoformat(), pre.end.isoformat(), "nbr"),
                IndexQuery(post.start.isoformat(), post.end.isoformat(), "nbr"),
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

        dnbr_img = generate_image(delta_nbr, "dNBR Haritası", True, cmap="RdBu_r", vmin=-1, vmax=1)
        severity_img = generate_image(
            classify(delta_nbr),
            "Yangın Şiddeti (USGS dNBR sınıfları)",
            cmap=_SEVERITY_CMAP,
            vmin=-0.5,
            vmax=len(SEVERITY_CLASSES) - 0.5,
        )
        burned_area_img = generate_image(
            fetch_data(bbox_coords, post.start.isoformat(), post.end.isoformat(), "burned_area"),
            "Yanmış Alan Görünümü",
        )

        stats = FireStats(
            pre_fire=pre,
            post_fire=post,
            total_area_km2=total_area,
            analysed_area_km2=analysed_area,
            analysed_percent=min(100.0, analysed_area / total_area * 100),
            burned_area_km2=analysed_area * summary.burned_fraction,
            burned_percent=summary.burned_fraction * 100,
            severity=tuple(
                SeverityShare(cls.label, cls.color, share * 100, analysed_area * share)
                for cls, share in zip(SEVERITY_CLASSES, summary.class_fractions, strict=True)
            ),
        )
        charts = {"severity": severity_img, "dnbr": dnbr_img, "burned_area": burned_area_img}
        return AnalysisResult(stats, charts)
