"""Crop calendars and the display names of growth stages and regions.

Calendars are generalised for the main growing region of each crop in Turkey. Dates are
(month, day) tuples.
"""

from typing import Any

CROP_CALENDAR_TR: dict[str, dict[str, Any]] = {
    "bugday": {
        "region_default": "Ic_Anadolu",
        "planting": (10, 1),
        "harvest": (7, 15),
        "phenology": {
            "tillering": {"start": (3, 1), "end": (4, 15)},
            # Stem elongation and flowering: the yield-critical stage.
            "flowering": {"start": (4, 16), "end": (5, 31)},
            "ripening": {"start": (6, 1), "end": (7, 15)},
        },
    },
    "aycicegi": {
        "region_default": "Marmara",
        "planting": (4, 1),
        "harvest": (8, 30),
        "phenology": {
            "vegetative": {"start": (4, 15), "end": (6, 15)},
            # Flowering and head formation: most sensitive to water stress.
            "flowering": {"start": (6, 16), "end": (7, 20)},
            "maturation": {"start": (7, 21), "end": (8, 30)},
        },
    },
    "misir": {
        "region_default": "Akdeniz_GAP",
        "planting": (4, 15),  # Main crop. A second crop is sown in June.
        "harvest": (9, 15),
        "phenology": {
            "V_stage": {"start": (5, 1), "end": (6, 30)},
            # Tasselling and silking (R1 onwards): nitrogen and water critical.
            "R_stage": {"start": (7, 1), "end": (8, 15)},
            "maturation": {"start": (8, 16), "end": (9, 15)},
        },
    },
    "pamuk": {
        "region_default": "Güneydogu_Anadolu",
        "planting": (5, 1),
        "harvest": (10, 15),
        "phenology": {
            "squaring": {"start": (6, 1), "end": (7, 10)},
            # Flowering and boll filling, assessed with NDRE.
            "boll_filling": {"start": (7, 11), "end": (9, 15)},
            "opening": {"start": (9, 16), "end": (10, 15)},
        },
    },
}

OFF_SEASON_STAGE = "dormant_or_harvested"

STAGE_LABELS = {
    "tillering": "Kardeşlenme",
    "flowering": "Çiçeklenme",
    "ripening": "Olgunlaşma",
    "vegetative": "Vejetatif gelişim",
    "maturation": "Olgunlaşma",
    "V_stage": "Vejetatif gelişim (V)",
    "R_stage": "Tepe püskülü ve tane dolumu (R)",
    "squaring": "Taraklanma",
    "boll_filling": "Çiçeklenme ve koza dolumu",
    "opening": "Koza açımı",
    OFF_SEASON_STAGE: "Gelişim dönemi dışında",
}

REGION_LABELS = {
    "Ic_Anadolu": "İç Anadolu",
    "Marmara": "Marmara",
    "Akdeniz_GAP": "Akdeniz ve GAP",
    "Güneydogu_Anadolu": "Güneydoğu Anadolu",
}
