"""Content of a report as a flat list of blocks, independent of its layout.

The blocks are read from the report the page shows, so both always say the same.
"""

from __future__ import annotations

import base64
import re
from collections.abc import Iterable
from dataclasses import dataclass
from html.parser import HTMLParser

_PNG_PREFIX = "data:image/png;base64,"
_SWATCH = re.compile(r"background-color:\s*(#[0-9a-fA-F]{6})")


@dataclass(frozen=True)
class Heading:
    """Heading with its HTML level, 2 being the title of the report."""

    text: str
    level: int


@dataclass(frozen=True)
class Paragraph:
    text: str
    bullet: bool = False


@dataclass(frozen=True)
class TableRow:
    """Cells of one row and the colour that marks it in the legend of a map."""

    cells: tuple[str, ...]
    header: bool = False
    color: str | None = None


@dataclass(frozen=True)
class Picture:
    png: bytes


Block = Heading | Paragraph | TableRow | Picture


class _ReportParser(HTMLParser):
    _HEADINGS = frozenset({"h2", "h3", "h4", "h5"})
    _BLOCKS = _HEADINGS | {"p", "li", "div", "ul", "table", "tr", "td", "th", "br"}

    def __init__(self) -> None:
        super().__init__()
        self.blocks: list[Block] = []
        self._tag = "p"
        self._text: list[str] = []
        self._cells: list[str] = []
        self._header = False
        self._color: str | None = None

    def handle_data(self, data: str) -> None:
        self._text.append(data)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag in self._BLOCKS:
            self._finish_text()
            self._tag = tag
        if tag == "tr":
            self._cells, self._header, self._color = [], True, None
        elif tag == "td":
            self._header = False
        elif tag == "img":
            source = values.get("src") or ""
            if source.startswith(_PNG_PREFIX):
                png = base64.b64decode(source.removeprefix(_PNG_PREFIX))
                self.blocks.append(Picture(png))
        elif match := _SWATCH.search(values.get("style") or ""):
            self._color = match[1]

    def handle_endtag(self, tag: str) -> None:
        if tag in ("td", "th"):
            self._cells.append(self._take_text())
        elif tag == "tr":
            self.blocks.append(TableRow(tuple(self._cells), self._header, self._color))
        elif tag in self._BLOCKS:
            self._finish_text()
            self._tag = "p"

    def close(self) -> None:
        super().close()
        self._finish_text()

    def _take_text(self) -> str:
        text = " ".join("".join(self._text).split())
        self._text = []
        return text

    def _finish_text(self) -> None:
        text = self._take_text()
        if not text:
            return
        if self._tag in self._HEADINGS:
            self.blocks.append(Heading(text, int(self._tag[1])))
        else:
            self.blocks.append(Paragraph(text, bullet=self._tag == "li"))


def blocks_from_report(html: str) -> list[Block]:
    """Read the blocks of a report rendered from ``templates/reports``."""
    parser = _ReportParser()
    parser.feed(html)
    parser.close()
    return parser.blocks


def blocks_from_commentary(text: str, charts: Iterable[str]) -> list[Block]:
    """Return a commentary, whose first line is its title, followed by its charts.

    Args:
        text: Multi-line commentary.
        charts: Base64-encoded PNG images.
    """
    title, *lines = [line for line in text.splitlines() if line.strip()]
    return [
        Heading(title, 2),
        *(Paragraph(line) for line in lines),
        *(Picture(base64.b64decode(chart)) for chart in charts),
    ]
