"""Fail if a committed file contains a path to somebody's home folder.

A path such as a Windows profile folder gives away a username, and it only
works on one machine. Finds Windows (`C:\\Users\\...`), macOS (`/Users/...`),
Linux (`/home/...`), Git Bash (`/c/Users/...`) and WSL (`/mnt/c/Users/...`)
home folders. Web links in an `href`, `src`, `to` or `action`
attribute are ignored.

Always allowed: placeholder names (`you`, `your-name`, `username`, `<name>`,
`%USERNAME%`, `$USER`) and accounts that come with a system or container
(`Public`, `runner`, `ubuntu`, `ec2-user`, `vscode` and similar).

Per-repo exceptions:
  - add the username to `.precommit-hooks-allowlist.txt` at the repo root, or
  - put `allow-personal-path` in a comment on the offending line.
"""

import re
import sys

from aws_precommit_hooks._common import ALLOWLIST_FILENAME, load_allowlist, read_text

# A name that starts with <, %, $ or { is a placeholder or a variable, so it never matches.
# An all-digit name is left alone, because it is more likely an ID in a web route.
_NAME = r"(?P<name>(?!\d+\b)\w[\w.\-]*)"
PERSONAL_PATH_RES = (
    re.compile(r"(?<![A-Za-z])[A-Za-z]:[\\/]+Users[\\/]+" + _NAME, re.IGNORECASE),
    # Not after a word or a dot, so a web address such as example.com/home/page is left alone.
    # A colon is allowed, for PATH entries, scp targets and Docker volumes (a:/home/...).
    re.compile(
        r"""(?<![\w.-])(?<!href=["'])(?<!src=["'])(?<!\bto=["'])(?<!action=["'])(?:(?:/mnt|/cygdrive)?/[a-z])?/(?:Users|home)/"""
        + _NAME
    ),
)
ALWAYS_ALLOWED = {
    "all", "cloudshell-user", "default", "ec2-user", "example", "me", "name", "node", "public", "runner",
    "runneradmin", "ssm-user", "ubuntu", "user", "username", "vscode", "you", "your-name", "your-username",
    "yourname",
}  # fmt: skip
INLINE_MARKER = "allow-personal-path"


def main(argv=None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    allowlist = ALWAYS_ALLOWED | {entry.lower() for entry in load_allowlist()}
    failed = False

    for filename in argv:
        text = read_text(filename)
        if text is None:
            failed = True
            continue

        for lineno, line in enumerate(text.splitlines(), start=1):
            if INLINE_MARKER in line:
                continue
            found = [m for pattern in PERSONAL_PATH_RES for m in pattern.finditer(line)]
            if any(m.group("name").lower().rstrip(".") not in allowlist for m in found):
                print(
                    f"{filename}:{lineno}: contains a path to a personal home folder. Use a relative "
                    f"path, a variable (e.g. $HOME) or a placeholder (e.g. C:\\Users\\you), add the "
                    f"name to {ALLOWLIST_FILENAME}, or add the comment '{INLINE_MARKER}' to the line."
                )
                failed = True

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
