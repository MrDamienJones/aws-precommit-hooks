import pytest

from aws_precommit_hooks.check_personal_paths import main

# Built from parts so that this file does not trip the hook it tests.
WIN, MAC, LINUX = "C:" + "\\Users\\", "/" + "Users/", "/" + "home/"


def check(tmp_path, line):
    path = tmp_path / "file.md"
    path.write_text(line, encoding="utf-8")
    return main([str(path)])


@pytest.mark.parametrize(
    "line",
    [
        f"open {WIN}jsmith\\Music",
        f'"{WIN}jsmith\\Music"'.replace("\\", "\\\\"),
        WIN.lower().replace("\\", "/") + "jsmith/x",
        f"cd /c{MAC}jsmith/x",
        f"{MAC}jsmith/x",
        f"PATH={LINUX}jsmith/bin",
        f"{WIN}you\\x and {WIN}jsmith\\x",
    ],
)
def test_flags_personal_paths(tmp_path, line):
    assert check(tmp_path, line) == 1


@pytest.mark.parametrize(
    "line",
    [
        f"{WIN}you\\Music",
        f"{WIN}<name>\\Music",
        f"{WIN}%USERNAME%\\Music",
        f"{LINUX}$USER/x",
        f"{LINUX}runner/work",
        f"{WIN}Public\\x",
        f"https://example.com{LINUX}page",
        f"GET /api{MAC}42",
        "$HOME/Music",
    ],
)
def test_placeholders_and_web_addresses_pass(tmp_path, line):
    assert check(tmp_path, line) == 0


def test_inline_marker_and_repo_allowlist(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert check(tmp_path, f"{WIN}jsmith\\x  # allow-personal-path") == 0
    (tmp_path / ".precommit-hooks-allowlist.txt").write_text("JSmith\n")
    assert check(tmp_path, f"{WIN}jsmith\\x") == 0


def test_a_file_that_is_not_utf8_is_skipped(tmp_path):
    path = tmp_path / "x.bin"
    path.write_bytes(b"\xff\xfe\x00\x01")
    assert main([str(path)]) == 0
