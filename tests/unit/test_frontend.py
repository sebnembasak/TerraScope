import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "static" / "scripts"
UNSAFE_SINKS = re.compile(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|\beval\(")


def _imports(script):
    return re.findall(r"from '\./([\w.]+)'", script.read_text(encoding="utf-8"))


def test_only_server_reports_are_inserted_as_html():
    sinks = [
        (script.name, line.strip())
        for script in sorted(SCRIPTS.glob("*.js"))
        for line in script.read_text(encoding="utf-8").splitlines()
        if UNSAFE_SINKS.search(line)
    ]

    assert sinks == [("results.js", "container.innerHTML = html;")]


@pytest.mark.parametrize("script", sorted(SCRIPTS.glob("*.js")), ids=lambda path: path.name)
def test_imported_modules_exist(script):
    assert all((SCRIPTS / name).is_file() for name in _imports(script))


def test_every_script_is_used():
    pages = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "templates").glob("*.html"))
    loaded = set(re.findall(r'type="module" src=.*?scripts/([\w.]+)', pages))
    pending = list(loaded)
    while pending:
        new = set(_imports(SCRIPTS / pending.pop())) - loaded
        loaded |= new
        pending += new

    assert loaded == {script.name for script in SCRIPTS.glob("*.js")}


def test_cdn_files_have_integrity_hashes():
    source = (SCRIPTS / "map.js").read_text(encoding="utf-8")

    assert source.count("${CDN}/") == source.count("integrity: 'sha512-") == 4
