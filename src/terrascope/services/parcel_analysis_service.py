"""Measured index values of a parcel, read for its crop and growth stage."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date

import numpy as np

from terrascope.analyses.charts import INDEX_SCALES, MapImage, difference_map, heatmap
from terrascope.config.crops import CROP_CALENDAR_TR, REGION_LABELS, STAGE_LABELS
from terrascope.core.area import AreaLike, as_area
from terrascope.services.base_service import BaseAnalysisService
from terrascope.services.coverage import is_mostly_clear, require_mostly_clear
from terrascope.services.crop_analytics import INDICES, index_means, observe_crop
from terrascope.services.results import AnalysisResult
from terrascope.utils.errors import NoDataError

# The page asks for a single date, so there is no range to widen.
_CLOUDY_MESSAGE = (
    "Seçilen tarihten önceki haftalarda parselin yeterince bulutsuz bir görüntüsü yok. "
    "Başka bir tarih deneyin."
)


@dataclass(frozen=True)
class YearlyMeans:
    """Parcel means before the same calendar day of one year; ``None`` marks a cloudy parcel."""

    year: int
    ndvi: float | None
    ndre: float | None
    ndmi: float | None


@dataclass(frozen=True)
class ParcelAnalysisStats:
    """Index means of one parcel and how to read them.

    Attributes:
        calendar_region: Region whose crop calendar set the stage, not the parcel's location.
        stage_note: What the indices can and cannot show in this stage.
        index_means: Parcel means; ``None`` when the index has no clear pixel.
        same_crop_years: Earlier years in which, according to the user, the parcel held this crop.
            They carry no rating: the few years available cannot support one, and weather, variety
            and sowing date differ between them.
    """

    crop: str
    analysis_date: date
    stage: str
    stage_label: str
    calendar_region: str
    stage_note: str
    index_means: Mapping[str, float | None]
    same_crop_years: tuple[YearlyMeans, ...]


def _same_day(day: date, year: int) -> date:
    """Move ``day`` to another year; February 29 becomes February 28 where it does not exist."""
    try:
        return day.replace(year=year)
    except ValueError:
        return day.replace(year=year, day=28)


# Index and title of the primary and supporting maps. Other crops show NDVI and its deviation
# from the parcel mean.
_CROP_MAPS = {
    "pamuk": (("ndre", "NDRE (Klorofil Haritası)"), ("ndvi", "Referans NDVI Haritası")),
    "aycicegi": (("ndmi", "NDMI (Nem İçeriği Haritası)"), ("ndvi", "Vejetasyon Haritası (NDVI)")),
}


class ParcelAnalysisService(BaseAnalysisService):
    def analyze(
        self,
        area: AreaLike,
        crop_type: str,
        analysis_date: date,
        same_crop_years: Sequence[int] = (),
    ) -> AnalysisResult[ParcelAnalysisStats]:
        """Measure the parcel and describe the growth stage of ``crop_type`` on the date.

        Args:
            area: Parcel to measure.
            crop_type: Crop in the parcel on ``analysis_date``.
            analysis_date: Last day of the observation window.
            same_crop_years: Earlier years to measure before the same calendar day.

        Raises:
            NoDataError: If clouds hide most of the parcel in the weeks before the date.
        """
        years = sorted(same_crop_years)
        targets = [analysis_date, *(_same_day(analysis_date, year) for year in years)]
        cube, *earlier = self._imagery.fetch_cubes(area, targets)
        if cube is None:
            raise NoDataError(_CLOUDY_MESSAGE)
        require_mostly_clear(cube["ndvi"], area, _CLOUDY_MESSAGE)

        observation = observe_crop(crop_type, cube, analysis_date)
        stats = ParcelAnalysisStats(
            crop=observation.crop,
            analysis_date=analysis_date,
            stage=observation.stage,
            stage_label=STAGE_LABELS[observation.stage],
            calendar_region=REGION_LABELS[CROP_CALENDAR_TR[crop_type]["region_default"]],
            stage_note=observation.stage_note,
            index_means={f"{name}_mean": mean for name, mean in observation.index_means.items()},
            same_crop_years=tuple(
                self._yearly_means(area, year, past)
                for year, past in zip(years, earlier, strict=True)
            ),
        )
        return AnalysisResult(stats, self._render_maps(crop_type, cube))

    @staticmethod
    def _yearly_means(
        area: AreaLike, year: int, cube: Mapping[str, np.ndarray] | None
    ) -> YearlyMeans:
        if cube is None or not is_mostly_clear(cube["ndvi"], as_area(area).inside_fraction):
            return YearlyMeans(year, **dict.fromkeys(INDICES))
        return YearlyMeans(year, **index_means(cube))

    def _render_maps(self, crop_type: str, cube: Mapping[str, np.ndarray]) -> dict[str, MapImage]:
        """Render the most relevant index of the crop and a supporting map."""

        def index_map(index: str, title: str) -> MapImage | None:
            raster = cube[index]
            return (
                heatmap(raster, title, INDEX_SCALES[index]) if np.isfinite(raster).any() else None
            )

        if crop_type in _CROP_MAPS:
            primary, secondary = (index_map(*view) for view in _CROP_MAPS[crop_type])
        else:
            primary = index_map("ndvi", "Bitki Örtüsü (NDVI)")
            secondary = difference_map(
                cube["ndvi"] - np.nanmean(cube["ndvi"]), "Parsel Ortalamasından Fark (NDVI)"
            )
        maps = {"primary": primary, "secondary": secondary}
        return {name: image for name, image in maps.items() if image is not None}
