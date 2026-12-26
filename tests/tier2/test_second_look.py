"""The second look at a session at the relaxed pace that was in a turn when conduct sent it a message (bernstein's trial of 26 December 2026): it looks at its mail
when its turn ends, but may have looked already, and the message then lay unread. It is rung once its turn is over and the message still unread, never
in the turn: a line that waits behind a turn in which the session hands over would make it take its duty back. claude is the stand-in; all is invented."""

import json
import os

import pytest
from conftest import write_tree
from test_conduct_live import NAME, listed
from test_conduct_ring import RANG, VERBS, WORD, claw, ran, sent, watching
from test_conduct_status import entry
from test_notice import waits_unread
from test_on_its_account import acts, away
from test_other_account import SOUPS, STEWS
from test_two_accounts import A, B, alive, two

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


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("verb", VERBS)
def test_it_is_rung_once_its_turn_is_over_and_the_message_still_unread(world, verb):
    sleep = Steps(nothing, in_a_turn(world, verb=verb))
    code, out, err = world.conduct(verb, SOUPS, sleep=sleep)
    assert (code, err) == (0, "") and out.endswith(RANG) and sent(world) == [(SOUPS, WORD[verb])]
    assert len(ran(world, "-p")) == 1 and sleep.waited == [10, 10]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("verb", VERBS)
def test_one_that_reads_it_in_its_turn_is_not_rung_and_not_waited_for(world, verb):
    in_a_turn(world, verb=verb)
    sleep = Steps(nothing, lambda: is_read(world))
    code, out, err = world.conduct(verb, SOUPS, sleep=sleep)
    assert (code, err) == (0, "") and "Rang" not in out and ran(world, "-p") == [] and sleep.waited == [10, 10]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("verb", VERBS)
def test_one_still_in_its_turn_after_a_minute_is_named_and_the_run_is_not_done(world, verb):
    in_a_turn(world, verb=verb)
    sleep = Steps()
    code, _, err = world.conduct(verb, SOUPS, sleep=sleep)
    assert code == 6 and ran(world, "-p") == [] and sleep.waited == [10] * 6
    assert err == (f"conduct: the {WORD[verb]} message lies unread in the mailbox of 1 project whose session is still in a turn: soups-tools. It is read when that "
                   "turn ends, if the session looks at its mail then; for one that does not: conduct ring NAME\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_one_at_a_question_is_named_too(world):
    folder = claw(world, "fresh", pace="relaxed", status="waiting")
    unread(world)
    assert world.conduct("stop", SOUPS)[0] == 6 and folder and ran(world, "-p") == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_one_that_has_handed_over_meanwhile_is_never_rung(world):
    over = in_a_turn(world)

    def hands_over():
        over()
        world.listing([entry(SOUPS, None, handover=True, pace="relaxed")])
    code, out, err = world.conduct("stop", SOUPS, sleep=Steps(hands_over))
    assert (code, err) == (0, "") and ran(world, "-p") == [] and out.endswith(f"{SOUPS} has handed over by now: it was not rung.\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_ring_that_fails_then_is_a_failure_as_ever(world):
    over = in_a_turn(world)
    world.fail("claude:-p")
    code, _, err = world.conduct("stop", SOUPS, sleep=Steps(over))
    assert code == 6 and "the Stop message was sent to soups-tools, but its session" in err and "was not rung" in err and "lies unread" not in err


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("how, why", [
    ("gone", "no session is alive in its folder any more"),
    ("several", f'2 sessions are alive in its folder ("{NAME}", idle; "second", idle): which to ring is not clear'),
    ("listing", "whether its session is alive is not known (the listing of live sessions could not be read: claude agents --json failed (exit 1))"),
    ("mailbox", "whether it was read is not known (its mailbox could not be listed)")])
def test_whatever_keeps_it_from_being_rung_is_said(world, how, why):
    in_a_turn(world)
    folder = os.path.join(world.code, SOUPS)
    does = {"gone": lambda: world.live([]), "several": lambda: world.live([listed(folder, name=NAME), listed(folder, name="second", sid=B)]),
            "listing": lambda: world.fail("claude:agents"), "mailbox": lambda: world.fail("lobster-mail:list")}[how]
    code, _, err = world.conduct("stop", SOUPS, sleep=Steps(does))
    assert (code, err) == (6, f"conduct: the Stop message was sent to soups-tools and was not seen to be read: {why}, so nothing was rung\n")
    assert ran(world, "-p") == []


def test_without_the_bell_there_is_no_second_look(world):
    in_a_turn(world)
    sleep = Steps()
    code, out, err = world.conduct("stop", SOUPS, "--no-ring", sleep=sleep)
    assert (code, err, sleep.waited) == (0, "", []) and ran(world, "-p") == [] and "ring" not in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_dry_run_says_that_it_would_be_rung_later_and_waits_for_nothing(world):
    in_a_turn(world)
    sleep = Steps()
    code, out, err = world.conduct("stop", SOUPS, "--dry-run", sleep=sleep)
    assert (code, err, sleep.waited) == (0, "", []) and ran(world, "-p") == []
    assert f'Would ring soups-tools\'s session ("{NAME}", busy) once its turn is over, if the message is still unread then.\n' in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_with_a_wait_it_is_looked_at_as_long_as_the_handover_is_waited_for(world):
    over = in_a_turn(world)

    def hands_over():
        is_read(world)
        world.listing([entry(SOUPS, None, handover=True, pace="relaxed")])
    sleep = Steps(*[nothing] * 8, over, hands_over)
    code, out, err = world.conduct("stop", SOUPS, "--wait", "300", sleep=sleep)
    assert (code, err) == (0, "") and out.endswith(RANG + f"{SOUPS} has handed over.\n") and sleep.waited == [10] * 10


@pytest.mark.xfail(strict=True, reason="waiting for the code")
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


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("pace", ["relaxed", "normal"])
def test_one_in_the_background_whose_turn_is_over_is_rung_at_once_though_listed_busy(world, pace):
    """Its keep-warm runs, or another command of its own. At the normal pace no mail watch of its runs."""
    behind(world, ENDED, pace)
    sleep = Steps()
    code, out, err = world.conduct("stop", SOUPS, "--keep", sleep=sleep)
    assert (code, err, sleep.waited) == (0, "", [])
    assert out.endswith(f'Rang soups-tools\'s session ("{NAME}", busy, background): the line was delivered.\n')


def test_at_the_normal_pace_one_whose_watch_runs_is_not_rung(world):
    behind(world, ENDED, "normal")
    world.processes(watching(SOUPS))
    code, out, _ = world.conduct("stop", SOUPS, "--keep")
    assert code == 0 and "Rang" not in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("lines", [AT_WORK, None])
def test_one_in_the_background_in_a_turn_or_with_no_transcript_is_looked_at_again(world, lines):
    behind(world, lines)
    code, out, err = world.conduct("stop", SOUPS, "--keep", sleep=Steps(nothing, lambda: talk(world, ENDED)))
    assert (code, err) == (0, "") and "the line was delivered.\n" in out and len(ran(world, "-p")) == 1


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_of_one_opened_in_the_app_the_listing_is_believed(world):
    folder = claw(world, "fresh", pace="relaxed")
    world.live([listed(folder, name=NAME, sid=A, status="busy")])
    talk(world, ENDED)
    unread(world)
    assert world.conduct("stop", SOUPS)[0] == 6 and ran(world, "-p") == []


# --- everybody ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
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
    assert err == ("conduct: the Stop message lies unread in the mailbox of 2 projects whose session is still in a turn: jams-tools, pies-tools. It is read when that turn "
                   "ends, if the session looks at its mail then; for one that does not: conduct ring NAME\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_one_listing_of_each_account_is_read_at_each_look(world):
    folders = [world.project(name, "code", sister="") for name in ("jams-tools", "pies-tools")]
    world.listing([entry(name, "fresh", pace="relaxed") for name in ("jams-tools", "pies-tools")])
    world.live([listed(folder, name="x", status="busy") for folder in folders])
    unread(world, name="jams-tools")
    unread(world, name="pies-tools")
    world.conduct("stop", "--all")
    assert len(ran(world, "agents")) == 1 + 6 + 2                     # the first look, six more, and the endings' own of each project
