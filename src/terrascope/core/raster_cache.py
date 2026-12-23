"""Size-bounded disk cache for Sentinel Hub rasters."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import tempfile
import time
from collections.abc import Mapping
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import numpy as np

from terrascope.paths import PROJECT_ROOT
from terrascope.utils.errors import ConfigurationError

logger = logging.getLogger(__name__)

DEFAULT_CACHE_DIR = PROJECT_ROOT / ".cache" / "rasters"
DEFAULT_MAX_MB = 512

# Scenes can reach the archive days after acquisition, so a window that ended recently may still
# gain observations.
SETTLING_PERIOD = timedelta(days=10)
UNSETTLED_TTL = timedelta(hours=6)


def cache_key(payload: Mapping[str, Any]) -> str:
    """Hash a request payload independently of its key order."""
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode()).hexdigest()


class RasterCache:
    """Store rasters as ``.npy`` files and evict the least recently used ones.

    A file's modification time records when it was written and its access time when it was last
    read. Disk failures are logged and treated as misses, so they never fail an analysis.
    """

    def __init__(self, directory: Path, max_bytes: int) -> None:
        self._directory = directory
        self._max_bytes = max_bytes

    @classmethod
    def from_env(cls) -> RasterCache | None:
        """Build the cache from ``TERRASCOPE_CACHE_*``, or ``None`` when it is disabled.

        Raises:
            ConfigurationError: If the size limit is not a non-negative integer.
        """
        raw_limit = os.environ.get("TERRASCOPE_CACHE_MAX_MB") or str(DEFAULT_MAX_MB)
        if not raw_limit.isdecimal():
            raise ConfigurationError("TERRASCOPE_CACHE_MAX_MB negatif olmayan bir tam sayı olmalı.")
        if int(raw_limit) == 0:
            return None
        directory = Path(os.environ.get("TERRASCOPE_CACHE_DIR") or DEFAULT_CACHE_DIR)
        return cls(directory, int(raw_limit) * 1024 * 1024)

    def get(self, key: str, window_end: date) -> np.ndarray | None:
        """Return the raster stored under ``key``, or ``None`` if it is missing or stale."""
        path = self._path(key)
        try:
            written = path.stat().st_mtime
            if _is_stale(written, window_end):
                return None
            raster = np.load(path, allow_pickle=False)
            os.utime(path, (time.time(), written))
        except FileNotFoundError:
            return None
        except (OSError, ValueError, EOFError) as exc:
            logger.warning("Ignoring unreadable cache entry %s: %r", path.name, exc)
            return None
        return raster

    def put(self, key: str, raster: np.ndarray) -> None:
        """Store ``raster`` atomically, then evict old entries beyond the size limit."""
        temporary: Path | None = None
        try:
            self._directory.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                dir=self._directory, suffix=".tmp", delete=False
            ) as file:
                temporary = Path(file.name)
                np.save(file, raster, allow_pickle=False)
            temporary.replace(self._path(key))
            self._evict()
        except (OSError, ValueError) as exc:
            logger.warning("Could not cache raster %s: %r", key, exc)
            if temporary is not None:
                temporary.unlink(missing_ok=True)

    def _path(self, key: str) -> Path:
        return self._directory / f"{key}.npy"

    def _evict(self) -> None:
        entries = []
        for path in self._directory.glob("*.npy"):
            try:
                stat = path.stat()
            except FileNotFoundError:
                continue
            entries.append((stat.st_atime, stat.st_size, path))

        total = sum(size for _, size, _ in entries)
        for _, size, path in sorted(entries):
            if total <= self._max_bytes:
                break
            path.unlink(missing_ok=True)
            total -= size


def _is_stale(written: float, window_end: date) -> bool:
    written_at = datetime.fromtimestamp(written, UTC)
    if written_at.date() > window_end + SETTLING_PERIOD:
        return False
    return datetime.now(UTC) - written_at > UNSETTLED_TTL
