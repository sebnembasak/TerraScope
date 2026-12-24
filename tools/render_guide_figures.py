"""Render the figures of the guide from satellite data.

Needs Sentinel Hub credentials. The charts are written as templates, so that they use the font and
the colours of the page.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from datetime import date, timedelta
from pathlib import Path

import numpy as np
from matplotlib import colormaps
from PIL import Image
from sentinelhub import CRS, BBox, DataCollection, SentinelHubCatalog, SentinelHubRequest
from sentinelhub.constants import MimeType

import terrascope
from terrascope.analyses.burn_severity import SEVERITY_CLASSES, summarize
from terrascope.config.thresholds import (
    DEVELOPED_CANOPY_NDVI,
    NDVI_CLASSES,
    NDVI_DECLINE,
    STRESS_LEVEL_PERCENT,
    STRESS_REFERENCE_PERCENTILE,
)
from terrascope.core.credentials import get_sentinel_hub_config
from terrascope.core.imagery import IndexQuery
from terrascope.core.sentinel_client import SentinelClient, output_size

ROOT = Path(terrascope.__file__).parent
IMAGES = ROOT / "static" / "images" / "guide"
FIGURES = ROOT / "templates" / "figures"

# Irrigated plain near Çumra, Konya.
PLAIN = (32.868, 37.578, 32.984, 37.632)
BARE_DAY = date(2025, 5, 22)
SUMMER_DAY = date(2025, 7, 14)
CLOUDY_DAY = date(2025, 5, 30)
LOOKBACK_DAYS = 20

# Median Sentinel-2A wavelengths in nanometres (ESA). Every chart uses the bands of the analyses.
WAVELENGTHS = {
    "B02": 493,
    "B03": 560,
    "B04": 665,
    "B05": 704,
    "B06": 741,
    "B07": 783,
    "B8A": 865,
    "B11": 1614,
    "B12": 2202,
}
BANDS = tuple(WAVELENGTHS)
CLOUD_CLASSES = (3, 8, 9, 10)

# Pixel windows (rows, columns) in the picture of the plain that lie inside one field.
SUMMER_FIELD = (slice(350, 384), slice(642, 670))
SPRING_FIELD = (slice(105, 129), slice(883, 897))

Picture = np.ndarray

# The same field on two days: name, reflectances and style.
States = Sequence[tuple[str, np.ndarray, str]]


class Plain:
    """Single satellite passes over the plain."""

    def __init__(self) -> None:
        self._config = get_sentinel_hub_config()
        self.client = SentinelClient.from_env()

    def bands(self, day: date) -> np.ndarray:
        """Return the reflectances in ``BANDS`` order, followed by the scene classification."""
        names = ", ".join(f'"{band}"' for band in (*BANDS, "SCL"))
        values = ", ".join(f"s.{band}" for band in (*BANDS, "SCL"))
        script = f"""//VERSION=3
function setup() {{
  return {{ input: [{names}], output: {{ bands: {len(BANDS) + 1}, sampleType: "FLOAT32" }} }};
}}
function evaluatePixel(s) {{
  return [{values}];
}}
"""
        request = SentinelHubRequest(
            evalscript=script,
            input_data=[
                SentinelHubRequest.input_data(
                    data_collection=DataCollection.SENTINEL2_L2A,
                    time_interval=(day.isoformat(), day.isoformat()),
                )
            ],
            responses=[SentinelHubRequest.output_response("default", MimeType.TIFF)],
            size=output_size(PLAIN),
            bbox=BBox(PLAIN, CRS.WGS84),
            config=self._config,
        )
        (raster,) = request.get_data()
        return raster

    def passes(self, start: date, end: date) -> dict[date, float]:
        """Return the cloud cover in percent of every pass, by day."""
        scenes = SentinelHubCatalog(config=self._config).search(
            DataCollection.SENTINEL2_L2A,
            bbox=BBox(PLAIN, CRS.WGS84),
            time=(start.isoformat(), end.isoformat()),
        )
        return {
            date.fromisoformat(scene["properties"]["datetime"][:10]): scene["properties"][
                "eo:cloud_cover"
            ]
            for scene in scenes
        }


def _true_colour(bands: np.ndarray) -> Picture:
    red, green, blue = (bands[..., BANDS.index(name)] for name in ("B04", "B03", "B02"))
    return np.clip(np.dstack([red, green, blue]) * 3.2, 0, 1)


def _cloudy(bands: np.ndarray) -> np.ndarray:
    return np.isin(bands[..., -1], CLOUD_CLASSES)


def _ndvi(bands: np.ndarray) -> np.ndarray:
    nir, red = bands[..., BANDS.index("B8A")], bands[..., BANDS.index("B04")]
    return (nir - red) / (nir + red)


def _ndvi_map(ndvi: np.ndarray) -> Picture:
    return colormaps["RdYlGn"](np.nan_to_num(ndvi))[..., :3]


def _save(picture: Picture, name: str) -> None:
    image = Image.fromarray((picture[..., :3] * 255).astype(np.uint8))
    # Only JPEG files use the quality.
    image.save(IMAGES / name, optimize=True, quality=85)


def _text(x: float, y: float, content: str, style: str = "", anchor: str = "start") -> str:
    kind = f' class="{style}"' if style else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}"{kind}>{content}</text>'


def _line(x1: float, y1: float, x2: float, y2: float, style: str) -> str:
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" class="{style}"/>'


def _bar(x: float, y: float, width: float, height: float, style: str, title: str = "") -> str:
    shape = f'x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{height:.1f}"'
    return f'<rect {shape} class="{style}"><title>{title}</title></rect>'


def _write(name: str, size: tuple[int, int], label: str, parts: Iterable[str]) -> None:
    width, height = size
    head = f'<svg class="chart" viewBox="0 0 {width} {height}" role="img" aria-label="{label}">'
    source = "\n".join([head, *(f"    {part}" for part in parts), "</svg>", ""])
    (FIGURES / f"{name}.html").write_text(source, encoding="utf-8")


def _series(points: Sequence[tuple[float, float, str]], style: str) -> list[str]:
    path = " ".join(f"{x:.1f},{y:.1f}" for x, y, _ in points)
    return [
        f'<polyline points="{path}" class="chart-line {style}"/>',
        *(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" class="chart-dot {style}">'
            f"<title>{title}</title></circle>"
            for x, y, title in points
        ),
    ]


def render_steps(plain: Plain, summer: np.ndarray) -> None:
    """Save the two pictures of the first steps and the calendar between them."""
    window = (slice(290, 390), slice(575, 725))
    _save(_true_colour(summer)[window], "area.png")
    _save(_ndvi_map(_ndvi(summer))[window], "result.png")

    passes = plain.passes(date(2025, 5, 1), date(2025, 5, 31))
    parts = []
    for column, name in enumerate(("Pt", "Sa", "Ça", "Pe", "Cu", "Ct", "Pz")):
        parts.append(_text(column * 60 + 30, 18, name, "chart-note", "middle"))
    first = date(2025, 5, 1)
    for offset in range(31):
        day = first + timedelta(offset)
        slot = first.weekday() + offset
        x, y = slot % 7 * 60 + 2, slot // 7 * 52 + 28
        cover = passes.get(day)
        style = "day" if cover is None else "day-clear" if cover < 20 else "day-cloudy"
        title = "Geçiş yok" if cover is None else f"Bulut oranı %{cover:.0f}"
        parts.append(_bar(x, y, 56, 48, style, f"{day.day} Mayıs. {title}"))
        parts.append(_text(x + 28, y + 20, str(day.day), f"{style}-text", "middle"))
        if cover is not None:
            parts.append(_text(x + 28, y + 39, f"%{cover:.0f}", f"{style}-text", "middle"))
    _write("calendar", (420, 290), "Mayıs 2025 uydu geçişleri ve bulut oranları", parts)


def render_light(states: States) -> None:
    """Draw how much red and near-infrared light one field reflects without and with a crop."""
    parts = []
    for panel, (name, bands, style) in enumerate(states):
        left = panel * 330
        parts.append(_text(left, 20, name, "chart-title"))
        parts.append(_bar(left, 232, 300, 44, f"ground-{style}"))
        for lane, (light, band) in enumerate((("Kırmızı", "B04"), ("Yakın kızılötesi", "B8A"))):
            share = float(np.median(bands[..., BANDS.index(band)]))
            x = left + 6 + lane * 142
            kind = "light-red" if band == "B04" else "light-infrared"
            half = 22 * share
            start, end = x + 66, x + 92
            parts += [
                f'<polygon points="{x},70 {x + 44},70 {x + 66},232 {x + 22},232" '
                f'class="{kind} light-in"/>',
                f'<polygon points="{start - half:.1f},232 {start + half:.1f},232 '
                f'{end + half:.1f},92 {end - half:.1f},92" class="{kind}"/>',
                _text(x, 58, light, "chart-note"),
                _text(end + 8 + half, 112, f"%{share * 100:.0f}", "chart-value"),
            ]
    label = "Aynı tarlanın bitkisizken ve bitkiliyken yansıttığı ışık"
    _write("light", (640, 280), label, parts)


def render_spectrum(states: States) -> None:
    """Draw the measured reflectance of the field in every band."""
    left, right, top, bottom = 50, 520, 50, 290

    def x_of(position: float) -> float:
        return left + position * (right - left) / (len(BANDS) - 1)

    def y_of(value: float) -> float:
        return bottom - value / 0.6 * (bottom - top)

    parts = []
    for value in (0, 0.2, 0.4, 0.6):
        parts.append(_line(left, y_of(value), right, y_of(value), "chart-grid"))
        parts.append(_text(left - 8, y_of(value) + 5, f"%{value * 100:.0f}", "chart-note", "end"))
    for i, band in enumerate(BANDS):
        parts.append(_text(x_of(i), bottom + 22, str(WAVELENGTHS[band]), "chart-note", "middle"))
    groups = (
        (0, 0, "Mavi"),
        (1, 1, "Yeşil"),
        (2, 2, "Kırmızı"),
        (3, 5, "Kırmızı kenar"),
        (6, 6, "Yakın"),
        (7, 8, "Kısa dalga"),
    )
    for start, end, name in groups:
        middle = (x_of(start) + x_of(end)) / 2
        parts.append(_text(middle, bottom + 46, name, "chart-label", "middle"))
    parts.append(_text(x_of(6), bottom + 64, "kızılötesi", "chart-label", "middle"))
    parts.append(_text(x_of(7.5), bottom + 64, "kızılötesi", "chart-label", "middle"))
    parts.append(_text(left - 42, 24, "Geri yansıyan ışık, dalga boyu nanometre", "chart-note"))
    for name, bands, style in states:
        values = np.median(bands[..., :-1], axis=(0, 1))
        parts += _series(
            [
                (x_of(i), y_of(v), f"{name}, {WAVELENGTHS[b]} nm: %{v * 100:.0f}")
                for i, (b, v) in enumerate(zip(BANDS, values, strict=True))
            ],
            f"series-{style}",
        )
        parts.append(_text(right + 14, y_of(values[-1]) + 5, name, "chart-label"))
    _write(
        "spectrum",
        (680, 366),
        "Aynı tarlanın bitkisizken ve bitkiliyken bant bant yansıtması",
        parts,
    )


def render_ruler(states: States) -> None:
    """Draw the USGS ranges of NDVI with both states of the field on them."""
    left, width = 10, 620
    parts = []
    lower = 0.0
    for index, (label, upper) in enumerate(NDVI_CLASSES):
        x = left + lower * width
        parts.append(_bar(x + 1, 60, (upper - lower) * width - 2, 34, f"range-{index + 1}", label))
        lower = upper
    for value in (0, 0.1, 0.2, 0.5, 0.6, 1):
        parts.append(_text(left + value * width, 114, f"{value:g}", "chart-note", "middle"))
    for middle, label in ((0.05, "Çıplak"), (0.35, "Seyrek"), (0.8, "Yoğun")):
        parts.append(_text(left + middle * width, 140, label, "chart-label", "middle"))
    for name, bands, _ in states:
        value = float(np.median(_ndvi(bands)))
        x = left + value * width
        parts.append(_line(x, 34, x, 98, "chart-marker"))
        anchor = "end" if value > 0.5 else "middle"
        parts.append(_text(x, 24, f"{name} {value:.2f}", "chart-label", anchor))
    _write("ruler", (640, 150), "NDVI aralıkları", parts)


def render_clouds(plain: Plain) -> None:
    """Save a cloudy pass, its discarded pixels and the picture completed from earlier passes."""
    window = (slice(120, 420), slice(420, 920))
    cloudy = plain.bands(CLOUDY_DAY)
    picture = _true_colour(cloudy)
    _save(picture[window], "cloudy.jpg")

    missing = _cloudy(cloudy)
    masked = picture.copy()
    masked[missing] = (0.93, 0.95, 0.93)
    _save(masked[window], "masked.jpg")
    print(f"discarded on {CLOUDY_DAY}: {missing[window].mean():.0%}")

    start = CLOUDY_DAY - timedelta(LOOKBACK_DAYS)
    earlier = plain.passes(start, CLOUDY_DAY - timedelta(1))
    for day in sorted(earlier, reverse=True):
        bands = plain.bands(day)
        usable = missing & ~_cloudy(bands)
        picture[usable] = _true_colour(bands)[usable]
        missing &= ~usable
        print(f"after {day}: {missing[window].mean():.1%} missing")
        if not missing[window].any():
            break
    _save(picture[window], "completed.jpg")


def render_season(plain: Plain) -> None:
    """Draw the NDVI of two fields in the same plain on fifteen clear days."""
    first = date(2025, 3, 8)
    days = [first + timedelta(15 * i) for i in range(15)]
    maps = plain.client.fetch_indices(PLAIN, [IndexQuery(day, day, "ndvi") for day in days])
    left, right, top, bottom = 40, 610, 40, 290
    span = (days[-1] - first).days

    def x_of(day: date) -> float:
        return left + (day - first).days / span * (right - left)

    def y_of(value: float) -> float:
        return bottom - value * (bottom - top)

    parts = []
    for value in (0, 0.25, 0.5, 0.75, 1):
        parts.append(_line(left, y_of(value), right, y_of(value), "chart-grid"))
        parts.append(_text(left - 8, y_of(value) + 5, f"{value:g}", "chart-note", "end"))
    months = ("Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim")
    for number, month in enumerate(months, start=4):
        x = x_of(date(2025, number, 1))
        parts.append(_line(x, bottom, x, bottom + 6, "chart-axis"))
        parts.append(_text(x, bottom + 24, month, "chart-note", "middle"))
    parts.append(_text(0, 18, "NDVI", "chart-note"))
    labels = (
        ("Erken gelişen tarla", SPRING_FIELD, "series-soil", date(2025, 4, 27), 0.94),
        ("Yaz ürünü ekili tarla", SUMMER_FIELD, "series-crop", date(2025, 8, 12), 1.03),
    )
    for name, window, style, label_day, label_value in labels:
        points = []
        for day, ndvi in zip(days, maps, strict=True):
            value = float(np.nanmedian(ndvi[window]))
            if np.isfinite(value):
                points.append((x_of(day), y_of(value), f"{day:%d.%m.%Y}: {value:.2f}"))
        parts += _series(points, style)
        parts.append(_text(x_of(label_day), y_of(label_value), name, "chart-label", "middle"))
        print(name, [title for *_, title in points])
    _write("season", (640, 320), "Aynı ovadaki iki tarlanın sezon boyunca NDVI değeri", parts)


def _histogram(
    name: str,
    label: str,
    values: np.ndarray,
    edges: np.ndarray,
    marked: Callable[[float], bool],
    lines: Sequence[tuple[float, str, str]],
) -> None:
    left, right, top, bottom = 10, 630, 70, 250
    counts, _ = np.histogram(values, edges)

    def x_of(value: float) -> float:
        return left + (value - edges[0]) / (edges[-1] - edges[0]) * (right - left)

    parts = []
    for count, low, high in zip(counts, edges, edges[1:], strict=False):
        height = count / counts.max() * (bottom - top)
        style = "bar-marked" if marked((low + high) / 2) else "bar-plain"
        width = x_of(high) - x_of(low) - 2
        title = f"{low:.2f} ile {high:.2f} arası: alanın %{count / values.size * 100:.1f} kadarı"
        parts.append(_bar(x_of(low) + 1, bottom - height, width, height, style, title))
    parts.append(_line(left, bottom, right, bottom, "chart-axis"))
    step = 0.1 if edges[-1] - edges[0] < 0.8 else 0.5
    ticks = np.arange(np.ceil(edges[0] / step - 1e-9), np.floor(edges[-1] / step + 1e-9) + 1)
    for tick in ticks * step:
        parts.append(_text(x_of(tick), bottom + 22, f"{tick:.1f}", "chart-note", "middle"))
    for row, (value, text, anchor) in enumerate(lines):
        y = 18 + row * 24
        parts.append(_line(x_of(value), y - 12, x_of(value), bottom, "chart-marker"))
        gap = 8 if anchor == "start" else -8
        parts.append(_text(x_of(value) + gap, y, text, "chart-label", anchor))
    _write(name, (640, 280), label, parts)


def _sample(name: str) -> dict[str, np.ndarray]:
    with np.load(ROOT / "samples" / f"{name}.npz") as data:
        return {key: data[key] for key in data.files if key != "allow_pickle"}


def _band(sample: dict[str, np.ndarray], prefix: str) -> np.ndarray:
    return next(values for key, values in sample.items() if key.startswith(prefix))


def render_stress() -> None:
    """Draw the NDRE of one field with its reference and marking level."""
    sample = _sample("plant_stress")
    canopy = _band(sample, "index_ndvi") >= DEVELOPED_CANOPY_NDVI
    ndre = _band(sample, "index_ndre")[canopy]
    reference = float(np.percentile(ndre, STRESS_REFERENCE_PERCENTILE))
    limit = reference * STRESS_LEVEL_PERCENT / 100
    # The limit is a bin edge, so no bar mixes both sides.
    size = (reference - limit) / 5
    below = int(np.ceil((limit - ndre.min()) / size))
    above = int(np.ceil((ndre.max() - limit) / size))
    edges = limit + size * np.arange(-below, above + 1)
    print(f"stress: reference {reference:.3f}, limit {limit:.3f}, {(ndre < limit).mean():.1%}")
    lines = (
        (reference, f"Referans {reference:.2f}", "end"),
        (limit, f"Referansın %{STRESS_LEVEL_PERCENT} düzeyi, {limit:.2f}", "end"),
    )
    label = "Bir tarladaki NDRE değerlerinin dağılımı"
    _histogram("stress", label, ndre, edges, lambda value: value < limit, lines)


def render_change() -> None:
    """Draw the NDVI change between two dates with the marking limit."""
    before, after = (
        values for key, values in sorted(_sample("ndvi_anomaly").items()) if "ndvi" in key
    )
    change = (after - before)[np.isfinite(after - before)]
    edges = np.arange(-0.9, 0.9001, 0.05)
    print(f"change: {(change <= NDVI_DECLINE).mean():.1%} marked")
    _histogram(
        "change",
        "İki dönem arasındaki NDVI farkının dağılımı",
        change,
        edges,
        lambda value: value < NDVI_DECLINE,
        ((NDVI_DECLINE, f"İşaretleme sınırı {NDVI_DECLINE}", "start"),),
    )


def render_fire() -> None:
    """Save the burn ratio before and after a fire and draw the share of each severity class."""
    before, after = (
        values for key, values in sorted(_sample("fire_analysis").items()) if "nbr" in key
    )
    for name, values in (("before", before), ("after", after)):
        _save(colormaps["RdYlGn"]((values + 0.5) / 1.4), f"fire_{name}.png")

    shares = summarize(before - after).class_fractions
    parts = []
    for row, (cls, share) in enumerate(zip(SEVERITY_CLASSES, shares, strict=True)):
        y = row * 34
        parts.append(_text(190, y + 21, cls.label, "chart-label", "end"))
        width = max(share * 380, 1)
        shape = f'x="202" y="{y + 4}" width="{width:.1f}" height="24"'
        parts.append(f'<rect {shape} fill="{cls.color}"/>')
        parts.append(_text(210 + width, y + 21, f"%{share * 100:.1f}", "chart-value"))
    size = (640, len(SEVERITY_CLASSES) * 34)
    _write("fire", size, "Yangın şiddeti sınıflarının alandaki payı", parts)


def render_details(summer: np.ndarray) -> None:
    """Save one place in a 10 m and in a 20 m band."""
    window = (slice(310, 350), slice(690, 750))
    for band, name in (("B04", "detail_10m.png"), ("B05", "detail_20m.png")):
        values = summer[..., BANDS.index(band)][window]
        low, high = np.percentile(values, [1, 99])
        grey = np.clip((values - low) / (high - low), 0, 1)
        _save(np.dstack([grey] * 3), name)


def render_field_ndvi() -> None:
    """Save the NDVI map of the field whose NDRE and NDMI maps are shown beside it."""
    _save(_ndvi_map(_band(_sample("ndre_analysis"), "index_ndvi")), "field_ndvi.png")


def main() -> None:
    IMAGES.mkdir(exist_ok=True)
    FIGURES.mkdir(exist_ok=True)
    plain = Plain()
    summer = plain.bands(SUMMER_DAY)
    render_steps(plain, summer)
    states = (
        ("Toprak açıkken", plain.bands(BARE_DAY)[SUMMER_FIELD], "soil"),
        ("Bitkiyle kaplıyken", summer[SUMMER_FIELD], "crop"),
    )
    render_light(states)
    render_spectrum(states)
    render_ruler(states)
    render_clouds(plain)
    render_season(plain)
    render_stress()
    render_change()
    render_fire()
    render_details(summer)
    render_field_ndvi()


if __name__ == "__main__":
    main()
