# Changelog

## 0.1.0 — 2026-05-29

Initial release.

- `Note` class: parse, create, modify, and serialise Tomboy `.note` files
- `NoteStore` class: list, search, create, save, and delete notes in a directory
- Handles all Tomboy XML markup tags (bold, italic, underline, strikethrough,
  highlight, monospace, size variants, link:url, link:internal, lists, datetime)
- Robust date parser handling 7-digit sub-second precision and older single-digit seconds
- UTF-8 BOM-safe reading
- Zero runtime dependencies; requires Python 3.11+
