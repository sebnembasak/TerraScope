"""Barren soil composite: Bare Soil Index in red, NIR in green and SWIR in blue.

Adapted from the Sentinel Hub custom scripts collection (https://custom-scripts.sentinel-hub.com/,
CC BY-SA 4.0); author Monja Šebela. The index follows Nguyen et al., "A Modified Bare
Soil Index to Identify Bare Land Features during Agricultural Fallow-Period in Southeast Asia
Using Landsat 8", Land 10(3), 231 (2021).
"""

from evalscripts.base_evalscript import BaseEvalScript


class BarrenSoilEvalScript(BaseEvalScript):
    def get_script(self):
        return """
    //VERSION=3 (auto-converted from 1)

    //Author: Monja Sebela

    function evaluatePixel(s) {
        let val = 2.5 * ((s.B11 + s.B04)-(s.B08 + s.B02))/((s.B11 + s.B04)+(s.B08 + s.B02));
        return [2.5* val, s.B08, s.B11];
    }
    function setup() {
      return {
        input: [{
          bands: [
              "B02",
              "B04",
              "B08",
              "B11",
              "B12"
          ]
        }],
        output: { bands: 3 }
      }
    }
"""
