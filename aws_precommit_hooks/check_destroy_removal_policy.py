"""Fail if a CDK stack sets a stateful resource's removal policy to DESTROY
without an explicit ack.

Buckets, tables, and databases with their removal policy set to DESTROY get deleted the
moment their CDK stack (or the resource itself) is removed - no snapshot, no
recycle bin. This hook flags every occurrence and requires a deliberate
opt-out per line, so it can't slip in by copy-paste or a default-arg change.

DESTROY may be exactly right for a throwaway/sandbox stack - this isn't a
ban, just a requirement that the choice be visible and intentional rather
than silent. To accept a specific occurrence, append `# allow-destroy-policy`
(or `// allow-destroy-policy` in TypeScript) to that line.
"""

import re
import sys

from aws_precommit_hooks._common import read_text

ALIAS_RE = re.compile(r"\bRemovalPolicy\s+as\s+(\w+)")
INLINE_MARKER = "allow-destroy-policy"


def main(argv=None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    failed = False

    for filename in argv:
        text = read_text(filename)
        if text is None:
            failed = True
            continue

        names = "|".join(["RemovalPolicy", *(rf"\b{alias}" for alias in ALIAS_RE.findall(text))])
        destroy_re = re.compile(rf"(?:{names})\.DESTROY\b")
        for lineno, line in enumerate(text.splitlines(), start=1):
            if INLINE_MARKER in line:
                continue
            if destroy_re.search(line):
                print(
                    f"{filename}:{lineno}: RemovalPolicy.DESTROY committed without "  # allow-destroy-policy
                    f"acknowledgement. If this is deliberate (e.g. a throwaway/sandbox "
                    f"stack), add the comment '{INLINE_MARKER}' to the line."
                )
                failed = True

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
