"""Fail if a committed file contains a real-looking AWS account ID.

AWS account IDs are 12-digit numbers. This hook flags any 12-digit number
that isn't a recognised placeholder, so a real account ID doesn't end up
committed to git history by accident. It also finds the hyphenated form that
the AWS console shows (1234-5678-9012).

Digits inside a UUID or a long hex string (a hash or commit SHA) are ignored.
Messages show only the last 4 digits, so a CI log doesn't repeat the ID.

Always allowed:
  - 123456789012, 111122223333, 444455556666 (AWS's own documentation example
    account IDs - the standard trio used in cross-account tutorials)
  - any 12-digit string of a single repeated digit (000000000000, 111111111111, ...)
  - any 12-digit string where the digits step by a constant +1 or -1 (mod 10)
    from one to the next, e.g. 123456789012 or 210987654321
  - any 12-digit string made of six doubled digits whose values step by a
    constant +1 or -1 (mod 10), e.g. 112233445566, 221100998877

Per-repo exceptions, for 12-digit numbers that are not account IDs. In a public
repo, don't use these for a real account ID: that still publishes it.
  - add the ID to a `.precommit-hooks-allowlist.txt` file at the repo root
    (one ID per line, '#' starts a comment), or
  - append `# allow-account-id` to the offending line.
"""

import re
import sys

from aws_precommit_hooks._common import ALLOWLIST_FILENAME, load_allowlist, read_text

ACCOUNT_ID_RE = re.compile(r"(?<!\d)\d{12}(?!\d)|(?<![\w-])\d{4}-\d{4}-\d{4}(?![\w-])")
HASH_OR_UUID_RE = re.compile(
    r"(?<![0-9a-f])(?:[0-9a-f]{32,}|[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})(?![0-9a-f])", re.IGNORECASE
)
ALWAYS_ALLOWED = {"123456789012", "111122223333", "444455556666"}
INLINE_MARKER = "allow-account-id"


def _is_repeated_digit(candidate: str) -> bool:
    return len(set(candidate)) == 1


def _steps_by(digits: list, step: int) -> bool:
    return all((digits[i] + step) % 10 == digits[i + 1] for i in range(len(digits) - 1))


def _is_sequential_digits(candidate: str) -> bool:
    """e.g. 123456789012 or 210987654321 - each digit is +/-1 (mod 10) from the last."""
    digits = [int(c) for c in candidate]
    return _steps_by(digits, 1) or _steps_by(digits, -1)


def _is_sequential_digit_pairs(candidate: str) -> bool:
    """e.g. 112233445566 or 221100998877 - six doubled digits stepping +/-1 (mod 10)."""
    pairs = [candidate[i : i + 2] for i in range(0, 12, 2)]
    if not all(pair[0] == pair[1] for pair in pairs):
        return False
    digits = [int(pair[0]) for pair in pairs]
    return _steps_by(digits, 1) or _steps_by(digits, -1)


def _is_placeholder_pattern(candidate: str) -> bool:
    return (
        _is_repeated_digit(candidate)
        or _is_sequential_digits(candidate)
        or _is_sequential_digit_pairs(candidate)
    )


def main(argv=None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    allowlist = ALWAYS_ALLOWED | {entry.replace("-", "") for entry in load_allowlist()}
    failed = False

    for filename in argv:
        text = read_text(filename)
        if text is None:
            failed = True
            continue

        for lineno, line in enumerate(text.splitlines(), start=1):
            if INLINE_MARKER in line:
                continue
            hashes = [m.span() for m in HASH_OR_UUID_RE.finditer(line)]
            for match in ACCOUNT_ID_RE.finditer(line):
                if any(start <= match.start() and match.end() <= end for start, end in hashes):
                    continue
                candidate = match.group().replace("-", "")
                if candidate in allowlist or _is_placeholder_pattern(candidate):
                    continue
                print(
                    f"{filename}:{lineno}: possible real AWS account ID ending '{candidate[-4:]}' "
                    f"committed to git. Use a placeholder (e.g. 123456789012). If it is not an "
                    f"account ID, add it to {ALLOWLIST_FILENAME}, or mark the line with '# {INLINE_MARKER}'."
                )
                failed = True

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
