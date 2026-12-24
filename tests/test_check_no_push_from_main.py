import pytest

import aws_precommit_hooks.check_no_push_from_main as module


@pytest.fixture(autouse=True)
def no_inherited_ref(monkeypatch):
    monkeypatch.delenv("PRE_COMMIT_REMOTE_BRANCH", raising=False)


def test_blocks_push_from_main(monkeypatch, capsys):
    monkeypatch.setattr(module, "_current_branch", lambda: "main")
    assert module.main([]) == 1
    assert "main" in capsys.readouterr().out


def test_blocks_push_from_master(monkeypatch):
    monkeypatch.setattr(module, "_current_branch", lambda: "master")
    assert module.main([]) == 1


def test_allows_push_from_feature_branch(monkeypatch):
    monkeypatch.setattr(module, "_current_branch", lambda: "feature/add-thing")
    assert module.main([]) == 0


def test_custom_protected_branches_override_default(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(module, "_current_branch", lambda: "release")
    (tmp_path / ".precommit-hooks-allowlist.txt").write_text("PROTECTED_BRANCHES=release,main\n")
    assert module.main([]) == 1


def test_custom_protected_branches_allows_default_main_if_overridden(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(module, "_current_branch", lambda: "main")
    (tmp_path / ".precommit-hooks-allowlist.txt").write_text("PROTECTED_BRANCHES=release\n")
    assert module.main([]) == 0


@pytest.mark.parametrize(
    "checked_out, remote_ref, expected",
    [
        ("feature/x", "refs/heads/main", 1),
        ("HEAD", "refs/heads/main", 1),
        ("main", "refs/heads/feature/x", 0),
        ("main", "refs/tags/v1.0.0", 0),
        ("main", "refs/tags/main", 0),
        ("feature/x", "refs/heads/feature/main", 0),
    ],
)
def test_checks_the_push_target_not_the_checkout(monkeypatch, checked_out, remote_ref, expected):
    monkeypatch.setattr(module, "_current_branch", lambda: checked_out)
    monkeypatch.setenv("PRE_COMMIT_REMOTE_BRANCH", remote_ref)
    assert module.main([]) == expected
