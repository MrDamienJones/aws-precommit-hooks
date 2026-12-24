"""Fail if CDK/Terraform state, context or output files are committed.

Terraform state files (and their backups) can hold real secret values in
plaintext. `cdk.out/` is generated output that names the target account.
`.gitignore` normally keeps them out, but doesn't stop a deliberate
`git add -f`. This hook is that second line of defense.

`cdk.context.json` is a trade-off, not a mistake. It caches lookups: account
IDs, VPC and subnet IDs, AMI IDs, hosted zones, and the plaintext value of any
SSM parameter read with `valueFromLookup`. AWS says to commit it, because
without it a later synth can resolve different values and change or replace
resources. This hook blocks it by default because it was written with public
repos in mind. In a private repo, allow it.

To allow a specific file, add its exact repo-relative path to `.precommit-hooks-allowlist.txt` at the
repo root.
"""

import re
import sys
from pathlib import PurePosixPath

from aws_precommit_hooks._common import ALLOWLIST_FILENAME, load_allowlist

FORBIDDEN_NAMES = {"cdk.context.json"}
FORBIDDEN_FOLDERS = {"cdk.out"}
# Any suffix counts: terraform.tfstate.1700000000.backup, .tfstate.bak, .tfstate.lock.info
TFSTATE_RE = re.compile(r"\.tfstate(?:\.|$)", re.IGNORECASE)


def _is_forbidden(normalized: str) -> bool:
    path = PurePosixPath(normalized)
    return (
        path.name in FORBIDDEN_NAMES
        or bool(TFSTATE_RE.search(path.name))
        or not FORBIDDEN_FOLDERS.isdisjoint(path.parts[:-1])
    )


def main(argv=None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    allowlist = load_allowlist()
    failed = False

    for filename in argv:
        normalized = filename.replace("\\", "/")
        if normalized in allowlist or not _is_forbidden(normalized):
            continue
        print(
            f"{filename}: looks like a CDK/Terraform state, context or output file - these "
            f"hold resolved, account-specific values (and Terraform state can hold "
            f"real secrets). If committing it is deliberate, add its path to "
            f"{ALLOWLIST_FILENAME}."
        )
        failed = True

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
