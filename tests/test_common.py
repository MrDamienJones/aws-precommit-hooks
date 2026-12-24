import pytest

from aws_precommit_hooks import (
    check_aws_account_ids,
    check_cdk_nag_present,
    check_destroy_removal_policy,
    check_personal_paths,
)
from aws_precommit_hooks._common import load_allowlist

# Text that each content-scanning hook must flag. Built from parts so this file doesn't trip them.
CASES = [
    (check_aws_account_ids, "314159" + "265358"),
    (check_cdk_nag_present, "app = cdk." + "App()"),
    (check_destroy_removal_policy, "RemovalPolicy" + ".DESTROY"),
    (check_personal_paths, "/home" + "/jsmith/x"),
]


@pytest.mark.parametrize("module, text", CASES)
@pytest.mark.parametrize(
    "encoding", ["utf-8", "utf-8-sig", "cp1252", "utf-16", "utf-16-le", "utf-16-be", "utf-32"]
)
def test_findings_survive_any_encoding(tmp_path, module, text, encoding):
    path = tmp_path / "sample.py"
    path.write_bytes(f"# caf\u00e9\n{text}\n".encode(encoding))
    assert module.main([str(path)]) == 1


@pytest.mark.parametrize("module, text", CASES)
def test_unreadable_file_fails_with_a_message(tmp_path, capsys, module, text):
    assert module.main([str(tmp_path / "missing.py")]) == 1
    assert "not checked" in capsys.readouterr().out


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "utf-16"])
def test_allowlist_encodings(tmp_path, monkeypatch, encoding):
    monkeypatch.chdir(tmp_path)
    content = "first\n# \u2190 note \u010f\nsecond  # why\n\n"
    (tmp_path / ".precommit-hooks-allowlist.txt").write_bytes(content.encode(encoding))
    assert load_allowlist() == {"first", "second"}


def test_missing_allowlist_is_empty(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert load_allowlist() == set()
