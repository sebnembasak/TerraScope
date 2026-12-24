import pytest

from terrascope.services.crop_analytics import CROP_GUIDES
from terrascope.services.moisture_analysis_service import (
    MoistureStats,
    generate_moisture_commentary,
)
from terrascope.services.ndre_analysis_service import NdreStats, generate_ndre_commentary
from terrascope.services.ndvi_anomaly_service import ChangeStats, generate_commentary
from terrascope.services.notices import APPROXIMATE_NOTICE, MEASUREMENT_NOTICE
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
    stats = MoistureStats(mean_ndmi=value, std_ndmi=0, vegetated_percent=80)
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
    return generate_commentary(stats, "threshold", "", "")


def _yield(value):
    return generate_yield_commentary(value * 100)


@pytest.mark.parametrize("commentary", [_ndre, _moisture])
def test_index_commentary_does_not_rate_the_value(commentary):
    low, high = commentary(0.05), commentary(0.75)

    assert low.replace("0.05", "0.75") == high
    assert MEASUREMENT_NOTICE in low


def test_change_commentary_states_the_limit_and_its_origin():
    text = _change(0.4)

    assert "0.15 sınırı bu uygulamanın seçimidir" in text
    assert MEASUREMENT_NOTICE in text


@pytest.mark.parametrize("commentary", [_yield])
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


@pytest.mark.parametrize("guide", CROP_GUIDES.values(), ids=CROP_GUIDES)
def test_stage_notes_are_tentative(guide):
    text = " ".join(guide.stage_notes.values())

    assert not any(word in text for word in CATEGORICAL_WORDS)


@pytest.mark.parametrize(
    ("gap", "label"),
    [(4.9, "Düşük açık"), (5, "Hafif açık"), (15, "Orta düzey açık"), (30, "Yüksek açık")],
)
def test_gap_label_matches_its_description(gap, label):
    assert _describe_gap(gap)[0] == label
    assert _describe_gap(gap)[1].startswith(label)
