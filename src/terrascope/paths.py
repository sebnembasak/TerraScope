"""Location of the checkout, which holds the files that are never committed or packaged."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
