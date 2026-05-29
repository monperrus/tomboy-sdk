"""Integration tests against the real Tomboy notes directory.

These tests read from and (briefly) modify the actual notes on disk.
They are marked with ``@pytest.mark.integration`` and skipped automatically
when the Tomboy directory or the expected note does not exist.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from tomboy_sdk import Note, NoteStore

TOMBOY_DIR = Path.home() / ".local" / "share" / "tomboy"
TEST_NOTE_TITLE = "Test dropbox sync"


def _tomboy_available() -> bool:
    return TOMBOY_DIR.is_dir()


def _test_note_exists() -> bool:
    if not _tomboy_available():
        return False
    store = NoteStore(TOMBOY_DIR)
    return store.get_by_title(TEST_NOTE_TITLE) is not None


skip_no_tomboy = pytest.mark.skipif(
    not _tomboy_available(), reason="Tomboy notes directory not found"
)
skip_no_test_note = pytest.mark.skipif(
    not _test_note_exists(), reason=f"Note '{TEST_NOTE_TITLE}' not found"
)


@skip_no_tomboy
class TestRealStore:
    def test_list_returns_notes(self):
        store = NoteStore(TOMBOY_DIR)
        notes = store.list()
        assert len(notes) > 0
        for n in notes:
            assert isinstance(n, Note)
            assert n.title  # every note has a non-empty title
            assert n.uuid

    def test_all_notes_parse(self):
        errors = []
        for p in TOMBOY_DIR.glob("*.note"):
            try:
                Note.from_file(p)
            except Exception as exc:
                errors.append(f"{p.name}: {exc}")
        assert errors == [], "\n".join(errors)

    def test_search_returns_results(self):
        store = NoteStore(TOMBOY_DIR)
        # Search for something very likely to exist across 1000+ notes
        results = store.search("a")
        assert len(results) > 0


@skip_no_test_note
class TestModifyTestNote:
    """Read, modify, and restore the 'Test dropbox sync' note."""

    def test_read_note(self):
        store = NoteStore(TOMBOY_DIR)
        note = store.get_by_title(TEST_NOTE_TITLE)
        assert note is not None
        assert note.title == TEST_NOTE_TITLE
        assert note.uuid
        assert note.path is not None and note.path.exists()

    def test_append_and_restore(self):
        store = NoteStore(TOMBOY_DIR)
        note = store.get_by_title(TEST_NOTE_TITLE)
        assert note is not None

        original_xml = note.content_xml

        try:
            note.append_text("\n[tomboy-sdk integration test]")
            store.save(note)

            # Verify the modification was persisted
            reloaded = store.get_by_title(TEST_NOTE_TITLE)
            assert reloaded is not None
            assert "[tomboy-sdk integration test]" in reloaded.content_text
        finally:
            # Always restore the original content
            note.set_content_xml(original_xml)
            store.save(note)

        # Verify restoration
        restored = store.get_by_title(TEST_NOTE_TITLE)
        assert restored is not None
        assert "[tomboy-sdk integration test]" not in restored.content_text

    def test_set_and_restore_content(self):
        store = NoteStore(TOMBOY_DIR)
        note = store.get_by_title(TEST_NOTE_TITLE)
        assert note is not None

        original_xml = note.content_xml

        try:
            note.set_content_xml(
                f"<underline>{note.title}</underline>\n\n"
                "Modified by tomboy-sdk test."
            )
            store.save(note)

            reloaded = store.get_by_title(TEST_NOTE_TITLE)
            assert "Modified by tomboy-sdk test." in reloaded.content_text
        finally:
            note.set_content_xml(original_xml)
            store.save(note)
