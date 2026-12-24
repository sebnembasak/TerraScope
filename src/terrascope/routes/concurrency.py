"""Limit on how many analyses run at the same time."""

from __future__ import annotations

from collections.abc import Callable
from functools import wraps
from threading import BoundedSemaphore

from flask import Flask, current_app
from flask.typing import ResponseReturnValue

from terrascope.utils.errors import ServerBusyError

_EXTENSION_KEY = "terrascope_analysis_slots"


def init_concurrency(app: Flask) -> None:
    """Prepare the slots for ``MAX_ANALYSES`` simultaneous analyses, unlimited when it is 0."""
    if limit := app.config["MAX_ANALYSES"]:
        app.extensions[_EXTENSION_KEY] = BoundedSemaphore(limit)


def uses_analysis_slot[**P](
    view: Callable[P, ResponseReturnValue],
) -> Callable[P, ResponseReturnValue]:
    """Let a view wait for a free slot, since the rasters of each analysis stay in memory.

    Raises:
        ServerBusyError: If no slot becomes free within ``ANALYSIS_WAIT_SECONDS``.
    """

    @wraps(view)
    def limited(*args: P.args, **kwargs: P.kwargs) -> ResponseReturnValue:
        slots: BoundedSemaphore | None = current_app.extensions.get(_EXTENSION_KEY)
        if slots is None:
            return view(*args, **kwargs)
        if not slots.acquire(timeout=current_app.config["ANALYSIS_WAIT_SECONDS"]):
            raise ServerBusyError()
        try:
            return view(*args, **kwargs)
        finally:
            slots.release()

    return limited
