"""The limits on a project's PLAN.md and DIARY.md, and what is over them (Request 93, Settled 218): pure functions."""

import os

import pytest

pytestmark = pytest.mark.xfail(strict=True, reason="waiting for the code")

DEFAULT = {"PLAN.md": 100000, "DIARY.md": 100000}


def the():
    from bernstein import papers
    return papers


def sized(folder, **sizes):
    """Files of exactly so many bytes: PLAN=5 makes PLAN.md of 5 bytes."""
    os.makedirs(folder, exist_ok=True)
    for name, size in sizes.items():
        with open(os.path.join(folder, name + ".md"), "wb") as f:
            f.write(b"x" * size)
    return str(folder)


@pytest.mark.parametrize("text, plan, diary", [
    ("", 100000, 100000),
    ("PLAN_MD_WARN=5000\n", 5000, 100000),
    ("DIARY_MD_WARN = 7\n", 100000, 7),
    ("PLAN_MD_WARN='120,000'\nDIARY_MD_WARN=\"1_000_000\"\n", 120000, 1000000),
    ("#PLAN_MD_WARN=5\n\n  # DIARY_MD_WARN=6\n", 100000, 100000),
    ("PLAN_MD_WARN=5\nPLAN_MD_WARN=6\n", 6, 100000),                        # the last one counts, as in lobster-tools
    ("MAIL_ROOT=~/mail\nMEMORY_WARN=lots\nno equals sign\nX_PLAN_MD_WARN=3\n", 100000, 100000),     # not ours to judge
])
def test_the_limits_are_two_lines_of_lobster_tools_settings_with_defaults_and_every_other_line_is_passed_over(text, plan, diary):
    assert the().limits(text) == {"PLAN.md": plan, "DIARY.md": diary}


@pytest.mark.parametrize("name", ["PLAN_MD_WARN", "DIARY_MD_WARN"])
@pytest.mark.parametrize("value", ["a lot", "", "0", "-1", "4.5", "100k", "1,,000", ",5", "5,", "\u00b2", "\u0663"])
def test_a_limit_that_is_not_a_whole_number_of_bytes_is_refused_by_name_with_its_value(name, value):
    papers = the()
    with pytest.raises(papers.LimitRefused) as refused:
        papers.limits(f"{name}={value}\n")
    assert str(refused.value) == f'{name} is "{value}": give a whole number of bytes, such as 100000'


def test_no_settings_file_is_the_defaults_and_one_that_is_there_is_read(tmp_path):
    papers = the()
    assert papers.read_limits(str(tmp_path / "none.conf")) == DEFAULT
    (tmp_path / "t.conf").write_text("DIARY_MD_WARN=12\n")
    assert papers.read_limits(str(tmp_path / "t.conf")) == {"PLAN.md": 100000, "DIARY.md": 12}


def test_a_settings_file_that_cannot_be_read_is_refused_in_plain_words(tmp_path):
    papers = the()
    (tmp_path / "bad.conf").write_bytes(b"PLAN_MD_WARN=\xff\n")
    with pytest.raises(papers.LimitRefused) as refused:
        papers.read_limits(str(tmp_path / "bad.conf"))
    assert str(refused.value) == "it is not plain UTF-8 text: save it again as UTF-8"
    with pytest.raises(papers.LimitRefused) as refused:
        papers.read_limits(str(tmp_path))
    assert str(refused.value) == "it cannot be read (Is a directory): check its permissions"


def test_the_sizes_are_bytes_and_none_for_what_is_not_there_or_not_a_file(tmp_path):
    papers = the()
    (tmp_path / "PLAN.md").write_bytes("é".encode() * 3)
    assert papers.measure(str(tmp_path)) == {"PLAN.md": 6, "DIARY.md": None}
    (tmp_path / "DIARY.md").mkdir()
    assert papers.measure(str(tmp_path)) == {"PLAN.md": 6, "DIARY.md": None}
    assert papers.measure(str(tmp_path / "gone")) == {"PLAN.md": None, "DIARY.md": None}


def test_one_byte_over_is_over_and_exactly_at_the_limit_is_not(tmp_path):
    papers = the()
    folder = sized(tmp_path / "p", PLAN=100000, DIARY=100001)
    assert papers.over(folder, DEFAULT) == [{"file": "DIARY.md", "bytes": 100001, "limit": 100000, "setting": "DIARY_MD_WARN"}]
    assert papers.over(folder, {"PLAN.md": 99999, "DIARY.md": 100001}) == [
        {"file": "PLAN.md", "bytes": 100000, "limit": 99999, "setting": "PLAN_MD_WARN"}]


def test_what_is_over_is_said_with_its_size_its_limit_and_the_settings_name():
    assert the().said({"file": "DIARY.md", "bytes": 462268, "limit": 100000, "setting": "DIARY_MD_WARN"}) == (
        "DIARY.md is 462,268 bytes, over the 100,000 of DIARY_MD_WARN")
