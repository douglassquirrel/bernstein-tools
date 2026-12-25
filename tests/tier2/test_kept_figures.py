"""conduct status keeps each session's context figure with its transcript's size and time and the session's process number, and runs session-check
again only when one of them has changed (PLAN.md, Request 144, the second piece). Every session, transcript and figure is invented."""

import json
import os

import pytest
from test_conduct_context import (
    BACKGROUND,
    CLI,
    LIVE,
    asked,
    checks,
    listed,
    name_transcript,
    rows,
    use,
)
from test_conduct_status import SID, a_pair, app_store, entry

from bernstein.settings import read_settings

WHEN = 1_792_300_000_000_000_000        # nanoseconds: a time for a transcript


def transcript(world, ident, text="{}\n", when=WHEN, folder="-a-folder"):
    path = os.path.join(world.home, ".claude", "projects", folder, ident + ".jsonl")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    os.utime(path, ns=(when, when))
    return path


def kept(world):
    return os.path.join(world.home, ".bernstein", "figures.json")


@pytest.fixture
def one(world):
    """A project with one session alive, whose transcript is there and whose figure is 14%."""
    _nc, world.tools, world.video = a_pair(world)
    world.figure(LIVE, percent=14)
    world.live([listed(world.tools, LIVE)])
    world.listing([entry("recipes-tools", "fresh")])
    use(world)
    transcript(world, LIVE)
    return world


def percent(world, mailbox="recipes-tools"):
    code, by_mailbox, err = rows(world)
    assert (code, err) == (0, "")
    found = by_mailbox[mailbox]["context"]
    return found and found["percent"]


def test_a_transcript_that_has_not_changed_is_not_read_again_and_the_row_is_the_same(one):
    first = rows(one)
    one.figure(LIVE, percent=99)            # what session-check would say now: it is not asked
    assert rows(one) == first and first[1]["recipes-tools"]["context"]["percent"] == 14
    assert checks(one) == [asked(LIVE)]


@pytest.mark.parametrize("text, when", [("{}\n{}\n", WHEN), ("{}\n{}\n", WHEN + 1), ("\n", WHEN), ("[]\n", WHEN + 1)],
                         ids=["longer", "longer and later", "replaced by a shorter one", "as long and later"])
def test_a_transcript_of_another_size_or_time_is_read_again(one, text, when):
    assert percent(one) == 14
    transcript(one, LIVE, text, when)
    one.figure(LIVE, percent=20)
    assert percent(one) == 20 and len(checks(one)) == 2


def test_and_the_new_figure_is_the_one_kept_from_then_on(one):
    percent(one)
    transcript(one, LIVE, "{}\n{}\n")
    one.figure(LIVE, percent=20)
    assert [percent(one), percent(one)] == [20, 20] and len(checks(one)) == 2


def test_a_session_restarted_in_the_same_folder_is_asked_about_again_though_its_transcript_is_the_same(one):
    assert [percent(one), percent(one)] == [14, 14] and len(checks(one)) == 1
    one.live([dict(listed(one.tools, LIVE), pid=5151)])
    one.figure(LIVE, percent=15)
    assert [percent(one), percent(one)] == [15, 15] and len(checks(one)) == 2


def test_with_the_listing_of_live_sessions_unread_a_kept_figure_holds_while_its_transcript_does(one):
    app_store(one, [(SID, one.tools, 1794401892175, False)])
    name_transcript(one, SID, LIVE)
    assert percent(one) == 14
    one.fail("claude")
    assert rows(one)[1]["recipes-tools"]["context"]["percent"] == 14
    one.fail()
    assert percent(one) == 14 and len(checks(one)) == 1             # and its process number is still known afterwards
    one.fail("claude")
    transcript(one, LIVE, "{}\n{}\n")
    one.figure(LIVE, percent=20)
    assert rows(one)[1]["recipes-tools"]["context"]["percent"] == 20 and len(checks(one)) == 2


def test_a_session_not_alive_has_its_figure_kept_too(world):
    _nc, tools, _video = a_pair(world)
    app_store(world, [(SID, tools, 1794401892175, False)])
    name_transcript(world, SID, CLI)
    world.figure(CLI, percent=14)
    transcript(world, CLI)
    world.listing([entry("recipes-tools")])
    use(world)
    assert [percent(world), percent(world)] == [14, 14] and checks(world) == [asked(CLI)]


@pytest.mark.parametrize("setting", ["CONTEXT_WARN=5", "CONTEXT_WINDOW=200000"])
def test_another_window_or_warning_level_is_asked_for_again(one, setting):
    assert [percent(one), percent(one)] == [14, 14] and len(checks(one)) == 1
    use(one, setting + "\n")
    percent(one)
    assert len(checks(one)) == 2


def test_what_cannot_be_told_is_not_kept(one):
    one.figure(LIVE, text="null", code=3)
    assert percent(one) is None
    one.figure(LIVE, percent=14)
    assert percent(one) == 14 and len(checks(one)) == 2


@pytest.mark.parametrize("folders", [[], ["-a-folder", "-another"]], ids=["none", "two of them"])
def test_with_no_one_transcript_of_that_name_nothing_is_kept_and_session_check_is_asked_each_time(one, folders):
    os.unlink(transcript(one, LIVE))
    for folder in folders:
        transcript(one, LIVE, folder=folder)
    assert [percent(one), percent(one)] == [14, 14] and len(checks(one)) == 2


def test_only_the_session_that_changed_is_asked_about_and_one_that_has_gone_is_forgotten(one):
    one.figure(BACKGROUND, percent=30)
    one.live([listed(one.tools, LIVE), listed(one.video, BACKGROUND, kind="background")])
    one.listing([entry("recipes-tools", "fresh"), entry("video-tools", "fresh")])
    transcript(one, BACKGROUND)
    percent(one)
    transcript(one, BACKGROUND, "{}\n{}\n")
    percent(one)
    assert sorted(a[4] for a in checks(one)) == [LIVE, BACKGROUND, BACKGROUND]
    with open(kept(one), encoding="utf-8") as f:
        assert sorted(json.load(f)) == [LIVE, BACKGROUND]
    one.live([listed(one.tools, LIVE)])
    percent(one)
    with open(kept(one), encoding="utf-8") as f:
        assert sorted(json.load(f)) == [LIVE]


@pytest.mark.parametrize("spoil", [
    lambda whole: "half a fi", lambda whole: "[]", lambda whole: json.dumps({LIVE: 5}), lambda whole: json.dumps({LIVE: {}}),
    lambda whole: json.dumps({LIVE: dict(whole[LIVE], figure={"percent": 3})}), lambda whole: json.dumps({LIVE: dict(whole[LIVE], figure=None)}),
    lambda whole: json.dumps({LIVE: dict(whole[LIVE], mark="x")})])
def test_a_file_that_is_damaged_or_of_another_shape_is_none_kept(one, spoil):
    percent(one)
    with open(kept(one), encoding="utf-8") as f:
        text = spoil(json.load(f))
    with open(kept(one), "w", encoding="utf-8") as f:
        f.write(text)
    assert [percent(one), percent(one)] == [14, 14] and len(checks(one)) == 2


def test_a_file_that_cannot_be_written_is_said_and_the_status_is_given_all_the_same(one, tmp_path):
    (tmp_path / "a file").write_text("", encoding="utf-8")
    path = str(tmp_path / "a file" / "figures.json")
    use(one, f"FIGURES={path}\n")
    code, by_mailbox, err = rows(one)
    assert code == 0 and by_mailbox["recipes-tools"]["context"]["percent"] == 14
    assert err == f"conduct status: the context figures could not be kept in {path} (File exists)\n" or \
        err == f"conduct status: the context figures could not be kept in {path} (Not a directory)\n"


def test_a_look_that_changes_nothing_does_not_write_the_file(one):
    percent(one)
    os.utime(kept(one), ns=(WHEN, WHEN))
    percent(one)
    assert os.stat(kept(one)).st_mtime_ns == WHEN


def test_with_no_figure_to_keep_no_file_is_made(one):
    one.figure(LIVE, text="null", code=3)
    percent(one)
    assert not os.path.exists(kept(one))


def test_the_text_form_keeps_them_too(one):
    assert one.conduct("status")[0] == 0 and one.conduct("status")[0] == 0 and len(checks(one)) == 1


def test_the_transcript_is_looked_at_before_session_check_is_run_so_that_what_is_added_meanwhile_is_not_missed(one, monkeypatch):
    from bernstein import context
    real = context.Figures.of

    def grows(self, ident):
        found = real(self, ident)
        transcript(one, LIVE, "{}\n" * (len(checks(one)) + 1))
        return found
    monkeypatch.setattr(context.Figures, "of", grows)
    percent(one)
    monkeypatch.undo()
    assert percent(one) == 14 and len(checks(one)) == 2 and percent(one) == 14 and len(checks(one)) == 2


def test_the_setting_is_a_path_in_bernstein_s_own_folder_by_default():
    assert read_settings("", "/h")["FIGURES"] == "/h/.bernstein/figures.json"
    assert read_settings("FIGURES=~/mine.json\n", "/h")["FIGURES"] == "/h/mine.json"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_look_that_cannot_read_the_listing_of_live_sessions_forgets_no_figure(one):
    assert percent(one) == 14                   # the app has no record of this session: only the listing names its transcript
    one.fail("claude")
    assert rows(one)[1]["recipes-tools"]["context"] is None
    one.fail()
    assert percent(one) == 14 and checks(one) == [asked(LIVE)]


def test_a_transcript_whose_name_is_there_and_which_cannot_be_looked_at_is_asked_about_each_time(one):
    path = transcript(one, LIVE)
    os.unlink(path)
    os.symlink(path + ".gone", path)
    assert [percent(one), percent(one)] == [14, 14] and len(checks(one)) == 2 and not os.path.exists(kept(one))
