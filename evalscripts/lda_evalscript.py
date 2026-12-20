from evalscripts.base_evalscript import BaseEvalScript


class LDAEvalScript(BaseEvalScript):
    def get_script(self):
        return """
return [Math.abs( 0.4809 * ((((B02 * 2.5) - 0.3329) * -9.4425) + (((B03 * 2.5) - 0.3182) * 2.1846) + (((B04 * 2.5) - 0.3380) * 2.5333) + (((B11 * 2.5) - 0.5644) * 9.9256) + (((B12 * 2.5) - 0.4216) * -13.6911)) + -0.4766),
        Math.abs( 0.3275 * ((((B02 * 2.5) - 0.2844) * 13.3644) + (((B03 * 2.5) - 0.2736) * -6.6588) + (((B04 * 2.5) - 0.2750) * -1.1994) + (((B08 * 2.5) - 0.5972) * -0.2090) + (((B8A * 2.5) - 0.6648) * 5.1630) + (((B11 * 2.5) - 0.5651) * -7.2183)) + 0.0463),
        Math.abs( 0.2361 * ((((B03 * 2.5) - 0.2429) * 21.8759) + (((B04 * 2.5) - 0.2321) * -6.0679) + (((B08 * 2.5) - 0.4371) * -3.0608) + (((B11 * 2.5) - 0.4146) * -4.4420)) + 0.2061)];
"""


"""
Land Use Visualization
We have used LDA to create a visualization where each image channel (red, green and blue) codes the maximum information
to identify respectively urban, crop and water related classes. Input class labels where taken from Spanish SIOSE
land use classification. We have thus created three different transformations using LDA, one per component.
Finally, as we have used a multiclass classifier for each type of data (for instance, urban data is separated
into non urban, urban, industrial…), we transform the new axis obtained in order to translate the center of non-urban
(resp. non-vegetation and non-water) classes to 0, and get the absolute value to recover any of the urban
(resp. vegetation, water) classes that might have passed to the negative axis.

In general, the colors for each zone are:
Urban areas: pink, orange.
Industrial: brigth purple.
Crops: purple and bright green tones.
Forests: dark greens.
No vegetation: yellow and pink.
Water: blue.
Snow: white.

Thanks to 'Marta Elvira, Roberto Calvo, Javier Becerra' for their contributions

References
[1] Scikit-learn, Linear Discriminant Analysis (LDA).
[2] GitHub repository, Collection of custom scripts: https://github.com/sentinel-hub/custom-scripts
[3] List of spectral indexes for Sentinel and Landsat.
[4] Borras, J. & Delegido, Jes˙s & Pezzola, Alejandro & Pereira, M. & Morassi, G. & Camps-Valls, Gustau. (2017). Clasificación de usos del suelo a partir de imágenes Sentinel-2. Revista de Teledeteccion.
[5] Pirotti, Francesco & Sunar, Filiz & Piragnolo, M.. (2016). BENCHMARK OF MACHINE LEARNING METHODS FOR CLASSIFICATION OF A SENTINEL-2 IMAGE. ISPRS - International Archives of the Photogrammetry, Remote Sensing and Spatial Information Sciences.
[6] Anaya Isaza, Andres & Peluffo, Diego & Alvarado PÈrez, Juan & Rios, Jorge & Castro Silva, Juan Antonio & Rosero, Paul & PeÒa, Diego & Salazar Castro, Jose & Umaquinga, Ana. (2016). Estudio comparativo de mÈtodos espectrales para reducciÛn de la dimensionalidad: LDA versus PCA.
[7] GitHub repository: https://github.com/PANOimagen/eobrowser-land-use-visualization
"""
