function evaluatePixel(samples, scenes) {
  const i = latestClearIndex(samples, scenes);
  if (i < 0) return [NaN, NaN, NaN, NaN, NaN, NaN];
  const s = samples[i];
  const ndvi = (s.B8A - s.B04) / (s.B8A + s.B04);
  const ndre = (s.B8A - s.B05) / (s.B8A + s.B05);
  const ndmi = (s.B8A - s.B11) / (s.B8A + s.B11);
  const ccci = ndvi > 0.1 ? ndre / ndvi : 0;
  return [ndvi, ndre, ndmi, ccci, s.B8A, s.B04];
}
