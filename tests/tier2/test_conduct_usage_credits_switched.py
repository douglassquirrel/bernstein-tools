"""conduct usage record --credits-switched on|off (PLAN.md, Settled 254, quartermaster-tools' Request 01): whether usage credits are switched
on, kept with the reading as `credits_on` and given in `newest` by conduct usage --json; and podium's words with a source that gives
the key and with one that does not. Every reading is invented."""

import json
import os
from html import unescape

import pytest
from conftest import NOW, tree
from test_conduct_usage import RECORD, WEEK, read, readings, readings_path
from test_podium_usage import found
from test_podium_usage_source import panel, says

from bernstein import podium


def newest(world):
    code, out, err = world.conduct("usage", "--json")
    assert (code, err) == (0, "")
    got = json.loads(out)
    assert got["bad_lines"] == []
    return got["newest"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("flags, kept", [(("--credits-switched", "on"), True), (("--credits-switched", "off"), False), ((), None)])
def test_it_is_kept_with_the_reading_and_the_json_gives_it(world, flags, kept):
    code, out, err = world.conduct(*RECORD, *flags)
    assert (code, err) == (0, "") and out.startswith("Recorded a reading: weekly 99%")
    assert json.loads(read(readings_path(world)))["credits_on"] is kept
    assert newest(world)["credits_on"] is kept


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_file_from_before_the_field_gives_null_and_no_bad_line(world):
    path = readings(world, week=WEEK)
    assert "credits_on" not in read(path)
    assert newest(world)["credits_on"] is None


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("word", ["maybe", "ON", "", "true"])
def test_a_word_other_than_on_or_off_is_exit_2_and_nothing_is_written(world, word):
    before = tree(world.home)
    assert world.conduct(*RECORD, "--credits-switched", word) == (2, "", "conduct: --credits-switched must be on or off\n")
    assert tree(world.home) == before and not os.path.exists(readings_path(world))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_dry_run_shows_it_and_writes_nothing(world):
    before = tree(world.home)
    code, out, err = world.conduct(*RECORD, "--credits-switched", "off", "--dry-run")
    assert (code, err) == (0, "") and json.loads(out.splitlines()[1])["credits_on"] is False
    assert tree(world.home) == before


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_flag_is_for_record_alone(world):
    assert world.conduct("usage", "--credits-switched", "on") == (2, "", "conduct: --credits-switched is for conduct usage record\n")


def test_the_flag_shortened_is_refused(world):
    code, out, err = world.conduct(*RECORD, "--credits-switch", "on")
    assert (code, out) == (2, "") and err.startswith("conduct: unrecognized arguments: --credits-switch")
    assert not os.path.exists(readings_path(world))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_help_names_the_flag(world):
    assert "[--credits-switched on|off]" in world.conduct("--help")[1]


# --- podium, whoever the figures come from ---

def page(world, **newest):
    told = found()
    told["newest"].pop("credits_on", None)
    told["newest"].update(newest)
    says(world, "figures.json", told)
    return unescape(podium.usage_strip(panel(world).usage()[0], NOW))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("value, said", [(True, "Usage credits are switched on."), (False, "Usage credits are switched off.")])
def test_a_source_that_gives_the_key_has_podium_say_on_or_off(world, value, said):
    assert page(world, credits_on=value).count(said) == 1


def test_a_source_that_does_not_give_the_key_has_podium_say_it_is_not_known(world):
    assert page(world).count("Whether usage credits are switched on is not known to podium.") == 1
