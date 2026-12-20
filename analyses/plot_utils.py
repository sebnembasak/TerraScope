import base64
from datetime import datetime
from io import BytesIO

import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns


def save_heatmap_base64(data, title, cmap="viridis"):
    plt.figure(figsize=(8, 6))
    sns.heatmap(data, cmap=cmap, cbar=True)
    plt.title(title)
    plt.tight_layout()

    buf = BytesIO()
    plt.savefig(buf, format="png", bbox_inches="tight", pad_inches=0.1)
    plt.close()
    buf.seek(0)
    return base64.b64encode(buf.read()).decode("utf-8")


def save_histogram_base64(data, title):
    plt.figure(figsize=(8, 5))
    plt.hist(data[~np.isnan(data)].flatten(), bins=50, color="skyblue", edgecolor="black")
    plt.axvline(
        np.nanmean(data),
        color="red",
        linestyle="dashed",
        linewidth=1,
        label=f"Ortalama: {np.nanmean(data):.4f}",
    )
    plt.title(title)
    plt.xlabel("NDVI Fark Değeri")
    plt.ylabel("Piksel Sayısı")
    plt.legend()
    buf = BytesIO()
    plt.savefig(buf, format="png", bbox_inches="tight", pad_inches=0.1)
    plt.close()
    buf.seek(0)
    return base64.b64encode(buf.read()).decode("utf-8")


def plot_time_series(dates, series, ylabel, title):
    """Zaman serisi grafiği çizer ve base64 PNG olarak döndürür."""
    plt.figure(figsize=(9, 5))

    # Tarihleri X ekseninde daha okunabilir hale getir
    x_ticks = [datetime.strptime(d, "%Y-%m-%d") for d in dates]

    plt.plot(x_ticks, series, marker="o", linestyle="-", color="#00A86B", linewidth=2)
    plt.title(title, fontsize=14, color="#374151")
    plt.xlabel("Tarih", fontsize=12)
    plt.ylabel(ylabel, fontsize=12)

    # X ekseni tarihlerini daha düzenli gösterme
    plt.xticks(rotation=45, ha="right")

    plt.grid(axis="y", linestyle="--", alpha=0.7)
    plt.tight_layout()

    buf = BytesIO()
    plt.savefig(buf, format="png")
    plt.close()  # ÖNEMLİ: Bellek sızıntılarını önlemek için figürü kapat
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def plot_histogram(data, title, xlabel, ylabel, color):
    """Veri dağılımı histogramı çizer."""
    plt.figure(figsize=(7, 4))
    # NaN değerleri hariç tut
    valid_data = data[~np.isnan(data)]

    if valid_data.size == 0:
        plt.text(0.5, 0.5, "Veri Yok", ha="center", va="center", transform=plt.gca().transAxes)

    else:
        # Otomatik bölmeler
        plt.hist(valid_data.flatten(), color=color, bins=30, alpha=0.8, edgecolor="none")

    plt.title(title, fontsize=12)
    plt.xlabel(xlabel, fontsize=10)
    plt.ylabel(ylabel, fontsize=10)
    plt.tight_layout()

    buffer = BytesIO()
    plt.savefig(buffer, format="png")
    plt.close()
    buffer.seek(0)
    return base64.b64encode(buffer.read()).decode("utf-8")


def plot_heatmap(data, title):
    """Veri değerlerini gösteren ısı haritası çizer (2D piksel değerleri)."""
    plt.figure(figsize=(7, 7))

    # Renk haritası (cmap) seçimi. Viridis veya Cividis gibi bilimsel haritalar önerilir.
    # Harita değerlerine göre vmin ve vmax ayarı, görselleştirmeyi iyileştirir
    vmin = np.nanpercentile(data, 5)
    vmax = np.nanpercentile(data, 95)

    sns.heatmap(
        data, cmap="viridis", cbar=True, vmin=vmin, vmax=vmax, xticklabels=False, yticklabels=False
    )

    plt.title(title, fontsize=12)
    plt.tight_layout()

    buffer = BytesIO()
    plt.savefig(buffer, format="png")
    plt.close()  # ÖNEMLİ: Figürü kapat
    buffer.seek(0)
    return base64.b64encode(buffer.read()).decode("utf-8")


def generate_image(data, title, cbar=False, cmap="magma", vmin=None, vmax=None):
    """Genel görüntü (heatmap benzeri) oluşturur."""
    plt.figure(figsize=(10, 10))
    plt.imshow(data, cmap=cmap, vmin=vmin, vmax=vmax)

    if cbar:
        plt.colorbar(label="Değer", shrink=0.8, aspect=20, pad=0.02).ax.tick_params(labelsize=12)

    plt.title(title)

    buffer = BytesIO()
    plt.savefig(buffer, format="png", bbox_inches="tight", pad_inches=0.1)
    plt.close()
    buffer.seek(0)
    return base64.b64encode(buffer.read()).decode("utf-8")
