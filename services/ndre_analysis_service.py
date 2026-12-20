from collections.abc import Sequence

import numpy as np

from analyses.plot_utils import save_heatmap_base64
from core.sentinel_client import fetch_index


# Yeni yardımcı fonksiyon: Yorum oluşturma (Azot Odaklı)
def generate_ndre_commentary(stats, date_range):
    comment = f"🟢 Klorofil ve Besin Analiz Özeti ({date_range})\n\n"

    mean_ndre = stats["mean_ndre"]

    comment += f"🌿Ortalama NDRE Değeri: {mean_ndre:.4f}\n"

    # NDRE Değerine göre yorum (Genel tarımsal konvansiyonlar)
    if mean_ndre >= 0.45:
        comment += "🟢 Mükemmel Klorofil Seviyesi: NDRE değeri çok yüksek. Bitki canlı ve sağlıklı, Azot beslemesi optimal düzeyde görünüyor.\n"
        comment += "👨‍🌾 Öneri: Rutin izlemeye devam edin. Aşırı Azot uygulamasına gerek yoktur.\n"
    elif 0.35 <= mean_ndre < 0.45:
        comment += "🟡 İyi Klorofil Seviyesi: NDRE değeri iyi durumda ancak dikkatli izleme gerektirir. Ürünün büyüme aşamasına bağlı olarak Azot ihtiyacı başlayabilir.\n"
        comment += "👨‍🌾 Öneri: Eğer kritik büyüme dönemindeyseniz, Azot gübreleme planını gözden geçirin.\n"
    else:  # mean_ndre < 0.35
        comment += "🔴 Düşük Klorofil Seviyesi UYARISI: NDRE değeri kritik seviyede düşük. Ciddi Azot (N) veya diğer besin eksikliği olabilir. Bitki stres altında veya olgunlaşma aşamasında.\n"
        comment += "👨‍🌾 Öneri: Hemen bir Azot takviyesi yapmayı veya toprak/yaprak analizi yapmayı düşünün.\n"

    comment += "\n---\n"
    comment += "NDRE (Kırmızı Kenar İndeksi), klorofil konsantrasyonunu NDVI'dan daha iyi yansıtır. Yüksek değerler, yoğun klorofil ve kalın yaprak yapısına işaret eder."

    return comment


# Ana Analiz Fonksiyonu
def ndre_analysis(bbox: Sequence[float], start_date: str, end_date: str) -> dict:
    """
    Belirtilen tarih aralığı için ortalama NDRE değerini hesaplar, haritalar ve yorumlar.
    """

    ndre_2d = fetch_index(bbox, start_date, end_date, "ndre")

    # Görselleri oluştur
    # NDRE için uygun renk haritası
    ndre_heatmap_b64 = save_heatmap_base64(
        ndre_2d,
        title="NDRE Haritası (Klorofil Yoğunluğu)",
        cmap="YlGn",  # Sarı-Yeşil tonları, sağlıklı bitkiyi vurgular
    )

    # İstatistiksel özet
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

    # YORUM OLUŞTURMA
    commentary = generate_ndre_commentary(stats, f"{start_date} - {end_date}")

    # JSON çıktısı
    result = {"ndre_heatmap": ndre_heatmap_b64, "stats": stats, "commentary": commentary}

    return result
