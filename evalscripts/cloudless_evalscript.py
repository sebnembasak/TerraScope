"""Cloud-free true-colour composite of the last 30 days with gamma and saturation boost."""

from evalscripts.base_evalscript import BaseEvalScript


class CloudlessEvalScript(BaseEvalScript):
    def get_script(self):
        return """
//VERSION=3
function setup() {
  return {
    input: ["B04", "B03", "B02", "B08", "SCL", "dataMask"],
    output: { bands: 4 },
    mosaicking: "ORBIT"
  };
}

function preProcessScenes(collections) {
  const fromTime = collections.to.getTime() - 30 * 24 * 3600 * 1000;
  collections.scenes.orbits = collections.scenes.orbits.filter(o =>
    new Date(o.dateFrom).getTime() >= fromTime
  );
  return collections;
}

function isCloud(scl) {
  return scl === 2 || scl === 3 || scl === 8 || scl === 9 || scl === 10 || scl === 11;
}

function calcNDVI(s) {
  const denom = s.B08 + s.B04;
  return denom !== 0 ? (s.B08 - s.B04) / denom : -1;
}

function scorePixel(s) {
  const ndvi = calcNDVI(s);
  const brightness = s.B04 + s.B03 + s.B02;

  if (ndvi > 0.2) {
    return ndvi * 0.8 + brightness * 0.2;
  } else if (ndvi >= 0) {
    return ndvi * 0.5 + brightness * 0.5;
  } else {
    return brightness < 1.5 ? brightness * 0.7 : -Infinity;
  }
}

const gamma = 1.3;
const satBoost = 1.1;

function applyGamma(v) {
  const c = Math.min(Math.max(v, 0), 1);
  return Math.pow(c, 1 / gamma);
}

function enhanceSaturation(r, g, b) {
  const avg = (r + g + b) / 3;
  return [
    clamp(avg + (r - avg) * satBoost),
    clamp(avg + (g - avg) * satBoost),
    clamp(avg + (b - avg) * satBoost)
  ];
}

function clamp(x) {
  return Math.min(1, Math.max(0, x));
}

function evaluatePixel(samples) {
  let bestSample = null;
  let bestScore = -Infinity;
  let fallbackSample = null;
  let fallbackScore = -Infinity;

  for (let i = 0; i < samples.length; i++) {
    const s = samples[i];
    if (s.SCL == null) continue;

    const cloud = isCloud(s.SCL);
    const score = scorePixel(s);

    if (!cloud && score > bestScore) {
      bestScore = score;
      bestSample = s;
    }

    if (score > fallbackScore) {
      fallbackScore = score;
      fallbackSample = s;
    }
  }

  const pixel = bestSample || fallbackSample;
  if (!pixel) return [0, 0, 0, 0];

  let r = applyGamma(pixel.B04);
  let g = applyGamma(pixel.B03);
  let b = applyGamma(pixel.B02);

  [r, g, b] = enhanceSaturation(r, g, b);

  return [r, g, b, pixel.dataMask];
}

    """
