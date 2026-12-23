import base64
from io import BytesIO

import numpy as np
import pytest
from matplotlib.image import imread
from sentinelhub import SHConfig

from core import sentinel_client
from core.area import AreaOfInterest
from core.sentinel_client import MAX_OUTPUT_PX, SentinelClient, _blank_outside, output_size
from services.image_fetcher import ImageFetcher
from utils.errors import NoDataError

SQUARE_KM = [32.45, 37.85, 32.4614, 37.859]
TRIANGLE = {
    "type": "Polygon",
    "coordinates": [[[32.45, 37.85], [32.50, 37.85], [32.45, 37.89], [32.45, 37.85]]],
}


def test_small_area_is_sampled_at_ten_metres():
    width, height = output_size(SQUARE_KM)

    assert width == pytest.approx(100, abs=3)
    assert height == pytest.approx(100, abs=3)


def test_large_area_is_capped_with_its_aspect_ratio():
    width, height = output_size([32.0, 37.8, 32.8, 38.0])

    assert width == MAX_OUTPUT_PX
    assert width / height == pytest.approx(70.3 / 22.2, rel=0.03)


def test_tiny_area_keeps_at_least_one_pixel():
    assert output_size([32.45, 37.85, 32.45001, 37.85001]) == (1, 1)


@pytest.mark.parametrize("area", [SQUARE_KM, AreaOfInterest.from_geojson(TRIANGLE)])
def test_requests_carry_size_and_polygon(monkeypatch, area):
    captured = {}

    def fake_request(**kwargs):
        captured.update(kwargs)

    fake_request.input_data = lambda **kwargs: None
    fake_request.output_response = lambda *args: None
    monkeypatch.setattr(sentinel_client, "SentinelHubRequest", fake_request)

    SentinelClient(SHConfig(use_defaults=True))._request(
        area, "2025-06-01", "2025-06-30", "//VERSION=3"
    )

    assert captured["size"] == output_size(area)
    assert (captured["geometry"] is not None) == isinstance(area, AreaOfInterest)


def test_satellite_image_accepts_a_polygon_area(imagery):
    area = AreaOfInterest.from_geojson(TRIANGLE)
    imagery.image = np.zeros((4, 5, 3), dtype=np.uint8)

    assert ImageFetcher(imagery).fetch_image(area, "2025-06-01", "2025-06-30", "true_color")
    assert imagery.areas == [area]


def test_missing_satellite_image_raises_no_data(imagery):
    imagery.image = np.array([])

    with pytest.raises(NoDataError):
        ImageFetcher(imagery).fetch_image(SQUARE_KM, "2025-06-01", "2025-06-30", "true_color")


def test_index_image_stays_visible_when_some_pixels_are_missing(imagery):
    imagery.image = np.array([[0.1, 0.8], [np.nan, 0.4]], dtype=np.float32)

    encoded = ImageFetcher(imagery).fetch_image(SQUARE_KM, "2025-06-01", "2025-06-30", "ndvi")
    alpha = imread(BytesIO(base64.b64decode(encoded)))[..., 3]

    np.testing.assert_array_equal(alpha, [[1, 1], [0, 1]])


def test_rgb_pixels_outside_the_polygon_are_white():
    image = np.zeros((10, 10, 3), dtype=np.uint8)

    result = _blank_outside(image, AreaOfInterest.from_geojson(TRIANGLE))

    assert result.dtype == np.uint8
    assert (result[0, -1] == 255).all()
    assert (result[-1, 0] == 0).all()
    assert _blank_outside(image, SQUARE_KM) is image
