<div align="center">

<img src="src/terrascope/static/images/logo.svg" alt="" width="88">

# TerraScope

**Tarlanın hangi bölümü farklı ve ne kadar farklı, uydudan görün.**

Haritada bir alan çizin. TerraScope o alanın Sentinel-2 görüntülerini okur,<br>bitki örtüsünü, klorofili, suyu ve yangın hasarını piksel piksel ölçer.

[![Canlı siteyi aç](https://img.shields.io/badge/Canlı_siteyi_aç-1d6b45?style=for-the-badge)](https://terrascope-9ys6.onrender.com/)

<sub>Hazır örnekler hesap gerektirmez. İlk açılış yaklaşık bir dakika sürebilir.</sub>

[English](README.md)

[Hangi soruları yanıtlar](#hangi-soruları-yanıtlar) · [Nasıl çalışır](#çizimden-rapora) · [Güvenilirlik](#sayılara-neden-güvenebilirsiniz) · [Kurulum](#kendiniz-çalıştırın) · [Belgeler](#belgeler)

[![CI](https://github.com/sebnembasak/TerraScope/actions/workflows/ci.yml/badge.svg)](https://github.com/sebnembasak/TerraScope/actions/workflows/ci.yml)
![Python 3.12](https://img.shields.io/badge/Python-3.12-1d6b45)
![Flask 3](https://img.shields.io/badge/Flask-3-1d6b45)
![Sentinel-2](https://img.shields.io/badge/Sentinel--2-L2A-1d6b45)
[![MIT lisansı](https://img.shields.io/badge/MIT-lisansı-1d6b45)](LICENSE)

![Aynı tarlalar gerçek renkle ve NDVI haritası olarak](docs/images/compare.gif)

</div>

## Hangi soruları yanıtlar

| Soru | Analiz |
|---|---|
| Ürün bu sezon nasıl gelişti? | **Sezon takibi**: zaman içinde NDVI ve EVI, işaretlenmiş düşüşler |
| İki tarih arasında bitki örtüsü nerede azaldı? | **NDVI değişimi**: iki dönemin piksel piksel karşılaştırması |
| Klorofil nerede daha düşük? | **Klorofil**: tarlanın NDRE haritası |
| Hangi yerlerde daha az su var? | **Nem**: NDMI haritası ve tarladan ayrışan yerler |
| Hangi bölümler tarlanın en iyi bitkilerinin gerisinde? | **Bitki stresi**: tarlanın kendisine göre klorofil ve su |
| Tarla önceki zirvesinden ne kadar uzak? | **Geçmiş zirve**: güncel NDVI ile geçmişteki en yüksek değer |
| Parsel önceki yıllara göre nasıl? | **Parsel**: gelişim dönemine göre buğday, mısır, ayçiçeği veya pamuk |
| Ne kadar alan, ne şiddette yandı? | **Yangın**: yanan alan ve USGS şiddet sınıfları |
| Orman kaybı, çıplak toprak ve kent yeşili nerede? | **Arazi örtüsü**: özel görünümler ve önceki yıla göre orman kaybı |

## Çizimden rapora

![Bir tarla çiziliyor, analiz ediliyor, harita ve zaman grafiği açılıyor](docs/images/analysis.gif)

1. Uydu görüntüsünde veya sokak haritasında bir dikdörtgen veya çokgen **çizin**. Alan hektar olarak yazılır ve
   diğer analizlerde de hazır gelir.
2. Tarihleri **seçin** ve analizi başlatın.
3. Haritayı, değerleri ve grafikleri **okuyun**. Sonucu **PDF** rapor, QGIS için **GeoTIFF** haritaları veya
   **GeoJSON** dosyası olarak indirin.

<table>
  <tr>
    <td width="50%" valign="top"><img src="docs/images/fire.gif" alt="Bir yangının şiddet, dNBR ve yanmış alan haritaları"><br><sub><b>Yangın hasarı.</b> Manavgat, Temmuz 2021. Tek analizin üç haritası</sub></td>
    <td width="50%" valign="top"><img src="docs/images/guide.jpg" alt="Bir tarlanın toprak açıkken ve bitkiyle kaplıyken yansıması"><br><sub><b>Resimli kılavuz.</b> İndeksler gerçek bir tarlanın ölçümleriyle anlatılıyor</sub></td>
  </tr>
</table>

<sub>Kayıtlar gerçek ölçümleri gösterir. Bekleme süresi kısaltılmıştır.</sub>

## Sayılara neden güvenebilirsiniz

- **Bulut eksik veridir.** Bulut, gölge ve kar pikselleri atılır, hiçbir zaman sıfır sayılmaz.
- **Yalnızca çiziminiz hesaba katılır.** Poligonun dışındaki pikseller ortalamaya ve grafiğe girmez.
- **Her sınırın ya kaynağı ya uyarısı vardır.** Aralıklar USGS'ten ve yayımlanmış makalelerden gelir. Diğerleri kalibre
  edilmemiş olarak işaretlidir.
- **Sağlık notu verilmez.** Denemelerimizde bu notlar daha çok sezonun hangi döneminde olunduğunu yansıttı. Raporlar bu
  yüzden ölçülen değerleri verir.

TerraScope önce nereye bakılacağını gösterir. Tarlayı yerinde görmenin yerini tutmaz.
[Yöntem, formüller ve sınırlar](docs/yontem.md)

## Nasıl kuruldu

```mermaid
flowchart LR
    UI["Tarayıcı<br/>Leaflet harita"] -->|"alan, tarihler"| API["Flask<br/>Pydantic doğrulama"]
    API --> SVC["Analiz servisleri<br/>NumPy, scikit-learn"]
    SVC --> CLIENT["Görüntü istemcisi<br/>disk önbelleği"]
    CLIENT -->|evalscript| SH[("Sentinel Hub")]
    SVC --> OUT["Harita, grafik<br/>PDF, GeoTIFF, GeoJSON"]
    OUT --> UI
```

- **Güvenli.** Ziyaretçi anahtarı tek istek için kullanılır, saklanmaz ve loglanmaz. Sayfalar sıkı bir içerik
  güvenliği politikasıyla çalışır.
- **Küçük sunucuya uygun.** İstek, görüntü birimi ve eşzamanlı analiz sınırları uygulamayı 512 MB içinde tutar.
- **Testli.** 400'den fazla test ağ erişimi olmadan çalışır. Her push'ta Ruff, mypy ve pytest denetler.

## Kendiniz çalıştırın

```bash
git clone https://github.com/sebnembasak/TerraScope.git
cd TerraScope
make install
make run        # http://127.0.0.1:5000
```

Python 3.12 gerekir. Hazır örnekler hemen çalışır. Kendi alanlarınız için ücretsiz
[30 günlük Sentinel Hub denemesi](https://insights.planet.com/sign-up/) alıp anahtarı uygulamaya girin. Ödeme bilgisi
istenmez, `/api-key` sayfası adımları gösterir.

## Belgeler

| Sayfa | İçerik |
|---|---|
| [Kurulum ve yayın](docs/kurulum.md) | Ayarlar, anahtarlar, Docker, Render üzerinde ücretsiz yayın, proje düzeni |
| [Yöntem ve sınırlar](docs/yontem.md) | Analizler, indeks formülleri, kaynaklar, bilinen sınırlamalar |
| [API (İngilizce)](docs/api.md) | Endpoint'ler, istek gövdeleri, hata kodları |

**Sıradaki işler:** Statistical API ile daha hızlı zaman serisi, yapılandırılmış JSON sonuç, kayıtlı parseller.

## Teşekkür ve atıflar

Copernicus Sentinel uydu verileri (2021, 2025) işlenerek hazırlanmıştır. İşleme Sentinel Hub ile yapılmıştır. Harita
[Leaflet](https://leafletjs.com/), sokak haritası © OpenStreetMap katkıda bulunanları. Uydu altlığı
[EOxCloudless](https://cloudless.eox.at), EOX IT Services GmbH (CC BY-NC-SA 4.0, yalnızca ticari olmayan kullanım). `src/terrascope/evalscripts/imagery/`
altındaki betiklerin çoğu [Sentinel Hub custom scripts](https://custom-scripts.sentinel-hub.com/) koleksiyonundan
uyarlanmıştır (CC BY-SA 4.0). Uyarlanan her dosya kaynağını belirtir.

[MIT](LICENSE) © 2026 Şebnem Başak
