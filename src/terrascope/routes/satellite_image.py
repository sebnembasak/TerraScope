from __future__ import annotations

from flask import Blueprint, jsonify
from flask.typing import ResponseReturnValue
from pydantic_core import to_jsonable_python

from terrascope.analyses.charts import index_legend
from terrascope.core.area import as_area
from terrascope.routes.imagery import current_imagery
from terrascope.routes.schemas import SatelliteImageRequest, parse_body
from terrascope.services.image_fetcher import ImageFetcher
from terrascope.utils.errors import InvalidRequestError

bp = Blueprint("satellite_image", __name__)


@bp.post("/get_satellite_image")
def get_image() -> ResponseReturnValue:
    params = parse_body(SatelliteImageRequest)
    try:
        image = ImageFetcher(current_imagery()).fetch_image(
            params.area, params.start_date, params.end_date, params.mode
        )
    except ValueError as exc:
        # The evalscript registry raises ValueError for modes it does not know.
        raise InvalidRequestError(f"Desteklenmeyen görüntü modu: {params.mode!r}.") from exc
    return jsonify(
        {
            "image": image,
            "legend": to_jsonable_python(index_legend(params.mode)),
            "area_size": as_area(params.area).area_km2,
        }
    )
