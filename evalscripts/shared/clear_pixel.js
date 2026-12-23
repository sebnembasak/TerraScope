// Scene Classification classes treated as unusable: 0 no data, 1 saturated or defective,
// 3 cloud shadow, 8 cloud (medium probability), 9 cloud (high probability), 10 thin cirrus,
// 11 snow or ice.
const EXCLUDED_SCL = [0, 1, 3, 8, 9, 10, 11];

function isClear(sample) {
  return sample.dataMask === 1 && !EXCLUDED_SCL.includes(sample.SCL);
}

function latestClearIndex(samples, scenes) {
  let best = -1;
  let bestTime = -Infinity;
  for (let i = 0; i < samples.length; i++) {
    if (!isClear(samples[i])) continue;
    const time = Date.parse(scenes.orbits[i].dateFrom);
    if (time > bestTime) {
      best = i;
      bestTime = time;
    }
  }
  return best;
}
