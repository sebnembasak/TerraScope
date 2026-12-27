# Kurulum ve yayın

[README'ye dön](../README.tr.md) · [English](setup.md)

## Gereksinimler

- Python 3.12
- Kendi alanlarınızı analiz etmek için OAuth istemcisi olan bir
  [Sentinel Hub](https://www.sentinel-hub.com/) hesabı

## Adımlar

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

## Yapılandırma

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

## Anahtar ve hazır örnekler

Ziyaretçiler anahtar düğmesiyle kendi Sentinel Hub OAuth istemcilerini
girebilir. `/api-key` sayfası anahtarın nasıl alınacağını adım adım anlatır. Sentinel Hub'ın
[30 günlük denemesi](https://insights.planet.com/sign-up/) ödeme bilgisi istemez. Tarayıcı anahtarı sekme kapanana kadar tutar ve her analizle gönderir. Sunucu onu yalnızca o
istek için kullanır, saklamaz ve loglamaz. Her analiz sayfasında anahtar gerektirmeyen bir hazır örnek de
vardır: aynı kod, kaydedilmiş görüntüler üzerinde çalışır. `python tools/record_samples.py` örnekleri yeniden kaydeder.

## Üretim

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

## Render üzerinde ücretsiz yayın

`render.yaml`, servisi [Render](https://render.com/) ücretsiz planı için tanımlar. Render panelinde
**New > Blueprint** seçip depoyu gösterin. Gizli anahtar kendiliğinden üretilir ve aynı anda tek analiz
çalışır, bu da planın 512 MB belleğine sığar. Sentinel Hub anahtarı tanımlanmaz, ziyaretçiler hazır örnekleri
veya kendi anahtarlarını kullanır.

Ücretsiz servis 15 dakika ziyaretçi gelmezse durur. Sonraki ziyaret onu yeniden başlatır, bu yaklaşık bir dakika
sürebilir.

## Proje düzeni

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

## Geliştirme

```bash
make check      # ruff lint + format kontrolü, mypy, pytest
make format     # ruff ile biçimlendirme
pre-commit install
```

Testler Sentinel Hub'ı çağırmaz. Dış istekler sahte (fake) nesnelerle değiştirilir. CI aynı
kontrolleri her push ve pull request'te çalıştırır.

## Depodaki veri

Hazır örneklerin küçük kayıtları (işlenmiş Copernicus Sentinel uydu verileri, yaklaşık 0,5 MB) dışında
depoda veri seti veya eğitilmiş model yoktur. Görüntüler Sentinel Hub'dan istek üzerine alınır. Anomali
tespiti scikit-learn modellerini her seferinde istenen alan üzerinde kurar.

Ana sayfa ile kılavuzdaki görseller ve grafikler de gerçek ölçümdür. `tools/render_home_images.py` ve
`tools/render_guide_figures.py` bunları yeniden üretir.
