"""Cloud-masked Sentinel-2 L2A evalscripts for spectral indices.

Every index script uses ORBIT mosaicking: Sentinel Hub hands each pixel all acquisitions in the
requested time range, the script drops observations that the L2A Scene Classification (SCL)
marks as unusable and composites the remaining ones. A pixel without any clear observation is
returned as NaN, so callers never mistake clouds for low vegetation.

All indices use the narrow NIR band B8A (865 nm). It shares the 20 m grid and the spectral
response design of the red-edge (B05) and SWIR (B11, B12) bands, which keeps the ratios
comparable across indices.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

_SHARED_DIR = Path(__file__).parent / "shared"


def _render(bands: Sequence[str], outputs: int, *parts: str) -> str:
    """Assemble a FLOAT32 script that sees every acquisition with its cloud mask."""
    input_bands = ", ".join(f'"{band}"' for band in (*bands, "SCL", "dataMask"))
    setup = f"""//VERSION=3
function setup() {{
  return {{
    input: [{{ bands: [{input_bands}] }}],
    output: {{ bands: {outputs}, sampleType: "FLOAT32" }},
    mosaicking: "ORBIT"
  }};
}}
"""
    return "\n".join([setup, _shared("clear_pixel"), *parts])


def _shared(name: str) -> str:
    return (_SHARED_DIR / f"{name}.js").read_text(encoding="utf-8")


class Composite(StrEnum):
    """How clear observations within the time range are combined per pixel."""

    LATEST = "latest"
    MAXIMUM = "maximum"


@dataclass(frozen=True)
class SpectralIndex:
    """A per-pixel spectral index expressed over Sentinel-2 L2A reflectances.

    Attributes:
        bands: Bands referenced by ``expression``.
        expression: JavaScript expression evaluated with the sample bound to ``s``.
        composite: Compositing strategy across clear acquisitions.
    """

    bands: tuple[str, ...]
    expression: str
    composite: Composite = Composite.LATEST

    def evalscript(self) -> str:
        """Render the Sentinel Hub evalscript for this index."""
        value = f"function indexValue(s) {{\n  return {self.expression};\n}}\n"
        return _render(self.bands, 1, value, _shared(self.composite))


_NDVI = "(s.B8A - s.B04) / (s.B8A + s.B04)"

SPECTRAL_INDICES: dict[str, SpectralIndex] = {
    "ndvi": SpectralIndex(("B04", "B8A"), _NDVI),
    "max_ndvi": SpectralIndex(("B04", "B8A"), _NDVI, Composite.MAXIMUM),
    "evi": SpectralIndex(
        ("B02", "B04", "B8A"),
        "2.5 * (s.B8A - s.B04) / (s.B8A + 6 * s.B04 - 7.5 * s.B02 + 1)",
    ),
    "ndre": SpectralIndex(("B05", "B8A"), "(s.B8A - s.B05) / (s.B8A + s.B05)"),
    "ndmi": SpectralIndex(("B8A", "B11"), "(s.B8A - s.B11) / (s.B8A + s.B11)"),
    "msi": SpectralIndex(("B8A", "B11"), "s.B11 / s.B8A"),
    "nbr": SpectralIndex(("B8A", "B12"), "(s.B8A - s.B12) / (s.B8A + s.B12)"),
}

# Outputs, in order: NDVI, NDRE, NDMI, CCCI, B8A and B04.
CUBE_EVALSCRIPT = _render(("B04", "B05", "B8A", "B11"), 6, _shared("cube"))
