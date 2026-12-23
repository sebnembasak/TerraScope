function evaluatePixel(samples) {
  let best = NaN;
  for (const sample of samples) {
    if (!isClear(sample)) continue;
    const value = indexValue(sample);
    if (Number.isFinite(value) && (Number.isNaN(best) || value > best)) best = value;
  }
  return [best];
}
