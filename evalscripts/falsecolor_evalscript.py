"""False-colour land cover composite from B12, B09 and B07.

Adapted from the Sentinel Hub custom scripts collection (https://custom-scripts.sentinel-hub.com/,
CC BY-SA 4.0), with contributions by Monja Šebela.
"""

from evalscripts.base_evalscript import BaseEvalScript


class FalseColorEvalScript(BaseEvalScript):
    def get_script(self):
        return """
                    //VERSION=3
                    function setup() {
                        return {
                            input: ["B07", "B09", "B12"],
                            output: { bands: 3 }
                        };
                    }
                    function evaluatePixel(sample) {
                        let gain = 1.5;
                        return [
                            gain * sample.B12 * 2.5,
                            gain * sample.B07 * 1.5,
                            gain * sample.B09 * 2.5
                        ];
                    }
"""
