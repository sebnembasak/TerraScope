import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

import terrascope
from terrascope.evalscripts.registry import EVALSCRIPTS, get_evalscript
from terrascope.evalscripts.spectral_indices import CUBE_EVALSCRIPT, SPECTRAL_INDICES

TEMPLATES = Path(terrascope.__file__).parent / "templates"
NODE = shutil.which("node")
requires_node = pytest.mark.skipif(NODE is None, reason="Node.js is required to run evalscripts")

CLEAR = 4
CLOUD_HIGH = 9
CLOUD_SHADOW = 3


def _sample(b04: float, b8a: float, scl: int = CLEAR, data_mask: int = 1, **bands: float) -> dict:
    return {"B04": b04, "B8A": b8a, "SCL": scl, "dataMask": data_mask, **bands}


def _evaluate(script: str, samples: list[dict], dates: list[str]) -> list[float | None]:
    """Run ``evaluatePixel`` of an evalscript in Node.js and return its output."""
    harness = f"""
{script}
const samples = {json.dumps(samples)};
const scenes = {{ orbits: {json.dumps([{"dateFrom": d} for d in dates])} }};
const result = evaluatePixel(samples, scenes).map((v) => (Number.isNaN(v) ? null : v));
process.stdout.write(JSON.stringify(result));
"""
    assert NODE is not None
    completed = subprocess.run(
        [NODE, "-e", harness], capture_output=True, text=True, check=True, timeout=30
    )
    return json.loads(completed.stdout)


def _ndvi(b04: float, b8a: float) -> float:
    return (b8a - b04) / (b8a + b04)


@requires_node
def test_latest_composite_skips_cloudy_newer_scene():
    samples = [_sample(0.30, 0.31, scl=CLOUD_HIGH), _sample(0.05, 0.40)]
    dates = ["2025-06-10T00:00:00Z", "2025-06-05T00:00:00Z"]

    (value,) = _evaluate(get_evalscript("ndvi"), samples, dates)

    assert value == pytest.approx(_ndvi(0.05, 0.40))


@requires_node
def test_latest_composite_prefers_most_recent_clear_scene():
    samples = [_sample(0.10, 0.30), _sample(0.05, 0.40)]
    dates = ["2025-06-01T00:00:00Z", "2025-06-08T00:00:00Z"]

    (value,) = _evaluate(get_evalscript("ndvi"), samples, dates)

    assert value == pytest.approx(_ndvi(0.05, 0.40))


@requires_node
@pytest.mark.parametrize("mode", sorted(SPECTRAL_INDICES))
def test_pixel_without_clear_observation_is_nan(mode):
    bands = {"B02": 0.1, "B05": 0.2, "B11": 0.2, "B12": 0.1}
    samples = [
        _sample(0.1, 0.3, scl=CLOUD_SHADOW, **bands),
        _sample(0.1, 0.3, scl=CLEAR, data_mask=0, **bands),
    ]
    dates = ["2025-06-01T00:00:00Z", "2025-06-02T00:00:00Z"]

    assert _evaluate(get_evalscript(mode), samples, dates) == [None]


@requires_node
def test_maximum_composite_ignores_bright_cloud_and_takes_peak():
    samples = [
        _sample(0.08, 0.30),
        _sample(0.02, 0.45, scl=CLOUD_HIGH),
        _sample(0.04, 0.42),
    ]
    dates = ["2025-06-01T00:00:00Z", "2025-06-06T00:00:00Z", "2025-06-11T00:00:00Z"]

    (value,) = _evaluate(get_evalscript("max_ndvi"), samples, dates)

    assert value == pytest.approx(_ndvi(0.04, 0.42))


@requires_node
def test_cube_masks_clouds_and_returns_all_bands():
    clear = _sample(0.05, 0.40, B05=0.20, B11=0.25)
    cloudy = _sample(0.30, 0.31, scl=CLOUD_HIGH, B05=0.30, B11=0.30)
    dates = ["2025-06-10T00:00:00Z", "2025-06-05T00:00:00Z"]

    ndvi, ndre, ndmi, ccci, nir, red = _evaluate(CUBE_EVALSCRIPT, [cloudy, clear], dates)

    assert ndvi == pytest.approx(_ndvi(0.05, 0.40))
    assert ndre == pytest.approx((0.40 - 0.20) / (0.40 + 0.20))
    assert ndmi == pytest.approx((0.40 - 0.25) / (0.40 + 0.25))
    assert ccci == pytest.approx(ndre / ndvi)
    assert (nir, red) == (pytest.approx(0.40), pytest.approx(0.05))


@requires_node
def test_cube_without_clear_observation_is_all_nan():
    cloudy = _sample(0.30, 0.31, scl=CLOUD_HIGH, B05=0.3, B11=0.3)

    result = _evaluate(CUBE_EVALSCRIPT, [cloudy], ["2025-06-10T00:00:00Z"])

    assert result == [None] * 6


@pytest.mark.parametrize("mode", sorted(SPECTRAL_INDICES))
def test_index_scripts_use_narrow_nir_and_scene_classification(mode):
    script = get_evalscript(mode)

    assert '"B08"' not in script
    assert '"SCL"' in script
    assert 'mosaicking: "ORBIT"' in script


def test_every_mode_offered_by_the_page_is_registered():
    page = (TEMPLATES / "agricultural_analysis.html").read_text(encoding="utf-8")
    offered = set(re.findall(r'<option value="(\w+)"', page))

    assert offered
    assert offered <= set(EVALSCRIPTS)


@requires_node
@pytest.mark.parametrize("mode", sorted(EVALSCRIPTS))
def test_scripts_are_valid_javascript(mode):
    # Scripts without setup() are function bodies, so all are compiled as one.
    harness = f"new Function({json.dumps(get_evalscript(mode))})"
    assert NODE is not None
    subprocess.run([NODE, "-e", harness], capture_output=True, check=True, timeout=30)


@pytest.mark.parametrize("mode", sorted(EVALSCRIPTS))
def test_version_marker_is_on_the_first_line(mode):
    script = get_evalscript(mode)

    assert script.startswith("//VERSION=3") == ("function setup()" in script)


def test_unknown_mode_raises():
    with pytest.raises(ValueError, match="Unknown evalscript mode"):
        get_evalscript("bai")
