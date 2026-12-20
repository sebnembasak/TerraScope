from __future__ import annotations

from flask import Blueprint, jsonify
from flask.typing import ResponseReturnValue

from analyses.analysis_functions import calculate_area_size
from routes.schemas import SatelliteImageRequest, parse_body
from services.image_fetcher import ImageFetcher
from utils.errors import InvalidRequestError

bp = Blueprint("get_satellite_image", __name__)


@bp.post("/get_satellite_image")
def get_image() -> ResponseReturnValue:
    params = parse_body(SatelliteImageRequest)
    try:
        image = ImageFetcher().fetch_image(
            params.bbox, params.start_date.isoformat(), params.end_date.isoformat(), params.mode
        )
    except ValueError as exc:
        # The evalscript registry raises ValueError for modes it does not know.
        raise InvalidRequestError(f"Desteklenmeyen görüntü modu: {params.mode!r}.") from exc
    return jsonify({"image": image, "area_size": calculate_area_size(params.bbox)})
