from evalscripts.base_evalscript import BaseEvalScript


class BAIEvalScript(BaseEvalScript):
    def get_script(self):
        return """
    //VERSION=3
    function setup() {
        return {
            input: ["B04", "B08", "B11", "B12"],
            output: { bands: 1, sampleType: "FLOAT32" }
        };
    }

    function evaluatePixel(sample) {
        var bai = (sample.B08 - sample.B12) / (sample.B08 + sample.B12);
        return [bai];
    }
    """


# Burned area index
# Kisisel kullanim icin ozellestirildi. Direkt almadim. Basite indirgedim. Daha sonra hibrit bir hesaplama yapacagim
