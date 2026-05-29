"""Shared fixtures for the test suite."""
from datetime import datetime, timezone
from pathlib import Path

import pytest

from tomboy_sdk import Note, NoteStore

# Fixed timestamp used across unit tests
_NOW = datetime(2024, 3, 10, 14, 0, 0, tzinfo=timezone.utc)

# Minimal Tomboy XML for a note with bold + link markup
RICH_NOTE_XML = """\
<?xml version="1.0" encoding="utf-8"?>
<note version="0.3" xmlns:link="http://beatniksoftware.com/tomboy/link" xmlns:size="http://beatniksoftware.com/tomboy/size" xmlns="http://beatniksoftware.com/tomboy">
  <title>Rich Note</title>

<text xml:space="preserve"><note-content version="0.1"><underline>Rich Note</underline>

<bold>important</bold> and <link:url>https://example.com</link:url>
<size:large>big text</size:large>
<list><list-item dir="ltr">item one</list-item><list-item dir="ltr">item two</list-item></list>
</note-content></text>
  <last-change-date>2024-03-10T14:00:00.0000000+00:00</last-change-date>
  <last-metadata-change-date>2024-03-10T14:00:00.0000000+00:00</last-metadata-change-date>
  <create-date>2024-01-01T10:00:00.0000000+00:00</create-date>
  <cursor-position>5</cursor-position>
  <selection-bound-position>5</selection-bound-position>
  <width>700</width>
  <height>500</height>
  <x>100</x>
  <y>200</y>
  <open-on-startup>False</open-on-startup>
</note>"""

TAGGED_NOTE_XML = """\
<?xml version="1.0" encoding="utf-8"?>
<note version="0.3" xmlns:link="http://beatniksoftware.com/tomboy/link" xmlns:size="http://beatniksoftware.com/tomboy/size" xmlns="http://beatniksoftware.com/tomboy">
  <title>Tagged Note</title>

<text xml:space="preserve"><note-content version="0.1"><underline>Tagged Note</underline>

Some content.
</note-content></text>
  <last-change-date>2024-03-10T14:00:00.0000000+00:00</last-change-date>
  <last-metadata-change-date>2024-03-10T14:00:00.0000000+00:00</last-metadata-change-date>
  <create-date>2024-01-01T10:00:00.0000000+00:00</create-date>
  <cursor-position>1</cursor-position>
  <selection-bound-position>1</selection-bound-position>
  <width>450</width>
  <height>360</height>
  <x>0</x>
  <y>0</y>
  <open-on-startup>False</open-on-startup>
  <tags>
    <tag>work</tag>
    <tag>system:template</tag>
  </tags>
</note>"""

BOM_NOTE_XML = "﻿" + RICH_NOTE_XML  # UTF-8 BOM prefix


def make_note(
    uuid: str = "aaaabbbb-0000-0000-0000-000000000001",
    title: str = "Test Note",
    content_xml: str = "<underline>Test Note</underline>\n\nHello world",
    tags: list | None = None,
) -> Note:
    """Build a Note without writing to disk."""
    return Note(
        uuid=uuid,
        title=title,
        content_xml=content_xml,
        create_date=_NOW,
        last_change_date=_NOW,
        last_metadata_change_date=_NOW,
        tags=tags or [],
    )


@pytest.fixture
def tmp_store(tmp_path: Path) -> NoteStore:
    """A NoteStore backed by a fresh temporary directory."""
    return NoteStore(tmp_path)


@pytest.fixture
def populated_store(tmp_path: Path) -> NoteStore:
    """A NoteStore with three pre-written notes."""
    store = NoteStore(tmp_path)
    store.create("Alpha Note", "content of alpha")
    store.create("Beta Note", "content of beta")
    store.create("Gamma Note", "content of gamma")
    return store


@pytest.fixture
def rich_note_file(tmp_path: Path) -> Path:
    """A .note file containing rich markup."""
    p = tmp_path / "rich-note.note"
    p.write_text(RICH_NOTE_XML, encoding="utf-8")
    return p


@pytest.fixture
def tagged_note_file(tmp_path: Path) -> Path:
    """A .note file containing tags."""
    p = tmp_path / "tagged-note.note"
    p.write_text(TAGGED_NOTE_XML, encoding="utf-8")
    return p


@pytest.fixture
def bom_note_file(tmp_path: Path) -> Path:
    """A .note file with a UTF-8 BOM, as older Tomboy versions produce."""
    p = tmp_path / "bom-note.note"
    p.write_bytes(BOM_NOTE_XML.encode("utf-8-sig"))
    return p
