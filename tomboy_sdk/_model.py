"""Note model and XML helpers."""
from __future__ import annotations

import re
import uuid as _uuid_mod
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional
from xml.sax.saxutils import escape as xml_escape, unescape as xml_unescape

# ── Namespaces ─────────────────────────────────────────────────────────────────

TOMBOY_NS = "http://beatniksoftware.com/tomboy"
LINK_NS = "http://beatniksoftware.com/tomboy/link"
SIZE_NS = "http://beatniksoftware.com/tomboy/size"

ET.register_namespace("", TOMBOY_NS)
ET.register_namespace("link", LINK_NS)
ET.register_namespace("size", SIZE_NS)

_T = f"{{{TOMBOY_NS}}}"

# ── Date helpers ───────────────────────────────────────────────────────────────

# Matches Tomboy's ISO 8601 dates; seconds may be 1 or 2 digits in old notes,
# sub-seconds may be up to 7 digits.
_DATE_RE = re.compile(
    r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{1,2})(\.\d+)?([+-]\d{2}:\d{2}|Z)?"
)


def _parse_date(s: str) -> datetime:
    """Parse a Tomboy ISO 8601 date string (handles 7-digit sub-second precision
    and single-digit seconds found in older notes)."""
    m = _DATE_RE.fullmatch(s.strip())
    if not m:
        raise ValueError(f"Unrecognised date: {s!r}")
    base, frac, tz = m.groups()
    # Zero-pad single-digit seconds (e.g. "T18:42:6" -> "T18:42:06")
    if len(base) == 18:  # YYYY-MM-DDTHH:MM:S
        base = base[:-1] + "0" + base[-1]
    if frac:
        frac = frac[:7]  # clamp to 6 decimal places for fromisoformat
    if not tz or tz == "Z":
        tz = "+00:00"
    return datetime.fromisoformat(base + (frac or "") + tz)


def _format_date(dt: datetime) -> str:
    """Format datetime as Tomboy-compatible ISO 8601 string."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


# ── Content helpers ────────────────────────────────────────────────────────────

_CONTENT_RE = re.compile(
    r"<note-content[^>]*>(.*?)</note-content>", re.DOTALL
)


def _extract_inner_xml(raw: str) -> str:
    """Extract the inner XML of the <note-content> element."""
    m = _CONTENT_RE.search(raw)
    return m.group(1) if m else ""


def _inner_xml_to_text(inner_xml: str) -> str:
    """Strip all XML markup tags from inner XML, returning plain text."""
    text = re.sub(r"<[^>]+>", "", inner_xml)
    return xml_unescape(text)


def _build_initial_content(title: str, body: str = "") -> str:
    """Build inner XML for a new note following Tomboy's title convention."""
    return f"<underline>{xml_escape(title)}</underline>\n\n{xml_escape(body)}"


# ── Serialisation template ─────────────────────────────────────────────────────

_NOTE_TEMPLATE = (
    '<?xml version="1.0" encoding="utf-8"?>\n'
    "<note version=\"0.3\""
    ' xmlns:link="http://beatniksoftware.com/tomboy/link"'
    ' xmlns:size="http://beatniksoftware.com/tomboy/size"'
    ' xmlns="http://beatniksoftware.com/tomboy">\n'
    "  <title>{title}</title>\n"
    "  \n"
    "<text xml:space=\"preserve\"><note-content version=\"0.1\">"
    "{content}</note-content></text>\n"
    "  <last-change-date>{last_change_date}</last-change-date>\n"
    "  <last-metadata-change-date>{last_metadata_change_date}"
    "</last-metadata-change-date>\n"
    "  <create-date>{create_date}</create-date>\n"
    "  <cursor-position>{cursor_position}</cursor-position>\n"
    "  <selection-bound-position>{selection_bound_position}"
    "</selection-bound-position>\n"
    "  <width>{width}</width>\n"
    "  <height>{height}</height>\n"
    "  <x>{x}</x>\n"
    "  <y>{y}</y>\n"
    "  <open-on-startup>{open_on_startup}</open-on-startup>\n"
    "{tags_xml}</note>"
)


# ── Note class ─────────────────────────────────────────────────────────────────


class Note:
    """Represents a single Tomboy note."""

    def __init__(
        self,
        uuid: str,
        title: str,
        content_xml: str,
        create_date: datetime,
        last_change_date: datetime,
        last_metadata_change_date: datetime,
        cursor_position: int = 0,
        selection_bound_position: int = 0,
        width: int = 450,
        height: int = 360,
        x: int = 0,
        y: int = 0,
        open_on_startup: bool = False,
        tags: Optional[List[str]] = None,
        path: Optional[Path] = None,
    ) -> None:
        self.uuid = uuid
        self.title = title
        self._content_xml = content_xml
        self.create_date = create_date
        self.last_change_date = last_change_date
        self.last_metadata_change_date = last_metadata_change_date
        self.cursor_position = cursor_position
        self.selection_bound_position = selection_bound_position
        self.width = width
        self.height = height
        self.x = x
        self.y = y
        self.open_on_startup = open_on_startup
        self.tags: List[str] = tags if tags is not None else []
        self._path = path

    # ── Properties ─────────────────────────────────────────────────────────────

    @property
    def content_xml(self) -> str:
        """Inner XML of the <note-content> element (preserves markup)."""
        return self._content_xml

    @property
    def content_text(self) -> str:
        """Plain text of the note with all XML markup stripped."""
        return _inner_xml_to_text(self._content_xml)

    @property
    def path(self) -> Optional[Path]:
        """Path to the .note file on disk, or None if unsaved."""
        return self._path

    # ── Content mutation ────────────────────────────────────────────────────────

    def set_content_xml(self, xml: str) -> None:
        """Replace note content with the given raw inner XML."""
        self._content_xml = xml

    def set_content_text(self, text: str) -> None:
        """Replace note content with plain text (XML-escaped automatically)."""
        self._content_xml = xml_escape(text)

    def append_text(self, text: str) -> None:
        """Append plain text to the end of the note content."""
        self._content_xml += xml_escape(text)

    # ── Serialisation ───────────────────────────────────────────────────────────

    def to_xml(self) -> str:
        """Serialise the note to Tomboy XML format."""
        tags_xml = ""
        if self.tags:
            items = "".join(
                f"    <tag>{xml_escape(t)}</tag>\n" for t in self.tags
            )
            tags_xml = f"  <tags>\n{items}  </tags>\n"

        return _NOTE_TEMPLATE.format(
            title=xml_escape(self.title),
            content=self._content_xml,
            last_change_date=_format_date(self.last_change_date),
            last_metadata_change_date=_format_date(self.last_metadata_change_date),
            create_date=_format_date(self.create_date),
            cursor_position=self.cursor_position,
            selection_bound_position=self.selection_bound_position,
            width=self.width,
            height=self.height,
            x=self.x,
            y=self.y,
            open_on_startup="True" if self.open_on_startup else "False",
            tags_xml=tags_xml,
        )

    # ── Factories ───────────────────────────────────────────────────────────────

    @classmethod
    def from_file(cls, path: Path) -> "Note":
        """Parse a .note file and return a Note instance."""
        raw = path.read_text(encoding="utf-8-sig")  # strips optional BOM

        try:
            tree = ET.fromstring(raw)
        except ET.ParseError as exc:
            raise ValueError(f"Invalid note XML in {path}: {exc}") from exc

        def text(tag: str) -> str:
            el = tree.find(f"{_T}{tag}")
            return el.text.strip() if el is not None and el.text else ""

        def integer(tag: str, default: int = 0) -> int:
            s = text(tag)
            try:
                return int(s)
            except ValueError:
                return default

        def boolean(tag: str) -> bool:
            return text(tag).lower() == "true"

        def date(tag: str) -> Optional[datetime]:
            s = text(tag)
            return _parse_date(s) if s else None

        tags: List[str] = []
        tags_el = tree.find(f"{_T}tags")
        if tags_el is not None:
            tags = [
                el.text.strip()
                for el in tags_el.findall(f"{_T}tag")
                if el.text
            ]

        now = datetime.now(timezone.utc)
        return cls(
            uuid=path.stem,
            title=text("title"),
            content_xml=_extract_inner_xml(raw),
            create_date=date("create-date") or now,
            last_change_date=date("last-change-date") or now,
            last_metadata_change_date=date("last-metadata-change-date") or now,
            cursor_position=integer("cursor-position"),
            selection_bound_position=integer("selection-bound-position"),
            width=integer("width", 450),
            height=integer("height", 360),
            x=integer("x"),
            y=integer("y"),
            open_on_startup=boolean("open-on-startup"),
            tags=tags,
            path=path,
        )

    @classmethod
    def new(cls, title: str, body: str = "") -> "Note":
        """Create a new Note with a fresh UUID and current timestamps."""
        now = datetime.now(timezone.utc)
        return cls(
            uuid=str(_uuid_mod.uuid4()),
            title=title,
            content_xml=_build_initial_content(title, body),
            create_date=now,
            last_change_date=now,
            last_metadata_change_date=now,
        )

    # ── Dunder helpers ──────────────────────────────────────────────────────────

    def __repr__(self) -> str:
        return f"Note(uuid={self.uuid!r}, title={self.title!r})"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Note):
            return NotImplemented
        return self.uuid == other.uuid

    def __hash__(self) -> int:
        return hash(self.uuid)
