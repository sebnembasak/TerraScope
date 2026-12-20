"""Train and persist the bundled classification models.

Usage:
    python -m scripts.train_models

The models are trained on synthetic index ranges and written to ``models/``. They are not
committed to version control; run this after cloning or whenever the training data changes.
"""

from __future__ import annotations

import logging

from services import crop_classification_service, disease_risk_service
from utils.logging_config import configure_logging

logger = logging.getLogger(__name__)


def main() -> None:
    configure_logging("INFO")
    for name, module in (
        ("disease_risk", disease_risk_service),
        ("crop_classification", crop_classification_service),
    ):
        module.get_pipeline(retrain=True)
        logger.info("Trained and saved model: %s", name)


if __name__ == "__main__":
    main()
