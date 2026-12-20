from evalscripts.base_evalscript import BaseEvalScript


class MaxNDVIEvalScript(BaseEvalScript):
    def get_script(self):
        return """
        //VERSION=3
        function setup() {
          return {
            input: [{
              bands: ["B04", "B08"]
            }],
            output: { bands: 1, sampleType: "FLOAT32" },
            mosaicking: "ORBIT"
          }
        }

        function preProcessScenes(collections) {
            collections.scenes.orbits = collections.scenes.orbits.filter(function (orbit) {
                var orbitDateFrom = new Date(orbit.dateFrom)
                return orbitDateFrom.getTime() >= (collections.to.getTime()-3*31*24*3600*1000);
            })
            return collections
        }

        function calcNDVI(sample) {
          var denom = sample.B04 + sample.B08;
          return ((denom != 0) ? (sample.B08 - sample.B04) / denom : 0.0);
        }

        function evaluatePixel(samples) {
          var max = -1;
          for (var i = 0; i < samples.length; i++) {
            var ndvi = calcNDVI(samples[i]);
            max = ndvi > max ? ndvi : max;
          }
          return [max];
        }
"""


"""
The script evaluates the NDVI for each scene of the past month and returns the highest NDVI value for every pixel.
In short, it returns the highest NDVI values of the past month for every pixel.
The script runs on-the-fly, since it doesn’t require preprocessing. It can be used as a cloud free
background or an input for further analysis, such as change detection and classification.
Note that multi-temporal processing needs to be enabled for this script to run.

https://custom-scripts.sentinel-hub.com/sentinel-2/max_ndvi/
"""
