"""OPUS_ONLY, the setting set-model reads: the projects that must stay on opus (PLAN.md, Settled 239)."""

import pytest

from bernstein.settings import SettingsRefused, read_settings

HOME = "/home/sq"
MARK = pytest.mark.xfail(strict=True, reason="waiting for the code")


@MARK
def test_opus_only_is_empty_unless_a_line_names_projects():
    assert read_settings("", HOME)["OPUS_ONLY"] == ""
    assert read_settings("OPUS_ONLY=stonework\n", HOME)["OPUS_ONLY"] == "stonework"


@MARK
@pytest.mark.parametrize("value", ["stonework recipes", "none", "stonework-tools  recipes", "'stonework recipes'"])
def test_opus_only_takes_project_names_separated_by_spaces_or_none(value):
    got = read_settings(f"OPUS_ONLY={value}\n", HOME)["OPUS_ONLY"]
    assert got == value.strip("'")


@MARK
@pytest.mark.parametrize("value", ["Stonework", "stonework,recipes", "none stonework", "stone_work", "../x", "$(id)"])
def test_opus_only_refuses_anything_else(value):
    with pytest.raises(SettingsRefused) as refused:
        read_settings(f"OPUS_ONLY={value}\n", HOME)
    assert str(refused.value) == "line 1: OPUS_ONLY must be project names separated by spaces, or none"
