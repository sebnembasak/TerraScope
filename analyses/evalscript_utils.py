"""Lookup of Sentinel Hub evalscripts by analysis mode."""

from __future__ import annotations

from collections.abc import Callable

from evalscripts.barrensoil_evalscript import BarrenSoilEvalScript
from evalscripts.base_evalscript import BaseEvalScript
from evalscripts.burnedarea_evalscript import BurnedAreaEvalScript
from evalscripts.cloudless_evalscript import CloudlessEvalScript
from evalscripts.cloudless_evalscript_original import CloudlessEvalScriptOriginal
from evalscripts.cloudless_sentinel_evalscript import CloudlessSentinelEvalScript
from evalscripts.falsecolor_evalscript import FalseColorEvalScript
from evalscripts.forest_cut_evalscript import ForestCutEvalScript
from evalscripts.green_city_evalscript import GreenCityEvalScript
from evalscripts.landslide_evalscript import LandSlideEvalScript
from evalscripts.lda_evalscript import LDAEvalScript
from evalscripts.spectral_indices import SPECTRAL_INDICES
from evalscripts.swir_evalscript import SWIREvalScript
from evalscripts.true_color_optimized_l2a_evalscript import TrueColorOptimizedL2AEvalScript
from evalscripts.truecolor_evalscript import TrueColorEvalScript

_IMAGERY_EVALSCRIPTS: dict[str, type[BaseEvalScript]] = {
    "burned_area": BurnedAreaEvalScript,
    "true_color": TrueColorEvalScript,
    "truecoloroptimizedl2a": TrueColorOptimizedL2AEvalScript,
    "false_color": FalseColorEvalScript,
    "swir": SWIREvalScript,
    "barren_soil": BarrenSoilEvalScript,
    "landslide": LandSlideEvalScript,
    "forest_cut": ForestCutEvalScript,
    "greencity": GreenCityEvalScript,
    "lda": LDAEvalScript,
    "cloudless": CloudlessEvalScript,
    "cloudlessoriginal": CloudlessEvalScriptOriginal,
    "cloudlesssentinel": CloudlessSentinelEvalScript,
}

EVALSCRIPTS: dict[str, Callable[[], str]] = {
    **{name: index.evalscript for name, index in SPECTRAL_INDICES.items()},
    **{name: script_cls().get_script for name, script_cls in _IMAGERY_EVALSCRIPTS.items()},
}


def get_evalscript(mode: str) -> str:
    """Return the evalscript source for an analysis mode.

    Args:
        mode: Registered mode name, e.g. ``"ndvi"`` or ``"true_color"``.

    Returns:
        Evalscript source code.

    Raises:
        ValueError: If the mode is not registered.
    """
    try:
        render = EVALSCRIPTS[mode]
    except KeyError:
        raise ValueError(f"Unknown evalscript mode: {mode!r}") from None
    return render()
