<div align="center">

<img src="src/terrascope/static/images/logo.svg" alt="" width="88">

# TerraScope

**See from satellite which part of a field is different, and by how much.**

Draw an area on the map. TerraScope reads the Sentinel-2 images of that area<br>and measures plant cover, chlorophyll, water and burn damage pixel by pixel.

[![Open the live site](https://img.shields.io/badge/Open_the_live_site-1d6b45?style=for-the-badge)](https://terrascope-9ys6.onrender.com/)

<sub>Ready-made examples work without an account. The first visit can take about a minute.</sub>

[Türkçe](README.tr.md)

[What it answers](#what-it-answers) · [How it works](#from-a-drawing-to-a-report) · [Reliability](#why-the-numbers-can-be-trusted) · [Run it](#run-it-yourself) · [Docs](#documentation)

[![CI](https://github.com/sebnembasak/TerraScope/actions/workflows/ci.yml/badge.svg)](https://github.com/sebnembasak/TerraScope/actions/workflows/ci.yml)
![Python 3.12](https://img.shields.io/badge/Python-3.12-1d6b45)
![Flask 3](https://img.shields.io/badge/Flask-3-1d6b45)
![Sentinel-2](https://img.shields.io/badge/Sentinel--2-L2A-1d6b45)
[![MIT license](https://img.shields.io/badge/MIT-license-1d6b45)](LICENSE)

![The same fields in true colour and as an NDVI map](docs/images/compare.gif)

</div>

## What it answers

| Question | Analysis |
|---|---|
| How did the crop develop this season? | **Season**: NDVI and EVI over time, with marked declines |
| Where did plant cover drop between two dates? | **NDVI change**: two periods compared pixel by pixel |
| Where is chlorophyll lower? | **Chlorophyll**: NDRE map of the field |
| Which places hold less water? | **Moisture**: NDMI map and the places that stand out |
| Which parts lag behind the best plants of the field? | **Plant stress**: chlorophyll and water relative to the field itself |
| How far is the field from its earlier peak? | **Past peak**: current NDVI against the highest earlier value |
| How does this parcel compare with earlier years? | **Parcel**: wheat, maize, sunflower or cotton, read by growth stage |
| How much burned, and how badly? | **Fire**: burned area and USGS severity classes |
| Where are forest loss, bare soil and urban green? | **Land cover**: dedicated views and forest loss against the previous year |

## From a drawing to a report

![A field is drawn, analysed and shown as a map and a time series](docs/images/analysis.gif)

1. **Draw** a rectangle or polygon on the satellite image or the street map. The area is shown in hectares and stays
   for the other analyses.
2. **Pick** the dates and start the analysis.
3. **Read** the map, the values and the charts, then download them as a **PDF** report, **GeoTIFF** maps for QGIS
   or a **GeoJSON** file.

<table>
  <tr>
    <td width="50%" valign="top"><img src="docs/images/fire.gif" alt="Severity, dNBR and burned area maps of a fire"><br><sub><b>Fire damage.</b> Manavgat, July 2021. The three maps of one analysis</sub></td>
    <td width="50%" valign="top"><img src="docs/images/guide.jpg" alt="Reflectance of a field with bare soil and with plants"><br><sub><b>Illustrated guide.</b> The indices explained with measurements of one real field</sub></td>
  </tr>
</table>

<sub>The interface is in Turkish. The recordings show real measurements. Waiting time is cut.</sub>

## Why the numbers can be trusted

- **Clouds are missing data.** Cloud, shadow and snow pixels are dropped, never counted as zero.
- **Only your drawing counts.** Pixels outside the polygon enter no mean and no chart.
- **Every limit has a source or a warning.** Ranges come from the USGS and published papers. The others are marked
  as uncalibrated.
- **No health grades.** In our tests such grades mostly followed the time of the season, so the reports give
  measured values instead.

TerraScope shows where to look first. It does not replace a visit to the field.
[Methods, formulas and limits](docs/methods.md)

## Under the hood

```mermaid
flowchart LR
    UI["Browser<br/>Leaflet map"] -->|"area, dates"| API["Flask<br/>Pydantic validation"]
    API --> SVC["Analysis services<br/>NumPy, scikit-learn"]
    SVC --> CLIENT["Imagery client<br/>disk cache"]
    CLIENT -->|evalscript| SH[("Sentinel Hub")]
    SVC --> OUT["Maps, charts<br/>PDF, GeoTIFF, GeoJSON"]
    OUT --> UI
```

- **Safe by default.** Visitor keys are used for one request and never stored or logged. Pages run under a strict
  content security policy.
- **Built for a small server.** Limits on requests, imagery units and simultaneous analyses keep it inside 512 MB.
- **Tested.** Over 400 tests run without network access. Ruff, mypy and pytest check every push.

## Run it yourself

```bash
git clone https://github.com/sebnembasak/TerraScope.git
cd TerraScope
make install
make run        # http://127.0.0.1:5000
```

You need Python 3.12. The examples work right away. To analyse your own areas, get a free
[30-day Sentinel Hub trial](https://insights.planet.com/sign-up/) and enter the key in the app. No payment details are
asked, and the page `/api-key` shows each step.

## Documentation

| Page | Contents |
|---|---|
| [Setup and hosting](docs/setup.md) | Settings, keys, Docker, free hosting on Render, project layout |
| [Methods and limits](docs/methods.md) | Analyses, index formulas, sources, known limitations |
| [API](docs/api.md) | Endpoints, request bodies, error codes |

**Next steps:** faster time series via the Statistical API, structured JSON results, saved parcels.

## Credits

Contains modified Copernicus Sentinel data (2021, 2025), processed with Sentinel Hub. Maps by
[Leaflet](https://leafletjs.com/), street map © OpenStreetMap contributors. The satellite base map is
[EOxCloudless](https://cloudless.eox.at) by EOX IT Services GmbH (CC BY-NC-SA 4.0, non-commercial use only). Most scripts in
`src/terrascope/evalscripts/imagery/` are adapted from the
[Sentinel Hub custom scripts](https://custom-scripts.sentinel-hub.com/) (CC BY-SA 4.0). Each adapted file names its
source.

[MIT](LICENSE) © 2026 Şebnem Başak
