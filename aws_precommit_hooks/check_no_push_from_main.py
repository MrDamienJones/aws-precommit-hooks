"""Fail a `git push` that targets a protected branch.

This is a fast, local speed bump for "everything goes via a branch and a
PR/MR" - not real enforcement. It only fires on a machine that ran
`pre-commit install` (which enables this for the `pre-push` git hook stage),
and anyone can bypass it with `git push --no-verify`. The actual guarantee
comes from server-side branch protection on the remote (require a PR before
merging to main, block direct pushes) - set that up on the repo itself; this
hook is just a courtesy that catches the common accident before it leaves
your machine.

The branch checked is the one being pushed to, not the one checked out, so
`git push origin HEAD:main` is blocked from anywhere and pushing a feature
branch or a tag while on main is fine. Two limits come from pre-commit itself:
when one push updates several refs it only describes the first, and it doesn't
run hooks for a push that only deletes a branch.

Protected branches default to `main` and `master`. Override per-repo with a
`PROTECTED_BRANCHES` line in `.precommit-hooks-allowlist.txt` at the repo
root, e.g. `PROTECTED_BRANCHES=main,release`.
"""

import os
import subprocess

from aws_precommit_hooks._common import ALLOWLIST_FILENAME, load_allowlist

DEFAULT_PROTECTED_BRANCHES = {"main", "master"}


def _load_protected_branches() -> set:
    branches = set()
    for entry in load_allowlist():
        if entry.startswith("PROTECTED_BRANCHES="):
            branches |= {b.strip() for b in entry.split("=", 1)[1].split(",") if b.strip()}
    return branches or DEFAULT_PROTECTED_BRANCHES


def _current_branch() -> str:
    result = subprocess.run(
        ["git", "rev-parse", "--abbrev-ref", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    return result.stdout.strip()


def _target_ref() -> str:
    """The remote ref being pushed to, which pre-commit passes in the environment.

    Falls back to the checked-out branch when the hook is run by hand.
    """
    return os.environ.get("PRE_COMMIT_REMOTE_BRANCH") or f"refs/heads/{_current_branch()}"


def main(argv=None) -> int:
    del argv  # pre-push hooks receive no useful filename args; unused here
    ref = _target_ref()

    if ref in {f"refs/heads/{branch}" for branch in _load_protected_branches()}:
        print(
            f"Direct push to '{ref[len('refs/heads/') :]}' is blocked. Push a branch and open a PR/MR "
            f"instead. (Local-only speed bump - the real guarantee is branch "
            f"protection on the remote. Override with PROTECTED_BRANCHES= in "
            f"{ALLOWLIST_FILENAME} if this repo genuinely doesn't use PRs.)"
        )
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
