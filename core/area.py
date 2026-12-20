"""Area of interest: a WGS84 bounding box, optionally narrowed to a polygon."""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from pyproj import Geod
from shapely.geometry import MultiPolygon, Polygon, box, shape

BBoxTuple = tuple[float, float, float, float]

_GEOD = Geod(ellps="WGS84")


@dataclass(frozen=True)
class AreaOfInterest:
    """A bounding box with an optional polygon that clips every Sentinel Hub request.

    It iterates like its bounding box, so code that only needs the extent can keep unpacking
    ``(min_lon, min_lat, max_lon, max_lat)``.
    """

    bbox: BBoxTuple
    polygon: Polygon | MultiPolygon | None = None

    @classmethod
    def from_geojson(cls, geometry: Mapping[str, Any]) -> AreaOfInterest:
        """Build an area from a GeoJSON ``Polygon`` or ``MultiPolygon`` geometry.

        Raises:
            ValueError: If the geometry is not a valid, non-empty (multi)polygon.
        """
        try:
            parsed = shape(geometry)
        except (AttributeError, KeyError, TypeError, ValueError) as exc:
            raise ValueError("geçerli bir GeoJSON geometrisi olmalı") from exc
        if not isinstance(parsed, Polygon | MultiPolygon):
            raise ValueError("Polygon veya MultiPolygon olmalı")
        if parsed.is_empty or not parsed.is_valid:
            raise ValueError("poligon boş olmamalı ve kendisiyle kesişmemeli")
        min_lon, min_lat, max_lon, max_lat = parsed.bounds
        return cls((min_lon, min_lat, max_lon, max_lat), parsed)

    @property
    def area_km2(self) -> float:
        """Geodesic area of the polygon, or of the bounding box when there is none."""
        geometry = self.polygon if self.polygon is not None else box(*self.bbox)
        area_m2, _ = _GEOD.geometry_area_perimeter(geometry)
        return abs(area_m2) / 1e6

    @property
    def bbox_area_km2(self) -> float:
        """Geodesic area of the bounding box, the footprint of every returned raster."""
        area_m2, _ = _GEOD.geometry_area_perimeter(box(*self.bbox))
        return abs(area_m2) / 1e6

    @property
    def inside_fraction(self) -> float:
        """Share of the bounding box covered by the area, i.e. of each raster's pixels."""
        return min(1.0, self.area_km2 / self.bbox_area_km2)

    def __iter__(self) -> Iterator[float]:
        return iter(self.bbox)

    def __len__(self) -> int:
        return 4


AreaLike = AreaOfInterest | Sequence[float]


def as_area(value: AreaLike) -> AreaOfInterest:
    """Wrap a plain ``(min_lon, min_lat, max_lon, max_lat)`` sequence as an area."""
    if isinstance(value, AreaOfInterest):
        return value
    min_lon, min_lat, max_lon, max_lat = (float(v) for v in value)
    return AreaOfInterest((min_lon, min_lat, max_lon, max_lat))
