function evaluatePixel(samples, scenes) {
  const i = latestClearIndex(samples, scenes);
  return [i < 0 ? NaN : indexValue(samples[i])];
}
