"""Lookup of Sentinel Hub evalscripts by analysis mode."""

from __future__ import annotations

from evalscripts.bai_evalscript import BAIEvalScript
from evalscripts.barrensoil_evalscript import BarrenSoilEvalScript
from evalscripts.base_evalscript import BaseEvalScript
from evalscripts.burnedarea_evalscript import BurnedAreaEvalScript
from evalscripts.cloudless_evalscript import CloudlessEvalScript
from evalscripts.cloudless_evalscript_original import CloudlessEvalScriptOriginal
from evalscripts.cloudless_sentinel_evalscript import CloudlessSentinelEvalScript
from evalscripts.evi_evalscript import EVIEvalScript
from evalscripts.falsecolor_evalscript import FalseColorEvalScript
from evalscripts.forest_cut_evalscript import ForestCutEvalScript
from evalscripts.green_city_evalscript import GreenCityEvalScript
from evalscripts.landslide_evalscript import LandSlideEvalScript
from evalscripts.lda_evalscript import LDAEvalScript
from evalscripts.max_ndvi_evalscript import MaxNDVIEvalScript
from evalscripts.msi_evalscript import MSIEvalScript
from evalscripts.nbr_evalscript import NBREvalScript
from evalscripts.ndmi_evalscript import NDMIEvalScript
from evalscripts.ndre_evalscript import NDREEvalScript
from evalscripts.ndvi_evalscript import NDVIEvalScript
from evalscripts.swir_evalscript import SWIREvalScript
from evalscripts.true_color_optimized_l2a_evalscript import TrueColorOptimizedL2AEvalScript
from evalscripts.truecolor_evalscript import TrueColorEvalScript

EVALSCRIPTS: dict[str, type[BaseEvalScript]] = {
    "ndvi": NDVIEvalScript,
    "evi": EVIEvalScript,
    "nbr": NBREvalScript,
    "ndmi": NDMIEvalScript,
    "ndre": NDREEvalScript,
    "msi": MSIEvalScript,
    "max_ndvi": MaxNDVIEvalScript,
    "bai": BAIEvalScript,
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
        script_cls = EVALSCRIPTS[mode]
    except KeyError:
        raise ValueError(f"Unknown evalscript mode: {mode!r}") from None
    return script_cls().get_script()
