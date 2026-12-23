"""Matplotlib renderers that return figures as base64-encoded PNG strings."""

import base64
from collections.abc import Mapping, Sequence
from datetime import date
from io import BytesIO

import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
from matplotlib.dates import date2num


def save_heatmap_base64(data, title, cmap="viridis"):
    """Render a heatmap with a colour bar."""
    plt.figure(figsize=(8, 6))
    sns.heatmap(data, cmap=cmap, cbar=True, square=True)
    plt.title(title)
    plt.tight_layout()

    buf = BytesIO()
    plt.savefig(buf, format="png", bbox_inches="tight", pad_inches=0.1)
    plt.close()
    buf.seek(0)
    return base64.b64encode(buf.read()).decode("utf-8")


def save_histogram_base64(data, title):
    """Render a histogram of NDVI differences with the mean marked."""
    plt.figure(figsize=(8, 5))
    plt.hist(data[~np.isnan(data)].flatten(), bins=50, color="skyblue", edgecolor="black")
    plt.axvline(
        np.nanmean(data),
        color="red",
        linestyle="dashed",
        linewidth=1,
        label=f"Ortalama: {np.nanmean(data):.4f}",
    )
    plt.title(title)
    plt.xlabel("NDVI Fark Değeri")
    plt.ylabel("Piksel Sayısı")
    plt.legend()
    buf = BytesIO()
    plt.savefig(buf, format="png", bbox_inches="tight", pad_inches=0.1)
    plt.close()
    buf.seek(0)
    return base64.b64encode(buf.read()).decode("utf-8")


_TEXT_COLOR = "#374151"
_GRID_COLOR = "#E5E7EB"
_SERIES_COLORS = ("#00A86B", "#2A78D6")


def plot_index_series(
    dates: Sequence[date], series: Mapping[str, Sequence[float]], declines: Sequence[int] = ()
) -> str:
    """Render up to two index series as lines; NaN values leave gaps.

    Args:
        dates: Shared x positions.
        series: Values keyed by legend label.
        declines: Positions to mark on the first series.
    """
    positions = date2num(dates)
    fig, ax = plt.subplots(figsize=(10, 4.2))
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

    buffer = BytesIO()
    fig.savefig(buffer, format="png", bbox_inches="tight")
    plt.close(fig)
    return base64.b64encode(buffer.getvalue()).decode("utf-8")


def plot_histogram(data, title, xlabel, ylabel, color):
    """Render a histogram of the non-NaN values."""
    plt.figure(figsize=(7, 4))
    valid_data = data[~np.isnan(data)]

    if valid_data.size == 0:
        plt.text(0.5, 0.5, "Veri Yok", ha="center", va="center", transform=plt.gca().transAxes)

    else:
        plt.hist(valid_data.flatten(), color=color, bins=30, alpha=0.8, edgecolor="none")

    plt.title(title, fontsize=12)
    plt.xlabel(xlabel, fontsize=10)
    plt.ylabel(ylabel, fontsize=10)
    plt.tight_layout()

    buffer = BytesIO()
    plt.savefig(buffer, format="png")
    plt.close()
    buffer.seek(0)
    return base64.b64encode(buffer.read()).decode("utf-8")


def plot_heatmap(data, title):
    """Render a 2D raster as a heatmap stretched between its 5th and 95th percentiles."""
    plt.figure(figsize=(7, 7))
    vmin = np.nanpercentile(data, 5)
    vmax = np.nanpercentile(data, 95)

    sns.heatmap(
        data,
        cmap="viridis",
        cbar=True,
        square=True,
        vmin=vmin,
        vmax=vmax,
        xticklabels=False,
        yticklabels=False,
    )

    plt.title(title, fontsize=12)
    plt.tight_layout()

    buffer = BytesIO()
    plt.savefig(buffer, format="png")
    plt.close()
    buffer.seek(0)
    return base64.b64encode(buffer.read()).decode("utf-8")


def generate_image(data, title, cbar=False, cmap="magma", vmin=None, vmax=None):
    """Render a raster with ``imshow`` and an optional colour bar."""
    plt.figure(figsize=(10, 10))
    plt.imshow(data, cmap=cmap, vmin=vmin, vmax=vmax)

    if cbar:
        plt.colorbar(label="Değer", shrink=0.8, aspect=20, pad=0.02).ax.tick_params(labelsize=12)

    plt.title(title)

    buffer = BytesIO()
    plt.savefig(buffer, format="png", bbox_inches="tight", pad_inches=0.1)
    plt.close()
    buffer.seek(0)
    return base64.b64encode(buffer.read()).decode("utf-8")
