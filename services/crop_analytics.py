"""Rule-based, growth-stage-aware risk assessment for individual crops."""

from datetime import datetime

import numpy as np

from config import thresholds as limits
from config.crops import CROP_CALENDAR_TR, OFF_SEASON_STAGE


class BaseCropAnalyzer:
    """Shared state and helpers for crop-specific risk analysers.

    ``risk_score`` stays ``None`` when no rule covers the growth stage, so that an unassessed
    parcel is never reported as risk-free.
    """

    crop: str

    def __init__(self, spectral_data, current_date):
        self.data = spectral_data
        self.date = datetime.strptime(current_date, "%Y-%m-%d")
        self.risk_score = None
        self.messages = []
        self.diagnosis = "Değerlendirilmedi"
        self.detailed_stats = {}

    def determine_phenological_stage(self, crop_name):
        """Return the phenological stage of the analysis date for ``crop_name``."""
        calendar = CROP_CALENDAR_TR[crop_name]["phenology"]
        current_md = (self.date.month, self.date.day)
        found_stage = OFF_SEASON_STAGE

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

    def result_package(self):
        """Return the assessment, explaining why the score is missing if no rule applied."""
        if self.risk_score is None:
            self.messages.append(
                "Analiz tarihi bu ürünün gelişim dönemlerinin dışında, risk skoru hesaplanmadı."
                if self.detailed_stats["stage"] == OFF_SEASON_STAGE
                else "Bu gelişim dönemi için tanımlı risk kuralı yok, risk skoru hesaplanmadı."
            )
        return {
            "crop": self.crop,
            "score": self.risk_score,
            "diagnosis": self.diagnosis,
            "details": self.messages,
            "stats": self.detailed_stats,
        }


class BugdayAnalyzer(BaseCropAnalyzer):
    crop = "Buğday"

    def analyze(self):
        stage = self.determine_phenological_stage("bugday")
        mean_ndvi, _ = self.get_stats("ndvi")
        self.detailed_stats["stage"] = stage
        self.detailed_stats["ndvi_mean"] = mean_ndvi

        if stage == "flowering":
            if mean_ndvi < limits.WHEAT_NDVI_FLOWERING_MIN:
                self.risk_score = 90
                self.diagnosis = "Kritik Çiçeklenme Dönemi Stresi"
                self.messages.append(
                    f"ALARM: Çiçeklenme döneminde NDVI ({mean_ndvi:.2f}) kritik eşiğin ({limits.WHEAT_NDVI_FLOWERING_MIN}) altında."
                )
            elif mean_ndvi < limits.WHEAT_NDVI_FLOWERING_OPTIMAL:
                self.risk_score = 50
                self.diagnosis = "Orta Seviye Gelişim Geriliği"
                self.messages.append("Bitki gelişimi ortalamanın altında. Saha kontrolü önerilir.")
            else:
                self.risk_score = 10
                self.diagnosis = "Sağlıklı Gelişim (Çiçeklenme)"
                self.messages.append("Buğday gelişimi çiçeklenme dönemi için optimal seviyede.")

        elif stage == "tillering":
            if mean_ndvi < limits.WHEAT_NDVI_TILLERING_MIN:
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

        return self.result_package()


class AycicegiAnalyzer(BaseCropAnalyzer):
    crop = "Ayçiçeği"

    def analyze(self):
        stage = self.determine_phenological_stage("aycicegi")
        mean_ndmi, _ = self.get_stats("ndmi")
        mean_ndvi, _ = self.get_stats("ndvi")
        self.detailed_stats["stage"] = stage
        self.detailed_stats["ndmi_mean"] = mean_ndmi

        if stage == "flowering":
            if mean_ndmi < limits.SUNFLOWER_NDMI_STRESS:
                self.risk_score = 95
                self.diagnosis = "Şiddetli Su Stresi"
                self.messages.append(
                    f"KRİTİK UYARI: Bitki su içeriği (NDMI: {mean_ndmi:.2f}) tehlikeli seviyede düşük."
                )
            elif mean_ndvi > limits.SUNFLOWER_NDVI_GREEN and mean_ndmi < limits.SUNFLOWER_NDMI_LOW:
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


class PamukAnalyzer(BaseCropAnalyzer):
    crop = "Pamuk"

    def analyze(self):
        stage = self.determine_phenological_stage("pamuk")
        mean_ndre, _ = self.get_stats("ndre")
        self.detailed_stats["stage"] = stage
        self.detailed_stats["ndre_mean"] = mean_ndre

        if stage in ["flowering", "boll_filling"]:
            if mean_ndre < limits.COTTON_NDRE_STRESS:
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


class MisirAnalyzer(BaseCropAnalyzer):
    crop = "Mısır"

    def analyze(self):
        stage = self.determine_phenological_stage("misir")
        mean_ndvi, _ = self.get_stats("ndvi")
        mean_ndre, _ = self.get_stats("ndre")
        mean_ndmi, _ = self.get_stats("ndmi")
        self.detailed_stats.update(
            {"stage": stage, "ndvi_mean": mean_ndvi, "ndre_mean": mean_ndre, "ndmi_mean": mean_ndmi}
        )

        if stage == "V_stage":
            if mean_ndvi < limits.MAIZE_NDVI_VEGETATIVE_MIN:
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
            if mean_ndmi < limits.MAIZE_NDMI_SILKING_MIN:
                self.risk_score = 90
                self.diagnosis = "Kritik Su Stresi (İpek Dönemi)"
                self.messages.append(
                    f"KRİTİK: NDMI ({mean_ndmi:.2f}) ipek döneminde tehlikeli seviyede. Tane bağlamama riski yüksek."
                )
            # Once NDVI saturates, NDRE is the more sensitive nitrogen indicator.
            elif mean_ndvi >= limits.MAIZE_NDVI_SATURATION:
                if mean_ndre < limits.MAIZE_NDRE_NITROGEN_RISK:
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
                if mean_ndvi < limits.MAIZE_NDVI_GRAIN_FILL_MIN:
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

        return self.result_package()


def crop_analyzer_factory(crop_type, spectral_data, date):
    map_crop = {
        "bugday": BugdayAnalyzer,
        "aycicegi": AycicegiAnalyzer,
        "pamuk": PamukAnalyzer,
        "misir": MisirAnalyzer,
    }
    analyzer_class = map_crop.get(crop_type.lower(), BugdayAnalyzer)
    return analyzer_class(spectral_data, date)
