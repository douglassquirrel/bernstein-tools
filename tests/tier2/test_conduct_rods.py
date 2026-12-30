"""conduct rods in and out, and the standing check while they are in (Squirrel, 25 December 2026, "192 yes"; PLAN.md, Settled 265, question 192).
lobster-mail, claude and ps are the stand-ins; every project, session and message is invented."""

import json
import os

import pytest
from conftest import tree
from test_conduct_check import SOUPS, STEWS, Factory, at, iso, unplaced
from test_conduct_status import entry
from test_stop_reaches_everybody import troubled

from bernstein import bell
from bernstein import rods as rods_kept

PIES = "pies-tools"


@pytest.fixture
def factory(world):
    return Factory(world)


@pytest.fixture
def three(factory):
    """Three projects on the check's list: soups and stews at the normal pace, pies relaxed already."""
    factory.has(SOUPS, "idle").has(STEWS, "busy").has(PIES, "idle", watch=False).look(0)
    factory.boxes[PIES]["pace"] = "relaxed"
    factory.lay()
    return factory


def rods(factory, *argv, minutes=1):
    factory.lay()
    return factory.world.conduct("rods", *argv, now=at(minutes))


def damped(factory, *names):
    """The listing after `rods in`: these are at the relaxed pace."""
    for name in names:
        factory.boxes[name]["pace"] = "relaxed"
    return factory


# --- in ---

def test_in_sets_every_project_on_the_list_to_relaxed_and_keeps_since_when_and_whom_it_set(three):
    code, out, err = rods(three, "in")
    assert (code, err) == (0, "") and three.did() == [("pace", SOUPS, "relaxed"), ("pace", STEWS, "relaxed")]
    assert out == ("pies-tools is at the relaxed pace already: it is left so, and rods out will not change it.\n"
                   "Set the pace of soups-tools to relaxed.\nSet the pace of stews-tools to relaxed.\n"
                   "The rods are in since 09:41Z. conduct check leaves the relaxed pace alone until: conduct rods out\n")
    assert three.state("rods.json") == {"in": True, "since": iso(1), "set": [SOUPS, STEWS]}


def test_no_mail_is_sent_nobody_is_rung_and_a_conductor_keeps_its_pace(three):
    three.world.conductor("roost", "roost-tools")
    three.has("bernstein", "idle", folder=three.world.home).look(0)
    code, out, _err = rods(three, "in")
    assert code == 0 and "bernstein" not in out and [what[0] for what in three.did()] == ["pace", "pace"]


def test_the_dry_run_says_it_all_and_writes_and_sets_nothing(three):
    before = tree(three.world.home)
    code, out, err = rods(three, "in", "--dry-run")
    assert (code, err, three.did()) == (0, "", []) and tree(three.world.home) == before
    assert out == ("pies-tools is at the relaxed pace already: it is left so, and rods out will not change it.\n"
                   "Would set the pace of soups-tools to relaxed.\nWould set the pace of stews-tools to relaxed.\n"
                   "Would keep that the rods are in, so that conduct check leaves the relaxed pace alone.\nDry run: nothing was set or kept.\n")


def test_in_a_second_time_sets_who_has_come_since_and_keeps_the_time_and_the_others(three):
    rods(three, "in")
    damped(three, SOUPS, STEWS).has("jams-tools", "idle").look(5)
    code, out, _err = rods(three, "in", minutes=6)
    assert code == 0 and "Set the pace of jams-tools to relaxed.\nThe rods are in since 09:41Z." in out
    assert three.state("rods.json") == {"in": True, "since": iso(1), "set": ["jams-tools", SOUPS, STEWS]}
    assert SOUPS not in out                                # it was set by the first, and rods out will set it back


def test_with_nobody_on_the_list_the_rods_are_in_all_the_same(factory):
    code, out, _err = rods(factory, "in")
    assert code == 0 and out.startswith("Nobody is on the list of who is expected at work: nobody's pace was set.\nThe rods are in since 09:41Z.")
    assert factory.state("rods.json")["in"] is True


def test_a_pace_that_cannot_be_set_is_said_and_the_others_are_set(three):
    three.world.fail("lobster-mail:pace")
    code, out, err = rods(three, "in")
    assert code == 4 and "Set the pace" not in out and "The rods are in since 09:41Z." in out
    assert err.startswith("conduct: the pace of 2 projects could not be set to relaxed: soups-tools (") and "stews-tools (" in err


NOT_IN = ("conduct: the pace of 1 project on duty was not set, since it cannot be read: jams-tools ({}). It goes on at its own pace: "
          "put that right, then run conduct rods in again\n")


def test_a_project_on_duty_that_cannot_be_read_is_named_last_and_the_others_are_set(three):
    path = unplaced(three, "jams-tools")
    code, out, err = rods(three, "in")
    assert code == 4 and err == NOT_IN.format(f"{path} is not plain UTF-8 text: save it again as UTF-8")
    assert three.did() == [("pace", SOUPS, "relaxed"), ("pace", STEWS, "relaxed")] and "The rods are in since 09:41Z." in out
    assert three.state("rods.json")["set"] == [SOUPS, STEWS]


def test_the_dry_run_names_it_too(three):
    unplaced(three, "jams-tools")
    code, out, err = rods(three, "in", "--dry-run")
    assert (code, err) == (0, "") and "Would not set the pace of jams-tools, which is on duty, since it cannot be read (" in out


def test_one_at_the_relaxed_pace_already_or_not_on_duty_or_with_no_project_is_not_named(three):
    unplaced(three, "jams-tools", pace="relaxed")
    unplaced(three, "teas-tools", duty="stale")
    three.boxes["nobody"] = entry("nobody", "fresh")
    code, out, err = rods(three, "in")
    assert (code, err) == (0, "") and not any(name in out for name in ("jams-tools", "teas-tools", "nobody"))


def test_one_on_the_list_is_set_though_it_can_no_longer_be_read(three):
    unplaced(three, SOUPS)
    assert rods(three, "in")[::2] == (0, "") and ("pace", SOUPS, "relaxed") in three.did()


def test_one_that_cannot_be_read_and_one_whose_pace_cannot_be_set_are_both_said(three):
    unplaced(three, "jams-tools")
    three.world.fail("lobster-mail:pace")
    code, _out, err = rods(three, "in")
    assert code == 4 and "the pace of 2 projects could not be set to relaxed" in err and "the pace of 1 project on duty was not set" in err


def test_a_project_on_the_list_with_no_mailbox_is_passed_over_and_said(three):
    del three.boxes[STEWS]
    code, out, _err = rods(three, "in")
    assert code == 0 and "stews-tools has no mailbox: passed over.\n" in out and three.did() == [("pace", SOUPS, "relaxed")]


@pytest.mark.parametrize("name", ["at-work.json", "rods.json"])
@pytest.mark.parametrize("way", ["in", "out"])
def test_a_file_that_cannot_be_read_stops_it_with_nothing_set(three, name, way):
    if (name, way) == ("at-work.json", "out"):
        rods(three, "in")                                  # out does not read the list: it goes by whom in set
    path = os.path.join(three.world.home, ".bernstein", name)
    with open(path, "w", encoding="utf-8") as f:
        f.write("not json")
    before = three.did()
    code, out, err = rods(three, way)
    if (name, way) == ("at-work.json", "out"):
        assert code == 0
    else:
        assert (code, out) == (4, "") and path in err and "nothing was set" in err and three.did() == before
        assert ("Move the file away and the rods count as out" in err) is (name == "rods.json")


@pytest.mark.parametrize("argv", [(), ("up",), ("in", "soups-tools"), ("in", "--dry")])
def test_anything_but_in_or_out_is_refused(factory, argv):
    code, out, err = rods(factory, *argv)
    assert (code, out) == (2, "") and "conduct --help shows the form" in err and factory.did() == []


# --- out ---

def test_out_sets_those_it_set_to_normal_and_leaves_the_rest(three):
    rods(three, "in")
    damped(three, SOUPS, STEWS)
    before = len(three.did())
    code, out, err = rods(three, "out", minutes=60)
    assert (code, err) == (0, "") and three.did()[before:] == [("pace", SOUPS, "normal"), ("pace", STEWS, "normal")]
    assert out == ("Set the pace of soups-tools to normal.\nSet the pace of stews-tools to normal.\n"
                   "The rods are out (they were in since 09:41Z).\n")
    assert three.state("rods.json") == {"in": False, "since": iso(60), "set": []}


def test_out_leaves_one_whose_pace_was_changed_meanwhile_one_that_is_dormant_and_one_that_is_gone(three):
    three.has("jams-tools", "idle").look(0)
    rods(three, "in")
    damped(three, SOUPS, STEWS)                            # jams was woken meanwhile: normal
    three.boxes[STEWS]["reported"] = {"status": "dormant", "set": iso(5), "until": None}
    del three.boxes["jams-tools"]
    three.boxes[SOUPS]["pace"] = "eager"
    before = len(three.did())
    code, out, _err = rods(three, "out", minutes=60)
    assert code == 0 and three.did()[before:] == []
    assert out == ("jams-tools has no mailbox: passed over.\nsoups-tools is at the eager pace: left so.\n"
                   "stews-tools is dormant: its pace is left relaxed, and conduct wake sets it to normal.\n"
                   "The rods are out (they were in since 09:41Z).\n")


# --- a mailbox of which it cannot be told who is on duty there (as conduct stop --all, test_stop_reaches_everybody.py) ---

def in_doubt(factory, trouble, skipped, minutes, *argv):
    """conduct rods with soups-tools' mailbox in this trouble."""
    factory.lay()
    boxes = [box for box in json.loads(read(factory.world.bin, "duty.json"))["mailboxes"] if box["mailbox"] != SOUPS]
    factory.world.listing([*boxes, *trouble], skipped=skipped)
    return factory.world.conduct("rods", *argv, now=at(minutes))


def read(*path):
    with open(os.path.join(*path), encoding="utf-8") as f:
        return f.read()


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@troubled
def test_in_sets_the_others_and_names_the_one_in_doubt_which_a_second_in_takes_up(three, trouble, skipped, why):
    code, out, err = in_doubt(three, trouble, skipped, 1, "in")
    assert (code, err) == (4, f"conduct: the pace of 1 project could not be set to relaxed: {SOUPS} ({why})\n")
    assert three.did() == [("pace", STEWS, "relaxed")] and "The rods are in since 09:41Z." in out and SOUPS not in out
    assert three.state("rods.json")["set"] == [STEWS]
    damped(three, STEWS)
    code, out, err = rods(three, "in", minutes=3)
    assert (code, err) == (0, "") and f"Set the pace of {SOUPS} to relaxed.\nThe rods are in since 09:41Z." in out
    assert three.state("rods.json")["set"] == [SOUPS, STEWS]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@troubled
def test_out_sets_the_others_and_the_rods_stay_in_for_the_one_in_doubt(three, trouble, skipped, why):
    rods(three, "in")
    damped(three, SOUPS, STEWS)
    three.did()
    code, _out, err = in_doubt(three, trouble, skipped, 5, "out")
    assert (code, err) == (4, (f"conduct: the pace of 1 project could not be set to normal: {SOUPS} ({why}); so the rods still count as in for conduct check: "
                               "run conduct rods out again\n"))
    assert ("pace", STEWS, "normal") in three.did() and ("pace", SOUPS, "normal") not in three.did()
    kept = three.state("rods.json")
    assert kept["in"] is True and kept["set"] == [SOUPS]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@troubled
@pytest.mark.parametrize("way, level", [("in", "relaxed"), ("out", "normal")])
def test_the_dry_run_names_it_too_and_sets_nothing(three, trouble, skipped, why, way, level):
    if way == "out":
        rods(three, "in")
        damped(three, SOUPS, STEWS)
    before, done = tree(three.world.home), len(three.did())
    code, out, err = in_doubt(three, trouble, skipped, 5, way, "--dry-run")
    assert (code, err) == (4, f"conduct: the pace of 1 project would not be set to {level}: {SOUPS} ({why})\n")
    assert f"Would set the pace of {STEWS} to {level}.\n" in out and SOUPS not in out
    assert len(three.did()) == done and tree(three.world.home) == before


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_one_in_doubt_that_the_rods_have_nothing_to_do_with_is_not_named(three):
    three.lay()
    boxes = json.loads(read(three.world.bin, "duty.json"))["mailboxes"]
    three.world.listing([*boxes, entry("jams-tools", changing=True)])
    code, _out, err = three.world.conduct("rods", "in", now=at(1))
    assert (code, err) == (0, "") and three.did() == [("pace", SOUPS, "relaxed"), ("pace", STEWS, "relaxed")]
    damped(three, SOUPS, STEWS).lay()
    boxes = json.loads(read(three.world.bin, "duty.json"))["mailboxes"]
    three.world.listing([*boxes, entry("jams-tools", changing=True)])
    code, out, err = three.world.conduct("rods", "out", now=at(5))
    assert (code, err) == (0, "") and "The rods are out" in out


def test_the_dry_run_of_out_changes_nothing(three):
    rods(three, "in")
    damped(three, SOUPS, STEWS)
    before, did = tree(three.world.home), three.did()
    code, out, _err = rods(three, "out", "--dry-run", minutes=60)
    assert code == 0 and tree(three.world.home) == before and three.did() == did
    assert out == ("Would set the pace of soups-tools to normal.\nWould set the pace of stews-tools to normal.\n"
                   "Would keep that the rods are out.\nDry run: nothing was set or kept.\n")


def test_out_with_the_rods_not_in_does_nothing(three):
    before = tree(three.world.home)
    assert rods(three, "out") == (0, "The rods are not in: nothing was set.\n", "") and tree(three.world.home) == before and three.did() == []


# --- the standing check, with the rods in ---

@pytest.fixture
def quiet(factory):
    """soups idle at the relaxed pace with no mail watch, the rods in."""
    factory.has(SOUPS, "idle").look(0)
    rods(factory, "in", minutes=0)
    return damped(factory.has(SOUPS, "idle", watch=False), SOUPS)


def test_a_relaxed_pace_is_left_alone_and_a_missing_mail_watch_is_no_fault(quiet):
    before = quiet.did()
    for minutes in (1, 3, 5, 7, 9):
        code, out, err = quiet.look(minutes)
        assert (code, err) == (0, "") and out == (f"{at(minutes):%Y-%m-%dT%H:%MZ}: 1 expected at work, 1 awake.\n"
                                                  "The rods are in since 09:40Z: a relaxed pace is left alone (1 project).\n"
                                                  "soups-tools: awake (idle at the relaxed pace, the rods in), 10%\n")
    assert quiet.did() == before


def test_urgent_mail_is_rung_for_as_ever_and_other_mail_only_after_an_hour(quiet):
    quiet.mail(SOUPS, (0, "stews-tools", "A question"))
    for minutes in range(4, 60, 4):
        quiet.look(minutes)
    assert not [what for what in quiet.did() if what[0] == "ring"]
    for minutes in (61, 64):
        quiet.look(minutes)
    assert [what for what in quiet.did() if what[0] == "ring"] == [("ring", f"{SOUPS} 0")]


def test_an_urgent_one_is_rung_for_after_the_usual_minutes(quiet):
    quiet.mail(SOUPS, (0, "bernstein", "Come at once")).gathers(SOUPS, -5, urgent=True)
    for minutes in (1, 4, 6, 9):
        quiet.look(minutes)
    assert [what for what in quiet.did() if what[0] == "ring"] == [("ring", f"{SOUPS} 0")]


def test_a_busy_one_with_mail_unread_is_held_up_only_after_an_hour_too(quiet):
    quiet.has(SOUPS, "busy", watch=False).mail(SOUPS, (0, "stews-tools", "A question"))
    damped(quiet, SOUPS)
    for minutes in range(4, 60, 4):
        quiet.look(minutes)
    assert not [what for what in quiet.did() if what[0] == "send"]


def test_one_that_is_gone_is_said_as_ever(quiet):
    quiet.has(SOUPS, duty=None)
    for minutes in (1, 3, 5):
        quiet.look(minutes)
    assert [what[3] for what in quiet.did() if what[0] == "send"] == ["Factory check: soups-tools is gone"]


def test_one_that_is_not_relaxed_is_judged_as_ever(quiet):
    quiet.has(SOUPS, "idle", watch=False)                  # at the normal pace: woken on purpose
    for minutes in (1, 4):
        quiet.look(minutes)
    assert [what for what in quiet.did() if what[0] == "ring"] == [("ring", f"{SOUPS} 0")]


def test_with_the_rods_out_again_a_relaxed_pace_is_set_right_as_before(quiet):
    path = os.path.join(quiet.world.home, ".bernstein", "rods.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"in": False, "since": iso(1), "set": []}, f)
    before = len(quiet.did())
    for minutes in (1, 4):
        quiet.look(minutes)
    assert ("pace", SOUPS, "normal") in quiet.did()[before:]


def test_where_it_cannot_be_read_whether_the_rods_are_in_that_is_said_and_a_relaxed_project_is_left_alone(quiet):
    path = os.path.join(quiet.world.home, ".bernstein", "rods.json")
    with open(path, "w", encoding="utf-8") as f:
        f.write("not json")
    before = [what for what in quiet.did() if what[0] != "send"]
    for minutes in (1, 4, 7):
        code, out, _err = quiet.look(minutes)
        assert code == 4 and f"NOT SEEN: {path} is not what conduct rods keeps" in out and "idle at the relaxed pace; whether the rods are in is not known" in out
    assert [what for what in quiet.did() if what[0] != "send"] == before


def test_the_json_says_since_when_the_rods_are_in_and_null_when_they_are_out(quiet):
    assert json.loads(quiet.look(1, "--json")[1])["rods_in"] == iso(0)
    rods(quiet, "out", minutes=2)
    assert json.loads(quiet.look(3, "--json")[1])["rods_in"] is None


def test_podium_says_that_the_rods_are_in_where_it_says_who_is_awake(quiet):
    from bernstein import awake
    quiet.look(1)
    look = quiet.state("check-state.json")["look"]
    for strip in (False, True):
        wrong, html = awake.block({"look": look, "why": None, "every": 1, "order": []}, at(2), strip)
        assert not wrong and "Rods in since 09:40Z · 1 expected at work, all awake" in html
        gone = dict(look, awake=0, projects=[dict(look["projects"][0], awake=False)])
        assert "Rods in since 09:40Z" in awake.block({"look": gone, "why": None, "every": 1, "order": []}, at(2), strip)[1]
        assert "Rods in" not in awake.block({"look": dict(look, rods_in=None), "why": None, "every": 1, "order": []}, at(2), strip)[1]
        older = {key: value for key, value in look.items() if key != "rods_in"}
        assert awake.block({"look": older, "why": None, "every": 1, "order": []}, at(2), strip)[0] is False
    late = awake.block({"look": look, "why": None, "every": 1, "order": []}, at(1440), False)[1]
    assert "Rods in since 09:40Z on 18 October" in late


def test_where_it_cannot_be_kept_in_sets_nobody_and_out_says_what_the_check_still_believes(three, monkeypatch):
    def refuse(path, change):
        raise rods_kept.NotKept(f"another run holds {path}")
    with monkeypatch.context() as patched:
        patched.setattr(rods_kept, "keep", refuse)
        code, out, err = rods(three, "in")
        assert code == 4 and "Set the pace" not in out and err.endswith("rods.json: nothing was set\n") and three.did() == []
    rods(three, "in")
    damped(three, SOUPS, STEWS)
    monkeypatch.setattr(rods_kept, "keep", refuse)
    code, out, err = rods(three, "out")
    assert code == 4 and "Set the pace of soups-tools to normal." in out and "The rods are out" not in out
    assert err.endswith("rods.json; so the rods still count as in for conduct check: run conduct rods out again\n") and "could not be set" not in err


# --- after gardener's fresh reading, 25 December 2026 ---

@pytest.mark.parametrize("kept", [True, False])
def test_out_says_what_was_done_and_keeps_the_rods_in_for_those_that_failed(three, monkeypatch, kept):
    rods(three, "in")
    damped(three, SOUPS, STEWS)
    three.world.fail("lobster-mail:pace")
    if not kept:
        def refuse(path, change):
            raise rods_kept.NotKept(f"{path} cannot be written (No space left on device)")
        monkeypatch.setattr(rods_kept, "keep", refuse)
    code, out, err = rods(three, "out", minutes=60)
    assert code == 4 and "The rods are out" not in out and "the paces are set" not in err
    assert err.startswith("conduct: the pace of 2 projects could not be set to normal: soups-tools (") and "stews-tools (" in err
    assert ("cannot be written (No space left on device)" in err) is not kept
    assert err.endswith("so the rods still count as in for conduct check: run conduct rods out again\n")
    assert three.state("rods.json") == {"in": True, "since": iso(1), "set": [SOUPS, STEWS]}


def test_a_second_out_takes_up_only_those_that_failed(three):
    rods(three, "in")
    damped(three, SOUPS, STEWS)
    three.world.fail("lobster-mail:pace")
    rods(three, "out", minutes=60)
    three.world.fail()
    three.boxes[SOUPS]["pace"] = "normal"
    code, out, _err = rods(three, "out", minutes=61)
    assert code == 0 and out == ("soups-tools is at the normal pace: left so.\nSet the pace of stews-tools to normal.\n"
                                 "The rods are out (they were in since 09:41Z).\n")
    assert three.state("rods.json")["in"] is False


def test_a_relaxed_session_is_rung_with_a_line_that_asks_for_no_mail_watch(quiet):
    quiet.mail(SOUPS, (0, "bernstein", "Come at once")).gathers(SOUPS, -5, urgent=True)
    quiet.look(4)
    quiet.look(6)
    assert "with this line: " + bell.RELAXED[0] in quiet.look(9, "--dry-run")[1]
    quiet.look(9)
    (call,) = [c for c in quiet.world.calls() if c["prog"] == "claude" and c["args"][0] == "-p"]
    (data,) = [line for line in call["stdin"].splitlines() if line.startswith("{")]
    assert json.loads(data)["message"] == bell.RELAXED[0]


def test_a_start_that_waits_unread_is_rung_for_as_ever(quiet):
    quiet.mail(SOUPS, (0, "bernstein", "Start: soups-tools"))
    for minutes in (4, 6, 9):
        quiet.look(minutes)
    assert [what for what in quiet.did() if what[0] == "ring"] == [("ring", f"{SOUPS} 0")]


def test_one_at_the_eager_pace_is_told_apart_for_out_makes_it_normal(three):
    three.boxes[SOUPS]["pace"] = "eager"
    assert "soups-tools is at the eager pace: rods out will set it to normal.\nSet the pace of soups-tools to relaxed.\n" in rods(three, "in")[1]
