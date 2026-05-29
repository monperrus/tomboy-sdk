# tomboy-sdk

Python SDK for reading and modifying [Tomboy](https://wiki.gnome.org/Apps/Tomboy) notes stored in `~/.local/share/tomboy`.

## Installation

```bash
pip install tomboy-sdk
```

Or from source:

```bash
pip install -e ".[dev]"
```

## Quick start

```python
from tomboy_sdk import NoteStore

store = NoteStore()                          # defaults to ~/.local/share/tomboy
store = NoteStore("/path/to/notes")          # or a custom directory

# List all notes
for note in store.list():
    print(note.title, note.create_date)

# Find by title
note = store.get_by_title("Shopping list")

# Find by UUID
note = store.get("6768FD6E-4719-4FB5-9D94-45345F839FA5")

# Full-text search
results = store.search("python")

# Find by tag
results = store.find_by_tag("work")
```

## Creating and modifying notes

```python
from tomboy_sdk import NoteStore

store = NoteStore()

# Create a new note
note = store.create("Meeting notes", "Discussed roadmap and Q3 goals.")

# Modify an existing note
note = store.get_by_title("Meeting notes")
note.append_text("\n\nAction items:\n- Update docs\n- Review PRs")
store.save(note)

# Replace content entirely
note.set_content_text("Completely new content.")
store.save(note)

# Set raw XML content (preserves Tomboy markup)
note.set_content_xml("<bold>Important</bold>\n\nDetails here.")
store.save(note)

# Delete a note
store.delete(note)
```

## Note object

```python
note = store.get_by_title("My Note")

note.uuid                       # str  – UUID from filename
note.title                      # str
note.content_xml                # str  – inner XML of <note-content>
note.content_text               # str  – plain text, markup stripped
note.create_date                # datetime (timezone-aware)
note.last_change_date           # datetime
note.last_metadata_change_date  # datetime
note.cursor_position            # int
note.selection_bound_position   # int
note.width, note.height         # int  – window geometry
note.x, note.y                  # int  – window position
note.open_on_startup            # bool
note.tags                       # list[str]
note.path                       # Path | None  – .note file on disk

# Create a Note without saving
from tomboy_sdk import Note
note = Note.new("Draft", "body text")
```

## Tomboy XML markup

The `content_xml` property exposes the raw inner XML of the `<note-content>` element.
Tomboy supports the following markup tags:

| Tag | Meaning |
|-----|---------|
| `<bold>` | Bold |
| `<italic>` | Italic |
| `<underline>` | Underline (used for the title line) |
| `<strikethrough>` | Strikethrough |
| `<highlight>` | Highlight |
| `<monospace>` | Monospace font |
| `<size:small>` | Small text |
| `<size:large>` | Large text |
| `<size:huge>` | Very large text |
| `<link:url>` | Hyperlink |
| `<link:internal>` | Link to another note |
| `<link:broken>` | Broken link |
| `<list>` / `<list-item dir="ltr">` | Bulleted list |
| `<datetime>` | Timestamp stamp |

## Running the tests

```bash
# Unit tests only
pytest tests/test_note.py tests/test_store.py

# Unit + integration tests (requires a Tomboy notes directory)
pytest

# With coverage
pytest --cov=tomboy_sdk --cov-report=term-missing
```

The integration tests in `test_integration.py` read from your real
`~/.local/share/tomboy` directory. The `test_modify_test_dropbox_sync` tests
briefly modify the note titled **"Test dropbox sync"** and immediately restore
it — your notes are safe.
