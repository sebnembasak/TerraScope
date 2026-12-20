from evalscripts.base_evalscript import BaseEvalScript


# Simplistic true color image from red, green and blue bands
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


"""
The true color product maps Sentinel-2 band values B04, B03, and B02 which roughly
correspond to red, green, and blue part of the spectrum, respectively, to R, G, and B components of the image shown.
For the default script here, we apply simple gain correction, multiplying the pixel values of each image
band with a single constant value. This is the gain parameter which can be adjusted in the script window.

References
Sovdat, Blaž, Miha Kadunc, Matej Batič, and Grega Milčinski. “Natural color representation of Sentinel-2 data.” Remote sensing of environment 225 (2019): 392-402. Full Text
Wikipedia, True color. Accessed October 10th 2017.
"""
