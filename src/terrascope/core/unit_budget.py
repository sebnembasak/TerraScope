"""Daily limit on the Sentinel Hub processing units the application may spend."""

from __future__ import annotations

import re
import threading
from collections.abc import Callable
from datetime import UTC, date, datetime

from terrascope.utils.errors import QuotaExceededError

_BANDS = re.compile(r"\b(?:B0[1-9]|B1[0-2]|B8A|SCL|CLM|CLP)\b")

# One unit covers 512 x 512 px, three bands and one acquisition; no request counts as less than
# a hundredth of that area, and 32-bit output doubles the cost.
_UNIT_PIXELS = 512 * 512
_MIN_AREA_FACTOR = 0.01
# Observed where neighbouring orbits overlap: 15 acquisitions in 30 days.
_DAYS_PER_ACQUISITION = 2


def estimate_units(evalscript: str, size: tuple[int, int], start: date, end: date) -> float:
    """Estimate the processing units of a request, assuming overlapping orbits."""
    width, height = size
    area = max(width * height / _UNIT_PIXELS, _MIN_AREA_FACTOR)
    bands = len(set(_BANDS.findall(evalscript))) / 3
    depth = 2 if "FLOAT32" in evalscript else 1
    # Only mosaicking by orbit reads every acquisition in the range.
    days = (end - start).days + 1
    acquisitions = max(1.0, days / _DAYS_PER_ACQUISITION) if "ORBIT" in evalscript else 1
    return area * bands * depth * acquisitions


def _today() -> date:
    return datetime.now(UTC).date()


class UnitBudget:
    """Counts estimated units per UTC day, within one process."""

    def __init__(self, daily_units: float, today: Callable[[], date] = _today) -> None:
        self._daily_units = daily_units
        self._today = today
        self._day = today()
        self._spent = 0.0
        self._lock = threading.Lock()

    def spend(self, units: float) -> None:
        """Reserve ``units`` of today's budget.

        Raises:
            QuotaExceededError: If they do not fit; nothing is reserved then.
        """
        if units > self._daily_units:
            raise QuotaExceededError(
                "Bu alan ve tarih aralığı tek bir analiz için çok büyük. "
                "Daha küçük bir alan veya daha kısa bir dönem seçin."
            )
        with self._lock:
            if self._day != self._today():
                self._day, self._spent = self._today(), 0.0
            if self._spent + units > self._daily_units:
                raise QuotaExceededError()
            self._spent += units
