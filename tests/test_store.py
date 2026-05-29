"""Tests for NoteStore."""
from __future__ import annotations


import pytest

from tomboy_sdk import Note, NoteStore
from tests.conftest import TAGGED_NOTE_XML


# ── list ───────────────────────────────────────────────────────────────────────


class TestList:
    def test_empty_store(self, tmp_store):
        assert tmp_store.list() == []

    def test_returns_all_notes(self, populated_store):
        notes = populated_store.list()
        assert len(notes) == 3

    def test_returns_note_objects(self, populated_store):
        for note in populated_store.list():
            assert isinstance(note, Note)

    def test_non_note_files_ignored(self, tmp_path):
        (tmp_path / "readme.txt").write_text("hello")
        (tmp_path / "note.bak").write_text("backup")
        store = NoteStore(tmp_path)
        assert store.list() == []


# ── get ────────────────────────────────────────────────────────────────────────


class TestGet:
    def test_get_existing(self, tmp_store):
        note = tmp_store.create("Find Me")
        found = tmp_store.get(note.uuid)
        assert found is not None
        assert found.title == "Find Me"

    def test_get_case_insensitive(self, tmp_store):
        note = tmp_store.create("Case Test")
        found = tmp_store.get(note.uuid.upper())
        assert found is not None

    def test_get_missing_returns_none(self, tmp_store):
        assert tmp_store.get("00000000-0000-0000-0000-000000000000") is None


# ── get_by_title ───────────────────────────────────────────────────────────────


class TestGetByTitle:
    def test_finds_note(self, populated_store):
        note = populated_store.get_by_title("Alpha Note")
        assert note is not None
        assert note.title == "Alpha Note"

    def test_returns_none_for_missing(self, populated_store):
        assert populated_store.get_by_title("Nonexistent") is None

    def test_exact_match_required(self, populated_store):
        assert populated_store.get_by_title("alpha note") is None  # case-sensitive

    def test_unicode_title(self, tmp_store):
        tmp_store.create("Réunion de l'équipe")
        note = tmp_store.get_by_title("Réunion de l'équipe")
        assert note is not None


# ── search ─────────────────────────────────────────────────────────────────────


class TestSearch:
    def test_finds_by_title_substring(self, populated_store):
        results = populated_store.search("Alpha")
        assert len(results) == 1
        assert results[0].title == "Alpha Note"

    def test_case_insensitive(self, populated_store):
        results = populated_store.search("ALPHA")
        assert len(results) == 1

    def test_finds_by_content(self, populated_store):
        results = populated_store.search("content of beta")
        assert len(results) == 1
        assert results[0].title == "Beta Note"

    def test_no_match_returns_empty(self, populated_store):
        assert populated_store.search("zzznomatch") == []

    def test_multiple_matches(self, populated_store):
        results = populated_store.search("Note")
        assert len(results) == 3


# ── find_by_tag ────────────────────────────────────────────────────────────────


class TestFindByTag:
    def test_finds_tagged_note(self, tmp_path):
        p = tmp_path / "tagged.note"
        p.write_text(TAGGED_NOTE_XML, encoding="utf-8")
        store = NoteStore(tmp_path)
        results = store.find_by_tag("work")
        assert len(results) == 1
        assert results[0].title == "Tagged Note"

    def test_no_match(self, tmp_store):
        tmp_store.create("Untagged")
        assert tmp_store.find_by_tag("nonexistent-tag") == []


# ── create ─────────────────────────────────────────────────────────────────────


class TestCreate:
    def test_creates_file_on_disk(self, tmp_store):
        note = tmp_store.create("New Note")
        assert note.path is not None
        assert note.path.exists()

    def test_file_is_valid_xml(self, tmp_store):
        import xml.etree.ElementTree as ET

        note = tmp_store.create("Valid XML Note")
        ET.parse(note.path)

    def test_title_in_file(self, tmp_store):
        note = tmp_store.create("Titled Note")
        assert "Titled Note" in note.path.read_text()

    def test_body_in_content(self, tmp_store):
        note = tmp_store.create("T", "my body text")
        assert "my body text" in note.content_text

    def test_path_inside_store_dir(self, tmp_store):
        note = tmp_store.create("Location Test")
        assert note.path.parent == tmp_store.path

    def test_listable_after_create(self, tmp_store):
        tmp_store.create("Should Appear")
        notes = tmp_store.list()
        titles = [n.title for n in notes]
        assert "Should Appear" in titles


# ── save ───────────────────────────────────────────────────────────────────────


class TestSave:
    def test_saves_new_note(self, tmp_store):
        note = Note.new("Unsaved Note")
        tmp_store.save(note)
        assert note.path is not None
        assert note.path.exists()

    def test_updates_timestamp(self, tmp_store):
        note = tmp_store.create("Timestamp Test")
        old_ts = note.last_change_date
        note.append_text(" updated")
        tmp_store.save(note)
        assert note.last_change_date >= old_ts

    def test_persists_content_change(self, tmp_store):
        note = tmp_store.create("Content Test", "original")
        note.set_content_text("completely new content")
        tmp_store.save(note)

        reloaded = tmp_store.get_by_title("Content Test")
        assert "completely new content" in reloaded.content_text

    def test_persists_title_change(self, tmp_store):
        note = tmp_store.create("Old Title")
        note.title = "New Title"
        tmp_store.save(note)

        assert tmp_store.get_by_title("New Title") is not None

    def test_persists_tags(self, tmp_store):
        note = tmp_store.create("Tag Test")
        note.tags = ["python", "sdk"]
        tmp_store.save(note)

        reloaded = tmp_store.get_by_title("Tag Test")
        assert "python" in reloaded.tags
        assert "sdk" in reloaded.tags

    def test_persists_geometry(self, tmp_store):
        note = tmp_store.create("Geo Test")
        note.width = 1024
        note.height = 768
        tmp_store.save(note)

        reloaded = tmp_store.get_by_title("Geo Test")
        assert reloaded.width == 1024
        assert reloaded.height == 768

    def test_open_on_startup_persisted(self, tmp_store):
        note = tmp_store.create("Startup Test")
        note.open_on_startup = True
        tmp_store.save(note)

        reloaded = tmp_store.get_by_title("Startup Test")
        assert reloaded.open_on_startup is True

    def test_unicode_content_persisted(self, tmp_store):
        note = tmp_store.create("Unicode Test")
        note.set_content_text("日本語テスト\nÉléphant\nΑλφα")
        tmp_store.save(note)

        reloaded = tmp_store.get_by_title("Unicode Test")
        assert "日本語テスト" in reloaded.content_text
        assert "Éléphant" in reloaded.content_text


# ── delete ─────────────────────────────────────────────────────────────────────


class TestDelete:
    def test_removes_file(self, tmp_store):
        note = tmp_store.create("To Delete")
        p = note.path
        tmp_store.delete(note)
        assert not p.exists()

    def test_clears_path(self, tmp_store):
        note = tmp_store.create("Clear Path")
        tmp_store.delete(note)
        assert note.path is None

    def test_no_longer_listed(self, tmp_store):
        note = tmp_store.create("Gone")
        tmp_store.delete(note)
        titles = [n.title for n in tmp_store.list()]
        assert "Gone" not in titles

    def test_delete_missing_raises(self, tmp_store):
        note = Note.new("Never Saved")
        note._path = tmp_store.path / "nonexistent.note"
        with pytest.raises(FileNotFoundError):
            tmp_store.delete(note)


# ── repr ───────────────────────────────────────────────────────────────────────


class TestStoreRepr:
    def test_repr_contains_path(self, tmp_store):
        assert str(tmp_store.path) in repr(tmp_store)
