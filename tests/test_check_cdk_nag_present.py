import time

import pytest

from aws_precommit_hooks.check_cdk_nag_present import main


def _write(tmp_path, name, content):
    path = tmp_path / name
    path.write_text(content)
    return path


def test_flags_app_without_nag(tmp_path):
    path = _write(tmp_path, "app.py", "app = cdk.App()\n")
    assert main([str(path)]) == 1


def test_passes_when_nag_present(tmp_path):
    path = _write(
        tmp_path,
        "app.py",
        "app = cdk.App()\ncdk.Aspects.of(app).add(AwsSolutionsChecks())\n",
    )
    assert main([str(path)]) == 0


def test_ignores_files_without_cdk_app(tmp_path):
    path = _write(tmp_path, "handler.py", "def handler(event, context):\n    return {}\n")
    assert main([str(path)]) == 0


def test_repo_allowlist_suppresses_finding(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".precommit-hooks-allowlist.txt").write_text("app.py\n")
    _write(tmp_path, "app.py", "app = cdk.App()\n")
    assert main(["app.py"]) == 0


@pytest.mark.parametrize(
    "content",
    [
        "from aws_cdk import App\napp = App()\n",
        "from aws_cdk import Stack, App, Tags\napp = App()\n",
        "from aws_cdk import (\n    App,\n    Stack,\n)\napp = App()\n",
        "import aws_cdk\napp = aws_cdk.App()\n",
        "import aws_cdk as core\napp = core.App()\n",
        "from aws_cdk import App as CdkApp\napp = CdkApp()\n",
        "from aws_cdk import core\napp = core.App()\n",
        "app = cdk.App()\nthis is not valid python\n",
    ],
)
def test_flags_other_ways_to_construct_an_app(tmp_path, content):
    assert main([str(_write(tmp_path, "app.py", content))]) == 1


def test_app_from_another_library_passes(tmp_path):
    assert main([str(_write(tmp_path, "app.py", "from slack_bolt import App\napp = App()\n"))]) == 0


def test_other_nag_pack_passes(tmp_path):
    content = "app = cdk.App()\ncdk.Aspects.of(app).add(HIPAASecurityChecks())\n"
    assert main([str(_write(tmp_path, "app.py", content))]) == 0


@pytest.mark.parametrize("name", ["test_stack.py", "stack_test.py", "conftest.py"])
def test_test_files_are_skipped(tmp_path, name):
    assert main([str(_write(tmp_path, name, "app = cdk.App()\n"))]) == 0


def test_large_unusual_file_is_checked_quickly(tmp_path):
    path = _write(tmp_path, "app.py", "from aws_cdk import (" * 20000)
    start = time.monotonic()
    assert main([str(path)]) == 0
    assert time.monotonic() - start < 5
