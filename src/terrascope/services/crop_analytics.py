"""Rule-based, growth-stage-aware risk assessment for individual crops."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import date

import numpy as np

from terrascope.config import thresholds as limits
from terrascope.config.crops import CROP_CALENDAR_TR, OFF_SEASON_STAGE
from terrascope.utils.errors import InvalidRequestError

_NATURAL_DRYING = (
    "Bitki bu dönemde doğal olarak kurur ve NDVI düşer; risk skoru hesaplanmadı. "
    "Beklenenden erken kuruma görürseniz sahada kontrol edin."
)

# Published limits for these stages compare a field with a well-fertilised strip in it: sunflower
# (2021, Agronomy Journal 113, doi:10.1002/agj2.20685) and cotton (Bronson et al., 2020,
# doi:10.1002/agj2.20120). A parcel mean has no such reference.
_EARLY_CANOPY = (
    "Bitkiler bu dönemde toprağı henüz tam örtmez; indeksler bitki sağlığı kadar ekim tarihine "
    "ve sıra aralığına da bağlıdır. Güvenilir bir sınır değer olmadığı için risk skoru "
    "hesaplanmadı. Bitki örtüsü yeterince geliştiyse Bitki Stresi analizi, tarlanın geride kalan "
    "yerlerini gösterir."
)

# Leaves age and fall while bolls open (Ren et al., 2020, Remote Sensing 12, 1712).
_LEAF_FALL = (
    "Kozalar açılırken yapraklar yaşlanıp dökülür, yaprak döktürücü uygulaması da bunu "
    "hızlandırır. İndekslerdeki düşüş bu dönemde beklenir; risk skoru hesaplanmadı."
)


@dataclass(frozen=True)
class Verdict:
    """Outcome of one rule; a higher score means a higher risk."""

    score: int
    diagnosis: str
    finding: str | None = None


Rule = Callable[[Mapping[str, float]], Verdict]


@dataclass(frozen=True)
class CropRules:
    """Risk rules of one crop.

    Attributes:
        name: Display name.
        indices: Indices whose parcel means the rules read.
        rules: Rule of each growth stage that can be assessed.
        unscored: Why each remaining stage gets no score.
    """

    name: str
    indices: tuple[str, ...]
    rules: Mapping[str, Rule]
    unscored: Mapping[str, str]


@dataclass(frozen=True)
class CropAssessment:
    """Risk of a parcel; ``score`` is ``None`` when nothing supports one.

    An unassessed parcel must never look risk-free, so ``findings`` then says why.
    """

    crop: str
    stage: str
    score: int | None
    diagnosis: str
    findings: tuple[str, ...]
    index_means: Mapping[str, float]


def _wheat_tillering(means: Mapping[str, float]) -> Verdict:
    ndvi = means["ndvi"]
    if ndvi < limits.WHEAT_NDVI_TILLERING_MIN:
        return Verdict(
            65,
            "Kardeşlenmede Düşük Gelişim",
            f"NDVI ({ndvi:.2f}) düşük; çıkış sorunu veya don zararı olabilir. Sahada kontrol edin.",
        )
    return Verdict(20, "Normal Kardeşlenme Gelişimi")


def _wheat_flowering(means: Mapping[str, float]) -> Verdict:
    ndvi = means["ndvi"]
    if ndvi < limits.WHEAT_NDVI_FLOWERING_MIN:
        return Verdict(
            90,
            "Çiçeklenme Döneminde Düşük Gelişim",
            f"Çiçeklenme döneminde NDVI ({ndvi:.2f}), beklenen alt sınırın "
            f"({limits.WHEAT_NDVI_FLOWERING_MIN}) altında. Olası nedenler: su stresi, besin "
            "eksikliği, hastalık veya seyrek ekim. Sahada kontrol edin.",
        )
    if ndvi < limits.WHEAT_NDVI_FLOWERING_OPTIMAL:
        return Verdict(
            50,
            "Beklenenden Zayıf Gelişim",
            f"Çiçeklenme döneminde NDVI ({ndvi:.2f}), beklenen düzeyin "
            f"({limits.WHEAT_NDVI_FLOWERING_OPTIMAL}) altında. Saha kontrolü önerilir.",
        )
    return Verdict(
        10, "Beklenen Gelişim (Çiçeklenme)", "NDVI, çiçeklenme dönemi için beklenen aralıkta."
    )


def _sunflower_flowering(means: Mapping[str, float]) -> Verdict:
    ndmi, ndvi = means["ndmi"], means["ndvi"]
    if ndmi < limits.SUNFLOWER_NDMI_STRESS:
        return Verdict(
            95,
            "Olası Su Stresi",
            f"Bitki su içeriği göstergesi (NDMI: {ndmi:.2f}) düşük. Su stresi veya seyrek "
            "bitki örtüsü olabilir; toprak nemini sahada kontrol edin.",
        )
    if ndvi > limits.SUNFLOWER_NDVI_GREEN and ndmi < limits.SUNFLOWER_NDMI_LOW:
        return Verdict(
            75,
            "Olası Erken Su Stresi",
            f"Bitki yeşil görünüyor (NDVI: {ndvi:.2f}) ancak su içeriği göstergesi "
            f"(NDMI: {ndmi:.2f}) görece düşük. Toprak nemini sahada kontrol edin.",
        )
    return Verdict(5, "Beklenen Nem ve Gelişim", "Nem ve gelişim göstergeleri beklenen aralıkta.")


def _cotton_boll_filling(means: Mapping[str, float]) -> Verdict:
    ndre = means["ndre"]
    if ndre < limits.COTTON_NDRE_STRESS:
        return Verdict(
            85,
            "Olası Azot Eksikliği",
            f"NDRE ({ndre:.2f}) beklenenden düşük; azot eksikliği olabilir. Gübreleme "
            "kararından önce yaprak veya toprak analizi yaptırın.",
        )
    return Verdict(
        0, "Beklenen Gelişim", "NDRE beklenen aralıkta; azot eksikliği belirtisi görülmüyor."
    )


def _maize_vegetative(means: Mapping[str, float]) -> Verdict:
    ndvi = means["ndvi"]
    if ndvi < limits.MAIZE_NDVI_VEGETATIVE_MIN:
        return Verdict(
            60,
            "Zayıf Vejetatif Gelişim",
            f"NDVI ({ndvi:.2f}) düşük; erken dönem çıkış sorunu veya besin eksikliği olabilir.",
        )
    return Verdict(15, "Normal Vejetatif Gelişim", "Vejetatif gelişim beklenen aralıkta.")


def _maize_grain_filling(means: Mapping[str, float]) -> Verdict:
    ndvi, ndre, ndmi = means["ndvi"], means["ndre"], means["ndmi"]
    if ndmi < limits.MAIZE_NDMI_SILKING_MIN:
        return Verdict(
            90,
            "Olası Su Stresi (İpek Dönemi)",
            f"NDMI ({ndmi:.2f}) ipek dönemi için düşük. Bu dönemdeki su stresi tane "
            "tutumunu azaltabilir; toprak nemini sahada kontrol edin.",
        )
    if ndvi < limits.MAIZE_NDVI_GRAIN_FILL_MIN:
        return Verdict(
            70,
            "Tane Dolumunda Düşük Gelişim",
            f"Tane dolumu döneminde NDVI ({ndvi:.2f}) beklenenden düşük. Saha kontrolü önerilir.",
        )
    if ndvi < limits.MAIZE_NDVI_SATURATION:
        return Verdict(20, "Normal Tane Dolumu")
    # Once NDVI saturates, NDRE is the more sensitive nitrogen indicator.
    if ndre < limits.MAIZE_NDRE_NITROGEN_RISK:
        return Verdict(
            75,
            "Olası Azot Eksikliği",
            f"NDVI yüksek ({ndvi:.2f}) ama NDRE ({ndre:.2f}) düşük; azot eksikliği "
            "olabilir. Gübreleme kararından önce yaprak veya toprak analizi yaptırın.",
        )
    return Verdict(
        10, "Beklenen Tane Dolumu", "NDRE beklenen aralıkta; azot eksikliği belirtisi görülmüyor."
    )


CROP_RULES: Mapping[str, CropRules] = {
    "bugday": CropRules(
        "Buğday",
        ("ndvi",),
        {"tillering": _wheat_tillering, "flowering": _wheat_flowering},
        unscored={"ripening": _NATURAL_DRYING},
    ),
    "aycicegi": CropRules(
        "Ayçiçeği",
        ("ndmi", "ndvi"),
        {"flowering": _sunflower_flowering},
        unscored={"vegetative": _EARLY_CANOPY, "maturation": _NATURAL_DRYING},
    ),
    "pamuk": CropRules(
        "Pamuk",
        ("ndre",),
        {"boll_filling": _cotton_boll_filling},
        unscored={"squaring": _EARLY_CANOPY, "opening": _LEAF_FALL},
    ),
    "misir": CropRules(
        "Mısır",
        ("ndvi", "ndre", "ndmi"),
        {"V_stage": _maize_vegetative, "R_stage": _maize_grain_filling},
        unscored={"maturation": _NATURAL_DRYING},
    ),
}


def growth_stage(crop_type: str, day: date) -> str:
    """Return the crop calendar's stage on ``day``, or :data:`OFF_SEASON_STAGE`."""
    month_day = (day.month, day.day)
    for stage, period in CROP_CALENDAR_TR[crop_type]["phenology"].items():
        if period["start"] <= month_day <= period["end"]:
            return stage
    return OFF_SEASON_STAGE


def assess_crop(crop_type: str, rasters: Mapping[str, np.ndarray], day: date) -> CropAssessment:
    """Apply the rule of the crop's growth stage to the parcel means.

    Args:
        crop_type: Key of :data:`CROP_RULES`.
        rasters: Index rasters by name; NaN marks pixels without a clear observation.
        day: Date that decides the growth stage.

    Raises:
        InvalidRequestError: If there are no rules for ``crop_type``.
    """
    if crop_type not in CROP_RULES:
        raise InvalidRequestError(
            f"Desteklenmeyen ürün: {crop_type!r}. Geçerli seçenekler: {', '.join(CROP_RULES)}."
        )
    crop = CROP_RULES[crop_type]
    stage = growth_stage(crop_type, day)
    means = {
        index: float(np.nanmean(rasters[index]))
        for index in crop.indices
        if np.isfinite(rasters[index]).any()
    }
    rule = crop.rules.get(stage)

    def unassessed(reason: str) -> CropAssessment:
        return CropAssessment(crop.name, stage, None, "Değerlendirilmedi", (reason,), means)

    if stage == OFF_SEASON_STAGE:
        return unassessed(
            "Analiz tarihi bu ürünün gelişim dönemlerinin dışında, risk skoru hesaplanmadı."
        )
    if rule is None:
        return unassessed(crop.unscored[stage])
    if missing := [index.upper() for index in crop.indices if index not in means]:
        return unassessed(f"Bu alan için {', '.join(missing)} verisi yok, risk skoru hesaplanmadı.")

    verdict = rule(means)
    findings = (verdict.finding,) if verdict.finding else ()
    return CropAssessment(crop.name, stage, verdict.score, verdict.diagnosis, findings, means)
