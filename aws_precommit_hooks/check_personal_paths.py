"""Fail if a committed file contains a path to somebody's home folder.

A path such as a Windows profile folder gives away a username, and it only
works on one machine. Finds Windows (`C:\\Users\\...`), macOS (`/Users/...`),
Linux (`/home/...`) and Git Bash (`/c/Users/...`) home folders.

Always allowed: placeholder names (`you`, `your-name`, `username`, `<name>`,
`%USERNAME%`, `$USER`) and accounts that come with a system or container
(`Public`, `runner`, `ubuntu`, `ec2-user`, `vscode` and similar).

Per-repo exceptions:
  - add the username to `.precommit-hooks-allowlist.txt` at the repo root, or
  - append `# allow-personal-path` to the offending line.
"""

import re
import sys
from pathlib import Path

# A name that starts with <, %, $ or { is a placeholder or a variable, so it never matches.
_NAME = r"(?P<name>[A-Za-z_][\w.\-]*)"
PERSONAL_PATH_RES = (
    re.compile(r"(?<![A-Za-z])[A-Za-z]:[\\/]+Users[\\/]+" + _NAME, re.IGNORECASE),
    # Not after a word or a dot, so a web address such as example.com/home/page is left alone.
    re.compile(r"(?<![\w.:-])(?:/[a-z])?/(?:Users|home)/" + _NAME),
)
ALWAYS_ALLOWED = {
    "all", "default", "ec2-user", "example", "me", "name", "node", "public", "runner", "runneradmin",
    "ubuntu", "user", "username", "vscode", "you", "your-name", "your-username", "yourname",
}  # fmt: skip
ALLOWLIST_FILENAME = ".precommit-hooks-allowlist.txt"
INLINE_MARKER = "allow-personal-path"


def _load_repo_allowlist() -> set:
    allowlist_path = Path.cwd() / ALLOWLIST_FILENAME
    if not allowlist_path.exists():
        return set()
    entries = set()
    for line in allowlist_path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            entries.add(line.lower())
    return entries


def main(argv=None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    allowlist = ALWAYS_ALLOWED | _load_repo_allowlist()
    failed = False

    for filename in argv:
        try:
            text = Path(filename).read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue

        for lineno, line in enumerate(text.splitlines(), start=1):
            if f"# {INLINE_MARKER}" in line:
                continue
            found = [m for pattern in PERSONAL_PATH_RES for m in pattern.finditer(line)]
            if any(m.group("name").lower().rstrip(".") not in allowlist for m in found):
                print(
                    f"{filename}:{lineno}: contains a path to a personal home folder. Use a relative "
                    f"path, a variable (e.g. $HOME) or a placeholder (e.g. C:\\Users\\you), add the "
                    f"name to {ALLOWLIST_FILENAME}, or mark the line with '# {INLINE_MARKER}'."
                )
                failed = True

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
