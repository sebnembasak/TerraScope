"""Request payload schemas shared by the analysis endpoints."""

from __future__ import annotations

import math
from datetime import date
from typing import Annotated, Any, Literal, Self

from flask import request
from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict, Field, model_validator

from terrascope.core.area import AreaOfInterest
from terrascope.utils.errors import InvalidRequestError

# Sentinel-2A launch date; earlier requests can never return imagery.
SENTINEL2_FIRST_DATE = date(2015, 6, 23)

# Sentinel Hub serves the L2A product worldwide from January 2017.
FIRST_COMPARISON_YEAR = 2017

# Keeps capped outputs at a meaningful ground resolution (~50 m/px for a square at the limit).
MAX_AREA_KM2 = 2_500.0

_KM_PER_DEGREE_LAT = 110.574
_KM_PER_DEGREE_LON_AT_EQUATOR = 111.320


def _coerce_bbox(value: object) -> object:
    if isinstance(value, str):
        value = [part.strip() for part in value.split(",")]
    if not isinstance(value, list | tuple) or len(value) != 4:
        raise ValueError("4 sayıdan oluşmalı: [min_lon, min_lat, max_lon, max_lat]")
    return value


def approximate_area_km2(bbox: tuple[float, float, float, float]) -> float:
    """Approximate the area of a WGS84 bounding box with an equirectangular projection."""
    min_lon, min_lat, max_lon, max_lat = bbox
    mid_lat = math.radians((min_lat + max_lat) / 2)
    width = (max_lon - min_lon) * _KM_PER_DEGREE_LON_AT_EQUATOR * math.cos(mid_lat)
    height = (max_lat - min_lat) * _KM_PER_DEGREE_LAT
    return abs(width * height)


def _check_bbox(bbox: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
    min_lon, min_lat, max_lon, max_lat = bbox
    if not (-180.0 <= min_lon < max_lon <= 180.0):
        raise ValueError("boylamlar [-180, 180] aralığında ve min < max olmalı")
    if not (-90.0 <= min_lat < max_lat <= 90.0):
        raise ValueError("enlemler [-90, 90] aralığında ve min < max olmalı")
    area = approximate_area_km2(bbox)
    if area > MAX_AREA_KM2:
        raise ValueError(f"alan {area:.0f} km²; en fazla {MAX_AREA_KM2:.0f} km² seçilebilir")
    return bbox


def _check_observation_date(value: date) -> date:
    if value < SENTINEL2_FIRST_DATE:
        raise ValueError(f"tarih {SENTINEL2_FIRST_DATE.isoformat()} veya sonrası olmalı")
    if value > date.today():
        raise ValueError("tarih bugünden ileri olamaz")
    return value


BBox = Annotated[
    tuple[float, float, float, float],
    BeforeValidator(_coerce_bbox),
    AfterValidator(_check_bbox),
]
ObservationDate = Annotated[date, AfterValidator(_check_observation_date)]
Contamination = Annotated[float, Field(gt=0.0, le=0.5)]


def _ensure_ordered(start: date, end: date, label: str) -> None:
    if start > end:
        raise ValueError(f"{label}: başlangıç tarihi bitiş tarihinden sonra olamaz")


MAX_POLYGON_VERTICES = 2_000


class AnalysisRequest(BaseModel):
    """Common request fields: the area as a ``bbox``, a GeoJSON ``geometry``, or both.

    When a geometry is given its bounds replace the bounding box and every analysis is
    restricted to the pixels inside it.
    """

    model_config = ConfigDict(frozen=True, extra="ignore")

    bbox: BBox
    geometry: dict[str, Any] | None = None

    @model_validator(mode="before")
    @classmethod
    def _bbox_from_geometry(cls, data: Any) -> Any:
        if not isinstance(data, dict) or data.get("geometry") is None:
            return data
        area = AreaOfInterest.from_geojson(data["geometry"])
        return {**data, "bbox": list(area.bbox)}

    @model_validator(mode="after")
    def _check_geometry(self) -> Self:
        if self.geometry is not None:
            polygon = AreaOfInterest.from_geojson(self.geometry).polygon
            assert polygon is not None
            vertices = sum(
                len(part.exterior.coords) + sum(len(r.coords) for r in part.interiors)
                for part in getattr(polygon, "geoms", [polygon])
            )
            if vertices > MAX_POLYGON_VERTICES:
                raise ValueError(f"poligon en fazla {MAX_POLYGON_VERTICES} köşe içerebilir")
        return self

    @property
    def area(self) -> AreaOfInterest:
        """The requested area, clipped to the polygon when one was sent."""
        if self.geometry is not None:
            return AreaOfInterest.from_geojson(self.geometry)
        return AreaOfInterest(self.bbox)


class DateRangeRequest(AnalysisRequest):
    start_date: ObservationDate
    end_date: ObservationDate

    @model_validator(mode="after")
    def _validate_order(self) -> Self:
        _ensure_ordered(self.start_date, self.end_date, "tarih aralığı")
        return self


class SatelliteImageRequest(DateRangeRequest):
    mode: str = Field(min_length=1, max_length=64)


class MoistureRequest(DateRangeRequest):
    contamination: Contamination = 0.05


class NdviAnomalyRequest(AnalysisRequest):
    start_date_1: ObservationDate
    end_date_1: ObservationDate
    start_date_2: ObservationDate
    end_date_2: ObservationDate
    method: Literal["threshold", "kmeans", "isoforest"] = "threshold"
    contamination: Contamination = 0.02

    @model_validator(mode="after")
    def _validate_periods(self) -> Self:
        _ensure_ordered(self.start_date_1, self.end_date_1, "1. dönem")
        _ensure_ordered(self.start_date_2, self.end_date_2, "2. dönem")
        _ensure_ordered(self.end_date_1, self.start_date_2, "dönem sırası")
        return self


class FireAnalysisRequest(AnalysisRequest):
    fire_date: ObservationDate


class GreenCityRequest(DateRangeRequest):
    mode: Literal["barren_soil", "landslide", "forest_cut", "greencity"]


class ParcelAnalysisRequest(AnalysisRequest):
    crop_type: Literal["bugday", "aycicegi", "pamuk", "misir"] = "bugday"
    end_date: ObservationDate
    same_crop_years: tuple[int, ...] = ()

    @model_validator(mode="after")
    def _validate_years(self) -> Self:
        years = self.same_crop_years
        if len(set(years)) != len(years):
            raise ValueError("karşılaştırma yılları: her yıl bir kez seçilebilir")
        if any(not FIRST_COMPARISON_YEAR <= year < self.end_date.year for year in years):
            raise ValueError(
                f"karşılaştırma yılları: {FIRST_COMPARISON_YEAR} ile analiz tarihinden önceki yıl "
                "arasında olmalı"
            )
        return self


class YieldForecastRequest(AnalysisRequest):
    current_date: ObservationDate
    historical_start_date: ObservationDate
    historical_end_date: ObservationDate

    @model_validator(mode="after")
    def _validate_periods(self) -> Self:
        _ensure_ordered(self.historical_start_date, self.historical_end_date, "geçmiş dönem")
        return self


def parse_body[ModelT: BaseModel](model: type[ModelT]) -> ModelT:
    """Validate the JSON body of the current request against ``model``.

    Raises:
        InvalidRequestError: If the body is missing or is not a JSON object.
        pydantic.ValidationError: If the payload does not satisfy the schema.
    """
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise InvalidRequestError("İstek gövdesi JSON nesnesi olmalıdır.")
    return model.model_validate(payload)
