"""
services/base_service.py

Tüm analiz servislerinin miras aldığı temel sınıf.

Sağladıkları:
  - fetch_index()  → fetch + normalize + 2D tek adımda
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from core.sentinel_client import fetch_index as _fetch_index


class BaseAnalysisService:
    """Analiz servisleri için ortak yardımcılar.

    Miras alan sınıflar kendi analyze() imzalarını koruyabilir;
    sadece fetch_index() kazanımı için kullanılır.
    """

    def fetch_index(
        self,
        bbox: Sequence[float],
        start_date: str,
        end_date: str,
        index: str,
    ) -> np.ndarray:
        """Sentinel Hub'dan indeks çeker, normalize eder, 2D döner."""
        return _fetch_index(bbox, start_date, end_date, index)
