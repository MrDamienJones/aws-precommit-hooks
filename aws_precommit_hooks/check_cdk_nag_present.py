"""Fail if a CDK entrypoint doesn't wire in a cdk-nag rule pack.

This is a cheap, static backstop, not real verification: it only proves the
name of a cdk-nag rule pack (such as `AwsSolutionsChecks`) appears somewhere in
a file that also constructs a CDK App - it can't tell if the wiring is dead code, commented out, or
actually applied via `Aspects.of(app).add(...)`. The real check is a pytest
test that synthesizes the stack with cdk-nag attached and asserts there are
no unsuppressed findings. This hook exists to catch the obvious regression -
someone deletes the two lines that wire cdk-nag in - before that test even
runs.

Only files that construct a CDK App are checked: `cdk.App()`, or `App` reached
through any import of `aws_cdk`, aliases included. Test files (`test_*.py`, `*_test.py`,
`conftest.py`) are skipped, because tests build throwaway apps.
To exempt a specific file, add its exact repo-relative path to
`.precommit-hooks-allowlist.txt` at the repo root.
"""

import ast
import re
import sys
from pathlib import PurePosixPath

from aws_precommit_hooks._common import ALLOWLIST_FILENAME, load_allowlist, read_text

NAG_PACK_RE = re.compile(
    r"\b(?:AwsSolutions|HIPAASecurity|NIST80053R4|NIST80053R5|PCIDSS321|Serverless)Checks\b"
)


def _is_test_file(normalized: str) -> bool:
    name = PurePosixPath(normalized).name
    return name == "conftest.py" or name.startswith("test_") or name.endswith("_test.py")


def _constructs_app(text: str) -> bool:
    try:
        nodes = list(ast.walk(ast.parse(text)))
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return "cdk.App(" in text

    modules = {"cdk", "aws_cdk"}  # names that refer to the aws_cdk module
    apps = set()  # names that refer to the App class
    for node in nodes:
        if isinstance(node, ast.Import):
            modules |= {a.asname for a in node.names if a.name in ("aws_cdk", "aws_cdk.core") and a.asname}
        elif isinstance(node, ast.ImportFrom) and node.module in ("aws_cdk", "aws_cdk.core"):
            apps |= {a.asname or a.name for a in node.names if a.name == "App"}
            modules |= {a.asname or a.name for a in node.names if a.name == "core"}

    for node in nodes:
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Name) and func.id in apps:
            return True
        if isinstance(func, ast.Attribute) and func.attr == "App":
            if isinstance(func.value, ast.Name) and func.value.id in modules:
                return True
    return False


def main(argv=None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    allowlist = load_allowlist()
    failed = False

    for filename in argv:
        normalized = filename.replace("\\", "/")
        if normalized in allowlist or _is_test_file(normalized):
            continue

        text = read_text(filename)
        if text is None:
            failed = True
            continue

        if _constructs_app(text) and not NAG_PACK_RE.search(text):
            print(
                f"{filename}: constructs a CDK App but never mentions a "
                f"cdk-nag rule pack (e.g. AwsSolutionsChecks) - cdk-nag doesn't appear "
                f"to be wired in. If this is deliberate, add this file's path to {ALLOWLIST_FILENAME}."
            )
            failed = True

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
