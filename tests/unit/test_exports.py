import base64
import zipfile
from io import BytesIO

import numpy as np
import pytest
import tifffile

from terrascope.analyses.charts import INDEX_SCALES, class_map, heatmap, rgb_map
from terrascope.exports.blocks import (
    Heading,
    Paragraph,
    Picture,
    TableRow,
    blocks_from_commentary,
    blocks_from_report,
)
from terrascope.exports.geotiff import geotiff, geotiff_archive
from terrascope.exports.pdf import _layout, _text_width, render_pdf, wrap

BBOX = (32.0, 37.0, 32.4, 37.2)
NAN = np.nan


def _page(content):
    with tifffile.TiffFile(BytesIO(content)) as file:
        return file.pages[0], file.pages[0].asarray(), file.geotiff_metadata


def test_measurements_keep_their_values_and_position():
    raster = np.array([[0.123456, NAN, 0.3, 0.4], [0.5, 0.6, 0.7, 0.8]])

    page, values, geo = _page(geotiff(heatmap(raster, "NDVI", INDEX_SCALES["ndvi"]), BBOX))

    np.testing.assert_array_equal(values, raster.astype(np.float32))
    assert geo["GeographicTypeGeoKey"] == 4326
    assert geo["ModelTiepoint"] == [0, 0, 0, 32.0, 37.2, 0]
    assert geo["ModelPixelScale"][:2] == pytest.approx([0.1, 0.1])
    assert page.tags[42113].value == "nan"


def test_classes_are_stored_as_bytes_with_a_missing_value():
    image = class_map(
        np.array([[0, 1], [NAN, 1]]), "Sınıflar", [("a", "#000000"), ("b", "#FFFFFF")]
    )

    page, values, _ = _page(geotiff(image, BBOX))

    assert values.dtype == np.uint8
    assert values.tolist() == [[0, 1], [255, 1]]
    assert page.tags[42113].value == "255"


@pytest.mark.parametrize("bands", [3, 4])
@pytest.mark.parametrize("bright", [1.0, np.uint8(255)])
def test_visualisations_are_stored_as_colours(bands, bright):
    _, values, _ = _page(geotiff(rgb_map(np.full((2, 5, bands), bright), "Görünüm"), BBOX))

    assert values.shape == (2, 5, bands)
    assert (values == 255).all()


def test_archive_explains_its_files():
    image = class_map(np.zeros((2, 2)), "Düşük Şiddet (%)", [("Yanmamış", "#000000")])

    with zipfile.ZipFile(BytesIO(geotiff_archive([image], BBOX))) as archive:
        assert archive.namelist() == ["1_dusuk_siddet.tif", "OKUBENI.txt"]
        text = archive.read("OKUBENI.txt").decode()

    assert "0 = Yanmamış" in text
    assert "Copernicus Sentinel" in text


def test_blocks_follow_the_order_of_the_report():
    html = """
    <h2><i class="fas"></i> Rapor</h2>
    <div><strong>Etiket</strong><p>Değer:
      <span>0.5</span> &gt; 0.2</p></div>
    <ul><li>Madde</li></ul>
    <table>
      <tr><th>Ad</th></tr>
      <tr><td><span style="background-color: #a50026"></span>Yüksek</td></tr>
    </table>
    <img src="data:image/png;base64,QUJD" alt="Harita">
    """

    assert blocks_from_report(html) == [
        Heading("Rapor", 2),
        Paragraph("Etiket"),
        Paragraph("Değer: 0.5 > 0.2"),
        Paragraph("Madde", bullet=True),
        TableRow(("Ad",), header=True),
        TableRow(("Yüksek",), color="#a50026"),
        Picture(b"ABC"),
    ]


def test_first_line_of_a_commentary_is_the_title():
    assert blocks_from_commentary("Özet\n\nSatır", ["QUJD"]) == [
        Heading("Özet", 2),
        Paragraph("Satır"),
        Picture(b"ABC"),
    ]


def test_wrapped_lines_fit_and_lose_no_words():
    text = "Bulut, bulut gölgesi ve kar olarak sınıflanan pikseller atılır. " * 5

    lines = wrap(text, 200, 9.5)

    assert " ".join(lines) == text.strip()
    assert all(_text_width(line, 9.5, "normal") <= 200 for line in lines)


def test_heading_moves_to_the_page_of_its_picture():
    tall = Picture(
        base64.b64decode(heatmap(np.zeros((9, 3)), "Harita", INDEX_SCALES["ndvi"]).figure)
    )
    filler = [Paragraph("Satır")] * 25

    pages = _layout([Heading("Başlık", 2), *filler, Heading("Harita", 4), tall], [])

    assert len(pages) == 2
    assert "Harita" in [text.get_text() for text in pages[1].texts]


def test_long_reports_continue_on_new_pages():
    title = Heading("Başlık", 2)

    assert len(_layout([title, Paragraph("Kısa")], ["Alan"])) == 1
    assert len(_layout([title, *[Paragraph("Uzun metin " * 40)] * 20], ["Alan"])) > 1
    assert render_pdf([title, Paragraph("Kısa")], ["Alan"]).startswith(b"%PDF")
