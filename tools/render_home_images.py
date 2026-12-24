"""Render the pictures of the home page from satellite data.

The background needs Sentinel Hub credentials. The analysis pictures come from the recorded samples.
"""

from __future__ import annotations

import base64
from datetime import date
from pathlib import Path

import numpy as np
from matplotlib import colormaps
from PIL import Image

import terrascope
from terrascope.app import create_app
from terrascope.core.imagery import IndexQuery
from terrascope.core.sentinel_client import SentinelClient
from terrascope.samples import SAMPLE_REQUESTS

IMAGES = Path(terrascope.__file__).parent / "static" / "images"

# Irrigated plain near Çumra, Konya.
PLAIN = (32.868, 37.578, 32.984, 37.632)
START, END = date(2025, 7, 1), date(2025, 7, 15)


def _save_background(pixels: np.ndarray, name: str) -> None:
    height, width = pixels.shape[:2]
    image = Image.fromarray((pixels * 255).astype(np.uint8))
    image = image.resize((width * 2, height * 2), Image.Resampling.LANCZOS)
    image.save(IMAGES / name, quality=80, optimize=True, progressive=True)


def render_backgrounds() -> None:
    """Save the same place in true colour and as an NDVI map."""
    client = SentinelClient.from_env()
    colour = client.fetch_image(PLAIN, START, END, "true_color")[..., :3].astype(float)
    low, high = np.percentile(colour, [0.5, 99.5])
    _save_background(np.clip((colour - low) / (high - low), 0, 1), "plain_true_colour.jpg")

    (ndvi,) = client.fetch_indices(PLAIN, [IndexQuery(START, END, "ndvi")])
    _save_background(colormaps["RdYlGn"](np.nan_to_num(ndvi))[..., :3], "plain_ndvi.jpg")


def render_samples() -> None:
    """Save the first map of every ready-made example, one image pixel per measured pixel."""
    folder = IMAGES / "analyses"
    folder.mkdir(exist_ok=True)
    client = create_app(env="testing").test_client()
    for name in SAMPLE_REQUESTS:
        layer = client.post(f"/{name}/sample").get_json()["layers"][0]
        (folder / f"{name}.png").write_bytes(base64.b64decode(layer["image"]))


if __name__ == "__main__":
    render_backgrounds()
    render_samples()
