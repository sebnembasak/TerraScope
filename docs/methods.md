# Methods and limits

[Back to the README](../README.md) · [Türkçe](yontem.md)

## Analyses

| Analysis | What it does | Indices / method |
|---|---|---|
| **Imagery viewer** | True colour, false colour, SWIR and index visualisations for any date range | Evalscript per mode |
| **Seasonal development** | Time series, distribution and trend of the plant cover | NDVI, EVI, max NDVI, marked declines, trend since the seasonal peak or low |
| **Change detection** | Compares two periods and marks the largest declines | ΔNDVI with a fixed limit stated in the report (K-Means / Isolation Forest optional) |
| **Chlorophyll** | Differences in canopy chlorophyll within a field | NDRE |
| **Moisture** | Canopy water content and the places that differ most from the rest of the field | NDMI, Isolation Forest |
| **Vegetation stress** | Places whose chlorophyll or water lags behind the field's best plants | NDRE and MSI relative to the field's 95th percentile |
| **Parcel analysis** | Index means of a wheat, maize, sunflower or cotton parcel, with notes on reading them in its growth stage. Can be listed next to earlier years with the same crop | Cloud-masked 10 m cube (SCL), phenology calendar |
| **Difference from peak** | How far current NDVI is from the highest NDVI of an earlier period. Not a yield estimate | NDVI minus the per-pixel historical maximum |
| **Fire damage** | Burn extent and severity after a fire date, 90 days before vs 15 days after | dNBR, USGS severity classes |
| **Land cover change** | Views of bare soil, landslide scars and urban green space. Forest loss is measured against the same season of the previous year | Dedicated evalscripts, max NDVI difference |

Every result can be downloaded as a PDF report, as GeoTIFF maps in WGS84 for QGIS and similar software, and as
a GeoJSON file with the drawn boundary and the measured values.

## Spectral indices

| Index | Formula (Sentinel-2 bands) | Used for |
|---|---|---|
| NDVI | (B8A − B04) / (B8A + B04) | Vegetation cover |
| EVI | 2.5 · (B8A − B04) / (B8A + 6·B04 − 7.5·B02 + 1) | Cover in dense canopies |
| NDRE | (B8A − B05) / (B8A + B05) | Chlorophyll |
| NDMI | (B8A − B11) / (B8A + B11) | Canopy water content |
| MSI | B11 / B8A | Canopy water relative to the field |
| NBR / dNBR | (B8A − B12) / (B8A + B12), dNBR = NBR<sub>pre</sub> − NBR<sub>post</sub> | Burn severity |

Every index uses the narrow NIR band B8A. Observations flagged by the Scene Classification Layer
(SCL) as cloud, cloud shadow, cirrus, snow or no data are discarded. Each pixel then takes its most
recent clear observation in the requested range (or the highest value, for max NDVI). Pixels
without a clear observation are returned as missing rather than as zero.

## How the measurements are kept reliable

- **Clouds are missing data, not zeros.** Cloud, cloud shadow, cirrus and snow pixels are dropped before an
  index is calculated. A field analysis returns no result when less than half of the area is clear.
- **Only the drawn area counts.** Pixels outside the polygon never enter a mean or a chart.
- **Bare soil is kept out.** The NDRE and moisture analyses use only pixels with an NDVI of at least 0.2, where
  sparse vegetation starts according to the USGS.
- **Published ranges are named.** Vegetation cover follows the
  [USGS NDVI ranges](https://www.usgs.gov/special-topics/remote-sensing-phenology/science/ndvi-foundation-remote-sensing-phenology)
  and burn severity follows the USGS dNBR classes (Key and Benson, 2006). The stress reference is the 95th
  percentile of the field ([Holland and Schepers, 2013](https://doi.org/10.1007/s11119-012-9301-6)).
- **Unsourced limits are marked.** `src/terrascope/config/thresholds.py` names the source of each limit or marks it
  as uncalibrated. The change, stress and season reports also say which marking limit is a choice of the
  application.
- **No verdict without evidence.** Earlier versions gave health grades and risk levels. In a test on fields in five
  places the same field moved between grades as the season went on. The labels mostly reflected
  the time of the season, so they were removed.

## Limitations

TerraScope is under active development. Results should be treated as decision support, not as
agronomic advice:

- Vegetation stress compares a field with itself: it needs a single crop per drawing, misses problems
  that affect the whole field evenly and does not identify causes.
- The limits for marking stress and NDVI declines are **uncalibrated**. They show where to look first, not
  whether a crop is in trouble. The stress report also gives the marked area for two other limits, because the
  share depends strongly on the choice.
- Bare soil, landslide and green space maps are visualisations without field validation. The forest loss limits
  come from a public script that gives no validation either.
- Time series are built from one Process API request per window, sent concurrently. A full
  season takes about 10 seconds for a single field and about a minute at the area limit.
- Parcel analysis reports measured values, not a risk score: no suitable published limits were found.
  Growth stages come from a general crop calendar, not from the field.
- Earlier years are compared only when the user says the field held the same crop. The values are listed
  without a rating: at most a few years are comparable, and weather and sowing dates differ.
- All indices use band B8A, which has a native resolution of 20 m, so details smaller than that are not
  resolved although rasters are sampled at 10 m.
- Rasters are sampled at 10 m up to 1,024 px per side. Larger areas are sampled more coarsely.
