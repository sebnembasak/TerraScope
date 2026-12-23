from datetime import date

import numpy as np
import pytest

from terrascope.config.crops import CROP_CALENDAR_TR
from terrascope.services.crop_analytics import assess_crop
from terrascope.services.moisture_analysis_service import (
    MoistureStats,
    generate_moisture_commentary,
)
from terrascope.services.ndre_analysis_service import NdreStats, generate_ndre_commentary
from terrascope.services.ndvi_anomaly_service import ChangeStats, generate_commentary
from terrascope.services.notices import APPROXIMATE_NOTICE
from terrascope.services.plant_stress_service import PlantStressStats, generate_stress_commentary
from terrascope.services.yield_forecast_service import _describe_gap, generate_yield_commentary

CATEGORICAL_WORDS = ("KRİTİK", "ALARM", "UYARI", "Acil", "Ciddi", "Şiddetli", "Hemen")


def _ndre(value):
    stats = NdreStats(
        mean_ndre=value,
        max_ndre=value,
        min_ndre=value,
        std_ndre=0,
        valid_pixels=100,
        vegetated_percent=80,
    )
    return generate_ndre_commentary(stats, "")


def _moisture(value):
    stats = MoistureStats(
        mean_ndmi=value, std_ndmi=0, dry_area_percent=50, wet_area_percent=5, vegetated_percent=80
    )
    return generate_moisture_commentary(stats, "")


def _change(value):
    stats = ChangeStats(
        mean_difference=-0.1,
        std_difference=0.1,
        anomaly_ratio_percent=value * 100,
        negative_change_percent=60,
        mean_negative_change=-0.2,
        positive_change_percent=40,
        mean_positive_change=0.1,
        valid_pixel_count=100,
    )
    return generate_commentary(stats, "", "")


def _yield(value):
    return generate_yield_commentary(value * 100)


@pytest.mark.parametrize("commentary", [_ndre, _moisture, _change, _yield])
@pytest.mark.parametrize("value", [0.0, 0.05, 0.1, 0.2, 0.4, 0.7])
def test_commentary_is_tentative_and_carries_the_notice(commentary, value):
    text = commentary(value)

    assert APPROXIMATE_NOTICE in text
    assert not any(word in text for word in CATEGORICAL_WORDS)


@pytest.mark.parametrize("behind", [0, 10, 80])
def test_stress_result_is_not_presented_as_a_diagnosis(behind):
    text = generate_stress_commentary(
        PlantStressStats(
            low_chlorophyll_percent=behind,
            low_water_percent=behind,
            low_both_percent=behind,
            below_reference_percent=behind,
            sparse_percent=0,
            assessed_pixels=100,
        ),
        "",
    )

    assert "hastalık teşhisi değildir" in text
    assert APPROXIMATE_NOTICE in text
    assert not any(word in text for word in CATEGORICAL_WORDS)


@pytest.mark.parametrize("crop", CROP_CALENDAR_TR)
@pytest.mark.parametrize("level", [0.05, 0.5, 0.7, 0.9])
def test_parcel_findings_are_tentative(crop, level):
    data = {index: np.array([level]) for index in ("ndvi", "ndre", "ndmi")}
    data["ndre"] *= 0.5

    for month in range(1, 13):
        result = assess_crop(crop, data, date(2025, month, 20))
        text = " ".join([result.diagnosis, *result.findings])
        assert not any(word in text for word in CATEGORICAL_WORDS)


@pytest.mark.parametrize(
    ("gap", "label"),
    [(4.9, "Düşük açık"), (5, "Hafif açık"), (15, "Orta düzey açık"), (30, "Yüksek açık")],
)
def test_gap_label_matches_its_description(gap, label):
    assert _describe_gap(gap)[0] == label
    assert _describe_gap(gap)[1].startswith(label)
