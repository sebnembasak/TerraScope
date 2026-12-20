from collections.abc import Sequence

import numpy as np

from analyses.anomaly_detection import detect_anomalies_isoforest
from analyses.plot_utils import save_heatmap_base64
from core.sentinel_client import fetch_index


def generate_moisture_commentary(stats, date_range):
    comment = f"💧 Tarımsal Su Durumu Analiz Özeti ({date_range})\n\n"

    mean_ndmi = stats["mean_ndmi"]
    anomaly_ratio = stats["anomaly_ratio_percent"]

    comment += f"💦 Ortalama NDMI Değeri: {mean_ndmi:.4f}\n"

    # NDMI Yorumu (Genel konvansiyon: yüksek NDMI = yüksek nem, 0.45 civarı ideal kabul edilebilir)
    if mean_ndmi < 0.2:
        comment += "🔥 KURAKLIK UYARISI: Ortalama NDMI çok düşük. Bölge genelinde su stresi riski yüksektir.\n"
    elif mean_ndmi > 0.6:
        comment += "🌊 AŞIRI NEM UYARISI: Ortalama NDMI çok yüksek. Bölge genelinde drenaj sorunları veya aşırı sulama olabilir.\n"
    else:
        comment += "✅ İdeal Nem Seviyesi: Ortalama nem içeriği optimal aralıkta görünüyor.\n"

    comment += "\n---"
    comment += f"\n⚠️ Kritik Anomali Oranı: %{anomaly_ratio:.2f} \n"

    if anomaly_ratio > 5:
        comment += "💧 Aksiyon: Anomali haritasındaki kırmızı bölgeler (en uç değerler) ya en kuru (sulama eksikliği) ya da en ıslak (drenaj sorunu) alanlardır. Mutlaka sahada kontrol edilmelidir."
    else:
        comment += "💧 Aksiyon: Rutin izlemeye devam edin. Su yönetimi iyi görünüyor."

    return comment


def moisture_analysis(
    bbox: Sequence[float], start_date: str, end_date: str, contamination: float = 0.05
) -> dict:
    """
    Belirtilen tarih aralığı için ortalama NDMI (Nem İndeksi) değerini hesaplar,
    nemdeki anomalileri tespit eder ve yorumlar.
    """

    ndmi_2d = fetch_index(bbox, start_date, end_date, "ndmi")

    # Anomali tespiti: NDMI değerlerinin kendisindeki en uç noktaları bul
    # Anomali, hem çok düşük (aşırı kuruluk) hem de çok yüksek (aşırı ıslaklık) NDMI değerleri olabilir.
    anomaly_mask = detect_anomalies_isoforest(ndmi_2d, contamination=contamination)

    # Görselleri oluştur
    # NDMI için uygun renk haritası (koyu mavi ıslak, kırmızı/sarı kuru)
    ndmi_heatmap_b64 = save_heatmap_base64(
        ndmi_2d,
        title="NDMI Haritası (Nem İçeriği)",
        cmap="BrBG",  # Nem/Kuruluk için uygun bir palet
    )

    anomaly_heatmap_b64 = save_heatmap_base64(
        anomaly_mask,
        title="Nem Anomali Bölgeleri (En Uç Değerler)",
        cmap="Reds",  # Anomalileri kırmızı ile işaretle
    )

    # İstatistiksel özet
    mean_ndmi = np.nanmean(ndmi_2d)
    std_ndmi = np.nanstd(ndmi_2d)

    anomaly_ratio = np.sum(anomaly_mask == 1) / anomaly_mask.size * 100

    stats = {
        "mean_ndmi": float(round(mean_ndmi, 4)),
        "std_ndmi": float(round(std_ndmi, 4)),
        "anomaly_ratio_percent": float(round(anomaly_ratio, 2)),
    }

    # YORUM OLUŞTURMA
    commentary = generate_moisture_commentary(stats, f"{start_date} - {end_date}")

    # JSON çıktısı
    result = {
        "ndmi_heatmap": ndmi_heatmap_b64,
        "anomaly_heatmap": anomaly_heatmap_b64,
        "stats": stats,
        "commentary": commentary,
    }

    return result
