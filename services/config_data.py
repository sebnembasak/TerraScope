"""
Türkiye Tarımsal Risk Analizi Konfigürasyon Modülü.
Bu dosya, bölgesel fenolojik takvimleri ve bilimsel literatüre dayalı
spektral eşik değerlerini içerir.

Referanslar:
- Buğday Eşikleri:(İç Anadolu)
- Ayçiçeği Nem Eşikleri:  (Trakya)
- Pamuk NDRE Değerleri:  (GAP)
"""

# Türkiye Bölgesel Ürün Takvimi (Genelleştirilmiş Başlangıç-Bitiş Tarihleri)
# Format: (Ay, Gün)
CROP_CALENDAR_TR = {
    "bugday": {
        "region_default": "Ic_Anadolu",
        "planting": (10, 1),  # Ekim başı
        "harvest": (7, 15),  # Temmuz ortası
        "phenology": {
            # Kardeşlenme: Mart - Nisan başı
            "tillering": {"start": (3, 1), "end": (4, 15)},
            # Sapa Kalkma ve Çiçeklenme: Nisan ortası - Mayıs sonu (KRİTİK DÖNEM)
            "flowering": {"start": (4, 16), "end": (5, 31)},
            # Olgunlaşma: Haziran - Temmuz
            "ripening": {"start": (6, 1), "end": (7, 15)},
        },
    },
    "aycicegi": {
        "region_default": "Marmara",
        "planting": (4, 1),  # Nisan
        "harvest": (8, 30),  # Ağustos sonu
        "phenology": {
            # Vejetatif Gelişim
            "vegetative": {"start": (4, 15), "end": (6, 15)},
            # Çiçeklenme ve Tabla Oluşumu (Su Stresine En Duyarlı Dönem)
            "flowering": {"start": (6, 16), "end": (7, 20)},
            # Olgunlaşma
            "maturation": {"start": (7, 21), "end": (8, 30)},
        },
    },
    "misir": {
        "region_default": "Akdeniz_GAP",
        "planting": (4, 15),  # İkinci ürün ise Haziran olabilir, burada ana ürün varsayıldı
        "harvest": (9, 15),
        "phenology": {
            "V_stage": {"start": (5, 1), "end": (6, 30)},
            # Tepe Püskülü ve Koçan Oluşumu (R1) - Azot ve Su Kritik
            "R_stage": {"start": (7, 1), "end": (8, 15)},
            "maturation": {"start": (8, 16), "end": (9, 15)},
        },
    },
    "pamuk": {
        "region_default": "Güneydogu_Anadolu",
        "planting": (5, 1),
        "harvest": (10, 15),
        "phenology": {
            "squaring": {"start": (6, 1), "end": (7, 10)},
            # Çiçeklenme ve Koza Oluşumu (NDRE İndeksi Önem Kazanır)
            "boll_filling": {"start": (7, 11), "end": (9, 15)},
            "opening": {"start": (9, 16), "end": (10, 15)},
        },
    },
}

# Spektral Eşik Değerleri
THRESHOLDS = {
    "bugday": {
        # Çiçeklenmede NDVI < 0.65 ise verim kaybı kesindir [4]
        "ndvi_flowering_min": 0.65,
        "ndvi_flowering_optimal": 0.80,
        "ndvi_tillering_min": 0.40,
        # Sapa kalkmada ani düşüş hastalık (sarı pas) belirtisi olabilir
        "anomaly_tolerance": -0.15,
    },
    "aycicegi": {
        # Ayçiçeği yüksek biyokütleye sahiptir, tepe noktasında yüksek NDVI beklenir
        "ndvi_peak_min": 0.70,
        # NDMI (Nem İndeksi) < 0.1 ise "Fizyolojik Kuraklık" [6]
        "ndmi_stress_threshold": 0.10,
        "ndmi_optimal": 0.25,
    },
    "pamuk": {
        # Pamukta NDVI doygunluğa ulaşır, NDRE kullanılır.
        # NDRE > 0.45 sağlıklı, < 0.38 stres [8]
        "ndre_healthy_min": 0.45,
        "ndre_stress_max": 0.38,
        # CCCI (Canopy Chlorophyll Content Index) Azot yönetimi için
        "ccci_min": 0.30,
    },
    "misir": {
        "ndvi_saturation_point": 0.85,  # Bu değerin üzerinde NDRE'ye geçilir
        "ndre_nitrogen_risk": 0.50,  #
        "ndmi_silking_min": 0.15,
    },
}

# Görselleştirme Renk Paletleri
VISUALIZATION_PARAMS = {
    "ndvi": {"min": 0.0, "max": 1.0, "cmap": "RdYlGn"},
    "ndre": {"min": 0.2, "max": 0.6, "cmap": "YlGn"},  # Klorofil odaklı
    "ndmi": {"min": -0.2, "max": 0.4, "cmap": "RdBu"},  # Nem odaklı (Kırmızı=Kuru, Mavi=Islak)
    "risk_map": {
        "min": 0,
        "max": 100,
        "cmap": "RdYlGn_r",
    },  # Ters çevrilmiş (Yeşil=Düşük Risk, Kırmızı=Yüksek)
}
