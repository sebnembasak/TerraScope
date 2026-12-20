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

    """
    Short wave infrared (SWIR) measurements can help scientists estimate how much water is present in
    plants and soil, as water absorbs SWIR wavelengths. Short wave infrared bands
    (a band is a region of the electromagnetic spectrum; a satellite sensor can image Earth in different bands)
    are also useful for distinguishing between cloud types (water clouds versus ice clouds), snow and ice,
    all of which appear white in visible light. In this composite vegetation appears in shades of green,
    soils and built-up areas are in various shades of brown, and water appears black.
    Newly burned land reflects strongly in SWIR bands, making them valuable for mapping fire damages.
    Each rock type reflects shortwave infrared light differently, making it possible to
    map out geology by comparing reflected SWIR light.

    The composite:
    For Sentinel-2: B12, B8A, B04

    For Landsat 7 ETM+: B07, B05, B03
    For Landsat 4-5 TM: B07, B05, B03
    For Landsat 8: B07, B06, B04
    For MODIS: B07, B06, B01

    References
    https://custom-scripts.sentinel-hub.com/sentinel-2/l2a_optimized/
    """
