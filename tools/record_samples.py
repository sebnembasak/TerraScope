"""Record the rasters behind the example analyses with the credentials from ``.env``.

Usage: ``python tools/record_samples.py [analysis ...]``; without arguments, all of them.
"""

from __future__ import annotations

import sys

from terrascope.app import create_app
from terrascope.core.recorded_imagery import ImageryRecorder
from terrascope.core.sentinel_client import SentinelClient
from terrascope.samples import SAMPLE_REQUESTS, recording_path


def main(names: list[str]) -> None:
    for name in names or SAMPLE_REQUESTS:
        recorder = ImageryRecorder(SentinelClient.from_env())
        client = create_app(env="testing", imagery=recorder).test_client()
        response = client.post(f"/{name}", json=SAMPLE_REQUESTS[name])
        if response.status_code != 200:
            raise SystemExit(f"{name}: {response.get_json()}")
        path = recording_path(name)
        recorder.save(path)
        print(f"{name}: {path.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main(sys.argv[1:])
