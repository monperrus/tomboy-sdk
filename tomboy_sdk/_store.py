"""NoteStore: read and write Tomboy notes from a directory."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from tomboy_sdk._model import Note

_DEFAULT_DIR = Path.home() / ".local" / "share" / "tomboy"


class NoteStore:
    """Manages Tomboy notes stored in a directory.

    By default uses ``~/.local/share/tomboy``; pass *path* to override.
    """

    def __init__(self, path: Optional[Path | str] = None) -> None:
        self.path = Path(path) if path is not None else _DEFAULT_DIR

    # ── Read ────────────────────────────────────────────────────────────────────

    def list(self) -> List[Note]:
        """Return all notes, sorted by filename."""
        return [Note.from_file(p) for p in sorted(self.path.glob("*.note"))]

    def get(self, note_uuid: str) -> Optional[Note]:
        """Find a note by UUID (case-insensitive). Returns None if not found."""
        for p in self.path.glob("*.note"):
            if p.stem.lower() == note_uuid.lower():
                return Note.from_file(p)
        return None

    def get_by_title(self, title: str) -> Optional[Note]:
        """Find a note by exact title. Returns None if not found."""
        for p in self.path.glob("*.note"):
            note = Note.from_file(p)
            if note.title == title:
                return note
        return None

    def search(self, query: str) -> List[Note]:
        """Return notes whose title or plain-text content contains *query*."""
        q = query.lower()
        return [
            note
            for note in self.list()
            if q in note.title.lower() or q in note.content_text.lower()
        ]

    def find_by_tag(self, tag: str) -> List[Note]:
        """Return notes that carry the given tag."""
        return [note for note in self.list() if tag in note.tags]

    # ── Write ───────────────────────────────────────────────────────────────────

    def create(self, title: str, body: str = "") -> Note:
        """Create a new note, save it to disk, and return it."""
        note = Note.new(title, body)
        self.save(note)
        return note

    def save(self, note: Note) -> None:
        """Write *note* to disk, updating its last-change timestamps."""
        now = datetime.now(timezone.utc)
        note.last_change_date = now
        note.last_metadata_change_date = now

        if note._path is None:
            note._path = self.path / f"{note.uuid}.note"

        note._path.write_text(note.to_xml(), encoding="utf-8")

    def delete(self, note: Note) -> None:
        """Delete a note from disk. Raises FileNotFoundError if not found."""
        p = note._path or (self.path / f"{note.uuid}.note")
        p.unlink()
        note._path = None

    # ── Dunder helpers ──────────────────────────────────────────────────────────

    def __repr__(self) -> str:
        return f"NoteStore(path={str(self.path)!r})"
