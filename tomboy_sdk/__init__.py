"""tomboy-sdk – read and write Tomboy notes."""

from importlib.metadata import PackageNotFoundError, version

from tomboy_sdk._model import Note
from tomboy_sdk._store import NoteStore

__all__ = ["Note", "NoteStore"]

try:
    __version__ = version("tomboy-sdk")
except PackageNotFoundError:
    __version__ = "0.1.0"  # fallback when running from source without install
