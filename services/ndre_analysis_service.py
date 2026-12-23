"""Chlorophyll and nitrogen status assessment from NDRE."""

import numpy as np

from analyses.plot_utils import save_heatmap_base64
from core.area import AreaLike
from core.sentinel_client import fetch_index
from services.coverage import require_mostly_clear


def generate_ndre_commentary(stats, date_range):
    """Interpret the mean NDRE in terms of chlorophyll and nitrogen supply."""
    comment = f"🟢 Klorofil ve Besin Analiz Özeti ({date_range})\n\n"

    mean_ndre = stats["mean_ndre"]

    comment += f"🌿Ortalama NDRE Değeri: {mean_ndre:.4f}\n"

    if mean_ndre >= 0.45:
        comment += "🟢 Mükemmel Klorofil Seviyesi: NDRE değeri çok yüksek. Bitki canlı ve sağlıklı, Azot beslemesi optimal düzeyde görünüyor.\n"
        comment += "👨‍🌾 Öneri: Rutin izlemeye devam edin. Aşırı Azot uygulamasına gerek yoktur.\n"
    elif 0.35 <= mean_ndre < 0.45:
        comment += "🟡 İyi Klorofil Seviyesi: NDRE değeri iyi durumda ancak dikkatli izleme gerektirir. Ürünün büyüme aşamasına bağlı olarak Azot ihtiyacı başlayabilir.\n"
        comment += "👨‍🌾 Öneri: Eğer kritik büyüme dönemindeyseniz, Azot gübreleme planını gözden geçirin.\n"
    else:
        comment += "🔴 Düşük Klorofil Seviyesi UYARISI: NDRE değeri kritik seviyede düşük. Ciddi Azot (N) veya diğer besin eksikliği olabilir. Bitki stres altında veya olgunlaşma aşamasında.\n"
        comment += "👨‍🌾 Öneri: Hemen bir Azot takviyesi yapmayı veya toprak/yaprak analizi yapmayı düşünün.\n"

    comment += "\n---\n"
    comment += "NDRE (Kırmızı Kenar İndeksi), klorofil konsantrasyonunu NDVI'dan daha iyi yansıtır. Yüksek değerler, yoğun klorofil ve kalın yaprak yapısına işaret eder."

    return comment


def ndre_analysis(bbox: AreaLike, start_date: str, end_date: str) -> dict:
    """Map NDRE over the date range and summarise it with statistics and commentary.

    Raises:
        NoDataError: If clouds hide most of the area.
    """
    ndre_2d = fetch_index(bbox, start_date, end_date, "ndre")
    require_mostly_clear(ndre_2d, bbox)

    ndre_heatmap_b64 = save_heatmap_base64(
        ndre_2d,
        title="NDRE Haritası (Klorofil Yoğunluğu)",
        cmap="YlGn",
    )

    mean_ndre = np.nanmean(ndre_2d)
    max_ndre = np.nanmax(ndre_2d)
    min_ndre = np.nanmin(ndre_2d)
    std_ndre = np.nanstd(ndre_2d)

    valid_pixels = np.sum(~np.isnan(ndre_2d))

    stats = {
        "mean_ndre": float(round(mean_ndre, 4)),
        "max_ndre": float(round(max_ndre, 4)),
        "min_ndre": float(round(min_ndre, 4)),
        "std_ndre": float(round(std_ndre, 4)),
        "valid_pixels": int(valid_pixels),
    }

    commentary = generate_ndre_commentary(stats, f"{start_date} - {end_date}")

    result = {"ndre_heatmap": ndre_heatmap_b64, "stats": stats, "commentary": commentary}

    return result
