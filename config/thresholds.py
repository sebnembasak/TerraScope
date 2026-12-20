"""
config/thresholds.py
Ürün türü ve bölge bazlı fenolojik eşik değerleri ile tarım takvimi.
Kaynak: services/config_data.py genişletilmiş ve bölgeselleştirilmiş hali.
"""

from __future__ import annotations

VALID_CROP_TYPES: list[str] = ["bugday", "aycicegi", "pamuk", "misir"]

# FENOLOJİK TAKVİM — TÜRKİYE
# Format: (Ay, Gün)
CROP_CALENDAR_TR: dict = {
    "bugday": {
        "region_default": "Ic_Anadolu",
        "planting": (10, 1),
        "harvest": (7, 15),
        "phenology": {
            "tillering": {"start": (3, 1), "end": (4, 15)},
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
            "flowering": {"start": (6, 16), "end": (7, 20)},
            "maturation": {"start": (7, 21), "end": (8, 30)},
        },
    },
    "misir": {
        "region_default": "Akdeniz_GAP",
        "planting": (4, 15),
        "harvest": (9, 15),
        "phenology": {
            "V_stage": {"start": (5, 1), "end": (6, 30)},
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
            "boll_filling": {"start": (7, 11), "end": (9, 15)},
            "opening": {"start": (9, 16), "end": (10, 15)},
        },
    },
}

# SPEKTRAL EŞİK DEĞERLERİ — BÖLGESEL
# Yapı: THRESHOLDS[crop_type][region | 'default'][eşik_adı]
# Bölge belirtilmezse 'default' kullanılır.
# Kaynak: services/config_data.py + literatür genişletmesi
THRESHOLDS: dict = {
    "bugday": {
        "Ic_Anadolu": {
            "ndvi_flowering_min": 0.65,
            "ndvi_flowering_optimal": 0.80,
            "ndvi_tillering_min": 0.40,
            "anomaly_tolerance": -0.15,
        },
        "Ege": {
            "ndvi_flowering_min": 0.60,
            "ndvi_flowering_optimal": 0.75,
            "ndvi_tillering_min": 0.35,
            "anomaly_tolerance": -0.15,
        },
        "Marmara": {
            "ndvi_flowering_min": 0.62,
            "ndvi_flowering_optimal": 0.78,
            "ndvi_tillering_min": 0.38,
            "anomaly_tolerance": -0.15,
        },
        "default": {
            "ndvi_flowering_min": 0.65,
            "ndvi_flowering_optimal": 0.80,
            "ndvi_tillering_min": 0.40,
            "anomaly_tolerance": -0.15,
        },
    },
    "aycicegi": {
        "Marmara": {
            "ndvi_peak_min": 0.70,
            "ndmi_stress_threshold": 0.10,
            "ndmi_optimal": 0.25,
        },
        "Trakya": {
            "ndvi_peak_min": 0.68,
            "ndmi_stress_threshold": 0.10,
            "ndmi_optimal": 0.22,
        },
        "default": {
            "ndvi_peak_min": 0.70,
            "ndmi_stress_threshold": 0.10,
            "ndmi_optimal": 0.25,
        },
    },
    "pamuk": {
        "Güneydogu_Anadolu": {
            "ndre_healthy_min": 0.45,
            "ndre_stress_max": 0.38,
            "ccci_min": 0.30,
        },
        "Ege": {
            "ndre_healthy_min": 0.43,
            "ndre_stress_max": 0.36,
            "ccci_min": 0.28,
        },
        "default": {
            "ndre_healthy_min": 0.45,
            "ndre_stress_max": 0.38,
            "ccci_min": 0.30,
        },
    },
    "misir": {
        "Akdeniz_GAP": {
            "ndvi_saturation_point": 0.85,
            "ndre_nitrogen_risk": 0.50,
            "ndmi_silking_min": 0.15,
        },
        "Karadeniz": {
            "ndvi_saturation_point": 0.82,
            "ndre_nitrogen_risk": 0.48,
            "ndmi_silking_min": 0.12,
        },
        "default": {
            "ndvi_saturation_point": 0.85,
            "ndre_nitrogen_risk": 0.50,
            "ndmi_silking_min": 0.15,
        },
    },
}


def get_thresholds(crop_type: str, region: str | None = None) -> dict:
    """Ürün + bölge için eşik değerlerini döner; bölge yoksa 'default' kullanılır."""
    crop = THRESHOLDS.get(crop_type)
    if crop is None:
        raise ValueError(f"Bilinmeyen ürün türü: {crop_type!r}. Geçerliler: {VALID_CROP_TYPES}")
    if region and region in crop:
        return crop[region]
    return crop["default"]


# GÖRSELLEŞTİRME PARAMETRELERİ
# Kaynak: services/config_data.py → VISUALIZATION_PARAMS
VISUALIZATION_PARAMS: dict = {
    "ndvi": {"min": 0.0, "max": 1.0, "cmap": "RdYlGn"},
    "ndre": {"min": 0.2, "max": 0.6, "cmap": "YlGn"},
    "ndmi": {"min": -0.2, "max": 0.4, "cmap": "RdBu"},
    "risk_map": {"min": 0, "max": 100, "cmap": "RdYlGn_r"},
}
