"""Tests for the Note class and its XML helpers."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import datetime, timezone

import pytest

from tomboy_sdk import Note
from tomboy_sdk._model import (
    _build_initial_content,
    _extract_inner_xml,
    _format_date,
    _inner_xml_to_text,
    _parse_date,
)
from tests.conftest import (
    make_note,
)


# ── Date helpers ───────────────────────────────────────────────────────────────


class TestParseDate:
    def test_7_digit_subseconds(self):
        dt = _parse_date("2026-05-29T07:51:27.9516895+02:00")
        assert dt.year == 2026
        assert dt.month == 5
        assert dt.day == 29
        assert dt.hour == 7
        assert dt.minute == 51
        assert dt.second == 27

    def test_no_subseconds(self):
        dt = _parse_date("2024-01-01T10:00:00+00:00")
        assert dt.year == 2024

    def test_negative_offset(self):
        dt = _parse_date("2024-06-15T12:00:00.000000-05:00")
        assert dt.utcoffset().total_seconds() == -5 * 3600

    def test_z_suffix(self):
        dt = _parse_date("2024-01-01T00:00:00Z")
        assert dt.tzinfo is not None

    def test_no_offset_defaults_utc(self):
        dt = _parse_date("2024-01-01T00:00:00")
        assert dt.tzinfo is not None

    def test_single_digit_seconds(self):
        # Some older Tomboy notes have non-padded seconds
        dt = _parse_date("2010-08-17T18:42:6.681203Z")
        assert dt.second == 6

    def test_invalid_raises(self):
        with pytest.raises(ValueError):
            _parse_date("not-a-date")


class TestFormatDate:
    def test_roundtrip(self):
        dt = datetime(2024, 6, 1, 12, 0, 0, 123456, tzinfo=timezone.utc)
        s = _format_date(dt)
        assert "2024-06-01" in s
        assert "12:00:00" in s

    def test_naive_gets_utc(self):
        dt = datetime(2024, 1, 1, 0, 0, 0)
        s = _format_date(dt)
        assert "+00:00" in s or "Z" in s.upper()


# ── Content helpers ────────────────────────────────────────────────────────────


class TestExtractInnerXml:
    def test_extracts_content(self):
        xml = "<note-content version=\"0.1\"><underline>Title</underline>\n\nbody</note-content>"
        assert _extract_inner_xml(xml) == "<underline>Title</underline>\n\nbody"

    def test_returns_empty_for_no_match(self):
        assert _extract_inner_xml("<other>text</other>") == ""

    def test_multiline_content(self):
        xml = "<note-content version=\"0.1\">line1\nline2\nline3</note-content>"
        assert _extract_inner_xml(xml) == "line1\nline2\nline3"


class TestInnerXmlToText:
    def test_strips_tags(self):
        assert _inner_xml_to_text("<bold>hello</bold>") == "hello"

    def test_strips_nested_tags(self):
        assert _inner_xml_to_text("<bold><italic>hi</italic></bold>") == "hi"

    def test_unescapes_entities(self):
        assert _inner_xml_to_text("a &amp; b &lt; c") == "a & b < c"

    def test_mixed_content(self):
        text = _inner_xml_to_text("<underline>Title</underline>\n\nsome text")
        assert "Title" in text
        assert "some text" in text

    def test_link_stripped(self):
        result = _inner_xml_to_text("<link:url>https://example.com</link:url>")
        assert result == "https://example.com"
        assert "<" not in result


class TestBuildInitialContent:
    def test_contains_underline_title(self):
        xml = _build_initial_content("My Note")
        assert "<underline>My Note</underline>" in xml

    def test_contains_body(self):
        xml = _build_initial_content("Title", "body text here")
        assert "body text here" in xml

    def test_escapes_special_chars_in_title(self):
        xml = _build_initial_content("A & B")
        assert "&amp;" in xml
        assert "<underline>A &amp; B</underline>" in xml

    def test_escapes_special_chars_in_body(self):
        xml = _build_initial_content("T", "x < y")
        assert "&lt;" in xml


# ── Note.from_file ─────────────────────────────────────────────────────────────


class TestNoteFromFile:
    def test_parses_title(self, rich_note_file):
        note = Note.from_file(rich_note_file)
        assert note.title == "Rich Note"

    def test_parses_uuid_from_filename(self, rich_note_file):
        note = Note.from_file(rich_note_file)
        assert note.uuid == "rich-note"

    def test_parses_dates(self, rich_note_file):
        note = Note.from_file(rich_note_file)
        assert note.create_date.year == 2024
        assert note.last_change_date.year == 2024

    def test_parses_geometry(self, rich_note_file):
        note = Note.from_file(rich_note_file)
        assert note.width == 700
        assert note.height == 500
        assert note.x == 100
        assert note.y == 200

    def test_parses_cursor_position(self, rich_note_file):
        note = Note.from_file(rich_note_file)
        assert note.cursor_position == 5
        assert note.selection_bound_position == 5

    def test_open_on_startup_false(self, rich_note_file):
        note = Note.from_file(rich_note_file)
        assert note.open_on_startup is False

    def test_path_is_set(self, rich_note_file):
        note = Note.from_file(rich_note_file)
        assert note.path == rich_note_file

    def test_content_xml_preserved(self, rich_note_file):
        note = Note.from_file(rich_note_file)
        assert "<bold>important</bold>" in note.content_xml
        assert "<link:url>" in note.content_xml

    def test_content_text_strips_markup(self, rich_note_file):
        note = Note.from_file(rich_note_file)
        text = note.content_text
        assert "important" in text
        assert "https://example.com" in text
        assert "<bold>" not in text

    def test_parses_tags(self, tagged_note_file):
        note = Note.from_file(tagged_note_file)
        assert "work" in note.tags
        assert "system:template" in note.tags

    def test_handles_bom(self, bom_note_file):
        note = Note.from_file(bom_note_file)
        assert note.title == "Rich Note"

    def test_invalid_xml_raises(self, tmp_path):
        bad = tmp_path / "bad.note"
        bad.write_text("not xml at all", encoding="utf-8")
        with pytest.raises(ValueError, match="Invalid note XML"):
            Note.from_file(bad)

    def test_size_markup_in_content(self, rich_note_file):
        note = Note.from_file(rich_note_file)
        assert "big text" in note.content_text

    def test_list_markup_in_content(self, rich_note_file):
        note = Note.from_file(rich_note_file)
        assert "item one" in note.content_text
        assert "item two" in note.content_text


# ── Note.new ───────────────────────────────────────────────────────────────────


class TestNoteNew:
    def test_has_uuid(self):
        note = Note.new("My Note")
        assert len(note.uuid) == 36  # standard UUID4 format

    def test_title_set(self):
        note = Note.new("Hello")
        assert note.title == "Hello"

    def test_content_contains_title(self):
        note = Note.new("Hello", "world")
        assert "Hello" in note.content_text
        assert "world" in note.content_text

    def test_timestamps_are_recent(self):
        now = datetime.now(timezone.utc)
        note = Note.new("T")
        assert abs((note.create_date - now).total_seconds()) < 5

    def test_path_is_none(self):
        note = Note.new("T")
        assert note.path is None


# ── Note.to_xml ────────────────────────────────────────────────────────────────


class TestNoteToXml:
    def test_produces_valid_xml(self):
        note = make_note()
        xml = note.to_xml()
        ET.fromstring(xml)  # raises if invalid

    def test_contains_title(self):
        note = make_note(title="My Title")
        assert "<title>My Title</title>" in note.to_xml()

    def test_contains_content(self):
        note = make_note(content_xml="<bold>hi</bold>")
        assert "<bold>hi</bold>" in note.to_xml()

    def test_escapes_title_entities(self):
        note = make_note(title="A & B")
        assert "<title>A &amp; B</title>" in note.to_xml()

    def test_open_on_startup_true(self):
        note = make_note()
        note.open_on_startup = True
        assert "<open-on-startup>True</open-on-startup>" in note.to_xml()

    def test_open_on_startup_false(self):
        note = make_note()
        note.open_on_startup = False
        assert "<open-on-startup>False</open-on-startup>" in note.to_xml()

    def test_tags_block_present(self):
        note = make_note(tags=["work", "system:template"])
        xml = note.to_xml()
        assert "<tags>" in xml
        assert "<tag>work</tag>" in xml
        assert "<tag>system:template</tag>" in xml

    def test_no_tags_block_when_empty(self):
        note = make_note(tags=[])
        assert "<tags>" not in note.to_xml()

    def test_geometry_fields(self):
        note = make_note()
        note.width = 800
        note.height = 600
        note.x = 50
        note.y = 75
        xml = note.to_xml()
        assert "<width>800</width>" in xml
        assert "<height>600</height>" in xml
        assert "<x>50</x>" in xml
        assert "<y>75</y>" in xml

    def test_roundtrip(self, tmp_path):
        """to_xml -> write to disk -> from_file reproduces all public fields."""
        note = Note.new("Round-trip Test", "some body text")
        note.tags = ["example"]
        note.width = 999
        note.height = 888

        p = tmp_path / f"{note.uuid}.note"
        p.write_text(note.to_xml(), encoding="utf-8")

        loaded = Note.from_file(p)
        assert loaded.title == note.title
        assert loaded.tags == note.tags
        assert loaded.width == note.width
        assert loaded.height == note.height
        assert "some body text" in loaded.content_text


# ── Content mutation ───────────────────────────────────────────────────────────


class TestContentMutation:
    def test_set_content_xml(self):
        note = make_note()
        note.set_content_xml("<bold>new</bold>")
        assert note.content_xml == "<bold>new</bold>"

    def test_set_content_text_escapes(self):
        note = make_note()
        note.set_content_text("a < b & c")
        assert "&lt;" in note.content_xml
        assert "&amp;" in note.content_xml
        assert "a &lt; b &amp; c" == note.content_xml

    def test_set_content_text_plain_text(self):
        note = make_note()
        note.set_content_text("plain text")
        assert note.content_text == "plain text"

    def test_append_text(self):
        note = make_note(content_xml="hello")
        note.append_text(" world")
        assert "hello world" == note.content_xml

    def test_append_text_escapes(self):
        note = make_note(content_xml="start")
        note.append_text(" <tag>")
        assert "&lt;tag&gt;" in note.content_xml


# ── Equality and hashing ───────────────────────────────────────────────────────


class TestNoteEquality:
    def test_equal_same_uuid(self):
        a = make_note(uuid="same-uuid")
        b = make_note(uuid="same-uuid")
        assert a == b

    def test_not_equal_different_uuid(self):
        a = make_note(uuid="uuid-1")
        b = make_note(uuid="uuid-2")
        assert a != b

    def test_hashable(self):
        a = make_note(uuid="uuid-x")
        b = make_note(uuid="uuid-y")
        s = {a, b}
        assert len(s) == 2

    def test_not_equal_to_non_note(self):
        note = make_note()
        assert note.__eq__("not a note") is NotImplemented

    def test_repr(self):
        note = make_note(uuid="abc-123", title="My Note")
        r = repr(note)
        assert "abc-123" in r
        assert "My Note" in r
