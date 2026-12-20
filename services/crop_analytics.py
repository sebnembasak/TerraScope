"""Rule-based, growth-stage-aware risk assessment for individual crops."""

from datetime import datetime

import numpy as np

from services.config_data import CROP_CALENDAR_TR, THRESHOLDS


class BaseCropAnalyzer:
    """Shared state and helpers for crop-specific risk analysers."""

    def __init__(self, spectral_data, current_date):
        self.data = spectral_data
        self.date = datetime.strptime(current_date, "%Y-%m-%d")
        self.risk_score = 0
        self.messages = []
        self.diagnosis = "Belirsiz"
        self.detailed_stats = {}

    def determine_phenological_stage(self, crop_name):
        """Return the phenological stage of the analysis date for ``crop_name``."""
        calendar = CROP_CALENDAR_TR[crop_name]["phenology"]
        current_md = (self.date.month, self.date.day)
        found_stage = "dormant_or_harvested"

        for stage, dates in calendar.items():
            start_md = dates["start"]
            end_md = dates["end"]
            if start_md <= current_md <= end_md:
                found_stage = stage
                break
        return found_stage

    def get_stats(self, band_key):
        """Return the mean and standard deviation of a band, ignoring NaN values."""
        arr = self.data.get(band_key)
        if arr is None:
            return 0.0, 0.0
        valid = arr[~np.isnan(arr)]
        if valid.size == 0:
            return 0.0, 0.0
        return float(np.mean(valid)), float(np.std(valid))


class BugdayAnalyzer(BaseCropAnalyzer):
    def analyze(self):
        stage = self.determine_phenological_stage("bugday")
        mean_ndvi, _ = self.get_stats("ndvi")
        self.detailed_stats["stage"] = stage
        self.detailed_stats["ndvi_mean"] = mean_ndvi

        if stage == "flowering":
            threshold = THRESHOLDS["bugday"]["ndvi_flowering_min"]
            optimal = THRESHOLDS["bugday"]["ndvi_flowering_optimal"]
            if mean_ndvi < threshold:
                self.risk_score = 90
                self.diagnosis = "Kritik Çiçeklenme Dönemi Stresi"
                self.messages.append(
                    f"ALARM: Çiçeklenme döneminde NDVI ({mean_ndvi:.2f}) kritik eşiğin ({threshold}) altında."
                )
            elif mean_ndvi < optimal:
                self.risk_score = 50
                self.diagnosis = "Orta Seviye Gelişim Geriliği"
                self.messages.append("Bitki gelişimi ortalamanın altında. Saha kontrolü önerilir.")
            else:
                self.risk_score = 10
                self.diagnosis = "Sağlıklı Gelişim (Çiçeklenme)"
                self.messages.append("Buğday gelişimi çiçeklenme dönemi için optimal seviyede.")

        elif stage == "tillering":
            if mean_ndvi < THRESHOLDS["bugday"]["ndvi_tillering_min"]:
                self.risk_score = 65
                self.diagnosis = "Zayıf Kardeşlenme"
                self.messages.append("Erken dönem çıkış problemleri veya don zararı riski.")
            else:
                self.risk_score = 20
                self.diagnosis = "Normal Kardeşlenme Gelişimi"

        elif stage == "ripening":
            self.risk_score = 0
            self.diagnosis = "Olgunlaşma / Hasat Öncesi"
            self.messages.append("Bitki doğal kuruma sürecinde. NDVI düşüşü normal kabul ediliyor.")
        else:
            self.messages.append("Analiz tarihi ana gelişim dönemleri dışında.")

        return self.result_package()

    def result_package(self):
        return {
            "crop": "Buğday",
            "score": self.risk_score,
            "diagnosis": self.diagnosis,
            "details": self.messages,
            "stats": self.detailed_stats,
        }


class AycicegiAnalyzer(BaseCropAnalyzer):
    def analyze(self):
        stage = self.determine_phenological_stage("aycicegi")
        mean_ndmi, _ = self.get_stats("ndmi")
        mean_ndvi, _ = self.get_stats("ndvi")
        self.detailed_stats["stage"] = stage
        self.detailed_stats["ndmi_mean"] = mean_ndmi

        if stage == "flowering":
            stress_thresh = THRESHOLDS["aycicegi"]["ndmi_stress_threshold"]
            if mean_ndmi < stress_thresh:
                self.risk_score = 95
                self.diagnosis = "Şiddetli Su Stresi"
                self.messages.append(
                    f"KRİTİK UYARI: Bitki su içeriği (NDMI: {mean_ndmi:.2f}) tehlikeli seviyede düşük."
                )
            elif mean_ndvi > 0.70 and mean_ndmi < 0.20:
                self.risk_score = 75
                self.diagnosis = "Gizli Kuraklık Riski"
                self.messages.append(
                    "Bitki yeşil görünüyor ancak su içeriği azalıyor (Fizyolojik Kuraklık)."
                )
            else:
                self.risk_score = 5
                self.diagnosis = "Optimal Nem ve Gelişim"
                self.messages.append("Nem ve gelişim değerleri Trakya koşulları için ideal.")
        return self.result_package()

    def result_package(self):
        return {
            "crop": "Ayçiçeği",
            "score": self.risk_score,
            "diagnosis": self.diagnosis,
            "details": self.messages,
            "stats": self.detailed_stats,
        }


class PamukAnalyzer(BaseCropAnalyzer):
    def analyze(self):
        stage = self.determine_phenological_stage("pamuk")
        mean_ndre, _ = self.get_stats("ndre")
        self.get_stats("ndvi")
        self.detailed_stats["stage"] = stage
        self.detailed_stats["ndre_mean"] = mean_ndre

        if stage in ["flowering", "boll_filling"]:
            stress_max = THRESHOLDS["pamuk"]["ndre_stress_max"]
            if mean_ndre < stress_max:
                self.risk_score = 85
                self.diagnosis = "Ciddi Azot Eksikliği"
                self.messages.append(
                    f"UYARI: NDRE değeri ({mean_ndre:.2f}) kritik seviyenin altında. Azot açlığı olabilir."
                )
            else:
                self.risk_score = 0
                self.diagnosis = "Sağlıklı Gelişim"
                self.messages.append("Bitki canlılığı ve azot durumu optimal.")
        return self.result_package()

    def result_package(self):
        return {
            "crop": "Pamuk",
            "score": self.risk_score,
            "diagnosis": self.diagnosis,
            "details": self.messages,
            "stats": self.detailed_stats,
        }


class MisirAnalyzer(BaseCropAnalyzer):
    def analyze(self):
        stage = self.determine_phenological_stage("misir")
        mean_ndvi, _ = self.get_stats("ndvi")
        mean_ndre, _ = self.get_stats("ndre")
        mean_ndmi, _ = self.get_stats("ndmi")
        self.detailed_stats.update(
            {"stage": stage, "ndvi_mean": mean_ndvi, "ndre_mean": mean_ndre, "ndmi_mean": mean_ndmi}
        )

        saturation = THRESHOLDS["misir"]["ndvi_saturation_point"]
        n_risk = THRESHOLDS["misir"]["ndre_nitrogen_risk"]
        silk_min = THRESHOLDS["misir"]["ndmi_silking_min"]

        if stage == "V_stage":
            if mean_ndvi < 0.40:
                self.risk_score = 60
                self.diagnosis = "Zayıf Vejetatif Gelişim"
                self.messages.append(
                    f"NDVI ({mean_ndvi:.2f}) düşük; erken dönem çıkış sorunu veya besin eksikliği olabilir."
                )
            else:
                self.risk_score = 15
                self.diagnosis = "Normal Vejetatif Gelişim"
                self.messages.append("Vejetatif gelişim beklenen aralıkta.")

        elif stage == "R_stage":
            if mean_ndmi < silk_min:
                self.risk_score = 90
                self.diagnosis = "Kritik Su Stresi (İpek Dönemi)"
                self.messages.append(
                    f"KRİTİK: NDMI ({mean_ndmi:.2f}) ipek döneminde tehlikeli seviyede. Tane bağlamama riski yüksek."
                )
            # Once NDVI saturates, NDRE is the more sensitive nitrogen indicator.
            elif mean_ndvi >= saturation:
                if mean_ndre < n_risk:
                    self.risk_score = 75
                    self.diagnosis = "Azot Eksikliği (NDRE ile Tespit)"
                    self.messages.append(
                        f"NDVI doygun ({mean_ndvi:.2f}) ama NDRE ({mean_ndre:.2f}) düşük. Azot takviyesi önceliklidir."
                    )
                else:
                    self.risk_score = 10
                    self.diagnosis = "Sağlıklı Tane Dolum"
                    self.messages.append("Bitki canlılığı ve azot durumu optimal.")
            else:
                if mean_ndvi < 0.60:
                    self.risk_score = 70
                    self.diagnosis = "Genel Bitki Stresi (Verim Dönemi)"
                    self.messages.append(
                        f"Verim döneminde NDVI ({mean_ndvi:.2f}) beklenenden düşük. Saha kontrolü önerilir."
                    )
                else:
                    self.risk_score = 20
                    self.diagnosis = "Normal Tane Dolum"

        elif stage == "maturation":
            self.risk_score = 0
            self.diagnosis = "Olgunlaşma / Hasat Öncesi"
            self.messages.append("Bitki doğal kuruma sürecinde. NDVI düşüşü normaldir.")

        else:
            self.messages.append("Analiz tarihi ana gelişim dönemleri dışında.")

        return self.result_package()

    def result_package(self):
        return {
            "crop": "Mısır",
            "score": self.risk_score,
            "diagnosis": self.diagnosis,
            "details": self.messages,
            "stats": self.detailed_stats,
        }


def crop_analyzer_factory(crop_type, spectral_data, date):
    map_crop = {
        "bugday": BugdayAnalyzer,
        "aycicegi": AycicegiAnalyzer,
        "pamuk": PamukAnalyzer,
        "misir": MisirAnalyzer,
    }
    analyzer_class = map_crop.get(crop_type.lower(), BugdayAnalyzer)
    return analyzer_class(spectral_data, date)
