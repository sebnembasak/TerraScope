from __future__ import annotations

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from threading import Event

from terrascope.app import create_app
from terrascope.services.ndre_analysis_service import NdreAnalysisService


def _app(limit: int, wait: float):
    return create_app({"MAX_ANALYSES": limit, "ANALYSIS_WAIT_SECONDS": wait}, env="testing")


def test_analysis_is_refused_while_all_slots_are_taken(monkeypatch):
    started, finish = Event(), Event()
    analyze = NdreAnalysisService.analyze

    def slow(*args, **kwargs):
        started.set()
        finish.wait(10)
        return analyze(*args, **kwargs)

    monkeypatch.setattr(NdreAnalysisService, "analyze", slow)
    app = _app(limit=1, wait=0.01)

    with ThreadPoolExecutor(1) as pool:
        first = pool.submit(lambda: app.test_client().post("/ndre_analysis/sample"))
        assert started.wait(10)
        refused = app.test_client().post("/fire_analysis/sample")
        page = app.test_client().get("/fire_analysis")
        finish.set()

        assert (refused.status_code, refused.get_json()["code"]) == (503, "SERVER_BUSY")
        assert page.status_code == 200
        assert first.result().status_code == 200


def test_slot_is_free_again_after_a_failed_analysis():
    client = _app(limit=1, wait=0.01).test_client()

    assert client.post("/ndre_analysis", json={}).status_code == 400
    assert client.post("/ndre_analysis/sample").status_code == 200


def test_scikit_learn_is_not_loaded_at_start():
    code = "import sys, terrascope.app; sys.exit('sklearn' in sys.modules)"
    assert subprocess.run([sys.executable, "-c", code], check=False).returncode == 0
