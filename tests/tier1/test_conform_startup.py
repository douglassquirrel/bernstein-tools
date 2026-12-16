"""Request 83: the pure parts of conform's start-up sizes: the memory folder's name and the figures of a folder."""

import os
import re

import pytest

from bernstein import conform

WAITING = pytest.mark.xfail(strict=True, reason="waiting for the code")


@WAITING
@pytest.mark.parametrize("path, name", [
    ("/Users/sq/projects/non-code/local-llm-trial", "-Users-sq-projects-non-code-local-llm-trial"),
    ("/Users/sq/home sq/projects/code/x_y.z", "-Users-sq-home-sq-projects-code-x-y-z"),
    ("/Users/sq/é/ü", "-Users-sq---"),
])
def test_the_memory_folder_is_named_after_the_path_with_every_other_character_a_dash(path, name):
    assert conform.memory_folder(path, {"APP_TRANSCRIPTS": "/t"}) == os.path.join("/t", name, "memory")


@WAITING
def test_the_start_up_figures_count_bytes_of_claude_md_the_rules_it_loads_and_every_memory_file(tmp_path):
    folder = tmp_path / "p q"
    memory = tmp_path / "t" / re.sub(r"[^A-Za-z0-9]", "-", str(folder)) / "memory"
    folder.mkdir()
    (folder / "CLAUDE.md").write_bytes(b"c" * 10)
    (folder / "LOBSTER-RULES.md").write_bytes("é".encode() * 3)          # 6 bytes
    (folder / "START-HERE.txt").write_bytes(b"s" * 4)
    (folder / "PLAN.md").write_bytes(b"not loaded" * 100)
    (memory / "sub").mkdir(parents=True)
    (memory / "MEMORY.md").write_bytes(b"m" * 7)
    (memory / "sub" / "a.md").write_bytes(b"a" * 8)
    s = {"APP_TRANSCRIPTS": str(tmp_path / "t"), "CLAUDE_MD_WARN": "40000", "MEMORY_WARN": "20000"}
    assert conform.startup_of(str(folder), s) == {"claude_md": 10, "rules": 10, "memory": 15, "total": 35, "large": []}


@WAITING
def test_nothing_there_counts_nothing_and_is_not_a_fault(tmp_path):
    s = {"APP_TRANSCRIPTS": str(tmp_path / "none"), "CLAUDE_MD_WARN": "40000", "MEMORY_WARN": "20000"}
    assert conform.startup_of(str(tmp_path / "gone"), s) == {"claude_md": 0, "rules": 0, "memory": 0, "total": 0, "large": []}


@WAITING
def test_a_claude_md_or_a_memory_folder_over_its_limit_is_flagged_and_one_at_the_limit_is_not(tmp_path):
    folder = tmp_path / "p"
    folder.mkdir()
    (folder / "CLAUDE.md").write_bytes(b"c" * 41000)
    memory = conform.memory_folder(str(folder), {"APP_TRANSCRIPTS": str(tmp_path / "t")})
    os.makedirs(memory)
    with open(os.path.join(memory, "MEMORY.md"), "wb") as f:
        f.write(b"m" * 20000)
    s = {"APP_TRANSCRIPTS": str(tmp_path / "t"), "CLAUDE_MD_WARN": "40000", "MEMORY_WARN": "20000"}
    assert conform.startup_of(str(folder), s)["large"] == ["CLAUDE.md is 41,000 bytes, over the 40,000 of CLAUDE_MD_WARN"]
    s["MEMORY_WARN"] = "19999"
    assert conform.startup_of(str(folder), s)["large"] == [
        "CLAUDE.md is 41,000 bytes, over the 40,000 of CLAUDE_MD_WARN",
        "memory is 20,000 bytes, over the 19,999 of MEMORY_WARN"]
