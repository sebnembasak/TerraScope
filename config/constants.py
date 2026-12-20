"""
config/constants.py
Proje genelinde kullanılan sabit değerler.
Servis dosyalarına doğrudan sayı yazılmaz; buradan import edilir.
"""

from __future__ import annotations

SENTINEL_IMAGE_SIZE = 512  # analyses/analysis_functions.py → fetch_data() sabit boyutu (px)
SENTINEL_IMAGE_SIZE_MAX = 870  # services/image_fetcher.py üst sınır
MOSAICKING_DAYS = 30  # evalscripts/cloudless_evalscript.py pencere (satır 17)
SENTINEL_ENGINE_DAYS = 20  # analyses/sentinel_engine.py pencere
SENTINEL_RESOLUTION_M = 10  # Sentinel-2 L2A nominal çözünürlük (metre)

CLOUDLESS_GAMMA = 1.3  # cloudless_evalscript.py — belgelenen ve doğru değer
CLOUDLESS_BRIGHTNESS_CLOUD_THRESHOLD = 1.5  # cloudless_evalscript.py:42 → brightness < 1.5
CLOUDLESS_NDVI_VEGETATION_MIN = 0.2  # cloudless_evalscript.py:37 → ndvi > 0.2
CLOUDLESS_NDVI_WEIGHT = 0.8  # cloudless_evalscript.py:38 → ndvi * 0.8
CLOUDLESS_BRIGHTNESS_WEIGHT = 0.2  # cloudless_evalscript.py:38 → brightness * 0.2
CLOUDLESS_SAT_BOOST = 1.1  # cloudless_evalscript.py:47 → satBoost

# SCL (Scene Classification Layer) maskelenen kategoriler
# Kaynak: evalscripts/cloudless_evalscript.py:25 → isCloud()
SCL_DARK_AREA = 2  # Dark area pixels
SCL_CLOUD_SHADOW = 3  # Cloud shadow
SCL_CLOUD_MEDIUM = 8  # Cloud medium probability
SCL_CLOUD_HIGH = 9  # Cloud high probability
SCL_THIN_CIRRUS = 10  # Thin cirrus
SCL_SNOW_ICE = 11  # Snow / Ice

TIME_SERIES_POINTS = 6  # services/agricultural_analysis_service.py → tarih bölme sayısı
ZSCORE_THRESHOLD = 2.0  # analyses/analysis_functions.py → anomali eşiği (±2 std sapma)
POLYFIT_DEGREE = 1  # analyses/analysis_functions.py → trend doğrusu derecesi (1. derece)

ISOFOREST_CONTAMINATION_DEFAULT = 0.05  # services/moisture_analysis_service.py
ISOFOREST_CONTAMINATION_NDVI = 0.02  # services/ndvi_anomaly_service.py

KMEANS_N_CLUSTERS_DEFAULT = 2  # analyses/anomaly_detection.py → detect_anomalies_kmeans

RF_N_ESTIMATORS = 100  # services/disease_risk_service.py, crop_classification_service.py
RF_RANDOM_STATE = 42  # services/disease_risk_service.py
SMOTE_RANDOM_STATE = 42

NDVI_VALIDITY_MIN = -0.15  # services/agricultural_analysis_service.py → altı NaN
NDVI_VALIDITY_MAX = 0.95  # services/agricultural_analysis_service.py → saturasyon NaN
NDVI_WATER_MASK = 0.05  # services/yield_forecast_service.py → su/bulut maskesi

# Kaynak: services/agricultural_analysis_service.py → get_health_grade()
HEALTH_GRADE_A_PLUS = 0.60  # ≥ 0.60 → A+
HEALTH_GRADE_A = 0.45  # ≥ 0.45 → A
HEALTH_GRADE_B = 0.30  # ≥ 0.30 → B
HEALTH_GRADE_C = 0.15  # ≥ 0.15 → C
# < 0.15 → D

# NDVI stres eşikleri (agricultural_analysis_service); analysis_functions farklı eşik kullanıyor
NDVI_SEVERE_STRESS = 0.20  # services/agricultural_analysis_service.py
NDVI_MODERATE_STRESS = 0.30  # services/agricultural_analysis_service.py
NDVI_MILD_STRESS = 0.50  # services/agricultural_analysis_service.py
NDVI_HEALTHY = 1.00  # services/agricultural_analysis_service.py

# EVI eşikleri
# Kaynak: services/agricultural_analysis_service.py
EVI_LOW_BIOMASS = 0.10
EVI_MID_DEVELOPMENT = 0.25
EVI_HIGH_VITALITY = 0.45
EVI_VERY_HIGH = 1.00

# MAX_NDVI potansiyel eşikleri
# Kaynak: services/agricultural_analysis_service.py
MAX_NDVI_LOW_POTENTIAL = 0.30
MAX_NDVI_MID_POTENTIAL = 0.50
MAX_NDVI_HIGH_POTENTIAL = 0.70
MAX_NDVI_EXCELLENT_POTENTIAL = 1.00

RISK_COLOR_HIGH = "#dc3545"  # score > 75
RISK_COLOR_MEDIUM = "#ffc107"  # score > 40
RISK_COLOR_LOW = "#28a745"  # score ≤ 40
RISK_SCORE_HIGH_THRESHOLD = 75
RISK_SCORE_MEDIUM_THRESHOLD = 40

YIELD_GAP_EXCELLENT_MAX = 5.0  # %5 altı → Mükemmel
YIELD_GAP_MILD_MAX = 15.0  # %15 altı → Hafif açık
YIELD_GAP_MODERATE_MAX = 30.0  # %30 altı → Orta düzey
# ≥ 30.0 → Kritik

DISEASE_RISK_CRITICAL_THRESHOLD = 20.0  # %20 üstü → Kritik Uyarı
DISEASE_RISK_MEDIUM_THRESHOLD = 5.0  # %5 üstü → Orta Risk
# ≤ 5.0 → Düşük Risk

# Mock eğitim verisi aralıkları (disease_risk_service.py → create_dummy_training_data)
DISEASE_MOCK_NORMAL_NDVI_MIN = 0.65
DISEASE_MOCK_NORMAL_NDVI_MAX = 0.90
DISEASE_MOCK_NORMAL_NDRE_MIN = 0.40
DISEASE_MOCK_NORMAL_NDRE_MAX = 0.65
DISEASE_MOCK_NORMAL_MSI_MIN = 0.30
DISEASE_MOCK_NORMAL_MSI_MAX = 0.50
DISEASE_MOCK_ANORM_NDVI_MIN = 0.30
DISEASE_MOCK_ANORM_NDVI_MAX = 0.60
DISEASE_MOCK_ANORM_NDRE_MIN = 0.20
DISEASE_MOCK_ANORM_NDRE_MAX = 0.40
DISEASE_MOCK_ANORM_MSI_MIN = 0.60
DISEASE_MOCK_ANORM_MSI_MAX = 0.90

NDMI_DROUGHT_MAX = 0.20  # altı → Kuraklık uyarısı
NDMI_EXCESS_MOISTURE = 0.60  # üstü → Aşırı nem uyarısı
MOISTURE_ANOMALY_CRITICAL = 5.0  # %5 üstü anomali oranı → Kritik aksiyon

NDVI_ANOMALY_HIGH_RISK = 10.0  # %10 üstü → Yüksek Risk (acil saha kontrolü)
NDVI_ANOMALY_MEDIUM_RISK = 3.0  # %3 üstü → Orta Risk (lokal sorun)
# ≤ 3.0 → Düşük Risk
NDVI_CHANGE_DOMINANT = 50.0  # %50 üstü → baskın değişim yönü

NDRE_EXCELLENT_MIN = 0.45  # ≥ 0.45 → Mükemmel Klorofil Seviyesi
NDRE_GOOD_MIN = 0.35  # ≥ 0.35 → İyi
# < 0.35 → Kritik azot eksikliği

ERROR_EMPTY_DATA = "EMPTY_DATA"
ERROR_INVALID_BBOX = "INVALID_BBOX"
ERROR_API_TIMEOUT = "API_TIMEOUT"
ERROR_NORMALIZATION_FAILED = "NORMALIZATION_FAILED"
ERROR_MODEL_INFERENCE = "MODEL_INFERENCE_FAILED"
ERROR_INVALID_DATE = "INVALID_DATE"
ERROR_INVALID_CROP_TYPE = "INVALID_CROP_TYPE"

MATPLOTLIB_BACKEND = "Agg"  # main.py'de bir kez set edilecek (KOD-04)
