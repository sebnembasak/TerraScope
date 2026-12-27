"""Maps of an analysis as GeoTIFF files for GIS software."""

from __future__ import annotations

import re
import zipfile
from collections.abc import Iterable
from io import BytesIO

import numpy as np
import tifffile

from terrascope.analyses.charts import MapImage
from terrascope.core.area import BBoxTuple

_CLASS_NODATA = 255
_ASCII = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")

# GeoTIFF 1.1: model type 2 (geographic), raster type 1 (pixel is area), CRS code EPSG:4326.
_GEO_KEYS = (1, 1, 0, 3, 1024, 0, 1, 2, 1025, 0, 1, 1, 2048, 0, 1, 4326)
_PIXEL_SCALE_TAG, _TIEPOINT_TAG, _GEO_KEYS_TAG, _NODATA_TAG = 33550, 33922, 34735, 42113

_README = """TerraScope haritaları

Koordinat sistemi: WGS84 (EPSG:4326)
İndeksler 20 m çözünürlüklü bantlar da kullanır, bu yüzden 10 m'lik komşu pikseller aynı değeri
taşıyabilir.

{files}

Copernicus Sentinel uydu verileri işlenerek hazırlanmıştır. İşleme Sentinel Hub ile yapılmıştır.
"""


def _encode(raster: np.ndarray, bbox: BBoxTuple, nodata: str | None) -> bytes:
    west, south, east, north = bbox
    height, width = raster.shape[:2]
    scale = ((east - west) / width, (north - south) / height, 0.0)
    tags: list[tuple[int, str, int, object, bool]] = [
        (_PIXEL_SCALE_TAG, "d", 3, scale, True),
        (_TIEPOINT_TAG, "d", 6, (0.0, 0.0, 0.0, west, north, 0.0), True),
        (_GEO_KEYS_TAG, "H", len(_GEO_KEYS), _GEO_KEYS, True),
    ]
    if nodata is not None:
        tags.append((_NODATA_TAG, "s", 0, nodata, True))
    buffer = BytesIO()
    tifffile.imwrite(
        buffer,
        raster,
        photometric="minisblack" if raster.ndim == 2 else "rgb",
        compression="zlib",
        metadata=None,
        extratags=tags,
    )
    return buffer.getvalue()


def geotiff(image: MapImage, bbox: BBoxTuple) -> bytes:
    """Encode the raster of a map whose pixels cover ``bbox`` exactly.

    Measurements are stored as 32-bit floats with NaN for missing data, class positions as bytes
    with 255 for missing data, and ready-made visualisations as colours.
    """
    raster = image.raster
    if image.legend is None:
        if raster.dtype.kind == "f":
            raster = np.clip(raster, 0, 1) * 255
        return _encode(raster.astype(np.uint8), bbox, None)
    if image.legend.continuous:
        return _encode(raster.astype(np.float32), bbox, "nan")
    classes = np.where(np.isfinite(raster), raster, _CLASS_NODATA)
    return _encode(classes.astype(np.uint8), bbox, str(_CLASS_NODATA))


def _file_name(position: int, title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", title.translate(_ASCII).lower()).strip("_")
    return f"{position}_{slug}.tif"


def _describe(name: str, image: MapImage) -> str:
    lines = [f"{name}: {image.title}"]
    if image.legend is None:
        lines.append("  Hazır görselleştirme (renk değerleri)")
    elif image.legend.continuous:
        lines.append("  Ölçülen değerler, veri olmayan yerler NaN")
    else:
        lines += [f"  {i} = {label}" for i, label in enumerate(image.legend.labels)]
        lines.append(f"  {_CLASS_NODATA} = veri yok")
    return "\n".join(lines)


def geotiff_archive(images: Iterable[MapImage], bbox: BBoxTuple) -> bytes:
    """Return a ZIP file with one GeoTIFF per map and a text that explains their values."""
    named = [(_file_name(i, image.title), image) for i, image in enumerate(images, start=1)]
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, image in named:
            archive.writestr(name, geotiff(image, bbox))
        files = "\n\n".join(_describe(name, image) for name, image in named)
        archive.writestr("OKUBENI.txt", _README.format(files=files))
    return buffer.getvalue()
