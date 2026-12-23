"""Train and persist the bundled classification model.

Usage:
    python -m scripts.train_models

The model is trained on synthetic index ranges and written to ``models/``. It is not committed to
version control; run this after cloning or whenever the training data changes.
"""

from __future__ import annotations

import logging

from terrascope.services.disease_risk_service import train_model
from terrascope.utils.logging_config import configure_logging

logger = logging.getLogger(__name__)


def main() -> None:
    configure_logging("INFO")
    _, accuracy = train_model()
    logger.info("Trained and saved the stress model (synthetic held-out accuracy %.3f)", accuracy)


if __name__ == "__main__":
    main()
