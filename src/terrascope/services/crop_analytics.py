"""Growth stage of a crop and what the indices can and cannot show in it.

No stage gets a score: no suitable published limits were found. Cotton trials, for example, compare
plots with well-fertilised ones (Bronson et al., 2020, Agronomy Journal, doi:10.1002/agj2.20120), a
reference that a parcel mean lacks.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date

import numpy as np

from terrascope.config.crops import CROP_CALENDAR_TR, OFF_SEASON_STAGE
from terrascope.utils.errors import InvalidRequestError

INDICES = ("ndvi", "ndre", "ndmi")

_EARLY_CANOPY = (
    "Bitkiler bu dönemde toprağı henüz tam örtmez. İndeksler bitki sağlığı kadar ekim tarihine "
    "ve sıra aralığına da bağlıdır. Haritada düşük kalan yerlerde bitki çıkışını kontrol edin."
)
_NATURAL_DRYING = (
    "Bitki bu dönemde doğal olarak kurur ve indeksler düşer. Düşük değerler tek başına sorun "
    "göstermez. Beklenenden erken kuruma görürseniz sahada kontrol edin."
)

# Leaves age and fall while bolls open (Ren et al., 2020, Remote Sensing 12, 1712).
_LEAF_FALL = (
    "Kozalar açılırken yapraklar yaşlanıp dökülür, yaprak döktürücü uygulaması da bunu "
    "hızlandırır. İndekslerdeki düşüş bu dönemde beklenir."
)
_WATER_SENSITIVE = (
    "Bitki bu dönemde susuzluğa duyarlıdır. NDMI hem bitkinin su içeriğinden hem de örtünün "
    "sıklığından etkilenir. Düşük kalan yerlerde toprak nemini sahada kontrol edin."
)
_OFF_SEASON = (
    "Analiz tarihi bu ürünün gelişim dönemlerinin dışında. Değerler çıplak toprağı, anızı veya "
    "başka bir bitkiyi gösteriyor olabilir."
)


@dataclass(frozen=True)
class CropGuide:
    """Display name of a crop and how to read the indices in each of its growth stages."""

    name: str
    stage_notes: Mapping[str, str]


@dataclass(frozen=True)
class CropObservation:
    """Measured parcel means and the note for the crop's growth stage.

    A mean is ``None`` when the index has no clear pixel.
    """

    crop: str
    stage: str
    stage_note: str
    index_means: Mapping[str, float | None]


CROP_GUIDES: Mapping[str, CropGuide] = {
    "bugday": CropGuide(
        "Buğday",
        {
            "tillering": _EARLY_CANOPY,
            "flowering": (
                "Sapa kalkma ve çiçeklenme verim için belirleyici bir dönemdir. Düşük NDVI'ın "
                "nedeni susuzluk, besin eksikliği, hastalık veya seyrek ekim olabilir. Haritada "
                "düşük kalan yerleri sahada kontrol edin."
            ),
            "ripening": _NATURAL_DRYING,
        },
    ),
    "aycicegi": CropGuide(
        "Ayçiçeği",
        {
            "vegetative": _EARLY_CANOPY,
            "flowering": _WATER_SENSITIVE,
            "maturation": _NATURAL_DRYING,
        },
    ),
    "pamuk": CropGuide(
        "Pamuk",
        {
            "squaring": _EARLY_CANOPY,
            "boll_filling": (
                "NDRE yaprak klorofiliyle ilişkilidir, ancak düşük olması tek başına azot "
                "eksikliğini göstermez. Gübreleme kararından önce yaprak veya toprak analizi "
                "yaptırın."
            ),
            "opening": _LEAF_FALL,
        },
    ),
    "misir": CropGuide(
        "Mısır",
        {
            "V_stage": _EARLY_CANOPY,
            "R_stage": _WATER_SENSITIVE,
            "maturation": _NATURAL_DRYING,
        },
    ),
}


def growth_stage(crop_type: str, day: date) -> str:
    """Return the crop calendar's stage on ``day``, or :data:`OFF_SEASON_STAGE`."""
    month_day = (day.month, day.day)
    for stage, period in CROP_CALENDAR_TR[crop_type]["phenology"].items():
        if period["start"] <= month_day <= period["end"]:
            return stage
    return OFF_SEASON_STAGE


def index_means(rasters: Mapping[str, np.ndarray]) -> dict[str, float | None]:
    """Average each of :data:`INDICES`. The mean is ``None`` when the index has no clear pixel."""
    return {
        index: float(np.nanmean(rasters[index])) if np.isfinite(rasters[index]).any() else None
        for index in INDICES
    }


def observe_crop(crop_type: str, rasters: Mapping[str, np.ndarray], day: date) -> CropObservation:
    """Average the indices over the parcel and add the note for the growth stage.

    Args:
        crop_type: Key of :data:`CROP_GUIDES`.
        rasters: Rasters of :data:`INDICES` by name. NaN marks pixels without a clear observation.
        day: Date that decides the growth stage.

    Raises:
        InvalidRequestError: If ``crop_type`` is unknown.
    """
    if crop_type not in CROP_GUIDES:
        raise InvalidRequestError(
            f"Desteklenmeyen ürün: {crop_type!r}. Geçerli seçenekler: {', '.join(CROP_GUIDES)}."
        )
    guide = CROP_GUIDES[crop_type]
    stage = growth_stage(crop_type, day)
    note = _OFF_SEASON if stage == OFF_SEASON_STAGE else guide.stage_notes[stage]
    return CropObservation(guide.name, stage, note, index_means(rasters))
