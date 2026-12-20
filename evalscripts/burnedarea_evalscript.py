from evalscripts.base_evalscript import BaseEvalScript


class BurnedAreaEvalScript(BaseEvalScript):
    def get_script(self):
        return """
    //VERSION=3
    // Burneed area detection
    // Author: Monja B. Šebela

    function setup() {
        return {
            input: ["B02", "B03", "B04", "B08", "B11", "B12", "dataMask"],
            output: { bands: 4 }
          };
    }

    function evaluatePixel(samples) {
        var NDWI=index(samples.B03, samples.B08);
        var NDVI=index(samples.B08, samples.B04);
        var INDEX= ((samples.B11 - samples.B12) / (samples.B11 + samples.B12))+(samples.B08);

        if((INDEX>0.1)||(samples.B02>0.1)||(samples.B11<0.1)||(NDVI>0.3)||(NDWI > 0.1)){
            return[2.5*samples.B04, 2.5*samples.B03, 2.5*samples.B02, samples.dataMask]
        }
        else {
        return [1, 0, 0, samples.dataMask]
        }
    }
"""


"""
The script was developed to be used in the EO Browser wildfires theme.
It uses the normalized difference vegetation index (NDVI), normalized difference moisture index (NDMI) and a
custom index using bands 12, 11 and 8 to detect burned areas. SWIR bands 11 and 12 detect heat.
They have low reflectance values where land was recently burned (and has already cooled), and high reflectance values
where the heat is still high. They were used in a normalized difference SWIR index. As band 8 also has low reflectance
values in recently burned areas, it is added to the index to increase its accuracy.
Pixel values that have either high index values (>0.15 for S2L1C ), dense vegetation or high moisture,
are not burned and are returned in natural colors. All other pixels are considered burned and are returned in red.
The script does well ar detecting burned areas and covers burned land well in most cases.
The script is not perfect, as it sometimes fails to completely cover the burned area or overestimates them.
It is however useful for detecting burned areas nonetheless, as it consistently detects large scale recently burned areas.

Thanks to 'Monja Sebela' for her contributions
"""
