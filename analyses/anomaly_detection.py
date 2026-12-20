"""Pixel-level anomaly detection on index rasters and index difference maps.

All detectors return an integer mask with the input's shape: ``1`` marks an anomalous
pixel, ``0`` a normal or invalid (NaN/inf) pixel.
"""

from __future__ import annotations

from typing import Literal

import numpy as np
from sklearn.cluster import KMeans
from sklearn.ensemble import IsolationForest

Direction = Literal["negative", "positive", "both"]

# An NDVI loss of 0.15 or more between two dates is the change magnitude commonly treated
# as a significant vegetation decline in change-detection practice; smaller shifts are
# within the range of phenology, illumination and residual atmospheric noise.
NDVI_DECLINE_THRESHOLD = -0.15
ROBUST_Z_THRESHOLD = -2.0

# Scales the median absolute deviation to the standard deviation of a normal distribution.
_MAD_TO_STD = 1.4826
_RANDOM_STATE = 42


def _flatten_valid(data: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    flat = np.asarray(data, dtype=np.float64).ravel()
    return flat, np.isfinite(flat)


def _to_mask(flags: np.ndarray, valid: np.ndarray, shape: tuple[int, ...]) -> np.ndarray:
    mask = np.zeros(valid.shape, dtype=int)
    mask[valid] = flags.astype(int)
    return mask.reshape(shape)


def robust_zscore(values: np.ndarray) -> np.ndarray:
    """Compute median/MAD based z-scores, insensitive to the outliers being detected.

    Args:
        values: 1D array of finite values.

    Returns:
        Z-scores with the same shape; all zeros when the MAD is zero.
    """
    median = np.median(values)
    mad = np.median(np.abs(values - median)) * _MAD_TO_STD
    if mad == 0:
        return np.zeros_like(values, dtype=np.float64)
    return (values - median) / mad


def detect_anomalies_threshold(
    diff_map: np.ndarray,
    decline_threshold: float = NDVI_DECLINE_THRESHOLD,
    z_threshold: float | None = None,
) -> np.ndarray:
    """Flag pixels whose index declined by at least an absolute amount.

    The absolute criterion keeps the anomaly ratio data-driven: an unchanged field yields
    no anomalies and a field that collapsed entirely is flagged entirely. The optional
    robust z-score criterion only adds locality and is off by default, because a
    widespread decline shifts the median and would hide itself.

    Args:
        diff_map: Index difference map (later minus earlier).
        decline_threshold: Maximum (negative) change that still counts as a decline.
        z_threshold: If set, pixels must also have a robust z-score at or below it.

    Returns:
        Anomaly mask with the shape of ``diff_map``.
    """
    flat, valid = _flatten_valid(diff_map)
    values = flat[valid]
    flags = values <= decline_threshold
    if z_threshold is not None and values.size:
        flags &= robust_zscore(values) <= z_threshold
    return _to_mask(flags, valid, np.shape(diff_map))


def detect_anomalies_kmeans(
    diff_map: np.ndarray,
    n_clusters: int = 2,
    significance_threshold: float | None = NDVI_DECLINE_THRESHOLD,
) -> np.ndarray:
    """Flag the cluster with the lowest centroid as a decline anomaly.

    K-Means always splits the data, so without a significance check about half of an
    unchanged field would be flagged. The lowest cluster is therefore reported only when
    its centroid is at or below ``significance_threshold``.

    Args:
        diff_map: Index difference map (later minus earlier).
        n_clusters: Number of clusters.
        significance_threshold: Centroid value the lowest cluster must reach to be
            reported; ``None`` disables the check.

    Returns:
        Anomaly mask with the shape of ``diff_map``.
    """
    flat, valid = _flatten_valid(diff_map)
    values = flat[valid].reshape(-1, 1)
    if len(values) < n_clusters:
        return _to_mask(np.zeros(len(values), dtype=bool), valid, np.shape(diff_map))

    kmeans = KMeans(n_clusters=n_clusters, n_init=10, random_state=_RANDOM_STATE)
    labels = kmeans.fit_predict(values)
    centroids = kmeans.cluster_centers_.ravel()
    lowest = int(np.argmin(centroids))

    flags = labels == lowest
    if significance_threshold is not None and centroids[lowest] > significance_threshold:
        flags[:] = False
    return _to_mask(flags, valid, np.shape(diff_map))


def detect_anomalies_isoforest(
    data: np.ndarray,
    contamination: float = 0.02,
    direction: Direction = "both",
) -> np.ndarray:
    """Flag statistical outliers with an Isolation Forest.

    The share of flagged pixels is approximately ``contamination`` by construction, so
    the resulting ratio describes the chosen sensitivity, not the field condition.

    Args:
        data: Index raster or difference map.
        contamination: Expected outlier share in ``(0, 0.5]``.
        direction: Keep outliers below the median (``"negative"``), above it
            (``"positive"``) or both.

    Returns:
        Anomaly mask with the shape of ``data``.
    """
    flat, valid = _flatten_valid(data)
    values = flat[valid]
    if values.size == 0:
        return _to_mask(np.zeros(0, dtype=bool), valid, np.shape(data))

    forest = IsolationForest(contamination=contamination, random_state=_RANDOM_STATE)
    flags = forest.fit_predict(values.reshape(-1, 1)) == -1

    median = np.median(values)
    if direction == "negative":
        flags &= values < median
    elif direction == "positive":
        flags &= values > median
    return _to_mask(flags, valid, np.shape(data))
