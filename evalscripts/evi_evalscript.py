from evalscripts.base_evalscript import BaseEvalScript


# Enhanced vegetation index
class EVIEvalScript(BaseEvalScript):
    def get_script(self):
        return """
            //VERSION=3
            function setup() {
                return {
                    input: ["B04", "B08", "B02"],
                    output: { bands: 1, sampleType: "FLOAT32" }
                };
            }
            function evaluatePixel(sample) {
                let evi = 2.5 * ((sample.B08 - sample.B04) / (sample.B08 + 6 * sample.B04 - 7.5 * sample.B02 + 1));
                return [evi];
            }
"""


"""
EVI = 2.5 * ((B8-B4)/(B8+6 * B4-7.7 * B2+1))
"""
