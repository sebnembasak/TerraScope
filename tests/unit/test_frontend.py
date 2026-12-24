import re
from dataclasses import fields
from pathlib import Path

import pytest

import terrascope
from terrascope.services.agricultural_analysis_service import AgriculturalStats
from terrascope.services.fire_analysis_service import FireStats
from terrascope.services.green_city_service import LandCoverStats
from terrascope.services.moisture_analysis_service import MoistureStats
from terrascope.services.ndre_analysis_service import NdreStats
from terrascope.services.ndvi_anomaly_service import ChangeStats
from terrascope.services.parcel_analysis_service import ParcelAnalysisStats
from terrascope.services.peak_ndvi_service import PeakNdviStats
from terrascope.services.plant_stress_service import PlantStressStats

ROOT = Path(terrascope.__file__).parent
SCRIPTS = ROOT / "static" / "scripts"
STYLES = ROOT / "static" / "styles"
TEMPLATES = ROOT / "templates"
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


@pytest.mark.parametrize(
    ("script", "stats_type"),
    [
        ("plant_stress.js", PlantStressStats),
        ("moisture_analysis.js", MoistureStats),
        ("ndre_analysis.js", NdreStats),
        ("ndvi_anomaly.js", ChangeStats),
        ("peak_ndvi_analysis.js", PeakNdviStats),
        ("analysis_agricultural.js", AgriculturalStats),
        ("fire_analysis.js", FireStats),
        ("green_city.js", LandCoverStats),
        ("parcel_analysis.js", ParcelAnalysisStats),
    ],
)
def test_scripts_only_read_existing_statistics(script, stats_type):
    used = set(re.findall(r"\bstats\.(\w+)", (SCRIPTS / script).read_text(encoding="utf-8")))

    assert used
    assert used <= {field.name for field in fields(stats_type)}


def _templates():
    return {path: path.read_text(encoding="utf-8") for path in TEMPLATES.rglob("*.html")}


def _stylesheets():
    return "".join(path.read_text(encoding="utf-8") for path in STYLES.glob("*.css"))


def test_styles_live_in_the_shared_stylesheets():
    allowed = ("display: none;", "display:none;", "background-color: {{ item.color }}")

    for path, source in _templates().items():
        assert "<style" not in source, path.name
        inline = [value for value in re.findall(r'style="([^"]*)"', source) if value not in allowed]
        assert inline == [], path.name


def test_every_class_is_styled():
    styled = set(re.findall(r"\.([A-Za-z][\w-]*)", _stylesheets()))
    icons = re.compile(r"fa[sbr]?$|fa-")

    for path, source in _templates().items():
        source = re.sub(r"\{[{%].*?[}%]\}", " ", source)
        used = {name for value in re.findall(r'class="([^"]*)"', source) for name in value.split()}
        unknown = {name for name in used - styled if not icons.match(name)}
        assert {name for name in unknown if not name.endswith("-")} == set(), path.name


def test_every_style_variable_is_defined():
    stylesheets = _stylesheets()
    scripts = "".join(path.read_text(encoding="utf-8") for path in SCRIPTS.glob("*.js"))
    used = set(re.findall(r"var\((--[\w-]+)", stylesheets + scripts))

    assert used <= set(re.findall(r"^\s*(--[\w-]+):", stylesheets, re.MULTILINE))
