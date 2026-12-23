import numpy as np
import pytest

from terrascope.core.area import AreaOfInterest, as_area
from terrascope.services.agricultural_analysis_service import _clear_mean

TRIANGLE = {
    "type": "Polygon",
    "coordinates": [[[32.4, 37.8], [32.5, 37.8], [32.4, 37.9], [32.4, 37.8]]],
}


def test_polygon_area_sets_bounds_and_halves_the_box():
    area = AreaOfInterest.from_geojson(TRIANGLE)

    assert area.bbox == pytest.approx((32.4, 37.8, 32.5, 37.9))
    assert area.inside_fraction == pytest.approx(0.5, rel=0.01)
    assert area.area_km2 == pytest.approx(area.bbox_area_km2 / 2, rel=0.01)


def test_bbox_area_matches_known_size():
    area = as_area([32.4, 37.8, 32.5, 37.9])

    assert area.polygon is None
    assert area.area_km2 == pytest.approx(97.4, rel=0.01)
    assert area.inside_fraction == 1.0


def test_area_unpacks_like_a_bbox():
    assert tuple(AreaOfInterest.from_geojson(TRIANGLE)) == pytest.approx((32.4, 37.8, 32.5, 37.9))


@pytest.mark.parametrize(
    "geometry",
    [
        {"type": "LineString", "coordinates": [[32.4, 37.8], [32.5, 37.9]]},
        {"type": "Polygon", "coordinates": []},
        {"foo": "bar"},
    ],
)
def test_non_polygon_geometry_is_rejected(geometry):
    with pytest.raises(ValueError):
        AreaOfInterest.from_geojson(geometry)


def test_clear_mean_does_not_count_pixels_outside_polygon_as_clouds():
    raster = np.full((10, 10), np.nan)
    raster[:4] = 0.5

    assert np.isnan(_clear_mean(raster))
    assert _clear_mean(raster, inside_fraction=0.5) == pytest.approx(0.5)
