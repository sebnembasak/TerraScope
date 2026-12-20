"""
core/index_calculator.py

Ham bant dizilerinden spektral indeks hesaplamaları.

Tüm fonksiyonlar:
  - numpy array alır (aynı şekilde)
  - Sıfır bölme → NaN (ZeroDivisionError yok)
  - Giriş: [0, 1] aralığında normalize reflektans değerleri

İndeks formüllerinin bant dizileri üzerinden referans uygulamasıdır.
"""

from __future__ import annotations

import numpy as np


def _safe_ratio(num: np.ndarray, den: np.ndarray) -> np.ndarray:
    """Böleni sıfır olan pikselleri NaN yapar."""
    with np.errstate(invalid="ignore", divide="ignore"):
        result = np.where(den == 0, np.nan, num / den)
    return result.astype(np.float32)


def ndvi(nir: np.ndarray, red: np.ndarray) -> np.ndarray:
    """Normalize Difference Vegetation Index: (NIR - RED) / (NIR + RED).

    Bant eşlemesi Sentinel-2: NIR=B08, RED=B04
    Teorik aralık: [-1, +1]. Sağlıklı bitki > 0.5
    """
    nir, red = np.asarray(nir, np.float32), np.asarray(red, np.float32)
    return np.clip(_safe_ratio(nir - red, nir + red), -1.0, 1.0)


def ndre(nir: np.ndarray, red_edge: np.ndarray) -> np.ndarray:
    """Normalize Difference Red Edge: (NIR - RedEdge) / (NIR + RedEdge).

    Bant eşlemesi Sentinel-2: NIR=B08, RedEdge=B05
    Teorik aralık: [-1, +1]. Klorofil/azot göstergesi.
    """
    nir, re = np.asarray(nir, np.float32), np.asarray(red_edge, np.float32)
    return np.clip(_safe_ratio(nir - re, nir + re), -1.0, 1.0)


def ndmi(nir: np.ndarray, swir1: np.ndarray) -> np.ndarray:
    """Normalize Difference Moisture Index: (NIR - SWIR1) / (NIR + SWIR1).

    Bant eşlemesi Sentinel-2: NIR=B08, SWIR1=B11
    Teorik aralık: [-1, +1]. Yüksek değer → yüksek nem.
    """
    nir, s1 = np.asarray(nir, np.float32), np.asarray(swir1, np.float32)
    return np.clip(_safe_ratio(nir - s1, nir + s1), -1.0, 1.0)


def evi(
    nir: np.ndarray,
    red: np.ndarray,
    blue: np.ndarray,
    G: float = 2.5,
    C1: float = 6.0,
    C2: float = 7.5,
    L: float = 1.0,
) -> np.ndarray:
    """Enhanced Vegetation Index.

    Bant eşlemesi Sentinel-2: NIR=B08, RED=B04, BLUE=B02
    Teorik aralık: [-1, +1]. Atmosferik etkiyi azaltır.
    """
    nir = np.asarray(nir, np.float32)
    red = np.asarray(red, np.float32)
    blue = np.asarray(blue, np.float32)
    den = nir + C1 * red - C2 * blue + L
    return np.clip(_safe_ratio(G * (nir - red), den), -1.0, 1.0)


def msi(swir1: np.ndarray, nir: np.ndarray) -> np.ndarray:
    """Moisture Stress Index: SWIR1 / NIR.

    Bant eşlemesi Sentinel-2: SWIR1=B11, NIR=B08
    Aralık: [0, ∞). Yüksek değer → yüksek su stresi.
    Pratik üst sınır 3.0 olarak kliplenir.
    """
    s1 = np.asarray(swir1, np.float32)
    nir = np.asarray(nir, np.float32)
    return np.clip(_safe_ratio(s1, nir), 0.0, 3.0)


def nbr(nir: np.ndarray, swir2: np.ndarray) -> np.ndarray:
    """Normalized Burn Ratio: (NIR - SWIR2) / (NIR + SWIR2).

    Bant eşlemesi Sentinel-2: NIR=B08, SWIR2=B12  ← B11 DEĞİL!
    Teorik aralık: [-1, +1].

    Not: fire_analysis_service 'bai' modunu NBR için çağırıyordu.
    Bu fonksiyon gerçek NBR'dir. BAI ayrı bir indekstir (bkz. bai()).
    """
    nir = np.asarray(nir, np.float32)
    s2 = np.asarray(swir2, np.float32)
    return np.clip(_safe_ratio(nir - s2, nir + s2), -1.0, 1.0)


def dnbr(nbr_pre: np.ndarray, nbr_post: np.ndarray) -> np.ndarray:
    """Differenced NBR: NBR_pre - NBR_post.

    Teorik aralık: [-2, +2].
    Pozitif değerler yanmış alanı, negatifler iyileşmeyi gösterir.
    USGS sınıflandırması:
      dNBR > 0.66  → yüksek hasar
      0.44–0.66    → orta-yüksek hasar
      0.27–0.44    → orta-düşük hasar
      0.10–0.27    → düşük hasar
    """
    pre = np.asarray(nbr_pre, np.float32)
    post = np.asarray(nbr_post, np.float32)
    return np.clip(pre - post, -2.0, 2.0)


def bai(nir: np.ndarray, red: np.ndarray) -> np.ndarray:
    """Burned Area Index: 1 / ((0.1 - RED)^2 + (0.06 - NIR)^2).

    NBR'den farklıdır; aktif kor ve taze yanık alanlarında daha duyarlı.
    Bant eşlemesi Sentinel-2: NIR=B08, RED=B04
    """
    nir = np.asarray(nir, np.float32)
    red = np.asarray(red, np.float32)
    den = (0.1 - red) ** 2 + (0.06 - nir) ** 2
    return _safe_ratio(np.ones_like(den), den)


_CALCULATORS = {
    "ndvi": lambda bands: ndvi(bands["nir"], bands["red"]),
    "ndre": lambda bands: ndre(bands["nir"], bands["red_edge"]),
    "ndmi": lambda bands: ndmi(bands["nir"], bands["swir1"]),
    "evi": lambda bands: evi(bands["nir"], bands["red"], bands["blue"]),
    "msi": lambda bands: msi(bands["swir1"], bands["nir"]),
    "nbr": lambda bands: nbr(bands["nir"], bands["swir2"]),
    "dnbr": lambda bands: dnbr(bands["nbr_pre"], bands["nbr_post"]),
    "bai": lambda bands: bai(bands["nir"], bands["red"]),
}


def calculate(index: str, bands: dict[str, np.ndarray]) -> np.ndarray:
    """İndeks adına göre doğru hesaplama fonksiyonunu çağırır.

    Args:
        index: İndeks adı ('ndvi', 'ndre', 'ndmi', 'evi', 'msi', 'nbr', 'dnbr', 'bai')
        bands: Bant adı → numpy array sözlüğü.
               Gereken bantlar indekse göre değişir (her fonksiyonun docstring'ine bakın).

    Returns:
        Hesaplanmış indeks dizisi (float32)

    Raises:
        ValueError: Bilinmeyen indeks adı
        KeyError:   Gerekli bant eksik
    """
    fn = _CALCULATORS.get(index.lower())
    if fn is None:
        raise ValueError(f"Bilinmeyen indeks: {index!r}. Geçerliler: {list(_CALCULATORS)}")
    return fn(bands)
