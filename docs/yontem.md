# Yöntem ve sınırlar

[README'ye dön](../README.tr.md) · [English](methods.md)

## Analizler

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
