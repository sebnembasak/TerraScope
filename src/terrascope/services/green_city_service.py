"""Urban and land-cover analyses: barren soil, landslides, forest loss and green space."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import numpy as np

from terrascope.analyses.charts import MapImage, class_map, difference_map, rgb_map
from terrascope.analyses.time_windows import same_day_in
from terrascope.config.thresholds import DENSE_FOREST_NDVI, FOREST_LOSS
from terrascope.core.area import AreaLike, as_area
from terrascope.core.imagery import IndexQuery
from terrascope.services.base_service import BaseAnalysisService
from terrascope.services.coverage import require_mostly_clear
from terrascope.services.results import AnalysisResult
from terrascope.services.vegetation import percent_of_valid

FOREST_LOSS_MODE = "forest_cut"


@dataclass(frozen=True)
class _Visualisation:
    """How to read the ready-made colours of a mode's evalscript."""

    title: str
    description: str
    note: str


_VISUALISATIONS = {
    "barren_soil": _Visualisation(
        "Çıplak Toprak Görünümü",
        "Kırmızı tonlar çıplak toprak indeksinin (BSI) yüksek olduğu yerleri gösterir.",
        "Sürülmüş tarla, kuru ot, yol ve yapılar da çıplak toprağa benzer renkte görünebilir. "
        "Yayımlanmış sınırlar bölgeden bölgeye değiştiği için alan oranı verilmez.",
    ),
    "landslide": _Visualisation(
        "Heyelan İzi Görünümü",
        "Turuncu ve kırmızı tonlar bitki örtüsü az olan açık zemini gösterir.",
        "Harita tek bir görüntüye bakar. Taze bir heyelan ile sürülmüş tarla, kaya veya yol aynı "
        "renkte görünür. Yalnızca heyelan olduğunu bildiğiniz bir yamaçta kullanın ve olaydan "
        "önceki bir tarihle karşılaştırın.",
    ),
    "greencity": _Visualisation(
        "Yeşil Şehir Görünümü",
        "NDVI değeri 0.5 veya üzerinde olan yerler yeşile boyanır.",
        "Bu sınır betiği yazan kişinin seçimidir. Seyrek ağaçlar, kuru çimler ve küçük bahçeler "
        "sınırın altında kalabilir. Tarih yaz ortasına veya kışa kaydıkça yeşil alan değişir.",
    ),
}


@dataclass(frozen=True)
class LandCoverStats:
    """Description of a land-cover map.

    Attributes:
        marked_percent: Share of the clear area that is marked, or ``None`` for visualisations
            without a measured limit.
    """

    mode: str
    title: str
    description: str
    note: str
    area_km2: float
    marked_percent: float | None = None


class GreenCityService(BaseAnalysisService):
    def analyze(
        self, area: AreaLike, start: date, end: date, mode: str
    ) -> AnalysisResult[LandCoverStats]:
        """Render the visualisation selected by ``mode``, or measure forest loss.

        Raises:
            NoDataError: If clouds hide most of the area of a forest loss analysis.
        """
        if mode == FOREST_LOSS_MODE:
            return self._forest_loss(area, start, end)
        view = _VISUALISATIONS[mode]
        image = rgb_map(self._imagery.fetch_image(area, start, end, mode), view.title)
        stats = LandCoverStats(
            mode, view.title, view.description, view.note, as_area(area).area_km2
        )
        return AnalysisResult(stats, {"map": image})

    def _forest_loss(
        self, area: AreaLike, start: date, end: date
    ) -> AnalysisResult[LandCoverStats]:
        """Mark dense vegetation whose NDVI fell since the same season of the previous year."""
        # Undetected cloud lowers NDVI, so the highest value of each period is the safer one.
        earlier, later = self._imagery.fetch_indices(
            area,
            [
                IndexQuery(
                    same_day_in(start, start.year - 1), same_day_in(end, end.year - 1), "max_ndvi"
                ),
                IndexQuery(start, end, "max_ndvi"),
            ],
        )
        change = later - earlier
        require_mostly_clear(change, area)
        lost = (earlier >= DENSE_FOREST_NDVI) & (change <= FOREST_LOSS)
        marked = round(percent_of_valid(lost, change), 2)

        charts: dict[str, str | MapImage] = {
            "map": class_map(
                np.where(np.isfinite(change), lost, np.nan),
                "Kayıp İşaretlenen Yerler",
                [("İşaretlenmedi", "#D9D9D9"), ("Sık örtüde belirgin düşüş", "#CB181D")],
            ),
            "change": difference_map(change, "Bir Önceki Yıla Göre NDVI Farkı"),
        }
        stats = LandCoverStats(
            mode=FOREST_LOSS_MODE,
            title="Orman Kaybı Analizi",
            description=(
                "Seçilen dönemin en yüksek NDVI değeri, bir önceki yılın aynı dönemiyle "
                f"karşılaştırılır. Geçen yıl {DENSE_FOREST_NDVI:.1f} veya üzerindeyken en az "
                f"{-FOREST_LOSS:.2f} düşen yerler işaretlenir."
            ),
            note=(
                "Analiz orman haritası kullanmaz. Ürünü değişen veya erken hasat edilen sulu "
                "tarlalar da işaretlenebilir, bu yüzden alanı ormanın içinde çizin. Yangın, "
                "kuraklık ve böcek zararı da düşüşe yol açar. Sınırlar kullanılan betiğin "
                "yazarının seçimidir, saha verisiyle kalibre edilmemiştir."
            ),
            area_km2=as_area(area).area_km2,
            marked_percent=marked,
        )
        return AnalysisResult(stats, charts)
