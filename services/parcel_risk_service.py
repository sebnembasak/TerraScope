import base64
from io import BytesIO

import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns

from core.sentinel_client import SentinelClient
from services.base_service import BaseAnalysisService
from services.config_data import CROP_CALENDAR_TR
from services.crop_analytics import crop_analyzer_factory
from utils.errors import NoDataError


class AdvancedParcelRiskService(BaseAnalysisService):
    def __init__(self):
        self.client = SentinelClient()

    def _generate_heatmap_b64(self, data, title, cmap="RdYlGn", vmin=0, vmax=1):
        """
        Matplotlib kullanarak ısı haritası üretir ve Base64 string'e çevirir.
        """
        if data is None or np.all(np.isnan(data)):
            return None

        plt.figure(figsize=(6, 5))
        sns.heatmap(
            data, cmap=cmap, vmin=vmin, vmax=vmax, cbar=True, xticklabels=False, yticklabels=False
        )
        plt.title(title, fontsize=12)
        plt.tight_layout()

        buf = BytesIO()
        plt.savefig(buf, format="png", bbox_inches="tight", dpi=100)
        plt.close()
        return base64.b64encode(buf.getvalue()).decode("utf-8")

    def analyze_parcel(self, bbox, crop_type, date):
        """
        Ana servis fonksiyonu.
        1. Uydu verisini çeker.
        2. Ürüne özel analiz motorunu çalıştırır.
        3. Görselleri üretir.
        4. HTML raporu oluşturur.
        """
        # Veri Çekme
        data_cube = self.client.fetch_cube(bbox, date)

        if data_cube is None:
            raise NoDataError(
                "Belirtilen bölge ve tarih için uygun uydu görüntüsü bulunamadı "
                "(bulutluluk yüksek olabilir)."
            )

        # Analiz
        analyzer = crop_analyzer_factory(crop_type, data_cube, date)
        analysis_result = analyzer.analyze()

        # Görselleştirme (Ürüne Göre Seçim)
        # Pamuk -> NDRE, Ayçiçeği -> NDMI, Diğerleri -> NDVI
        visuals = {}

        if crop_type.lower() in ["pamuk", "cotton"]:
            visuals["primary"] = self._generate_heatmap_b64(
                data_cube["ndre"], "NDRE (Azot/Klorofil Haritası)", "YlGn", 0.2, 0.6
            )
            visuals["secondary"] = self._generate_heatmap_b64(
                data_cube["ndvi"], "Referans NDVI Haritası", "RdYlGn", 0.0, 1.0
            )
        elif crop_type.lower() in ["aycicegi", "sunflower"]:
            visuals["primary"] = self._generate_heatmap_b64(
                data_cube["ndmi"], "NDMI (Nem İçeriği Haritası)", "RdBu", -0.2, 0.4
            )
            visuals["secondary"] = self._generate_heatmap_b64(
                data_cube["ndvi"], "Vejetasyon Haritası (NDVI)", "RdYlGn", 0.0, 1.0
            )
        else:
            visuals["primary"] = self._generate_heatmap_b64(
                data_cube["ndvi"], "Bitki Sağlığı (NDVI)", "RdYlGn", 0.0, 1.0
            )
            # Anomali haritası (Ortalamadan sapma)
            mean_val = analysis_result["stats"].get("ndvi_mean", 0.5)
            anomaly_map = data_cube["ndvi"] - mean_val
            visuals["secondary"] = self._generate_heatmap_b64(
                anomaly_map, "Varyasyon/Anomali Haritası", "bwr", -0.2, 0.2
            )

        # HTML Rapor Oluşturma
        risk_score = analysis_result["score"]
        risk_color = "#28a745"  # Yeşil
        if risk_score > 75:
            risk_color = "#dc3545"  # Kırmızı
        elif risk_score > 40:
            risk_color = "#ffc107"  # Sarı

        html_report = f"""
        <div class="analysis-report" style="font-family: Arial, sans-serif; padding: 20px; border: 1px solid #ddd; border-radius: 8px;">
            <h2 style="color: #333; border-bottom: 2px solid {risk_color}; padding-bottom: 10px;">
                Tarımsal Parsel Risk Analizi: {analysis_result["crop"].upper()}
            </h2>

            <div style="display: flex; justify-content: space-between; margin-top: 20px;">
                <div style="width: 48%;">
                    <div style="background-color: {risk_color}; color: white; padding: 15px; border-radius: 5px; text-align: center;">
                        <h3 style="margin:0;">Risk Skoru</h3>
                        <div style="font-size: 3em; font-weight: bold;">{risk_score}/100</div>
                        <div>{analysis_result["diagnosis"]}</div>
                    </div>

                    <div style="margin-top: 20px;">
                        <h4 style="color: #555;"><i class="fas fa-clipboard-list"></i> Tespitler ve Öneriler</h4>
                        <ul style="background-color: #f9f9f9; padding: 15px 15px 15px 30px; border-radius: 5px;">
                            {"".join(f'<li style="margin-bottom: 8px;">{msg}</li>' for msg in analysis_result["details"])}
                        </ul>
                    </div>

                    <div style="margin-top: 20px; font-size: 0.9em; color: #666;">
                        <p><strong>Analiz Tarihi:</strong> {date}</p>
                        <p><strong>Fenolojik Evre:</strong> {analysis_result["stats"].get("stage", "Bilinmiyor")}</p>
                        <p><strong>Bölge:</strong> {CROP_CALENDAR_TR.get(crop_type.lower(), {}).get("region_default", "Genel")}</p>
                    </div>
                </div>

                <div style="width: 48%;">
                    <div style="margin-bottom: 20px;">
                        <h4 style="text-align: center;">Birincil Analiz Haritası</h4>
                        {f'<img src="data:image/png;base64,{visuals["primary"]}" style="width: 100%; border-radius: 5px; border: 1px solid #eee;" />' if visuals["primary"] else "<p>Görüntü Yok</p>"}
                    </div>
                    <div>
                        <h4 style="text-align: center;">Destekleyici İndeks</h4>
                        {f'<img src="data:image/png;base64,{visuals["secondary"]}" style="width: 100%; border-radius: 5px; border: 1px solid #eee;" />' if visuals["secondary"] else "<p>Görüntü Yok</p>"}
                    </div>
                </div>
            </div>
        </div>
        """

        return {"status": "success", "html_report": html_report, "raw_data": analysis_result}
