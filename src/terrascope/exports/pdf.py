"""Reports as A4 PDF documents, drawn with matplotlib."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from datetime import date
from io import BytesIO

import matplotlib
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure
from matplotlib.font_manager import FontProperties, findfont, get_font
from matplotlib.image import imread
from matplotlib.patches import Rectangle

from terrascope.exports.blocks import Block, Heading, Paragraph, Picture, TableRow

# TrueType embedding keeps Turkish letters searchable and copyable.
matplotlib.rcParams["pdf.fonttype"] = 42

# Lengths are in points, 72 per inch.
_WIDTH, _HEIGHT = 595, 842
_MARGIN = 50
_CONTENT = _WIDTH - 2 * _MARGIN
_BOTTOM = 60
_GAP = 12
_BODY_SIZE = 9.5
_HEADING_SIZES = {2: 17.0, 3: 13.0, 4: 11.0, 5: 10.0}
_LINE = 1.45
_WIDE_PICTURE = 2.0
_MIN_AFTER_HEADING = 60

_TEXT, _MUTED, _ACCENT, _RULE = "#1F2937", "#6B7280", "#1B4D3E", "#D1D5DB"
_FONTS = {
    weight: FontProperties(family="DejaVu Sans", weight=weight) for weight in ("normal", "bold")
}
_ATTRIBUTION = "Copernicus Sentinel uydu verileri işlenerek hazırlanmıştır."


def _text_width(text: str, size: float, weight: str) -> float:
    font = get_font(findfont(_FONTS[weight]))
    font.set_size(size, 72)
    font.set_text(text, 0.0)
    return float(font.get_width_height()[0]) / 64


def wrap(text: str, width: float, size: float, weight: str = "normal") -> list[str]:
    """Break ``text`` into lines that fit in ``width`` points."""
    lines: list[str] = []
    line = ""
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if line and _text_width(candidate, size, weight) > width:
            lines.append(line)
            line = word
        else:
            line = candidate
    return [*lines, line] if line else lines


class _Document:
    """Places blocks from top to bottom and starts a new page when one is full."""

    def __init__(self) -> None:
        self.pages: list[Figure] = []
        self._new_page()

    def _new_page(self) -> None:
        self.pages.append(Figure(figsize=(_WIDTH / 72, _HEIGHT / 72)))
        self._y = float(_HEIGHT - _MARGIN)

    def _reserve(self, height: float) -> None:
        if self._y - height < _BOTTOM and self._y < _HEIGHT - _MARGIN:
            self._new_page()

    def _write(self, text: str, x: float, y: float, size: float, color: str, weight: str) -> None:
        self.pages[-1].text(
            x / _WIDTH,
            y / _HEIGHT,
            text,
            fontproperties=_FONTS[weight],
            fontsize=size,
            color=color,
            va="baseline",
            parse_math=False,
        )

    def _rectangle(self, x: float, y: float, width: float, height: float, color: str) -> None:
        page = self.pages[-1]
        page.add_artist(
            Rectangle(
                (x / _WIDTH, y / _HEIGHT),
                width / _WIDTH,
                height / _HEIGHT,
                transform=page.transFigure,
                facecolor=color,
                linewidth=0,
            )
        )

    def text(
        self,
        text: str,
        size: float = _BODY_SIZE,
        *,
        color: str = _TEXT,
        weight: str = "normal",
        indent: float = 0,
    ) -> None:
        for line in wrap(text, _CONTENT - indent, size, weight):
            self._reserve(size * _LINE)
            self._y -= size * _LINE
            self._write(line, _MARGIN + indent, self._y, size, color, weight)

    def space(self, height: float) -> None:
        self._y -= height

    def rule(self) -> None:
        self._rectangle(_MARGIN, self._y, _CONTENT, 0.75, _RULE)

    def heading(self, heading: Heading, following: float) -> None:
        """Write a heading on the same page as the next ``following`` points of content."""
        size = _HEADING_SIZES[heading.level]
        self._reserve(size * (_LINE + 0.6) + 4 + following)
        self.space(size * 0.6)
        self.text(heading.text, size, color=_ACCENT, weight="bold")
        self.space(4)

    def paragraph(self, paragraph: Paragraph) -> None:
        if paragraph.bullet:
            self._reserve(_BODY_SIZE * _LINE)
            y = self._y - _BODY_SIZE * _LINE
            self._write("•", _MARGIN + 2, y, _BODY_SIZE, _ACCENT, "normal")
        self.text(paragraph.text, indent=14 if paragraph.bullet else 0)
        self.space(3)

    def table_row(self, row: TableRow) -> None:
        height = _BODY_SIZE * 1.9
        self._reserve(height)
        self._y -= height
        weight = "bold" if row.header else "normal"
        column = _CONTENT / len(row.cells)
        indent = 14 if row.color else 0
        if row.color:
            self._rectangle(_MARGIN, self._y + 5, 9, 9, row.color)
        for i, cell in enumerate(row.cells):
            x = _MARGIN + i * column + (indent if i == 0 else 0)
            self._write(cell, x, self._y + 6, _BODY_SIZE, _TEXT, weight)
        self.rule()

    def pictures(self, pictures: Sequence[Picture]) -> None:
        """Place pictures side by side, sharing the width of the page."""
        images, width, height = _fit(pictures)
        self._reserve(height + _GAP)
        self._y -= height + _GAP
        for i, image in enumerate(images):
            own_height = width * image.shape[0] / image.shape[1]
            axes = self.pages[-1].add_axes(
                (
                    (_MARGIN + i * (width + _GAP)) / _WIDTH,
                    (self._y + height - own_height) / _HEIGHT,
                    width / _WIDTH,
                    own_height / _HEIGHT,
                )
            )
            axes.imshow(image, interpolation="none", aspect="auto")
            axes.set_axis_off()

    def footers(self) -> None:
        created = f"TerraScope, {date.today():%d.%m.%Y}"
        for number, page in enumerate(self.pages, start=1):
            for text, x, align in (
                (f"{created}. {_ATTRIBUTION}", _MARGIN, "left"),
                (f"{number} / {len(self.pages)}", _WIDTH - _MARGIN, "right"),
            ):
                page.text(
                    x / _WIDTH,
                    32 / _HEIGHT,
                    text,
                    fontproperties=_FONTS["normal"],
                    fontsize=7.5,
                    color=_MUTED,
                    ha=align,
                )


def _is_wide(image: np.ndarray) -> bool:
    height, width = image.shape[:2]
    return width / height > _WIDE_PICTURE


def _fit(pictures: Sequence[Picture]) -> tuple[list[np.ndarray], float, float]:
    """Return the decoded pictures of a row, the width of each and the height of the row."""
    images = [imread(BytesIO(picture.png), format="png") for picture in pictures]
    alone = len(images) == 1 and _is_wide(images[0])
    width = _CONTENT if alone else (_CONTENT - _GAP) / 2
    return images, width, max(width * image.shape[0] / image.shape[1] for image in images)


def _picture_rows(blocks: Iterable[Block]) -> Iterable[Block | list[Picture]]:
    """Group neighbouring pictures in pairs. Wide ones stay alone."""
    pending: list[Picture] = []
    for block in blocks:
        if isinstance(block, Picture):
            if _is_wide(imread(BytesIO(block.png), format="png")):
                if pending:
                    yield pending
                    pending = []
                yield [block]
                continue
            pending.append(block)
            if len(pending) == 2:
                yield pending
                pending = []
            continue
        if pending:
            yield pending
            pending = []
        yield block
    if pending:
        yield pending


def _layout(blocks: Sequence[Block], details: Sequence[str]) -> list[Figure]:
    """Draw the pages. Takes the arguments of :func:`render_pdf`."""
    title, *content = blocks
    assert isinstance(title, Heading)
    document = _Document()
    document.text(title.text, _HEADING_SIZES[2], color=_ACCENT, weight="bold")
    document.space(6)
    for line in details:
        document.text(line, color=_MUTED)
    document.space(8)
    document.rule()
    document.space(8)
    rows = list(_picture_rows(content))
    for row, following in zip(rows, [*rows[1:], None], strict=True):
        match row:
            case Heading():
                picture_height = _fit(following)[2] if isinstance(following, list) else 0
                document.heading(row, max(picture_height + _GAP, _MIN_AFTER_HEADING))
            case Paragraph():
                document.paragraph(row)
            case TableRow():
                document.table_row(row)
            case [*pictures]:
                document.pictures(pictures)
    document.footers()
    return document.pages


def render_pdf(blocks: Sequence[Block], details: Sequence[str]) -> bytes:
    """Lay out a report.

    Args:
        blocks: Content whose first heading is the title.
        details: Lines about the request, such as the area and the dates, shown below the title.
    """
    title = blocks[0]
    assert isinstance(title, Heading)
    buffer = BytesIO()
    with PdfPages(buffer, metadata={"Title": title.text, "Creator": "TerraScope"}) as pdf:
        for page in _layout(blocks, details):
            pdf.savefig(page)
    return buffer.getvalue()
