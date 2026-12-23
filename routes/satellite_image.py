from __future__ import annotations

from flask import Blueprint, jsonify
from flask.typing import ResponseReturnValue

from core.area import as_area
from routes.imagery import current_imagery
from routes.schemas import SatelliteImageRequest, parse_body
from services.image_fetcher import ImageFetcher
from utils.errors import InvalidRequestError

bp = Blueprint("satellite_image", __name__)


@bp.post("/get_satellite_image")
def get_image() -> ResponseReturnValue:
    params = parse_body(SatelliteImageRequest)
    try:
        image = ImageFetcher(current_imagery()).fetch_image(
            params.area, params.start_date.isoformat(), params.end_date.isoformat(), params.mode
        )
    except ValueError as exc:
        # The evalscript registry raises ValueError for modes it does not know.
        raise InvalidRequestError(f"Desteklenmeyen görüntü modu: {params.mode!r}.") from exc
    return jsonify({"image": image, "area_size": as_area(params.area).area_km2})
