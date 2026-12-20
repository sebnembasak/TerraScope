from evalscripts.base_evalscript import BaseEvalScript


# Normalized difference vegetation index
class NDVIEvalScript(BaseEvalScript):
    def get_script(self):
        return """
            //VERSION=3
            function setup() {
                return {
                    input: ["B04", "B08"],
                    output: { bands: 1, sampleType: "FLOAT32" }
                };
            }
            function evaluatePixel(sample) {
                let ndvi = (sample.B08 - sample.B04) / (sample.B08 + sample.B04);
                return [ndvi];
            }
"""


"""
The well known and widely used NDVI is a simple, but effective index for quantifying green vegetation.
It normalizes green leaf scattering in Near Infra-red wavelengths with chlorophyll absorption in red wavelengths.

The value range of the NDVI is -1 to 1. Negative values of NDVI (values approaching -1) correspond to water.
Values close to zero (-0.1 to 0.1) generally correspond to barren areas of rock, sand, or snow.
Low, positive values represent shrub and grassland (approximately 0.2 to 0.4), while high values indicate
temperate and tropical rainforests (values approaching 1). It is a good proxy for live green vegetation.

The normalized difference vegetation index, abbreviated NDVI, is defined as:
NDVI := Index(NIR, RED) = (NIR-RED)/(NIR+RED)
For Sentinel-2, the index looks like this:
NDVI := Index(B8, B4) = (B8-B4)/(B8+B4)


"""
