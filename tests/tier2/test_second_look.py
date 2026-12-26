"""The second look at a session at the relaxed pace that was in a turn when conduct sent it a message (bernstein's trial of 26 December 2026): it looks at its mail
when its turn ends, but may have looked already, and the message then lay unread. It is rung once its turn is over and the message still unread, never
in the turn: a line that waits behind a turn in which the session hands over would make it take its duty back. claude is the stand-in; all is invented."""

import json
import os

import pytest
from conftest import write_tree
from test_conduct_live import DORMANT, NAME, listed
from test_conduct_ring import RANG, VERBS, WORD, claw, ran, sent, watching
from test_conduct_status import entry
from test_notice import waits_unread
from test_on_its_account import acts, away
from test_other_account import SOUPS, STEWS
from test_two_accounts import A, B, alive, two

from bernstein import bell, conduct

SHORT = "0a1b2c3d"
ENDED = [{"type": "user", "message": {"content": "private"}},
         {"type": "assistant", "message": {"stop_reason": "end_turn", "content": [{"type": "text", "text": "private"}]}}]
AT_WORK = [*ENDED, {"type": "user", "message": {"content": "private"}}]


def talk(world, lines, sid=A, root=None):
    """The transcript of a session, with these lines."""
    write_tree(root or os.path.join(world.home, ".claude"), {f"projects/-invented/{sid}.jsonl": "".join(json.dumps(line) + "\n" for line in lines)})


def unread(world, verb="stop", name=SOUPS):
    waits_unread(world, name, f"m-{name}", "x", subject=f"{WORD[verb]}: x")


def is_read(world, name=SOUPS):
    os.remove(os.path.join(world.bin, f"list-new-{name}.json"))


READ_THEN = ("It is read when that turn ends, if the session looks at its mail then. For one that does not, once its turn is over and it is still on duty "
             "(conduct status): ")
NOT_SEEN = "conduct: the Stop message was sent to soups-tools and was not seen to be read: {}, so nothing was rung\n"


class Steps:
    """A sleep that does one thing at each wait, and counts them."""

    def __init__(self, *does):
        self.does, self.waited = list(does), []

    def __call__(self, seconds):
        self.waited.append(seconds)
        if self.does:
            self.does.pop(0)()


def nothing():
    pass


def in_a_turn(world, **how):
    """soups-tools at the relaxed pace on duty, its one session in a turn, and the message unread; a step that ends the turn."""
    folder = claw(world, "fresh", pace="relaxed", status="busy")
    unread(world, **how)
    return lambda: world.live([listed(folder, name=NAME)])


@pytest.mark.parametrize("verb", VERBS)
def test_it_is_rung_once_its_turn_is_over_and_the_message_still_unread(world, verb):
    sleep = Steps(nothing, in_a_turn(world, verb=verb))
    code, out, err = world.conduct(verb, SOUPS, sleep=sleep)
    assert (code, err) == (0, "") and out.endswith(RANG) and sent(world) == [(SOUPS, WORD[verb])]
    assert len(ran(world, "-p")) == 1 and sleep.waited == [10, 10]


@pytest.mark.parametrize("verb", VERBS)
def test_one_that_reads_it_in_its_turn_is_not_rung_and_not_waited_for(world, verb):
    in_a_turn(world, verb=verb)
    sleep = Steps(nothing, lambda: is_read(world))
    code, out, err = world.conduct(verb, SOUPS, sleep=sleep)
    assert (code, err) == (0, "") and "Rang" not in out and ran(world, "-p") == [] and sleep.waited == [10, 10]


@pytest.mark.parametrize("verb", VERBS)
def test_one_still_in_its_turn_after_a_minute_is_named_and_the_run_is_not_done(world, verb):
    in_a_turn(world, verb=verb)
    sleep = Steps()
    code, _, err = world.conduct(verb, SOUPS, sleep=sleep)
    assert code == 6 and ran(world, "-p") == [] and sleep.waited == [10] * 6
    assert err == (f"conduct: the {WORD[verb]} message lies unread in the mailbox of 1 project whose session is still in a turn: soups-tools. "
                   + READ_THEN + "conduct ring soups-tools\n")


@pytest.mark.parametrize("status, why", [("waiting", "its session waits for an answer, and reads nothing before it has one"),
                                         (None, "whether its session's turn is over is not known")])
def test_one_at_a_question_and_one_of_which_that_is_not_known_are_named_as_that(world, status, why):
    claw(world, "fresh", pace="relaxed", status=status)
    unread(world)
    assert world.conduct("stop", SOUPS)[::2] == (6, NOT_SEEN.format(why)) and ran(world, "-p") == []


def test_one_that_has_handed_over_meanwhile_is_never_rung(world):
    over = in_a_turn(world)

    def hands_over():
        over()
        world.listing([entry(SOUPS, None, handover=True, pace="relaxed")])
    code, out, err = world.conduct("stop", SOUPS, sleep=Steps(hands_over))
    assert (code, err) == (0, "") and ran(world, "-p") == [] and out.endswith(f"{SOUPS} has handed over by now: it was not rung.\n")


def test_a_ring_that_fails_then_is_a_failure_as_ever(world):
    over = in_a_turn(world)
    world.fail("claude:-p")
    code, _, err = world.conduct("stop", SOUPS, sleep=Steps(over))
    assert code == 6 and "the Stop message was sent to soups-tools, but its session" in err and "was not rung" in err and "lies unread" not in err


@pytest.mark.parametrize("how, why", [
    ("gone", "no session is alive in its folder"),
    ("duty", "whether it has handed over is not known (the duty listing could not be read)"),
    ("no entry", "whether it has handed over is not known (the duty listing could not be read)")])
def test_nobody_is_rung_who_is_gone_or_of_whom_it_is_not_known_whether_it_has_handed_over(world, how, why):
    kept_from_being_rung(world, how, why)


@pytest.mark.parametrize("how, why", [
    ("several", f'2 sessions are alive in its folder ("{NAME}", idle; "second", idle): which to ring is not clear'),
    ("listing", "whether its session is alive is not known (the listing of live sessions could not be read: claude agents --json failed (exit 1))"),
    ("mailbox", "whether it was read is not known (its mailbox could not be listed)")])
def test_whatever_keeps_it_from_being_rung_is_said(world, how, why):
    kept_from_being_rung(world, how, why)


def kept_from_being_rung(world, how, why):
    in_a_turn(world)
    folder = os.path.join(world.code, SOUPS)
    does = {"gone": lambda: world.live([]), "several": lambda: world.live([listed(folder, name=NAME), listed(folder, name="second", sid=B)]),
            "listing": lambda: world.fail("claude:agents"), "mailbox": lambda: world.fail("lobster-mail:list"),
            "duty": lambda: (world.live([listed(folder, name=NAME)]), world.fail("lobster-mail:duty")),
            "no entry": lambda: (world.live([listed(folder, name=NAME)]), world.listing([]))}[how]
    code, _, err = world.conduct("stop", SOUPS, sleep=Steps(does))
    assert (code, err) == (6, NOT_SEEN.format(why)) and ran(world, "-p") == []


@pytest.mark.parametrize("verb", VERBS)
@pytest.mark.parametrize("sessions, why", [(0, "no session is alive in its folder"),
                                           (2, f'2 sessions are alive in its folder ("{NAME}", idle; "second 1", idle): which to ring is not clear')])
def test_with_none_or_several_there_from_the_first_an_unread_message_is_said_too(world, sessions, why, verb):
    """Where it was read all the same nothing is: test_conduct_ring.py has that."""
    claw(world, "fresh", pace="relaxed", sessions=sessions)
    unread(world, verb=verb)
    code, _, err = world.conduct(verb, SOUPS)
    assert (code, err) == (6, NOT_SEEN.format(why).replace("Stop", WORD[verb])) and ran(world, "-p") == []


def test_the_dry_run_says_that_nobody_is_there_to_read_it(world):
    claw(world, "fresh", pace="relaxed", sessions=0)
    code, out, err = world.conduct("stop", SOUPS, "--dry-run")
    assert (code, err) == (0, "") and "No session is alive in the folder of soups-tools: the message would lie unread.\n" in out


# --- what changes while others are rung ---

def two_whose_turns_end_together(world, monkeypatch, meanwhile):
    """jams-tools and pies-tools, whose turns end in the same wait; meanwhile(folder of pies-tools) happens while jams-tools is rung. The names rung."""
    jams, pies = (world.project(name, "code", sister="") for name in ("jams-tools", "pies-tools"))
    world.listing([entry(name, "fresh", pace="relaxed") for name in ("jams-tools", "pies-tools")])
    world.live([listed(jams, name="j", status="busy"), listed(pies, name="p", status="busy")])
    unread(world, name="jams-tools")
    unread(world, name="pies-tools")
    rung = []

    def ring(_claude, session, _every, _env):
        rung.append(session["name"])
        if len(rung) == 1:
            meanwhile(pies)
        return "rung", None
    monkeypatch.setattr(bell, "ring", ring)
    return rung, lambda: world.live([listed(jams, name="j"), listed(pies, name="p")])


def test_one_that_hands_over_while_another_is_rung_is_not_rung(world, monkeypatch):
    rung, over = two_whose_turns_end_together(world, monkeypatch, lambda _pies: world.listing(
        [entry("jams-tools", "fresh", pace="relaxed"), entry("pies-tools", None, handover=True)]))
    code, out, err = world.conduct("stop", "--all", "--keep", sleep=Steps(over))
    assert (code, err, rung) == (0, "", ["j"]) and "pies-tools has handed over by now: it was not rung.\n" in out


def test_one_that_begins_a_new_turn_while_another_is_rung_is_not_rung_in_it(world, monkeypatch):
    rung, over = two_whose_turns_end_together(world, monkeypatch, lambda pies: world.live([listed(pies, name="p", status="busy")]))
    code, _, err = world.conduct("stop", "--all", "--keep", sleep=Steps(over, nothing, lambda: is_read(world, "pies-tools")))
    assert (code, err, rung) == (0, "", ["j"])


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("meanwhile", ["starts its watch again", "begins a turn", "is made dormant"])
def test_at_the_normal_pace_too_one_that_needs_no_ring_any_more_gets_none_in_the_first_round(world, monkeypatch, meanwhile):
    jams, pies = (world.project(name, "code", sister="") for name in ("jams-tools", "pies-tools"))
    world.listing([entry(name, "fresh") for name in ("jams-tools", "pies-tools")])
    world.live([listed(jams, name="j"), listed(pies, name="p")])
    unread(world, name="pies-tools")
    rung = []

    def ring(_claude, session, _every, _env):
        rung.append(session["name"])
        if meanwhile == "starts its watch again":
            world.processes(watching("pies-tools"))
        elif meanwhile == "begins a turn":
            world.live([listed(jams, name="j"), listed(pies, name="p", status="busy")])
        else:
            world.listing([entry("jams-tools", "fresh"), entry("pies-tools", "fresh", reported=DORMANT)])
        return "rung", None
    monkeypatch.setattr(bell, "ring", ring)
    sleep = Steps()
    code, _out, err = world.conduct("stop", "--all", "--keep", sleep=sleep)
    assert (code, err, rung, sleep.waited) == (0, "", ["j"], [])


def test_in_the_first_round_too_nobody_is_rung_of_whom_it_is_not_known_whether_it_has_handed_over(world, monkeypatch):
    folder = claw(world)
    unread(world)
    seen, listing = [], conduct.duty_now
    monkeypatch.setattr(conduct, "duty_now", lambda *given: seen.append(1) or (listing(*given) if len(seen) > 1 else None))
    sleep = Steps()
    code, out, err = world.conduct("stop", "--all", "--keep", sleep=sleep)
    assert (code, err) == (0, "") and folder and out.count("Rang soups-tools's session") == 1 and sleep.waited == [10]


def test_without_the_bell_there_is_no_second_look(world):
    in_a_turn(world)
    sleep = Steps()
    code, out, err = world.conduct("stop", SOUPS, "--no-ring", sleep=sleep)
    assert (code, err, sleep.waited) == (0, "", []) and ran(world, "-p") == [] and "ring" not in out


def test_the_dry_run_says_that_it_would_be_rung_later_and_waits_for_nothing(world):
    in_a_turn(world)
    sleep = Steps()
    code, out, err = world.conduct("stop", SOUPS, "--dry-run", sleep=sleep)
    assert (code, err, sleep.waited) == (0, "", []) and ran(world, "-p") == []
    assert f'Would ring soups-tools\'s session ("{NAME}", busy) once its turn is over, if the message is still unread then.\n' in out


def test_with_a_wait_it_is_looked_at_as_long_as_the_handover_is_waited_for(world):
    over = in_a_turn(world)

    def hands_over():
        is_read(world)
        world.listing([entry(SOUPS, None, handover=True, pace="relaxed")])
    sleep = Steps(*[nothing] * 8, over, hands_over)
    code, out, err = world.conduct("stop", SOUPS, "--wait", "300", sleep=sleep)
    assert (code, err) == (0, "") and out.endswith(RANG + f"{SOUPS} has handed over.\n") and sleep.waited == [10] * 10


def test_a_wait_that_runs_out_names_it_as_well(world):
    in_a_turn(world)
    code, _, err = world.conduct("stop", SOUPS, "--wait", "10")
    assert code == 5 and err.startswith("conduct: after 10 seconds, still on duty: soups-tools\nconduct: the Stop message lies unread in the mailbox of 1 project")


# --- claude's word "busy" for a session in the background ---

def behind(world, lines, pace="relaxed"):
    """soups-tools' one session in the background, listed busy, with this transcript."""
    folder = claw(world, "fresh", pace=pace)
    world.live([listed(folder, name=NAME, sid=A, kind="background", short=SHORT, status="busy")])
    if lines:
        talk(world, lines)
    unread(world)
    return folder


@pytest.mark.parametrize("pace", ["relaxed", "normal"])
def test_one_in_the_background_whose_turn_is_over_is_rung_at_once_though_listed_busy(world, pace):
    """Its keep-warm runs, or another command of its own. At the normal pace no mail watch of its runs."""
    behind(world, ENDED, pace)
    sleep = Steps()
    code, out, err = world.conduct("stop", SOUPS, "--keep", sleep=sleep)
    assert (code, err, sleep.waited) == (0, "", [])
    assert out.endswith(f'Rang soups-tools\'s session ("{NAME}", idle, background): the line was delivered.\n')


def test_at_the_normal_pace_one_whose_watch_runs_is_not_rung(world):
    behind(world, ENDED, "normal")
    world.processes(watching(SOUPS))
    code, out, _ = world.conduct("stop", SOUPS, "--keep")
    assert code == 0 and "Rang" not in out


@pytest.mark.parametrize("lines", [AT_WORK, None])
def test_one_in_the_background_in_a_turn_or_with_no_transcript_is_looked_at_again(world, lines):
    behind(world, lines)
    code, out, err = world.conduct("stop", SOUPS, "--keep", sleep=Steps(nothing, lambda: talk(world, ENDED)))
    assert (code, err) == (0, "") and "the line was delivered.\n" in out and len(ran(world, "-p")) == 1


def test_of_one_opened_in_the_app_the_listing_is_believed(world):
    folder = claw(world, "fresh", pace="relaxed")
    world.live([listed(folder, name=NAME, sid=A, status="busy")])
    talk(world, ENDED)
    unread(world)
    assert world.conduct("stop", SOUPS)[0] == 6 and ran(world, "-p") == []


# --- everybody ---

def test_with_all_each_is_rung_on_its_own_account_and_those_in_a_turn_are_named_last_with_their_number(world):
    (stews, soups), account = two(world)
    more = [world.project(name, "code", sister="") for name in ("jams-tools", "pies-tools")]
    world.listing([entry(name, "fresh", pace="relaxed") for name in (STEWS, SOUPS, "jams-tools", "pies-tools")])
    world.live([away(stews, A, "at work", "busy")], "second")
    world.live([alive(soups, B, "soups 1"), *(alive(folder, None, "more", status="busy") for folder in more)])
    talk(world, AT_WORK, root=account)
    for name in (STEWS, "jams-tools", "pies-tools"):
        unread(world, name=name)
    sleep = Steps(lambda: talk(world, ENDED, root=account))
    code, out, err = world.conduct("stop", "--all", "--keep", sleep=sleep)
    assert code == 6 and len(sent(world)) == 4 and acts(world) == [("-p", None), ("-p", account)] and sleep.waited == [10] * 6
    assert "Rang stews-tools's session" in out
    assert err == ("conduct: the Stop message lies unread in the mailbox of 2 projects whose session is still in a turn: jams-tools, pies-tools. "
                   + READ_THEN + "conduct ring jams-tools pies-tools\n")


def test_one_listing_of_each_account_is_read_at_each_look(world):
    folders = [world.project(name, "code", sister="") for name in ("jams-tools", "pies-tools")]
    world.listing([entry(name, "fresh", pace="relaxed") for name in ("jams-tools", "pies-tools")])
    world.live([listed(folder, name="x", status="busy") for folder in folders])
    unread(world, name="jams-tools")
    unread(world, name="pies-tools")
    world.conduct("stop", "--all")
    assert len(ran(world, "agents")) == 1 + 6 + 2                     # the first look, six more, and the endings' own of each project
