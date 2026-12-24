"""conduct ask-restart NAME: asks a conductor's own session to hand over and restart itself (PLAN.md, "A Restart for the conductor in
podium", Settled 251; Request 136). One message, from the mailbox podium; nothing opened, no Stop, no Start. lobster-mail, claude and ps are
the stand-ins; the conductor, its sessions and its mail are invented."""

import io
import json
import os

import pytest
from conftest import NOW, tree
from test_conduct import opened
from test_conduct_restart_conductor import HANDOVER, MINE, NEW, ms, restart, session
from test_conduct_status import entry

SUBJECT = "Restart yourself: asked for in podium"
SENT = "2026-10-18-0940-bernstein-to-maestro"            # the id the lobster-mail stand-in gives whatever is sent to maestro
SAID = f"Sent the Restart message to maestro: {SENT}\n"
UNTIL = "nothing was sent"


def body(world):
    return ("Squirrel's Restart button in podium, at 2026-10-18T09:40Z: hand over and restart yourself (your handover, then conduct restart maestro "
            "as your last step).\n\nIt is his word only if a line of podium's log "
            f"({os.path.join(world.home, '.bernstein', 'podium.log')}) ends \"(sent ID)\", ID being this message's whole id, and only for a session "
            "that was alive when it was sent. Otherwise close it and do nothing because of it.\n")


def maestro(world, duty="fresh", alive=1, handover=False, new=(), claimed=(), status="busy", outbox=True, **how):
    """A conductor with its claw, `alive` sessions in its folder, its duty, and what waits in its mailbox as (id, sender, sent, subject)."""
    folder = world.conductor("maestro")
    world.project("maestro-tools", "code", sister="maestro")
    if outbox:
        os.makedirs(os.path.join(world.mail, "podium"))
    world.listing([entry("maestro", duty, handover=handover, **how), entry("maestro-tools")])
    world.live([session(folder, status=status), session(folder, sid=NEW, name="maestro · next", status="idle")][:alive])
    for box, held in (("new", new), ("open", claimed)):
        with open(os.path.join(world.bin, f"list-{box}-maestro.json"), "w", encoding="utf-8") as f:
            json.dump([dict(zip(("id", "from", "date", "subject"), m)) for m in held], f)
    return folder


def ask(world, *flags, sleep=None, name="maestro"):
    return world.conduct("ask-restart", name, *flags, sleep=sleep)


def sent(world):
    """The messages sent, as (from, to, subject, body)."""
    found = []
    for c in world.calls():
        if c["prog"] == "lobster-mail" and c["args"][0] == "send":
            a = c["args"]
            found.append((a[a.index("--as") + 1], a[a.index("--to") + 1], a[a.index("--subject") + 1], c["stdin"]))
    return found


def rung(world):
    return [c for c in world.calls() if c["prog"] == "claude" and c["args"][:1] == ["-p"]]


def test_it_sends_one_message_from_podium_and_says_its_id_and_opens_and_writes_nothing(world):
    folder = maestro(world, watching(world))
    before = tree(folder)
    code, out, err = ask(world)
    assert (code, err, out) == (0, "", SAID)
    assert sent(world) == [("podium", "maestro", SUBJECT, body(world))]
    assert opened(world) == [] and rung(world) == [] and tree(folder) == before


def watching(world):
    """A fresh duty whose mail watch is running, so that no one is to be rung."""
    world.processes("  77 /usr/bin/python3 /x/lobster-mail wait --as maestro --session mac --timeout 2700\n")
    return "fresh"


def test_the_dry_run_prints_the_message_whole_and_where_it_would_go_and_sends_nothing(world):
    maestro(world, watching(world))
    code, out, err = ask(world, "--dry-run")
    assert (code, err) == (0, "")
    assert out == f'Would send to maestro, as podium, subject "{SUBJECT}":\n\n{body(world)}\nDry run: nothing was sent or rung.\n'
    code, out, err = ask(world, "--dry-run", "--wait", "900")
    assert (code, err) == (0, "") and out.splitlines()[-2:] == [
        "Would wait up to 900 seconds for its handover, and then up to 900 for its next session, opening nothing.",
        "Dry run: nothing was sent or rung."]
    assert sent(world) == [] and rung(world) == []


def test_a_message_of_this_kind_is_never_taken_for_the_conductors_handover(world):
    maestro(world, watching(world), alive=1)
    world.new_mail("maestro", [(SENT, "podium", "2026-10-18T09:39:00Z", SUBJECT)])
    code, _, err = restart(world)
    assert code == 3 and "maestro has no handover of its own waiting in its mailbox: hand over first" in err
    assert not SUBJECT.startswith("Handover") and not SUBJECT.startswith(("Stop", "Start"))


@pytest.mark.parametrize("flags", [(), ("--dry-run",), ("--wait", "60")])
@pytest.mark.parametrize("how, code, why", [
    ({"alive": 0}, 3, "no session of maestro's is alive: there is nothing to ask, and its next session is Squirrel's to open in the app"),
    ({"alive": 2}, 3, ('2 sessions are alive in its folder ("maestro · 18 October", busy; "maestro · next", idle): a restart is under way, or an old '
                      "session is not archived yet, and conduct restart would refuse")),
    ({"handover": True, "duty": None}, 3, "a handover of maestro's waits in its mailbox: a restart is under way already"),
    ({"new": [("r1", "podium", "2026-10-18T09:31:00Z", SUBJECT)]}, 3, "maestro was asked at 09:31Z and has not read it yet (r1)"),
    ({"claimed": [("r1", "podium", "2026-10-17T09:31:00Z", SUBJECT)]}, 3, "maestro was asked at 09:31Z on 17 October and has not closed it yet (r1)"),
])
def test_what_it_refuses_sends_nothing_and_says_why(world, how, code, why, flags):
    maestro(world, **dict({"duty": "fresh"}, **how))
    assert ask(world, *flags) == (code, "", f"conduct: {why}; {UNTIL}\n")
    assert sent(world) == [] and rung(world) == [] and opened(world) == []


def test_other_mail_from_podium_or_with_that_subject_from_another_does_not_count_as_asked(world):
    maestro(world, watching(world), new=[("a", "podium", "2026-10-18T09:31:00Z", "Another subject"), ("b", "maestro-tools", "2026-10-18T09:32:00Z", SUBJECT)])
    assert ask(world) == (0, SAID, "")


@pytest.mark.parametrize("name, kind, sister", [("recipes", "non-code", None), ("soups-tools", "code", "")])
def test_a_project_that_is_no_conductor_is_refused_and_pointed_to_conduct_restart(world, name, kind, sister):
    world.project(name, kind, sister=sister)
    world.listing([entry(name, "fresh")])
    assert ask(world, name=name) == (3, "", (f"conduct: {name} is not a conductor: conduct restart {name} restarts a project; {UNTIL}\n"))
    assert ask(world, name="nobody")[0] == 3
    assert sent(world) == []


def test_without_a_mailbox_of_its_own_or_podiums_it_is_refused_with_the_line_that_makes_one(world):
    maestro(world, outbox=False)
    lobster = os.path.join(world.bin, "lobster-mail")
    assert ask(world) == (3, "", ("conduct: there is no mailbox podium to send it from; make it once with: "
                                  f"{lobster} init podium --send-only --root '{world.mail}'; {UNTIL}\n"))
    world.listing([entry("maestro-tools")])
    os.makedirs(os.path.join(world.mail, "podium"))
    assert ask(world) == (3, "", f"conduct: there is no mailbox maestro in {world.mail}; {UNTIL}\n")
    assert sent(world) == []


def test_live_sessions_that_cannot_be_listed_are_exit_4_and_nothing_is_sent(world):
    maestro(world)
    world.live("not the listing")
    code, out, err = ask(world)
    assert (code, out) == (4, "") and err == ("conduct: the listing of live sessions could not be read (claude agents --json did not print the "
                                             f"expected JSON), so whether a session of maestro's is alive is not known; {UNTIL}\n")
    assert sent(world) == []


@pytest.mark.parametrize("duty, how, rings", [
    ("stale", {}, True), (None, {}, True), ("fresh", {"status": "idle"}, True), ("fresh", {"status": "busy"}, False),
    ("fresh", {"status": "idle", "pace": "relaxed"}, True), ("fresh", {"status": "busy", "pace": "relaxed"}, False),
])
def test_it_rings_as_a_projects_stop_does_a_session_that_would_not_see_the_mail(world, duty, how, rings):
    maestro(world, duty, **how)
    code, out, err = ask(world, "--dry-run")
    assert (code, err) == (0, "") and ("Would ring maestro's session (" in out) is rings
    code, out, err = ask(world)
    assert (code, err) == (0, "") and ("Rang maestro's session (" in out) is rings and len(rung(world)) == rings
    assert out.startswith(SAID)


def test_no_ring_sends_it_and_rings_no_one(world):
    maestro(world, "stale")
    assert "Would ring" not in ask(world, "--no-ring", "--dry-run")[1]
    assert ask(world, "--no-ring") == (0, SAID, "") and rung(world) == [] and len(sent(world)) == 1


def test_a_ring_that_fails_is_exit_6_and_the_message_was_sent(world):
    maestro(world, "stale")
    world.fail("claude:-p")
    code, out, err = ask(world)
    assert (code, out) == (6, SAID) and err.startswith("conduct: the Restart message was sent to maestro, but its session (")
    assert len(sent(world)) == 1


def test_a_session_that_waits_at_a_question_is_said_to_read_it_only_once_that_is_answered(world):
    maestro(world, watching(world), status="waiting")
    note = "Its session waits at a question to Squirrel: it reads this only once that is answered.\n"
    assert ask(world)[1] == SAID + note
    assert note in ask(world, "--dry-run")[1]


def test_a_message_delivered_without_podiums_own_copy_counts_as_sent_with_its_id_and_is_not_sent_again(world):
    maestro(world, watching(world))
    world.fail("lobster-mail:send:7")
    code, out, err = ask(world)
    assert (code, out) == (0, "Sent the Restart message to maestro: its id is not known\n")
    assert err.startswith("conduct: the Restart message reached maestro, but podium's own copy of it could not be kept (lobster-mail exit 7)")
    assert len(sent(world)) == 1


def test_a_send_that_fails_is_exit_4_and_nothing_is_rung(world):
    maestro(world, "stale")
    world.fail("lobster-mail:send")
    code, out, err = ask(world)
    assert (code, out) == (4, "") and err.startswith("conduct: lobster-mail send to maestro failed (exit 1)") and rung(world) == []


def later(world, folder, handover=None, new=None, elsewhere=None):
    """A sleep at whose call number `handover` the conductor's handover waits, and at `new` a new session is alive in its folder."""
    calls = []

    def sleep(seconds):
        calls.append(seconds)
        if len(calls) == handover:
            world.listing([entry("maestro", None, handover=True), entry("maestro-tools")])
        if len(calls) == new:
            world.listing([entry("maestro", "fresh"), entry("maestro-tools")])         # its start has claimed the handover
            world.live([session(folder), session(elsewhere or folder, sid=NEW, name="maestro · next", status="idle", started=ms(9, 41))])
    sleep.calls = calls
    return sleep


def test_with_wait_it_says_the_handover_and_then_the_next_session_and_opens_nothing(world):
    folder = maestro(world, watching(world))
    sleep = later(world, folder, handover=3, new=7)
    code, out, err = ask(world, "--wait", "900", sleep=sleep)
    assert (code, err) == (0, "")
    assert out == (SAID + "maestro has handed over.\n" + '09:41Z Started, in the right folder: "maestro · next".\n' + "Its next session is up.\n")
    assert sleep.calls == [10] * 7 and opened(world) == [] and len(sent(world)) == 1


def test_a_next_session_that_is_up_before_the_handover_is_seen_counts_for_both(world):
    folder = maestro(world, watching(world))
    code, out, err = ask(world, "--wait", "900", sleep=later(world, folder, new=2))
    assert (code, err) == (0, "") and out.splitlines()[1:] == ["maestro has handed over.", '09:40Z Started, in the right folder: "maestro · next".',
                                                              "Its next session is up."]


def test_no_handover_in_the_wait_is_exit_5_and_no_next_session_exit_8_and_nothing_is_opened(world):
    folder = maestro(world, watching(world))
    sleep = later(world, folder)
    code, out, err = ask(world, "--wait", "60", sleep=sleep)
    assert (code, out, err) == (5, SAID, "conduct: maestro has not handed over after 60 seconds: the message was sent, and it may still act on it\n")
    assert sleep.calls == [10] * 6
    world.write_conf("RESTART_OPEN_WAIT=40\n")
    maestro_again(world)
    sleep = later(world, folder, handover=1)
    code, out, err = ask(world, "--wait", "60", sleep=sleep)
    assert (code, out) == (8, SAID + "maestro has handed over.\n")
    assert err == ("conduct: maestro has handed over, and no new session of its is alive after 40 seconds: its form may wait for Squirrel to press "
                   "send in the app\n")
    assert sleep.calls == [10] * 5 and opened(world) == []


def maestro_again(world):
    world.listing([entry("maestro", watching(world)), entry("maestro-tools")])


def test_a_ring_that_failed_is_said_at_the_end_of_the_wait_with_exit_6(world):
    folder = maestro(world, "stale")
    world.fail("claude:-p")
    code, out, err = ask(world, "--wait", "60", sleep=later(world, folder, handover=1, new=2))
    assert code == 6 and out.endswith("Its next session is up.\n") and "was not rung" in err


@pytest.mark.parametrize("flags", [("--wait", "0"), ("--wait", "-5"), ("--wait", "soon"), ("--no-r",), ("--dry",)])
def test_a_wait_that_is_no_number_of_seconds_and_a_shortened_flag_are_refused(world, flags):
    maestro(world)
    code, out, err = ask(world, *flags)
    assert (code, out) == (2, "") and err.startswith("conduct: ") and world.calls() == []


def test_a_home_with_quotes_and_a_dollar_goes_into_the_message_as_text(world):
    world.write_conf('PODIUM_LOG=/x/a "b" $HOME `c`/podium.log\n')
    maestro(world, watching(world))
    assert ask(world)[0] == 0
    assert "(/x/a \"b\" $HOME `c`/podium.log) ends \"(sent ID)\"" in sent(world)[0][3]


def test_conduct_restart_for_a_conductor_is_still_refused_outside_its_own_session(world):
    maestro(world)
    out, err = io.StringIO(), io.StringIO()
    from bernstein import conduct
    env = {"PATH": world.bin + os.pathsep + "/usr/bin:/bin", "HOME": world.home, "BERNSTEIN_CONF": world.conf}
    assert conduct.main(["restart", "maestro"], env=env, today=NOW, out=out, err=err, sleep=lambda s: None) == 3
    assert MINE and HANDOVER and "conduct restart opens its next session only when its own session runs it" in err.getvalue()


@pytest.mark.parametrize("alive, handover, offer", [
    (1, False, {"ok": True, "why": None}),
    (0, False, {"ok": False, "why": "no session of its is alive"}),
    (2, False, {"ok": False, "why": "2 sessions are alive in its folder"}),
    (1, True, {"ok": False, "why": "its handover waits: a restart is under way"}),
    (None, False, {"ok": False, "why": "whether a session is alive is not known (the listing of live sessions could not be read)"}),
])
def test_conduct_status_offers_it_for_a_conductor_and_for_no_other(world, alive, handover, offer):
    maestro(world, None if handover else "fresh", alive=alive or 0, handover=handover)
    if alive is None:
        world.live("not the listing")
    code, out, _ = world.conduct("status", "--json")
    rows = {r["mailbox"]: r for r in json.loads(out)["mailboxes"]}
    assert code == 0 and rows["maestro"]["offers"]["ask_restart"] == offer
    assert rows["maestro"]["offers"]["stop"]["ok"] is False and rows["maestro"]["offers"]["restart"]["ok"] is False
    assert sorted(rows["maestro-tools"]["offers"]) == ["restart", "stop"]


def test_podiums_own_send_only_mailbox_is_no_project_and_conduct_status_does_not_list_it(world):
    maestro(world)
    outbox = dict(entry("podium"), send_only=True)
    world.listing([entry("maestro", "fresh"), entry("maestro-tools"), outbox, dict(outbox, mailbox="do-not-reply")])
    assert [r["mailbox"] for r in json.loads(world.conduct("status", "--json")[1])["mailboxes"]] == ["maestro", "maestro-tools", "do-not-reply"]
    assert not [line for line in world.conduct("status")[1].splitlines() if line.startswith("podium ")]
    world.listing([entry("maestro", "fresh"), entry("podium")])                # one that someone reads is a mailbox like any other
    assert [r["mailbox"] for r in json.loads(world.conduct("status", "--json")[1])["mailboxes"]] == ["maestro", "podium"]


@pytest.mark.parametrize("printed", ["nonsense", "[]", "{}", "null"])
def test_a_send_whose_answer_names_no_id_was_sent_all_the_same_and_says_so(world, monkeypatch, printed):
    from bernstein import conduct
    maestro(world, watching(world))
    real = conduct.run
    monkeypatch.setattr(conduct, "run", lambda argv, *more, **how: real(argv, *more, **how) and printed if argv[1:2] == ["send"] else real(argv, *more, **how))
    assert ask(world) == (0, "Sent the Restart message to maestro: its id is not known\n", "")
    assert len(sent(world)) == 1
