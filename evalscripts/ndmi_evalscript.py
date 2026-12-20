from evalscripts.base_evalscript import BaseEvalScript

# Normalized burn ratio


class NDMIEvalScript(BaseEvalScript):
    def get_script(self):
        return """
        //VERSION=3
        function setup() {
           return {
              input: ["B08", "B11"],
              output: { bands: 1, sampleType: "FLOAT32" }
           };
        }

        function evaluatePixel(samples) {
           let ndmi = (samples.B08 - samples.B11) / (samples.B08 + samples.B11);
           return [ndmi];
        }
"""


"""
The NDMI is a normalized difference moisture index, that uses NIR and SWIR bands to display moisture.
The SWIR band reflects changes in both the vegetation water content and the spongy mesophyll structure
in vegetation canopies, while the NIR reflectance is affected by leaf internal structure and leaf
dry matter content but not by water content. The combination of the NIR with the SWIR removes variations
induced by leaf internal structure and leaf dry matter content, improving the accuracy in retrieving
the vegetation water content. The amount of water available in the internal leaf structure largely
controls the spectral reflectance in the SWIR interval of the electromagnetic spectrum.
WIR reflectance is therefore negatively related to leaf water content. In short, NDMI is used to monitor
changes in water content of leaves, and was proposed by Gao. NDMI is computed using the near
infrared (NIR) and the short wave infrared (SWIR) reflectances:

NDMI = (NIR – SWIR) / (NIR + SWIR)
Sentinel-2 NDMI = (B08 - B11) / (B08 + B11)

References
Normalized difference water index: https://www.usgs.gov/landsat-missions/normalized-difference-moisture-index
Gao, B.-C. 1996. NDWI - A normalized difference water index for remote
sensing of vegetation liquid water from space.
Remote Sensing of Environment 58: 257-266. Link to Article
"""

"""
https://eos.com/make-an-analysis/ndmi/
Normalize Edilmiş Fark Nem İndeksi (NDMI), yakın kızılötesi (NIR) ve kısa dalga kızılötesi (SWIR) spektral bantlarının
bir kombinasyonunu kullanarak bitki örtüsündeki nem seviyelerini tespit eder.
Bitkilerdeki su stresinin güvenilir bir göstergesidir .

NDMI INTERPRETATION
-1 – -0.8 Bare soil,
-0.8 – -0.6 Almost absent canopy cover,
-0.6 – -0.4 Very low canopy cover,
-0.4 – -0.2 Low canopy cover, dry or very low canopy cover, wet,
-0.2 – 0 Mid-low canopy cover, high water stress or low canopy cover, low water stress,
0 – 0.2 Average canopy cover, high water stress or mid-low canopy cover, low water stress,
0.2 – 0.4 Mid-high canopy cover, high water stress or average canopy cover, low water stress,
0.4 – 0.6 High canopy cover, no water stress,
0.6 – 0.8 Very high canopy cover, no water stress,
0.8 – 1 Total canopy cover, no water stress/waterlogging


"""
