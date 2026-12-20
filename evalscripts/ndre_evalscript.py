from evalscripts.base_evalscript import BaseEvalScript


class NDREEvalScript(BaseEvalScript):
    def get_script(self):
        return """
    //VERSION=3
    function setup() {
        return {
            input: ["B05", "B8A"],
            output: { bands: 1, sampleType: "FLOAT32" }
        };
    }

    function evaluatePixel(sample) {
        var ndre = (sample.B8A - sample.B05) / (sample.B8A + sample.B05);
        return [ndre];
    }
    """


# NDRE (Normalized Difference Red Edge Index)
# Sentinel-2 verisinden türetilmiştir.
# B05 = Red Edge (705 nm), B8A = Narrow NIR (865 nm)
# Klorofil içeriği ve bitki stres düzeylerini tespit etmek için kullanılır.
# Kişisel kullanım için sadeleştirilmiş versiyondur.
# Daha sonra hibrit (ör. NDRE + NDVI karşılaştırmalı) bir hesaplama için genişletilebilir.
