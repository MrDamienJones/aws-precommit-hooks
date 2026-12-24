"""Fail if a data file is committed.

Exports and extracts can hold personal or licensed data, and git keeps every
version forever. `.gitignore` normally keeps them out, but doesn't stop a
deliberate `git add -f` or a file saved in an unexpected folder.

Blocks these extensions by default: .avro, .csv, .orc, .parquet, .tsv, .xls,
.xlsx. Block more files in one repo with `--also`, which takes a filename
pattern and can be repeated:

    args: [--also, "iTunes-*.txt"]

To allow a file (e.g. a small test fixture), add its repo-relative path to
`.precommit-hooks-allowlist.txt` at the repo root. Patterns work there too,
e.g. `tests/fixtures/*.csv`.
"""

import argparse
import sys
from fnmatch import fnmatchcase
from pathlib import Path

FORBIDDEN_SUFFIXES = {".avro", ".csv", ".orc", ".parquet", ".tsv", ".xls", ".xlsx"}
ALLOWLIST_FILENAME = ".precommit-hooks-allowlist.txt"


def _load_repo_allowlist() -> set:
    allowlist_path = Path.cwd() / ALLOWLIST_FILENAME
    if not allowlist_path.exists():
        return set()
    entries = set()
    for line in allowlist_path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            entries.add(line)
    return entries


def _is_forbidden(normalized: str, also: list) -> bool:
    path = Path(normalized)
    if path.suffix.lower() in FORBIDDEN_SUFFIXES:
        return True
    return any(fnmatchcase(path.name.lower(), pattern.lower()) for pattern in also)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--also", action="append", default=[], metavar="PATTERN")
    parser.add_argument("filenames", nargs="*")
    args = parser.parse_args(argv if argv is not None else sys.argv[1:])
    allowlist = _load_repo_allowlist()
    failed = False

    for filename in args.filenames:
        normalized = filename.replace("\\", "/")
        if not _is_forbidden(normalized, args.also):
            continue
        if any(fnmatchcase(normalized.lower(), entry.lower()) for entry in allowlist):
            continue
        print(
            f"{filename}: looks like a data file - git would keep every version of it. "
            f"If committing it is deliberate (e.g. a test fixture), add its path to "
            f"{ALLOWLIST_FILENAME}."
        )
        failed = True

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
