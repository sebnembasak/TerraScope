"""Places in a field whose chlorophyll or water level lags behind the field's best plants."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import numpy as np

from terrascope.analyses.charts import RELATIVE_LEVEL, class_map, heatmap
from terrascope.config.thresholds import (
    DEVELOPED_CANOPY_NDVI,
    MOSTLY_SPARSE_PERCENT,
    STRESS_ALTERNATIVE_LEVELS,
    STRESS_LEVEL_PERCENT,
    STRESS_REFERENCE_PERCENTILE,
)
from terrascope.core.area import AreaLike
from terrascope.core.imagery import IndexQuery
from terrascope.services.base_service import BaseAnalysisService
from terrascope.services.coverage import require_mostly_clear
from terrascope.services.notices import APPROXIMATE_NOTICE
from terrascope.services.results import CommentedResult
from terrascope.services.vegetation import percent_of_valid, vegetated_only
from terrascope.utils.errors import NoDataError

_SPARSE, _NEAR_REFERENCE, _LOW_CHLOROPHYLL, _LOW_WATER, _LOW_BOTH = range(5)
_CLASSES = [
    ("Seyrek örtü, değerlendirilmedi", "#E7E1D3"),
    ("Referansa yakın", "#A8D5A2"),
    ("Düşük klorofil", "#F2B701"),
    ("Düşük su", "#2A78D6"),
    ("İkisi de düşük", "#B3261E"),
]


@dataclass(frozen=True)
class PlantStressStats:
    """Shares of the developed canopy, except ``sparse_percent``: a share of all vegetation."""

    low_chlorophyll_percent: float
    low_water_percent: float
    low_both_percent: float
    below_reference_percent: float
    below_alternative_percents: dict[int, float]
    sparse_percent: float
    assessed_pixels: int


def relative_levels(ndre: np.ndarray, msi: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Express chlorophyll and water as a percentage of the field's own reference.

    The reference is the level that only the best plants of the field exceed. MSI falls as leaves
    hold more water, so its ratio is inverted.

    Args:
        ndre: NDRE of the assessed pixels. NaN elsewhere.
        msi: MSI of the same pixels.
    """
    best_ndre = np.nanpercentile(ndre, STRESS_REFERENCE_PERCENTILE)
    best_msi = np.nanpercentile(msi, 100 - STRESS_REFERENCE_PERCENTILE)
    return ndre / best_ndre * 100, best_msi / msi * 100


def generate_stress_commentary(stats: PlantStressStats, date_range: str) -> str:
    """Describe the lagging places and what to check there."""
    lines = [
        f"Bitki Stresi Özeti ({date_range})",
        "",
        f"Tarlanın en iyi bitkilerine göre geride kalan alan: %{stats.below_reference_percent:.0f}",
        f"Düşük klorofil: %{stats.low_chlorophyll_percent:.0f}",
        f"Düşük su: %{stats.low_water_percent:.0f}",
        f"İkisi de düşük: %{stats.low_both_percent:.0f}",
        "",
    ]
    if stats.below_reference_percent == 0:
        lines.append("Tarla içinde belirgin şekilde geride kalan bir yer görülmüyor.")
    else:
        lines.append(
            "Yalnızca klorofilin düşük olduğu yerlerde besin durumuna, yalnızca suyun düşük olduğu "
            "yerlerde sulamaya bakın."
        )
        if stats.low_both_percent > 0:
            lines.append(
                "Saha kontrolüne ikisinin de düşük olduğu kırmızı yerlerden başlayın. Tarla "
                "kenarındaki pikseller yol veya komşu araziyle karıştığı için düşük çıkabilir."
            )
    if stats.sparse_percent > MOSTLY_SPARSE_PERCENT:
        lines.append(
            f"Bitkili alanın %{stats.sparse_percent:.0f}'inde örtü seyrek olduğu için "
            "değerlendirme yapılmadı. Bitkinin daha gelişmiş olduğu bir tarih deneyin."
        )
    lines += [
        "",
        "Bu analiz tarlayı kendi içinde karşılaştırır. Tek ürünlü tek bir tarla çizin: farklı "
        "ürünler veya gelişim dönemleri stres gibi görünür. Tarlanın tamamını eşit etkileyen bir "
        "sorun ise burada görünmez. Sonuç nedeni göstermez ve hastalık teşhisi değildir.",
        "",
        f"Referans, tarladaki değerlerin %{STRESS_REFERENCE_PERCENTILE}'lik dilimidir (Holland ve "
        f"Schepers, 2013). Referansın %{STRESS_LEVEL_PERCENT} düzeyinin altı işaretlenir. Bu "
        "ikinci sınır uygulamanın seçimidir. "
        + " ".join(
            f"Sınır %{level} olsaydı alanın %{percent:.0f} kadarı işaretlenirdi."
            for level, percent in stats.below_alternative_percents.items()
        )
        + " Bu yüzden orana değil, haritada nerelerin geride kaldığına bakın.",
        "",
        f"Not: {APPROXIMATE_NOTICE}",
    ]
    return "\n".join(lines)


class PlantStressService(BaseAnalysisService):
    def analyze(self, area: AreaLike, start: date, end: date) -> CommentedResult[PlantStressStats]:
        """Compare each developed plant canopy pixel with the best ones in the field.

        Raises:
            NoDataError: If clouds hide most of the area or no canopy is developed enough.
        """
        ndvi, ndre, msi = self._imagery.fetch_indices(
            area, [IndexQuery(start, end, index) for index in ("ndvi", "ndre", "msi")]
        )
        combined = ndvi + ndre + msi
        require_mostly_clear(combined, area)
        vegetated = np.isfinite(vegetated_only(combined, ndvi))
        assessed = vegetated & (ndvi >= DEVELOPED_CANOPY_NDVI)
        if not assessed.any():
            raise NoDataError(
                "Bu tarihlerde bitki örtüsü stres değerlendirmesi için henüz çok seyrek. "
                "Bitkinin daha gelişmiş olduğu bir tarih deneyin."
            )

        chlorophyll, water = relative_levels(
            np.where(assessed, ndre, np.nan), np.where(assessed, msi, np.nan)
        )
        low_chlorophyll = chlorophyll < STRESS_LEVEL_PERCENT
        low_water = water < STRESS_LEVEL_PERCENT
        classes = np.select(
            [
                ~vegetated,
                ~assessed,
                low_chlorophyll & low_water,
                low_chlorophyll,
                low_water,
            ],
            [np.nan, _SPARSE, _LOW_BOTH, _LOW_CHLOROPHYLL, _LOW_WATER],
            default=_NEAR_REFERENCE,
        )

        def share(selected: np.ndarray) -> float:
            return round(percent_of_valid(selected, chlorophyll), 2)

        stats = PlantStressStats(
            low_chlorophyll_percent=share(low_chlorophyll),
            low_water_percent=share(low_water),
            low_both_percent=share(low_chlorophyll & low_water),
            below_reference_percent=share(low_chlorophyll | low_water),
            below_alternative_percents={
                level: share((chlorophyll < level) | (water < level))
                for level in STRESS_ALTERNATIVE_LEVELS
            },
            sparse_percent=round(100 - float(assessed.sum() / vegetated.sum()) * 100, 2),
            assessed_pixels=int(assessed.sum()),
        )
        return CommentedResult(
            stats=stats,
            charts={
                "stress_map": class_map(classes, "Referansın Gerisinde Kalan Yerler", _CLASSES),
                "chlorophyll_map": heatmap(
                    chlorophyll, "Klorofil Düzeyi (Referansın %'si)", RELATIVE_LEVEL
                ),
                "water_map": heatmap(water, "Su Düzeyi (Referansın %'si)", RELATIVE_LEVEL),
            },
            commentary=generate_stress_commentary(stats, f"{start} - {end}"),
        )
