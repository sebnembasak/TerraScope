from evalscripts.base_evalscript import BaseEvalScript


class MSIEvalScript(BaseEvalScript):
    def get_script(self):
        return """
        // Simple Ratio 1600/820 Moisture Stress Index (abbrv. MSI)
        // General formula: 1600nm / 820nm
        // URL https://www.indexdatabase.de/db/si-single.php?sensor_id=96&rsindex_id=48

        //VERSION=3
        function setup() {
            return {
                input: ["B08", "B11"],
                output: { bands: 1, sampleType: "FLOAT32" }
            };
        }
        function evaluatePixel(sample) {
            let msi = sample.B11 / sample.B08;
            return [msi];
        }
    """


"""
The MSI is a reflectance measurement, sensitive to increases in leaf water content.

As water content in vegetation canopy leaves increases, the absorbtion at wavelengths around 1599 nm also increases.
Absorption at 819nm is used as a reference, since it’s nearly unaffected by changes in water content.
Applications of the MSI include canopy stress analysis, productivity prediction and modelling,
fire hazard analysis, and studies of ecosystem physiology. The index is inverted relative to the other water
vegetation indices; higher values indicate greater water stress and less water content.

Values description: The values of this index range from 0 to more than 3. The common range for green vegetation is 0.4 to 2.

MSI = B11 / B08
"""
