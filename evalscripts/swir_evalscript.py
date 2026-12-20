"""SWIR composite (B12, B8A, B04) for moisture, burn scars and geology.

Adapted from the Sentinel Hub custom scripts collection
(https://custom-scripts.sentinel-hub.com/sentinel-2/l2a_optimized/, CC BY-SA 4.0).
"""

from evalscripts.base_evalscript import BaseEvalScript


class SWIREvalScript(BaseEvalScript):
    def get_script(self):
        return """
            //VERSION=3
            function setup() {
              return {
                input: ["B12","B8A","B04", "dataMask"],
                output: { bands: 4 }
              };
            }

            function evaluatePixel(sample) {
              return [2.5 * sample.B12,2.5 * sample.B8A,2.5 * sample.B04, sample.dataMask ];
            }
    """
