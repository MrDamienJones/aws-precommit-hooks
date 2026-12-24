import pytest

from aws_precommit_hooks.check_raw_data_files import main


@pytest.mark.parametrize(
    "name", ["a.csv", "A.CSV", "deep/er/a.parquet", "a.snappy.parquet", "a.xlsx", "a.csv.gz", "a.sqlite"]
)
def test_flags_data_files(name, capsys):
    assert main([name]) == 1
    assert name in capsys.readouterr().out


@pytest.mark.parametrize("name", ["a.py", "notes.txt", "csv.md", "data.json", "src.tar.gz", "a.zip"])
def test_other_files_pass(name):
    assert main([name]) == 0


def test_also_blocks_a_filename_pattern():
    also = ["--also", "iTunes-*.txt"]
    assert main([*also, "raw/iTunes-Library-2026-01-04.txt"]) == 1
    assert main([*also, "requirements.txt"]) == 0


def test_repo_allowlist_takes_paths_and_patterns(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".precommit-hooks-allowlist.txt").write_text("one.csv\ntests/fixtures/*.csv  # small\n")
    assert main(["one.csv", "tests/fixtures/a.csv", "tests\\fixtures\\b.csv"]) == 0
    assert main(["other/one.csv"]) == 1


def test_repo_allowlist_takes_a_literal_path_with_brackets(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".precommit-hooks-allowlist.txt").write_text("data[1].csv\n")
    assert main(["data[1].csv"]) == 0
