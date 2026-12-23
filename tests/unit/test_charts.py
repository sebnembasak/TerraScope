import base64
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path

import numpy as np
import pytest
from matplotlib.image import imread

import terrascope
from terrascope.analyses import charts

ROOT = Path(terrascope.__file__).parent


def _pixels(encoded):
    return imread(BytesIO(base64.b64decode(encoded)))


def _map_color(encoded):
    """Return the most common colour that is not white, which is the map's own fill."""
    pixels = (_pixels(encoded)[..., :3].reshape(-1, 3) * 255).round().astype(int)
    colors, counts = np.unique(pixels[(pixels < 250).any(axis=1)], axis=0, return_counts=True)
    return colors[counts.argmax()]


def test_charts_drawn_at_the_same_time_do_not_mix():
    rasters = [np.full((20, 20), value) for value in np.linspace(0, 1, 12)]

    def draw(raster):
        return charts.heatmap(raster, f"{raster[0, 0]:.2f}", charts.INDEX_SCALES["ndvi"])

    alone = [draw(raster) for raster in rasters]
    with ThreadPoolExecutor(6) as pool:
        assert list(pool.map(draw, rasters)) == alone


def test_no_module_uses_the_shared_pyplot_state():
    folders = ("analyses", "core", "routes", "services", "utils")
    sources = [path for folder in folders for path in (ROOT / folder).rglob("*.py")]

    assert [p.name for p in sources if "pyplot as" in p.read_text(encoding="utf-8")] == []


def test_a_small_yield_gap_is_not_drawn_in_red():
    red, green, _ = _map_color(
        charts.heatmap(np.tile(np.linspace(0, 3, 30), (30, 1)), "", charts.PERCENT_GAP)
    )

    assert green > red


@pytest.mark.parametrize(("change", "warm"), [(-0.05, True), (0.05, False)])
def test_difference_colors_follow_the_sign(change, warm):
    # The rest of the field declines or improves much more, which must not shift the midpoint.
    raster = np.full((30, 30), change)
    raster[:4] = 0.6 if warm else -0.6

    red, green, _ = _map_color(charts.difference_map(raster, ""))

    assert bool(red > green) == warm


@pytest.mark.parametrize("value", [np.nan, 0.0])
def test_maps_without_contrast_are_rendered(value):
    raster = np.full((5, 5), value)

    for image in (
        charts.difference_map(raster, ""),
        charts.heatmap(raster, "", charts.RISK_PROBABILITY),
        charts.class_map(raster, "", [("a", "#000000"), ("b", "#ffffff")]),
        charts.histogram(raster, "", ""),
    ):
        assert _pixels(image).size
