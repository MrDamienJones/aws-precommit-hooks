# aws-precommit-hooks

Shared [pre-commit](https://pre-commit.com) hooks for AWS repos. They are not tied to one AWS
account or organisation, so you can use them in any repo.

This repo is public so that my own workflows can use it. You can use it under the
[MIT licence](LICENSE), but I do not offer support, and hooks can change between versions.

## Setup

```bat
py -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements-dev.txt
pre-commit install
```

`requirements-dev.txt` includes `-e .`, which installs this package into the virtual environment.
This repo's own `.pre-commit-config.yaml` needs that, because it runs the hooks with
`python -m aws_precommit_hooks.<module>`.

## AWS Hooks

### `no-real-aws-account-ids`

Fails if a committed file contains a 12-digit number shaped like a real AWS account ID
that isn't a recognised placeholder. The hyphenated form (`1234-5678-9012`) also counts. See
[aws_precommit_hooks/check_aws_account_ids.py](aws_precommit_hooks/check_aws_account_ids.py)
for what counts as a placeholder and how to add a per-repo exception.

### `no-destroy-removal-policy`

Fails if `RemovalPolicy.DESTROY` is committed (Python or TypeScript CDK) without an
explicit `allow-destroy-policy` comment on that line. This is not a ban.
`DESTROY` may be correct for a sandbox stack. The comment makes the choice visible. See
[aws_precommit_hooks/check_destroy_removal_policy.py](aws_precommit_hooks/check_destroy_removal_policy.py).

### `no-committed-iac-state`

Fails if one of these files is committed:

- a Terraform `.tfstate` file or one of its backups, which can hold secrets in plaintext
- a file in `cdk.out/`, which is generated output
- `cdk.context.json`

`cdk.context.json` can hold AWS account IDs, VPC and subnet IDs, and values read from SSM
parameters. However,
[AWS says to commit it](https://docs.aws.amazon.com/cdk/v2/guide/context.html), because
different lookup values can change or replace resources. In a public repo, keep the block. In a
private repo, add the path of the file to `.precommit-hooks-allowlist.txt`. See
[aws_precommit_hooks/check_committed_iac_state.py](aws_precommit_hooks/check_committed_iac_state.py)
for the per-file exception mechanism.

### `require-cdk-nag-present`

Fails if a file constructs a CDK App but never mentions a cdk-nag rule pack, such as
`AwsSolutionsChecks`. Test files are skipped. This hook
only finds the name in the file. It does not prove that cdk-nag runs or passes. For that, add a
pytest test that synthesises the stack with cdk-nag attached and asserts on the result. See
[aws_precommit_hooks/check_cdk_nag_present.py](aws_precommit_hooks/check_cdk_nag_present.py).

## General Hooks

These hooks are not specific to AWS. Any repo can use them.

### `no-push-from-main`

Fails a `git push` that targets `main` or `master`, whichever branch is checked out. This
hook catches accidents, but it does not enforce anything. It runs only on a machine where you ran
`pre-commit install` for the `pre-push` stage, and `git push --no-verify` skips it. To enforce the
rule, set up branch protection on the remote. If one push updates more than one branch, the hook
sees only the first. Override the protected-branch list per-repo via `PROTECTED_BRANCHES=` in
`.precommit-hooks-allowlist.txt`. See
[aws_precommit_hooks/check_no_push_from_main.py](aws_precommit_hooks/check_no_push_from_main.py).

### `no-raw-data-files`

Fails if a data file is committed: `.avro`, `.csv`, `.jsonl`, `.orc`, `.parquet`, `.sqlite`,
`.sqlite3`, `.tsv`, `.xls`, `.xlsb`, `.xlsm`, `.xlsx`, or a compressed copy such as `.csv.gz`.
Exports can hold personal data, and Git keeps every version. To block more files in
one repo, use `--also` with a filename pattern:

```yaml
      - id: no-raw-data-files
        args: [--also, "iTunes-*.txt"]
```

To allow a file, such as a test fixture, add its path or a pattern to
`.precommit-hooks-allowlist.txt`. See
[aws_precommit_hooks/check_raw_data_files.py](aws_precommit_hooks/check_raw_data_files.py).

### `no-personal-paths`

Fails if a text file contains a path to the home folder of a named user on Windows, macOS or
Linux. These paths show a username and work on one machine only. Placeholder names, such as
`you`, and system accounts, such as `runner`, are allowed. See
[aws_precommit_hooks/check_personal_paths.py](aws_precommit_hooks/check_personal_paths.py)
for the full list and how to add an exception.

## Use These Hooks From Another Repo

Add the hooks you want to that repo's `.pre-commit-config.yaml`:

```yaml
default_install_hook_types: [pre-commit, pre-push]

repos:
  - repo: https://github.com/MrDamienJones/aws-precommit-hooks
    rev: v1.0.0
    hooks:
      - id: no-real-aws-account-ids
      - id: no-destroy-removal-policy
      - id: no-committed-iac-state
      - id: require-cdk-nag-present
      - id: no-push-from-main
```

`no-raw-data-files` and `no-personal-paths` are not in v1.0.0. They need v1.1.0.

`no-push-from-main` runs at the `pre-push` stage, not the default `pre-commit` stage. The
`default_install_hook_types` line makes `pre-commit install` install both. Without that line, the
`pre-push` hook does not run, and you get no warning.

## Tests

Each hook has a matching pytest file in `tests/`. The tests call `main()` in-process, which is
faster than a subprocess and works the same on each platform.

```bat
pytest tests/ -v
```

This repo also runs its own hooks on itself, with ruff, detect-secrets and some general checks:

```bat
pre-commit run --all-files
```

GitHub Actions runs the tests and the hooks on Windows and Linux for each pull request.

## Release a New Version

Branch protection on `main` requires a PR, for admins too.

1. On a branch, update `version` in `pyproject.toml` to match the new tag.
2. Open a PR and merge it.
3. From `main`, create the tag and push it:

```bat
git tag vX.Y.Z -m "..."
git push origin vX.Y.Z
```

Then bump `rev:` in each consuming repo's `.pre-commit-config.yaml` to that tag (or let
[Renovate's pre-commit manager](https://docs.renovatebot.com/modules/manager/pre-commit/)
do it automatically).
