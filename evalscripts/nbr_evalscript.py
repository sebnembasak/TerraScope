from evalscripts.base_evalscript import BaseEvalScript

# Normalized burn ratio


class NBREvalScript(BaseEvalScript):
    def get_script(self):
        return """
        //VERSION=3
        // Normalized Difference NIR/SWIR Normalized Burn Ratio (abbrv. NBR)
        // General formula: (NIR - SWIR) / (NIR + SWIR)
        // URL https://www.indexdatabase.de/db/si-single.php?sensor_id=96&rsindex_id=53
                function setup() {
                    return {
                        input: ["B08", "B12"],
                        output: { bands: 1, sampleType: "FLOAT32" }
                    };
                }
                function evaluatePixel(sample) {
                    let nbr = (sample.B08 - sample.B12) / (sample.B08 + sample.B12);
                    return [nbr];
                }
"""


"""
To detect burned areas, the NBR-RAW index is the most appropriate choice.
Using bands 8 and 12 it highlights burnt areas in large fire zones greater than 500 acres.
To observe burn severity, you may subtract the post-fire NBR image from the pre-fire NBR image.
Values description: Darker pixels indicate burned areas.

NBR = (B08 - B12) / (B08 + B12)
"""
