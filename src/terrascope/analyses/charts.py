"""Charts and maps rendered as base64-encoded PNG images.

Figures are created directly instead of through ``pyplot``, whose shared "current figure" would
mix up the charts of requests that are served at the same time.
"""

from __future__ import annotations

import base64
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from io import BytesIO

import numpy as np
from matplotlib import colormaps
from matplotlib.axes import Axes
from matplotlib.colors import Colormap, ListedColormap, to_hex
from matplotlib.dates import date2num
from matplotlib.figure import Figure
from matplotlib.image import imsave
from matplotlib.patches import Patch

_TEXT_COLOR = "#374151"
_GRID_COLOR = "#E5E7EB"
_SERIES_COLORS = ("#00A86B", "#2A78D6")
_LEGEND_STEPS = 9


@dataclass(frozen=True)
class ColorScale:
    """Colour map and the values at its ends."""

    cmap: str
    vmin: float
    vmax: float


@dataclass(frozen=True)
class Legend:
    """Meaning of a map's colours.

    A continuous legend blends ``colors`` between its two labels. Otherwise every colour has a
    label of its own.
    """

    colors: tuple[str, ...]
    labels: tuple[str, ...]
    continuous: bool


@dataclass(frozen=True)
class MapImage:
    """One raster as a figure for the report and as an overlay for the interactive map.

    Attributes:
        title: Title of the figure and the overlay.
        figure: PNG with title and legend.
        overlay: PNG of the bare pixels, transparent where there is no data.
        legend: Colours of the overlay, or ``None`` for ready-made visualisations.
        raster: Values behind the image: measurements, class positions or colours.
    """

    title: str
    figure: str
    overlay: str
    legend: Legend | None
    raster: np.ndarray


# Fixed ranges keep the colours of an index comparable between fields and dates. They only affect
# the display. Values outside a range take the colour at its end.
INDEX_SCALES: Mapping[str, ColorScale] = {
    "ndvi": ColorScale("RdYlGn", 0.0, 1.0),
    "max_ndvi": ColorScale("RdYlGn", 0.0, 1.0),
    "evi": ColorScale("RdYlGn", 0.0, 1.0),
    "ndre": ColorScale("YlGn", 0.0, 0.7),
    "ndmi": ColorScale("BrBG", -0.6, 0.6),
}
# Has no white, which marks pixels without data.
RELATIVE_LEVEL = ColorScale("viridis", 40.0, 100.0)


def _encode(fig: Figure) -> str:
    buffer = BytesIO()
    fig.savefig(buffer, format="png", bbox_inches="tight", pad_inches=0.1)
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def _encode_pixels(
    raster: np.ndarray, cmap: str | Colormap | None, vmin: float | None, vmax: float | None
) -> str:
    buffer = BytesIO()
    # An unmasked NaN would spoil colour scaling and blank out the whole image.
    data = np.ma.masked_invalid(raster) if raster.ndim == 2 else raster
    imsave(buffer, data, format="png", cmap=cmap, vmin=vmin, vmax=vmax)
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def _map_figure(title: str) -> tuple[Figure, Axes]:
    fig = Figure(figsize=(7, 6))
    ax = fig.add_subplot()
    ax.set_title(title, fontsize=12, color=_TEXT_COLOR)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.spines[:].set_color(_GRID_COLOR)
    return fig, ax


def index_legend(index: str) -> Legend | None:
    """Return the legend of an index with a fixed scale."""
    scale = INDEX_SCALES.get(index)
    return _scale_legend(scale) if scale else None


def _scale_legend(scale: ColorScale) -> Legend:
    colors = colormaps[scale.cmap](np.linspace(0, 1, _LEGEND_STEPS))
    return Legend(
        colors=tuple(to_hex(color) for color in colors),
        labels=(f"{scale.vmin:.3g}", f"{scale.vmax:.3g}"),
        continuous=True,
    )


def heatmap(data: np.ndarray, title: str, scale: ColorScale) -> MapImage:
    """Render a raster with a colour bar. Pixels without data stay white."""
    fig, ax = _map_figure(title)
    image = ax.imshow(
        data, cmap=scale.cmap, vmin=scale.vmin, vmax=scale.vmax, interpolation="nearest"
    )
    below, above = np.any(data < scale.vmin), np.any(data > scale.vmax)
    extend = {(True, True): "both", (True, False): "min", (False, True): "max"}.get(
        (bool(below), bool(above)), "neither"
    )
    bar = fig.colorbar(image, ax=ax, shrink=0.8, pad=0.02, extend=extend)
    bar.outline.set_visible(False)
    bar.ax.tick_params(colors=_TEXT_COLOR)
    overlay = _encode_pixels(data, scale.cmap, scale.vmin, scale.vmax)
    return MapImage(title, _encode(fig), overlay, _scale_legend(scale), data)


def difference_map(data: np.ndarray, title: str) -> MapImage:
    """Render a change so that zero is always the neutral midpoint of the colours."""
    magnitudes = np.abs(data[np.isfinite(data)])
    limit = float(np.percentile(magnitudes, 98)) if magnitudes.size else 0.0
    limit = max(limit, 0.01)
    return heatmap(data, title, ColorScale("RdYlGn", -limit, limit))


def class_map(data: np.ndarray, title: str, classes: Sequence[tuple[str, str]]) -> MapImage:
    """Render a raster of class positions with a legend.

    Args:
        data: Positions into ``classes``. NaN marks pixels without data.
        title: Title above the map.
        classes: Label and colour of each class.
    """
    labels, colors = zip(*classes, strict=True)
    cmap, vmin, vmax = ListedColormap(colors), -0.5, len(classes) - 0.5
    fig, ax = _map_figure(title)
    ax.imshow(data, cmap=cmap, vmin=vmin, vmax=vmax, interpolation="nearest")
    ax.legend(
        handles=[Patch(facecolor=color, label=label) for label, color in classes],
        loc="upper center",
        bbox_to_anchor=(0.5, -0.02),
        ncols=min(len(classes), 3),
        frameon=False,
        labelcolor=_TEXT_COLOR,
    )
    overlay = _encode_pixels(data, cmap, vmin, vmax)
    legend = Legend(colors, labels, continuous=False)
    return MapImage(title, _encode(fig), overlay, legend, data)


def rgb_map(image: np.ndarray, title: str) -> MapImage:
    """Render a ready-made colour visualisation."""
    fig, ax = _map_figure(title)
    ax.imshow(image)
    return MapImage(title, _encode(fig), _encode_pixels(image, None, None, None), None, image)


def raster_image(raster: np.ndarray, index: str) -> str:
    """Encode a raster pixel by pixel, without axes. Known indices use their fixed scale."""
    scale = INDEX_SCALES.get(index)
    if scale is None:
        return _encode_pixels(raster, None, None, None)
    return _encode_pixels(raster, scale.cmap, scale.vmin, scale.vmax)


def histogram(
    data: np.ndarray,
    title: str,
    xlabel: str,
    *,
    color: str = _SERIES_COLORS[0],
    mark_mean: bool = False,
) -> str:
    """Render the distribution of the finite values."""
    fig = Figure(figsize=(7, 4))
    ax = fig.add_subplot()
    values = data[np.isfinite(data)]
    if values.size:
        ax.hist(values, bins=40, color=color)
        if mark_mean:
            mean = float(values.mean())
            ax.axvline(mean, color=_TEXT_COLOR, linestyle="dashed", label=f"Ortalama: {mean:.4f}")
            ax.legend(frameon=False, labelcolor=_TEXT_COLOR)
    else:
        ax.text(0.5, 0.5, "Veri Yok", ha="center", va="center", transform=ax.transAxes)
    ax.set_title(title, fontsize=12, color=_TEXT_COLOR)
    ax.set_xlabel(xlabel, color=_TEXT_COLOR)
    ax.set_ylabel("Piksel Sayısı", color=_TEXT_COLOR)
    ax.tick_params(colors=_TEXT_COLOR, length=0)
    ax.grid(axis="y", color=_GRID_COLOR)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(_GRID_COLOR)
    return _encode(fig)


def index_series(
    dates: Sequence[date], series: Mapping[str, Sequence[float]], declines: Sequence[int] = ()
) -> str:
    """Render up to two index series as lines. NaN values leave gaps.

    Args:
        dates: Shared x positions.
        series: Values keyed by legend label.
        declines: Positions to mark on the first series.
    """
    positions = date2num(dates)
    fig = Figure(figsize=(10, 4.2))
    ax = fig.add_subplot()
    for (label, values), color in zip(series.items(), _SERIES_COLORS, strict=False):
        ax.plot(
            positions,
            values,
            label=label,
            color=color,
            linewidth=2,
            marker="o",
            markersize=8,
            markeredgecolor="white",
            markeredgewidth=1.5,
        )

    if declines:
        first = next(iter(series.values()))
        ax.scatter(
            [positions[i] for i in declines],
            [first[i] for i in declines],
            s=190,
            facecolors="none",
            edgecolors="#D03B3B",
            linewidths=2,
            label="Belirgin düşüş",
            zorder=3,
        )

    values = np.concatenate([np.asarray(v, dtype=float) for v in series.values()])
    ax.set_ylim(min(0.0, np.nanmin(values) - 0.05), max(0.5, np.nanmax(values) + 0.1))
    ax.set_xticks(positions, [day.strftime("%d.%m.%Y") for day in dates])
    ax.set_ylabel("Ortalama değer", color=_TEXT_COLOR)
    ax.tick_params(colors=_TEXT_COLOR, length=0)
    ax.grid(axis="y", color=_GRID_COLOR, linewidth=1)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(_GRID_COLOR)
    ax.legend(
        loc="lower left", bbox_to_anchor=(0, 1), ncols=3, frameon=False, labelcolor=_TEXT_COLOR
    )

    return _encode(fig)
