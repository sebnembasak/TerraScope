import os
import time
from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace

import numpy as np
import pytest
from sentinelhub import SHConfig

from terrascope.core import sentinel_client
from terrascope.core.imagery import IndexQuery
from terrascope.core.raster_cache import RasterCache, cache_key
from terrascope.core.sentinel_client import SentinelClient, output_size
from terrascope.core.unit_budget import UnitBudget, estimate_units
from terrascope.evalscripts.registry import get_evalscript
from terrascope.utils.errors import ConfigurationError, QuotaExceededError

SETTLED = date(2024, 6, 30)
BBOX = [32.45, 37.85, 32.4614, 37.859]
DAY = 24 * 3600


@pytest.fixture
def cache(tmp_path):
    return RasterCache(tmp_path, max_bytes=10_000_000)


def _age(tmp_path, key, *, seconds):
    then = time.time() - seconds
    os.utime(tmp_path / f"{key}.npy", (then, then))


def test_roundtrip_preserves_values_and_dtype(cache):
    raster = np.array([[0.1, np.nan]], dtype=np.float32)
    cache.put("k", raster)

    result = cache.get("k", SETTLED)

    assert result.dtype == np.float32
    np.testing.assert_array_equal(result, raster)


def test_key_ignores_order_but_not_content():
    assert cache_key({"a": 1, "b": 2}) == cache_key({"b": 2, "a": 1})
    assert cache_key({"a": 1}) != cache_key({"a": 2})


def test_settled_window_does_not_expire(cache, tmp_path):
    cache.put("k", np.ones(1))
    _age(tmp_path, "k", seconds=100 * DAY)

    assert cache.get("k", SETTLED) is not None


def test_recent_window_expires_after_hours(cache, tmp_path):
    today = datetime.now(UTC).date()
    cache.put("k", np.ones(1))
    assert cache.get("k", today) is not None

    _age(tmp_path, "k", seconds=7 * 3600)
    assert cache.get("k", today) is None


def test_raster_written_before_its_window_settled_is_not_kept_forever(cache, tmp_path):
    cache.put("k", np.ones(1))
    _age(tmp_path, "k", seconds=60 * DAY)

    assert cache.get("k", datetime.now(UTC).date() - timedelta(days=61)) is None


def test_least_recently_read_entry_is_evicted(tmp_path):
    raster = np.zeros(1000, dtype=np.uint8)
    cache = RasterCache(tmp_path, max_bytes=2_500)
    for key, age in (("a", 300), ("b", 200)):
        cache.put(key, raster)
        _age(tmp_path, key, seconds=age)
    cache.get("a", SETTLED)
    cache.put("c", raster)

    assert {p.stem for p in tmp_path.iterdir()} == {"a", "c"}


def test_corrupt_entry_is_a_miss(cache, tmp_path):
    (tmp_path / "k.npy").write_bytes(b"broken")

    assert cache.get("k", SETTLED) is None


def test_unwritable_directory_does_not_raise(tmp_path):
    blocker = tmp_path / "file"
    blocker.touch()

    RasterCache(blocker / "cache", max_bytes=1000).put("k", np.ones(1))


def test_limit_is_read_from_environment(monkeypatch):
    monkeypatch.setenv("TERRASCOPE_CACHE_MAX_MB", "0")
    assert RasterCache.from_env() is None

    monkeypatch.setenv("TERRASCOPE_CACHE_MAX_MB", "")
    assert RasterCache.from_env() is not None

    monkeypatch.setenv("TERRASCOPE_CACHE_MAX_MB", "-5")
    with pytest.raises(ConfigurationError):
        RasterCache.from_env()


@pytest.fixture
def batches(monkeypatch):
    """Start dates of every batch that a client downloads."""
    batches = []

    class FakeDownloadClient:
        def __init__(self, session, config):
            pass

        def download(self, downloads, max_threads):
            batches.append([d.post_values["start"] for d in downloads])
            return [np.array([[float(d.post_values["start"][-1]) / 10]]) for d in downloads]

    def fake_request(self, area, start, end, evalscript):
        payload = {"start": str(start), "end": str(end), "script": evalscript}
        return SimpleNamespace(
            download_list=[SimpleNamespace(url="https://sh", post_values=payload)]
        )

    monkeypatch.setattr(sentinel_client, "SentinelHubDownloadClient", FakeDownloadClient)
    monkeypatch.setattr(SentinelClient, "_request", fake_request)
    monkeypatch.setattr(SentinelClient, "_authenticate", lambda self: None)
    return batches


def test_client_downloads_only_missing_rasters_in_query_order(batches, cache):
    first, second, third = (IndexQuery(date(2024, 6, d), SETTLED, "ndvi") for d in (1, 2, 3))

    client = SentinelClient(SHConfig(use_defaults=True), cache)
    client.fetch_indices(BBOX, [second])
    result = client.fetch_indices(BBOX, [first, second, third])

    assert batches == [["2024-06-02"], ["2024-06-01", "2024-06-03"]]
    assert [r.item() for r in result] == pytest.approx([0.1, 0.2, 0.3])


def test_cached_rasters_do_not_use_the_daily_budget(batches, cache):
    first, second = (IndexQuery(date(2024, 6, d), SETTLED, "ndvi") for d in (1, 2))
    cost = estimate_units(get_evalscript("ndvi"), output_size(BBOX), first.start, first.end)
    client = SentinelClient(SHConfig(use_defaults=True), cache, UnitBudget(cost))

    client.fetch_indices(BBOX, [first])
    client.fetch_indices(BBOX, [first])
    with pytest.raises(QuotaExceededError):
        client.fetch_indices(BBOX, [second])

    assert batches == [["2024-06-01"]]
