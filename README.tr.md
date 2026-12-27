# <img src="src/terrascope/static/images/logo.svg" alt="" width="36"> TerraScope

[![CI](https://github.com/sebnembasak/TerraScope/actions/workflows/ci.yml/badge.svg)](https://github.com/sebnembasak/TerraScope/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.12-blue)
![Lisans](https://img.shields.io/badge/lisans-MIT-green)

**Tarlanın neresi farklı ve ne kadar farklı, uydudan görün.**
Haritada bir alan çizin. TerraScope o alanın bitki örtüsünü, klorofilini, su içeriğini ve değişimini
Sentinel-2 görüntülerinden ölçer. Her analizin hesap gerektirmeyen bir hazır örneği vardır.

**[Canlı siteyi aç](https://terrascope-9ys6.onrender.com/)** (ilk açılış yaklaşık bir dakika sürebilir) · [English README](README.md)

![Aynı tarlaları gerçek renkle ve NDVI haritasıyla gösteren ana sayfa](docs/images/home.jpg)

---

## Özellikler

| Analiz | Ne yapar | İndeks / yöntem |
|---|---|---|
| **Görüntü görüntüleyici** | Gerçek renk, sahte renk, SWIR ve indeks görselleri | Moda özel evalscript |
| **Sezon gelişimi** | Bitki örtüsünün zaman serisi, dağılımı ve eğilimi | NDVI, EVI, max NDVI, işaretlenen düşüşler, sezonun zirvesinden veya dibinden bu yana eğilim |
| **Değişim tespiti** | İki dönemi karşılaştırır, en çok düşen yerleri işaretler | Raporda belirtilen sabit sınırla ΔNDVI (K-Means / Isolation Forest opsiyonel) |
| **Klorofil** | Tarla içindeki klorofil farkları | NDRE |
| **Nem** | Bitki örtüsünün su içeriği ve tarlanın geri kalanından en çok ayrışan yerler | NDMI, Isolation Forest |
| **Bitki stresi** | Klorofili veya suyu tarlanın en iyi bitkilerinin gerisinde kalan yerler | Tarlanın %95'lik dilimine göre NDRE ve MSI |
| **Parsel analizi** | Buğday, mısır, ayçiçeği veya pamuk parselinin indeks ortalamaları ve gelişim dönemine göre nasıl okunacağı. İstenirse aynı ürünün ekili olduğu önceki yıllarla yan yana | Bulut maskeli 10 m küp (SCL), fenoloji takvimi |
| **Geçmiş zirveden fark** | Güncel NDVI'ın, geçmiş bir dönemin en yüksek NDVI değerinden ne kadar uzak olduğu. Verim tahmini değildir | NDVI eksi piksel bazında geçmiş maksimum |
| **Yangın hasarı** | Yangın tarihinden sonra yanan alan ve şiddeti, 90 gün öncesi ile 15 gün sonrası | dNBR, USGS şiddet sınıfları |
| **Arazi örtüsü değişimi** | Çıplak toprak, heyelan izi ve kentsel yeşil alan görünümleri. Orman kaybı bir önceki yılın aynı dönemiyle karşılaştırılarak ölçülür | Özel evalscript'ler, max NDVI farkı |

Her sonuç PDF rapor, QGIS gibi yazılımlar için WGS84 koordinatlı GeoTIFF haritaları ve çizilen sınır ile ölçülen
değerleri içeren GeoJSON dosyası olarak indirilebilir.

## Ekran görüntüleri

Bütün harita ve grafikler gerçek ölçümlerdir.

<table>
  <tr>
    <td width="50%" valign="top"><img src="docs/images/season.jpg" alt="Yan yana ayarlar, harita ve sonuç"><br><sub>Ayarlar, harita ve sonuç yan yana. Çumra, Konya yakınındaki tarlalar, Eylül 2025</sub></td>
    <td width="50%" valign="top"><img src="docs/images/report.jpg" alt="Zaman serili sezon raporu"><br><sub>Haritanın altındaki rapor. Aynı tarlaların bitki örtüsü, Nisan ile Eylül 2025 arası</sub></td>
  </tr>
  <tr>
    <td width="50%" valign="top"><img src="docs/images/fire.jpg" alt="Manavgat yangınının şiddet haritası"><br><sub>28 Temmuz 2021 Manavgat yangınından sonra yangın şiddeti</sub></td>
    <td width="50%" valign="top"><img src="docs/images/guide.jpg" alt="Ölçülmüş yansıma eğrileri gösteren kılavuz sayfası"><br><sub>Kılavuz, indeksleri aynı tarlanın çıplak ve bitkili hâlinin ölçümleriyle anlatır</sub></td>
  </tr>
</table>

Değiştirilmiş Copernicus Sentinel verisi içerir (2021, 2025). Altlık harita © OpenStreetMap katkıda bulunanları.

## Mimari

```mermaid
flowchart LR
    UI["Tarayıcı<br/>Leaflet harita + formlar"] -->|JSON: poligon, tarihler| API["Flask blueprint'leri<br/>Pydantic doğrulama"]
    API --> SVC["Analiz servisleri"]
    SVC --> CLIENT["SentinelClient"]
    CLIENT -->|"evalscript (FLOAT32)"| SH[("Sentinel Hub<br/>Process API")]
    CLIENT --> NORM["İndeks normalizasyonu"]
    NORM --> SVC
    SVC --> ML["İstatistik ve ML<br/>NumPy · scikit-learn"]
    ML --> OUT["İstatistik + grafikler<br/>(base64 PNG)"]
    OUT --> API
```

Uygulama, `src/terrascope/` içindeki `terrascope` paketidir:

- **`routes/`**: sayfalar ve analiz endpoint'leri. Her analiz `routes/analyses.py` içinde tek
  bir kayıttır. İstek gövdeleri Pydantic ile doğrulanır
  (`routes/schemas.py`). Tüm hatalar `{"error", "code", "details?"}` biçiminde döner, hata
  ayrıntıları (stack trace) sunucudan dışarı çıkmaz (`routes/error_handlers.py`).
- **`services/`**: analiz mantığı. Servisler özel hata sözlükleri döndürmek yerine
  `NoDataError` (HTTP 422) gibi alan hataları fırlatır (`utils/errors.py`).
- **`core/`**: görüntü kaynağı arayüzü ve Sentinel Hub istemcisi, görüntü önbelleği ve alan
  geometrisi.
- **`exports/`**: sayfadakiyle aynı sonuçlardan üretilen PDF raporları ve GeoTIFF haritaları.
- **`evalscripts/`**: `.js` dosyaları halinde Sentinel Hub evalscript'leri. `imagery/<mod>.js` eklemek
  yeni bir görünüm tanımlar.
- **`config/`**: ortam profilleri (`development`, `testing`, `production`), ürün takvimleri ve kaynaklarıyla
  indeks eşikleri.

## Spektral indeksler

| İndeks | Formül (Sentinel-2 bantları) | Kullanım |
|---|---|---|
| NDVI | (B8A − B04) / (B8A + B04) | Bitki örtüsü |
| EVI | 2.5 · (B8A − B04) / (B8A + 6·B04 − 7.5·B02 + 1) | Sık bitki örtüsü |
| NDRE | (B8A − B05) / (B8A + B05) | Klorofil |
| NDMI | (B8A − B11) / (B8A + B11) | Kanopi su içeriği |
| MSI | B11 / B8A | Tarlaya göre bitkideki su |
| NBR / dNBR | (B8A − B12) / (B8A + B12), dNBR = NBR<sub>önce</sub> − NBR<sub>sonra</sub> | Yangın şiddeti |

Tüm indeksler dar NIR bandı B8A'yı kullanır. Sahne Sınıflandırma Katmanı'nın (SCL) bulut, bulut
gölgesi, sirrus, kar veya veri yok olarak işaretlediği gözlemler atılır. Her piksel istenen aralıktaki
en güncel açık gözlemi (max NDVI'de en yüksek değeri) alır. Açık gözlemi olmayan pikseller sıfır
yerine eksik değer olarak döner.

## Ölçümlerin güvenilirliği

- **Bulut sıfır değil, eksik veridir.** Bulut, bulut gölgesi, sirrus ve kar pikselleri indeks hesaplanmadan önce
  atılır. Alanın yarısından azı açıksa tarla analizleri sonuç üretmez.
- **Yalnızca çizilen alan hesaba katılır.** Poligonun dışındaki pikseller ortalamalara ve grafiklere girmez.
- **Çıplak toprak ayrılır.** NDRE ve nem analizleri yalnızca NDVI değeri en az 0.2 olan pikselleri kullanır. USGS'e
  göre seyrek bitki örtüsü bu değerde başlar.
- **Yayımlanmış aralıkların kaynağı bellidir.** Bitki örtüsü için
  [USGS NDVI aralıkları](https://www.usgs.gov/special-topics/remote-sensing-phenology/science/ndvi-foundation-remote-sensing-phenology),
  yangın şiddeti için USGS dNBR sınıfları (Key ve Benson, 2006) kullanılır. Stres analizinin referansı tarlanın %95'lik
  dilimidir ([Holland ve Schepers, 2013](https://doi.org/10.1007/s11119-012-9301-6)).
- **Kaynağı olmayan sınırlar işaretlidir.** `src/terrascope/config/thresholds.py` her sınırın kaynağını verir ya da kalibre
  edilmediğini belirtir. Değişim, stres ve sezon raporları hangi işaretleme sınırının uygulamanın
  seçimi olduğunu da yazar.
- **Dayanak yoksa yargı da yoktur.** Önceki sürümler sağlık notu ve risk düzeyi veriyordu. Beş farklı yerdeki tarlalarla
  yapılan denemede aynı tarlanın notu sezon ilerledikçe değişti. Etiketler daha çok sezonun hangi döneminde
  olunduğunu yansıtıyordu ve bu yüzden kaldırıldı.

## Kurulum

### Gereksinimler

- Python 3.12
- Kendi alanlarınızı analiz etmek için OAuth istemcisi olan bir
  [Sentinel Hub](https://www.sentinel-hub.com/) hesabı

### Adımlar

```bash
git clone https://github.com/sebnembasak/TerraScope.git
cd TerraScope
make install            # .venv oluşturur, bağımlılıkları kurar
cp .env.example .env    # SH_CLIENT_ID ve SH_CLIENT_SECRET değerlerini girin
make run                # http://127.0.0.1:5000
```

`make` olmadan:

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pip install --no-deps -e .
flask --app terrascope.wsgi run --debug
```

### Yapılandırma

| Değişken | Zorunlu | Açıklama |
|---|---|---|
| `SH_CLIENT_ID`, `SH_CLIENT_SECRET` | hayır | Kendi anahtarı olmayan ziyaretçiler için kullanılan OAuth istemcisi. Her ziyaretçiden anahtar istemek için ikisini de boş bırakın |
| `SH_INSTANCE_ID` | hayır | Yalnızca OGC servisleri için |
| `TERRASCOPE_ENV` | hayır | `development` (varsayılan), `testing` veya `production` |
| `TERRASCOPE_SECRET_KEY` | üretimde | Flask gizli anahtarı |
| `TERRASCOPE_LOG_LEVEL` | hayır | Profilin log seviyesini değiştirir |
| `TERRASCOPE_CORS_ORIGINS` | hayır | API'yi çağırabilecek origin'ler (virgülle ayrılmış) |
| `TERRASCOPE_CACHE_DIR` | hayır | Görüntü önbelleği klasörü (varsayılan `.cache/rasters`) |
| `TERRASCOPE_CACHE_MAX_MB` | hayır | Önbellek boyut sınırı, MB (varsayılan 512, `0` kapatır) |
| `TERRASCOPE_RATE_LIMIT` | hayır | Ziyaretçi adresi başına analiz sayısı (üretimde `10 per minute; 60 per hour`, diğerlerinde kapalı, `0` kapatır) |
| `TERRASCOPE_DAILY_UNITS` | hayır | Bir UTC gününde harcanabilecek tahmini Sentinel Hub işlem birimi (üretimde 1000, diğerlerinde kapalı, `0` kapatır) |
| `TERRASCOPE_MAX_ANALYSES` | hayır | Aynı anda çalışan analiz sayısı (üretimde 2, diğerlerinde sınırsız, `0` kapatır). Her biri yaklaşık 200 MB bellek isteyebilir |
| `TERRASCOPE_PROXY_COUNT` | hayır | Uygulamanın önündeki güvenilir ters vekil sayısı (varsayılan 0) |

Görüntüler diskte önbelleğe alınır. Aynı analiz tekrarlandığında Sentinel Hub'a yeni istek gitmez.
Son 10 gün içinde biten pencerelerin sonuçları, yeni görüntü gelebileceği için 6 saat sonra yenilenir.

### Anahtar ve hazır örnekler

Ziyaretçiler anahtar düğmesiyle kendi Sentinel Hub OAuth istemcilerini
girebilir. `/api-key` sayfası anahtarın nasıl alınacağını adım adım anlatır. Sentinel Hub'ın
[30 günlük denemesi](https://insights.planet.com/sign-up/) ödeme bilgisi istemez. Tarayıcı anahtarı sekme kapanana kadar tutar ve her analizle gönderir. Sunucu onu yalnızca o
istek için kullanır, saklamaz ve loglamaz. Her analiz sayfasında anahtar gerektirmeyen bir hazır örnek de
vardır: aynı kod, kaydedilmiş görüntüler üzerinde çalışır. `python tools/record_samples.py` örnekleri yeniden kaydeder.

### Üretim

```bash
docker build -t terrascope .
docker run --rm -p 8080:8080 -e TERRASCOPE_SECRET_KEY=... terrascope
```

Bu şekilde başlatıldığında ziyaretçiler kendi anahtarlarını girmelidir. Analizleri kendi hesabınızdan
karşılamak için `SH_CLIENT_ID` ve `SH_CLIENT_SECRET` ekleyin. Harcama `TERRASCOPE_DAILY_UNITS` ile sınırlanır.
Uygulamayı yalnızca HTTPS üzerinden sunun.

Konteyner sekiz iş parçacıklı tek bir gunicorn işçisi çalıştırır. Ziyaretçi ve birim sınırları bellekte sayılır:
konteynerle birlikte sıfırlanır ve her kopyada ayrı işler, bu yüzden tek kopya çalıştırın. Boş yer bulamayan
analiz en çok 30 saniye bekler, sonra 503 ile reddedilir. Ters vekil
arkasında `TERRASCOPE_PROXY_COUNT` ayarlanmalıdır, yoksa bütün ziyaretçiler tek adres ve tek sınır paylaşır.

`GET /health`, sağlık kontrolü için `{"status": "ok"}` döner.

### Render üzerinde ücretsiz yayın

`render.yaml`, servisi [Render](https://render.com/) ücretsiz planı için tanımlar. Render panelinde
**New > Blueprint** seçip depoyu gösterin. Gizli anahtar kendiliğinden üretilir ve aynı anda tek analiz
çalışır, bu da planın 512 MB belleğine sığar. Sentinel Hub anahtarı tanımlanmaz, ziyaretçiler hazır örnekleri
veya kendi anahtarlarını kullanır.

Ücretsiz servis 15 dakika ziyaretçi gelmezse durur. Sonraki ziyaret onu yeniden başlatır, bu yaklaşık bir dakika
sürebilir.

## API

Tüm analiz endpoint'leri JSON gövde alır ve JSON döner. Alan `bbox` olarak WGS84'te
`[min_lon, min_lat, max_lon, max_lat]` biçiminde (virgülle ayrılmış metin de kabul edilir) ya da
`geometry` olarak GeoJSON `Polygon`/`MultiPolygon` biçiminde verilir. Geometri verilirse bbox'ın
yerini alır ve her analiz yalnızca poligonun içindeki piksellerle yapılır. Alan en fazla
2.500 km² olabilir. Tarihler `YYYY-AA-GG` biçimindedir. Endpoint listesi ve örnek
istek için [İngilizce README](README.md#api) bölümüne bakın.

Anahtar isteğe bağlı başlıklarla gönderilir: `X-Sentinel-Client-Id` ve
`X-Sentinel-Client-Secret`. `POST /<analiz>/sample` hazır örneği döner, `POST /credentials/check`
anahtarı dener.

`POST /<analiz>/pdf` ve `POST /<analiz>/geotiff` aynı gövdeyi alır, raporu PDF olarak veya haritaları GeoTIFF
içeren bir ZIP dosyası olarak döner. Aynı analiz daha önce yapıldıysa görüntüler önbellekten gelir.

Yanıttaki her harita `layers` içinde `title`, `legend` ve `image` alanlarıyla da yer alır. `image`, alanın
sınırlayıcı kutusunu tam kaplayan ve veri olmayan yerleri saydam bırakan bir PNG'dir.

Hata yanıtları:

| Durum | `code` | Ne zaman |
|---|---|---|
| 400 | `INVALID_REQUEST` | Eksik veya geçersiz alan (`details` içinde) |
| 401 | `CREDENTIALS_REQUIRED`, `CREDENTIALS_REJECTED` | Anahtar yok veya Sentinel Hub kabul etmiyor |
| 403 | `ACCOUNT_REFUSED` | Hesabın süresi veya kotası dolmuş |
| 422 | `NO_DATA` | Alan ve tarihler için kullanılabilir görüntü yok |
| 429 | `RATE_LIMITED` | Bir adresten çok fazla analiz istendi (`Retry-After` başlığına bakın) |
| 429 | `QUOTA_EXCEEDED` | Analiz günlük birim bütçesine sığmıyor |
| 503 | `SERVER_BUSY` | Diğer analizler sunucuyu çok uzun süre meşgul etti |
| 502 | `UPSTREAM_ERROR` | Sentinel Hub isteği başarısız |
| 500 | `INTERNAL_ERROR` | Beklenmeyen sunucu hatası |

## Geliştirme

```bash
make check      # ruff lint + format kontrolü, mypy, pytest
make format     # ruff ile biçimlendirme
pre-commit install
```

Testler Sentinel Hub'ı çağırmaz. Dış istekler sahte (fake) nesnelerle değiştirilir. CI aynı
kontrolleri her push ve pull request'te çalıştırır.

## Veri

Hazır örneklerin küçük kayıtları (değiştirilmiş Copernicus Sentinel verisi, yaklaşık 0,5 MB) dışında
depoda veri seti veya eğitilmiş model yoktur. Görüntüler Sentinel Hub'dan istek üzerine alınır. Anomali
tespiti scikit-learn modellerini her seferinde istenen alan üzerinde kurar.

Ana sayfa ile kılavuzdaki görseller ve grafikler de gerçek ölçümdür. `tools/render_home_images.py` ve
`tools/render_guide_figures.py` bunları yeniden üretir.

## Sınırlamalar

TerraScope aktif olarak geliştiriliyor. Sonuçlar tarımsal tavsiye değil, karar destek amaçlıdır:

- Bitki stresi analizi tarlayı kendi içinde karşılaştırır: her çizimde tek ürün olmalıdır, tarlanın
  tamamını eşit etkileyen sorunları göremez ve nedeni göstermez.
- Stres ve NDVI düşüşü işaretleme sınırları **kalibre edilmemiştir**. Önce nereye bakılacağını gösterir,
  bitkide sorun olup olmadığını göstermez. Stres raporu iki farklı sınırla işaretlenen alanı da verir, çünkü
  oran seçilen sınıra çok bağlıdır.
- Çıplak toprak, heyelan ve yeşil alan haritaları saha doğrulaması olmayan görselleştirmelerdir. Orman kaybı
  sınırları da doğrulama vermeyen açık bir betikten alınmıştır.
- Zaman serileri her pencere için ayrı bir Process API isteğiyle, eşzamanlı olarak oluşturuluyor.
  Tam bir sezon tek bir tarla için yaklaşık 10 saniye, alan sınırında yaklaşık bir dakika sürüyor.
- Parsel analizi risk skoru değil, ölçülen değerleri verir: uygun, yayımlanmış bir sınır değer
  bulunamadı. Gelişim dönemi tarladan değil, genel ürün takviminden alınır.
- Önceki yıllarla karşılaştırma, yalnızca kullanıcı tarlada aynı ürünün ekili olduğunu söylerse yapılır.
  Değerler yorumsuz listelenir: karşılaştırılabilir yıl sayısı azdır, hava ve ekim tarihi yıldan yıla değişir.
- Bütün indeksler doğal çözünürlüğü 20 m olan B8A bandını kullanır. Görüntüler 10 m aralıkla örneklense de
  20 m'den küçük ayrıntılar seçilemez.
- Görüntüler kenar başına 1.024 piksele kadar 10 m çözünürlükte örnekleniyor. Daha büyük alanlarda
  çözünürlük düşüyor.

## Yol haritası

- Statistical API ile daha hızlı zaman serisi
- Her analiz için yapılandırılmış JSON sonuç, şablonlarla gösterim
- Kayıtlı parseller ve analiz geçmişi

## Teşekkür ve atıflar

- Değiştirilmiş Copernicus Sentinel verisi içerir. Sentinel Hub ile işlenmiştir.
- Harita: [Leaflet](https://leafletjs.com/), OpenStreetMap katmanları
  (© OpenStreetMap katkıcıları).
- `src/terrascope/evalscripts/imagery/` altındaki betiklerin çoğu
  [Sentinel Hub custom scripts](https://custom-scripts.sentinel-hub.com/) koleksiyonundan
  uyarlanmıştır (CC BY-SA 4.0). Kaynak her uyarlanan dosyanın başında belirtilir.

## Lisans

[MIT](LICENSE) © 2026 Şebnem Başak
