"""Lookup of Sentinel Hub evalscripts by mode.

Every ``imagery/<mode>.js`` file is a complete visualisation script; index scripts are assembled
in :mod:`terrascope.evalscripts.spectral_indices`.
"""

from __future__ import annotations

from pathlib import Path

from terrascope.evalscripts.spectral_indices import SPECTRAL_INDICES

_IMAGERY_DIR = Path(__file__).parent / "imagery"

EVALSCRIPTS: dict[str, str] = {
    **{path.stem: path.read_text(encoding="utf-8") for path in sorted(_IMAGERY_DIR.glob("*.js"))},
    **{name: index.evalscript() for name, index in SPECTRAL_INDICES.items()},
}


def get_evalscript(mode: str) -> str:
    """Return the evalscript source registered for ``mode``, e.g. ``"ndvi"`` or ``"true_color"``.

    Raises:
        ValueError: If the mode is not registered.
    """
    try:
        return EVALSCRIPTS[mode]
    except KeyError:
        raise ValueError(f"Unknown evalscript mode: {mode!r}") from None
