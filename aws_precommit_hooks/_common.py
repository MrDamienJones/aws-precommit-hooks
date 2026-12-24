"""Helpers shared by the hooks: reading the repo allowlist and reading files to scan."""

import codecs
from pathlib import Path
from typing import Optional

ALLOWLIST_FILENAME = ".precommit-hooks-allowlist.txt"

# UTF-32 comes first: its little-endian mark starts with the UTF-16 one.
_BOM_ENCODINGS = (
    (codecs.BOM_UTF32_LE, "utf-32"),
    (codecs.BOM_UTF32_BE, "utf-32"),
    (codecs.BOM_UTF16_LE, "utf-16"),
    (codecs.BOM_UTF16_BE, "utf-16"),
    (codecs.BOM_UTF8, "utf-8-sig"),
)


def decode(data: bytes) -> str:
    """Decode without ever failing, so an unusual encoding can't hide a finding."""
    for bom, encoding in _BOM_ENCODINGS:
        if data.startswith(bom):
            return data.decode(encoding, errors="replace")
    # UTF-16 without a byte order mark: dropping the NULs leaves its ASCII text readable.
    data = data.replace(b"\0", b"")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")


def read_text(filename: str) -> Optional[str]:
    """Return the file's text, or None (with a message) if it can't be read.

    Callers must treat None as a failure: an unread file is an unchecked file.
    """
    try:
        return decode(Path(filename).read_bytes())
    except OSError as error:
        print(f"{filename}: could not be read, so it was not checked ({error.strerror}).")
        return None


def load_allowlist() -> set:
    """Entries in the allowlist at the repo root: one per line, '#' starts a comment."""
    allowlist_path = Path.cwd() / ALLOWLIST_FILENAME
    if not allowlist_path.exists():
        return set()
    lines = (line.split("#", 1)[0].strip() for line in decode(allowlist_path.read_bytes()).splitlines())
    return {line for line in lines if line}
