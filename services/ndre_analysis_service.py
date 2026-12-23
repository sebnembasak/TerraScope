"""Chlorophyll and nitrogen status assessment from NDRE."""

import numpy as np

from analyses.plot_utils import save_heatmap_base64
from config.thresholds import NDRE_ADEQUATE, NDRE_HIGH
from core.area import AreaLike
from core.sentinel_client import IndexQuery, fetch_indices
from services.coverage import require_mostly_clear
from services.vegetation import percent_of_valid, vegetated_only


def generate_ndre_commentary(stats, date_range):
    """Interpret the mean NDRE in terms of chlorophyll and nitrogen supply."""
    comment = f"🟢 Klorofil ve Besin Analiz Özeti ({date_range})\n\n"

    mean_ndre = stats["mean_ndre"]

    comment += f"🌱 Değerlendirilen bitkili alan: %{stats['vegetated_percent']:.0f}\n"
    comment += f"🌿Ortalama NDRE Değeri: {mean_ndre:.4f}\n"

    if mean_ndre >= NDRE_HIGH:
        comment += "🟢 Mükemmel Klorofil Seviyesi: NDRE değeri çok yüksek. Bitki canlı ve sağlıklı, Azot beslemesi optimal düzeyde görünüyor.\n"
        comment += "👨‍🌾 Öneri: Rutin izlemeye devam edin. Aşırı Azot uygulamasına gerek yoktur.\n"
    elif mean_ndre >= NDRE_ADEQUATE:
        comment += "🟡 İyi Klorofil Seviyesi: NDRE değeri iyi durumda ancak dikkatli izleme gerektirir. Ürünün büyüme aşamasına bağlı olarak Azot ihtiyacı başlayabilir.\n"
        comment += "👨‍🌾 Öneri: Eğer kritik büyüme dönemindeyseniz, Azot gübreleme planını gözden geçirin.\n"
    else:
        comment += "🔴 Düşük Klorofil Seviyesi UYARISI: NDRE değeri kritik seviyede düşük. Ciddi Azot (N) veya diğer besin eksikliği olabilir. Bitki stres altında veya olgunlaşma aşamasında.\n"
        comment += "👨‍🌾 Öneri: Hemen bir Azot takviyesi yapmayı veya toprak/yaprak analizi yapmayı düşünün.\n"

    comment += "\n---\n"
    comment += "NDRE (Kırmızı Kenar İndeksi), klorofil konsantrasyonunu NDVI'dan daha iyi yansıtır. Yüksek değerler, yoğun klorofil ve kalın yaprak yapısına işaret eder."

    return comment


def ndre_analysis(bbox: AreaLike, start_date: str, end_date: str) -> dict:
    """Map NDRE of the vegetated pixels and summarise it with statistics and commentary.

    Raises:
        NoDataError: If clouds hide most of the area or nothing in it is vegetated.
    """
    ndre_2d, ndvi_2d = fetch_indices(
        bbox, [IndexQuery(start_date, end_date, index) for index in ("ndre", "ndvi")]
    )
    require_mostly_clear(ndre_2d + ndvi_2d, bbox)
    vegetated = vegetated_only(ndre_2d, ndvi_2d)

    ndre_heatmap_b64 = save_heatmap_base64(
        vegetated,
        title="NDRE Haritası (Klorofil Yoğunluğu)",
        cmap="YlGn",
    )

    mean_ndre = np.nanmean(vegetated)
    max_ndre = np.nanmax(vegetated)
    min_ndre = np.nanmin(vegetated)
    std_ndre = np.nanstd(vegetated)

    valid_pixels = np.sum(~np.isnan(vegetated))

    stats = {
        "mean_ndre": round(float(mean_ndre), 4),
        "max_ndre": round(float(max_ndre), 4),
        "min_ndre": round(float(min_ndre), 4),
        "std_ndre": round(float(std_ndre), 4),
        "valid_pixels": int(valid_pixels),
        "vegetated_percent": round(percent_of_valid(np.isfinite(vegetated), ndre_2d), 2),
    }

    commentary = generate_ndre_commentary(stats, f"{start_date} - {end_date}")

    result = {"ndre_heatmap": ndre_heatmap_b64, "stats": stats, "commentary": commentary}

    return result
