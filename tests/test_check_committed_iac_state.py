import pytest

from aws_precommit_hooks.check_committed_iac_state import main


def test_flags_cdk_context_json(tmp_path, capsys):
    path = tmp_path / "cdk.context.json"
    path.write_text("{}")
    assert main([str(path)]) == 1
    assert str(path) in capsys.readouterr().out


def test_flags_tfstate(tmp_path):
    path = tmp_path / "terraform.tfstate"
    path.write_text("{}")
    assert main([str(path)]) == 1


def test_flags_tfstate_backup(tmp_path):
    path = tmp_path / "terraform.tfstate.backup"
    path.write_text("{}")
    assert main([str(path)]) == 1


def test_normal_json_passes(tmp_path):
    path = tmp_path / "cdk.json"
    path.write_text("{}")
    assert main([str(path)]) == 0


def test_nested_path_still_flagged(tmp_path):
    nested = tmp_path / "infra"
    nested.mkdir()
    path = nested / "cdk.context.json"
    path.write_text("{}")
    assert main([str(path)]) == 1


def test_repo_allowlist_suppresses_finding(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".precommit-hooks-allowlist.txt").write_text("cdk.context.json\n")
    path = tmp_path / "cdk.context.json"
    path.write_text("{}")
    assert main(["cdk.context.json"]) == 0


@pytest.mark.parametrize(
    "name",
    [
        "terraform.tfstate.1735000000.backup",
        "a/errored.tfstate",
        "a.tfstate.bak",
        "a.tfstate.lock.info",
        "cdk.out/manifest.json",
        "a/cdk.out/b/c.json",
    ],
)
def test_flags_backups_and_cdk_output(name):
    assert main([name]) == 1


@pytest.mark.parametrize("name", ["docs/tfstate.md", "prod.tfvars", "main.tf", "notes.backup", "cdk.out.md"])
def test_other_names_pass(name):
    assert main([name]) == 0
