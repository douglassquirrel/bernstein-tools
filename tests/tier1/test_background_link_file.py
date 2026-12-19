"""The links of background sessions, kept where conduct start finds them and read by conduct status (Request 96, PLAN.md "`podium` in
four linked pages", Settled 221): a small JSON file, by the session's short id. Every id, link and name is invented."""

import datetime
import json
import os

import pytest

from bernstein import background

LINK = "https://claude.ai/code/session_01Invented-Name_9"
NOW = datetime.datetime(2026, 10, 18, 9, 40, 5, tzinfo=datetime.timezone.utc)


def kept(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_link_is_kept_under_the_short_id_with_its_project_and_the_time_and_the_folder_is_made(tmp_path):
    path = str(tmp_path / "new folder" / "links.json")
    assert background.keep(path, "0a1b2c3d", LINK, "soups-tools", NOW) is None
    assert kept(path) == {"0a1b2c3d": {"link": LINK, "project": "soups-tools", "saved": "2026-10-18T09:40:05Z"}}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_link_is_added_to_what_is_there_and_the_same_id_is_replaced(tmp_path):
    path = str(tmp_path / "links.json")
    background.keep(path, "aaaaaaaa", LINK, "a", NOW)
    background.keep(path, "bbbbbbbb", LINK + "x", "b", NOW)
    background.keep(path, "aaaaaaaa", LINK + "y", "a", NOW)
    assert {k: v["link"] for k, v in kept(path).items()} == {"aaaaaaaa": LINK + "y", "bbbbbbbb": LINK + "x"}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_what_was_kept_more_than_thirty_days_ago_is_dropped_and_a_month_less_a_day_is_not(tmp_path):
    path = str(tmp_path / "links.json")
    old = {"old": {"link": LINK, "project": "a", "saved": "2026-09-18T09:40:04Z"},
           "recent": {"link": LINK, "project": "a", "saved": "2026-09-18T09:40:06Z"}}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(old, f)
    background.keep(path, "new", LINK, "b", NOW)
    assert sorted(kept(path)) == ["new", "recent"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("held", ["not json {", "[1, 2]", '"text"', "7", ""])
def test_a_file_that_is_not_a_json_object_is_left_as_it_is_and_the_reason_is_given(tmp_path, held):
    path = str(tmp_path / "links.json")
    with open(path, "w", encoding="utf-8") as f:
        f.write(held)
    why = background.keep(path, "0a1b2c3d", LINK, "soups-tools", NOW)
    assert why is not None and path in why and "not a JSON object" in why
    with open(path, encoding="utf-8") as f:
        assert f.read() == held
    assert os.listdir(tmp_path) == ["links.json"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_folder_that_cannot_be_made_is_a_reason_not_an_error_and_nothing_is_left_behind(tmp_path):
    blocker = tmp_path / "file"
    blocker.write_text("x", encoding="utf-8")
    why = background.keep(str(blocker / "links.json"), "0a1b2c3d", LINK, "soups-tools", NOW)
    assert why is not None and str(blocker) in why
    assert os.listdir(tmp_path) == ["file"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_an_entry_that_is_not_the_shape_expected_is_left_alone_when_another_is_kept(tmp_path):
    path = str(tmp_path / "links.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"odd": 7, "fine": {"link": LINK, "project": "a", "saved": "2026-10-17T00:00:00Z"}}, f)
    assert background.keep(path, "new", LINK, "b", NOW) is None
    assert sorted(kept(path)) == ["fine", "new", "odd"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_known_gives_the_link_of_each_short_id_and_only_links_of_the_apps_own_shape(tmp_path):
    path = str(tmp_path / "links.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"good": {"link": LINK}, "other-site": {"link": "https://evil.example/code/session_1"},
                   "quote": {"link": 'https://claude.ai/code/session_1"onmouseover="x'},
                   "no-link": {"project": "a"}, "wrong-type": 7, "number": {"link": 5}}, f)
    assert background.known(path) == {"good": LINK}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("held", [None, "not json {", "[1]", ""])
def test_known_of_a_missing_or_damaged_file_is_nothing_and_never_an_error(tmp_path, held):
    path = str(tmp_path / "links.json")
    if held is not None:
        with open(path, "w", encoding="utf-8") as f:
            f.write(held)
    assert background.known(path) == {}
