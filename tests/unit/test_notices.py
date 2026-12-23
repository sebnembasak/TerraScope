import numpy as np
import pytest

from config.crops import CROP_CALENDAR_TR
from services.crop_analytics import crop_analyzer_factory
from services.disease_risk_service import generate_risk_commentary
from services.moisture_analysis_service import generate_moisture_commentary
from services.ndre_analysis_service import generate_ndre_commentary
from services.ndvi_anomaly_service import generate_commentary
from services.notices import APPROXIMATE_NOTICE, SYNTHETIC_MODEL_NOTICE
from services.yield_forecast_service import YieldForecastService, _describe_gap

CATEGORICAL_WORDS = ("KRİTİK", "ALARM", "UYARI", "Acil", "Ciddi", "Şiddetli", "Hemen")


def _ndre(value):
    return generate_ndre_commentary({"mean_ndre": value, "vegetated_percent": 80}, "")


def _moisture(value):
    shares = {"vegetated_percent": 80, "dry_area_percent": 50, "wet_area_percent": 5}
    return generate_moisture_commentary({"mean_ndmi": value, **shares}, "")


def _change(value):
    stats = {
        "anomaly_ratio_percent": value * 100,
        "negative_change_percent": 60,
        "positive_change_percent": 40,
        "mean_negative_change": -0.2,
        "mean_positive_change": 0.1,
    }
    return generate_commentary(stats, "", "")


def _yield(value):
    return YieldForecastService()._generate_commentary(value * 100)


@pytest.mark.parametrize("commentary", [_ndre, _moisture, _change, _yield])
@pytest.mark.parametrize("value", [0.0, 0.05, 0.1, 0.2, 0.4, 0.7])
def test_commentary_is_tentative_and_carries_the_notice(commentary, value):
    text = commentary(value)

    assert APPROXIMATE_NOTICE in text
    assert not any(word in text for word in CATEGORICAL_WORDS)


@pytest.mark.parametrize("risky", [0, 10, 80])
def test_disease_result_is_not_presented_as_a_diagnosis(risky):
    text = generate_risk_commentary({"risky_area_percent": risky})

    assert SYNTHETIC_MODEL_NOTICE in text
    assert not any(word in text for word in CATEGORICAL_WORDS)


@pytest.mark.parametrize("crop", CROP_CALENDAR_TR)
@pytest.mark.parametrize("level", [0.05, 0.5, 0.7, 0.9])
def test_parcel_findings_are_tentative(crop, level):
    data = {index: np.array([level]) for index in ("ndvi", "ndre", "ndmi")}
    data["ndre"] *= 0.5

    for month in range(1, 13):
        result = crop_analyzer_factory(crop, data, f"2025-{month:02d}-20").analyze()
        text = " ".join([result["diagnosis"], *result["details"]])
        assert not any(word in text for word in CATEGORICAL_WORDS)


@pytest.mark.parametrize(
    ("gap", "label"),
    [(4.9, "Düşük açık"), (5, "Hafif açık"), (15, "Orta düzey açık"), (30, "Yüksek açık")],
)
def test_gap_label_matches_its_description(gap, label):
    assert _describe_gap(gap)[0] == label
    assert _describe_gap(gap)[1].startswith(label)
