"""Crop calendars and spectral thresholds used by the parcel risk analysis.

Calendars are generalised for the main growing region of each crop in Turkey; dates are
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
        "planting": (4, 15),  # Main crop; a second crop is sown in June.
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

THRESHOLDS = {
    "bugday": {
        # NDVI below the minimum at flowering indicates yield loss.
        "ndvi_flowering_min": 0.65,
        "ndvi_flowering_optimal": 0.80,
        "ndvi_tillering_min": 0.40,
        # A sudden drop during stem elongation can indicate yellow rust.
        "anomaly_tolerance": -0.15,
    },
    "aycicegi": {
        "ndvi_peak_min": 0.70,
        # NDMI below this threshold indicates physiological drought.
        "ndmi_stress_threshold": 0.10,
        "ndmi_optimal": 0.25,
    },
    "pamuk": {
        # NDVI saturates over dense cotton canopies, so NDRE is used instead.
        "ndre_healthy_min": 0.45,
        "ndre_stress_max": 0.38,
        "ccci_min": 0.30,
    },
    "misir": {
        "ndvi_saturation_point": 0.85,  # Above this, NDRE is used for nitrogen status.
        "ndre_nitrogen_risk": 0.50,
        "ndmi_silking_min": 0.15,
    },
}
