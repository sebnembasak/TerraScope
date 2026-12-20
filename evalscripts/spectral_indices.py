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

from dataclasses import dataclass
from enum import StrEnum

# Scene Classification classes treated as unusable: 0 no data, 1 saturated or defective,
# 3 cloud shadow, 8 cloud (medium probability), 9 cloud (high probability), 10 thin cirrus,
# 11 snow or ice.
EXCLUDED_SCL_CLASSES: tuple[int, ...] = (0, 1, 3, 8, 9, 10, 11)

CLEAR_PIXEL_JS = f"""
const EXCLUDED_SCL = [{", ".join(str(code) for code in EXCLUDED_SCL_CLASSES)}];

function isClear(sample) {{
  return sample.dataMask === 1 && !EXCLUDED_SCL.includes(sample.SCL);
}}

function latestClearIndex(samples, scenes) {{
  let best = -1;
  let bestTime = -Infinity;
  for (let i = 0; i < samples.length; i++) {{
    if (!isClear(samples[i])) continue;
    const time = Date.parse(scenes.orbits[i].dateFrom);
    if (time > bestTime) {{
      best = i;
      bestTime = time;
    }}
  }}
  return best;
}}
""".strip()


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
        input_bands = ", ".join(f'"{band}"' for band in (*self.bands, "SCL", "dataMask"))
        return f"""//VERSION=3
function setup() {{
  return {{
    input: [{{ bands: [{input_bands}] }}],
    output: {{ bands: 1, sampleType: "FLOAT32" }},
    mosaicking: "ORBIT"
  }};
}}

{CLEAR_PIXEL_JS}

function indexValue(s) {{
  return {self.expression};
}}

{_COMPOSITE_JS[self.composite]}
"""


_COMPOSITE_JS: dict[Composite, str] = {
    Composite.LATEST: """function evaluatePixel(samples, scenes) {
  const i = latestClearIndex(samples, scenes);
  return [i < 0 ? NaN : indexValue(samples[i])];
}""",
    Composite.MAXIMUM: """function evaluatePixel(samples) {
  let best = NaN;
  for (const sample of samples) {
    if (!isClear(sample)) continue;
    const value = indexValue(sample);
    if (Number.isFinite(value) && (Number.isNaN(best) || value > best)) best = value;
  }
  return [best];
}""",
}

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
