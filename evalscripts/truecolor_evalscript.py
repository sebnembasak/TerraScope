"""True colour composite (B04, B03, B02) with a constant gain."""

from evalscripts.base_evalscript import BaseEvalScript


class TrueColorEvalScript(BaseEvalScript):
    def get_script(self):
        return """
            //VERSION=3
            function setup() {
                return {
                    input: ["B02", "B03", "B04"],
                    output: { bands: 3 }
                };
            }
            function evaluatePixel(sample) {
                return [sample.B04, sample.B03, sample.B02];
            }
            """
