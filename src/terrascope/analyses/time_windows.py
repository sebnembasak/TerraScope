"""Acquisition windows for Sentinel-2 time series.

Sentinel-2 revisits a site every five days at the equator and clouds hide many of those passes,
so a single calendar day usually holds no usable observation. Every sample of a time series is
therefore a cloud-masked composite over a window that spans several revisits.
"""

from __future__ import annotations

from datetime import date, timedelta

MIN_WINDOW_DAYS = 10
DEFAULT_LOOKBACK_DAYS = 15
MAX_SERIES_POINTS = 6


def series_windows(
    start: date,
    end: date,
    *,
    max_points: int = MAX_SERIES_POINTS,
    min_days: int = MIN_WINDOW_DAYS,
) -> list[tuple[date, date]]:
    """Split an inclusive date range into contiguous composite windows.

    The range yields as many windows as fit at ``min_days`` each, capped at ``max_points``. A
    range shorter than ``min_days`` yields a single window. Leftover days are spread over the
    earliest windows.

    Args:
        start: First day of the range.
        end: Last day of the range.
        max_points: Upper bound on the number of windows.
        min_days: Minimum window length in days.

    Returns:
        Inclusive ``(first_day, last_day)`` pairs in chronological order.

    Raises:
        ValueError: If ``end`` precedes ``start`` or a bound is not positive.
    """
    if end < start:
        raise ValueError("end must not precede start")
    if max_points < 1 or min_days < 1:
        raise ValueError("max_points and min_days must be positive")

    span = (end - start).days + 1
    count = max(1, min(max_points, span // min_days))
    base, extra = divmod(span, count)

    windows = []
    first = start
    for i in range(count):
        last = first + timedelta(days=base + (1 if i < extra else 0) - 1)
        windows.append((first, last))
        first = last + timedelta(days=1)
    return windows


def lookback_window(target: date, days: int = DEFAULT_LOOKBACK_DAYS) -> tuple[date, date]:
    """Return the inclusive window of ``days`` days that ends on ``target``."""
    if days < 1:
        raise ValueError("days must be positive")
    return target - timedelta(days=days - 1), target


def same_day_in(day: date, year: int) -> date:
    """Move ``day`` to another year. February 29 becomes February 28 where it does not exist."""
    try:
        return day.replace(year=year)
    except ValueError:
        return day.replace(year=year, day=28)
