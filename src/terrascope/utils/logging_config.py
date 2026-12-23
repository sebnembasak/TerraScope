"""Process-wide logging setup."""

from __future__ import annotations

import logging.config

_FORMAT = "%(asctime)s %(levelname)-8s %(name)s: %(message)s"


def configure_logging(level: str = "INFO") -> None:
    """Configure the root logger to write structured lines to stderr.

    Args:
        level: Minimum log level name, e.g. ``"INFO"``.
    """
    logging.config.dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {"default": {"format": _FORMAT}},
            "handlers": {
                "console": {
                    "class": "logging.StreamHandler",
                    "formatter": "default",
                }
            },
            "root": {"level": level.upper(), "handlers": ["console"]},
            # Third-party clients are chatty at DEBUG; the OAuth libraries also log access
            # tokens at that level, so they are capped regardless of the root level.
            "loggers": {
                "urllib3": {"level": "WARNING"},
                "matplotlib": {"level": "WARNING"},
                "sentinelhub": {"level": "INFO"},
                "oauthlib": {"level": "WARNING"},
                "requests_oauthlib": {"level": "WARNING"},
            },
        }
    )
