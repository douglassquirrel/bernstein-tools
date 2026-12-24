"""conduct restart NAME for a conductor: its own session, having handed over, opens the form for the next one and waits to
see it (PLAN.md, "`conduct restart` for a conductor", Settled 246; Request 131). It sends and writes nothing. lobster-mail,
claude and open are the stand-ins; the conductor, its sessions and its handover are invented."""

import datetime
import io
import json
import os
import urllib.parse

import pytest
from conftest import NOW, tree
from test_conduct import opened

MINE = "11111111-1111-4111-8111-111111111111"
OTHER = "33333333-3333-4333-8333-333333333333"
NEW = "22222222-2222-4222-8222-222222222222"
HANDOVER = ("h1", "maestro", "2026-10-18T09:38:00Z", "Handover 2026-10-18 09:38Z")
RULE = ("maestro is a conductor: conduct restart opens its next session only when its own session runs it, as the last step "
        "after its handover, and ")


def ms(hour, minute=0, day=18):
    return int(datetime.datetime(2026, 10, day, hour, minute, tzinfo=datetime.timezone.utc).timestamp() * 1000)


def session(folder, sid=MINE, name="maestro · 18 October", status="busy", started=0, kind="interactive"):
    listed = {"pid": 4242, "cwd": folder, "kind": kind, "sessionId": sid, "name": name, "status": status}
    started = ms(7) if started == 0 else started
    if started is not None:
        listed["startedAt"] = started
    return listed


def maestro(world, handovers=(HANDOVER,), alive=None, under=""):
    """A conductor with its claw, its own session alive in its folder since 07:00Z, and a handover sent at 09:38Z waiting."""
    folder = world.conductor("maestro", under=under)
    world.project("maestro-tools", "code", sister="maestro")
    world.new_mail("maestro", list(handovers))
    world.live([session(folder)] if alive is None else alive(folder) if callable(alive) else alive)
    return folder


def restart(world, *flags, sid=MINE, sleep=None, name="maestro"):
    """conduct restart NAME as the session sid runs it (None: in no session at all)."""
    from bernstein import conduct
    out, err = io.StringIO(), io.StringIO()
    env = {"PATH": world.bin + os.pathsep + "/usr/bin:/bin", "HOME": world.home, "BERNSTEIN_CONF": world.conf}
    _ = world.template                       # laid down for a command started without the World's own help
    if sid is not None:
        env["CLAUDE_CODE_SESSION_ID"] = sid
    code = conduct.main(["restart", name, *flags], env=env, today=NOW, out=out, err=err,
                        sleep=sleep or (lambda seconds: None))
    return code, out.getvalue(), err.getvalue()


def app_record(world, folder, sid, model, effort, ident=7):
    """The app's own record of the session whose id claude agents gives as sid; the path. A None is left out."""
    name = f"local_{ident:08d}-1111-4111-8111-111111111111"
    path = os.path.join(world.home, "Library", "Application Support", "Claude", "claude-code-sessions", "acct", "org", name + ".json")
    row = {"sessionId": name, "cliSessionId": sid, "cwd": folder, "isArchived": False, "lastActivityAt": ms(9, 40), "model": model,
           "effort": effort}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({k: v for k, v in row.items() if v is not None}, f)
    return path


def coming(world, folder, after=1, new_folder=None, record=("claude-fable-5-2", "xhigh")):
    """A sleep at whose call number `after` a new session is alive (in the conductor's folder, or new_folder), beside the
    old one, which stays; the app's record of it has the model and effort of record (None: there is none).
    sleep.opened: how many links had been opened at each call."""
    calls, seen = [], []

    def sleep(seconds):
        calls.append(seconds)
        seen.append(len(opened(world)))
        if len(calls) >= after:
            world.live([session(folder), session(new_folder or folder, sid=NEW, name="maestro · next", status="idle",
                                                 started=ms(9, 40))])
            if record:
                app_record(world, new_folder or folder, NEW, *record)
    sleep.calls = calls
    sleep.opened = seen
    return sleep


def link_of(world):
    (args,) = opened(world)
    (link,) = args
    return link


def asked(world):
    """What was run, as (program, its first words): the proof that nothing was sent."""
    return [(c["prog"], c["args"][0]) for c in world.calls()]


def first_line(folder, title="maestro · 18 October"):
    return (f"Before you press send: set the model to Fable and the effort to Extra High. Session title: {title}. This session must work in {folder}. If your working folder is anything else, say "
            "\"the app opened me in the wrong folder\" and stop. Otherwise: this session follows a restart of maestro's own "
            "session, which handed over and then ran conduct restart maestro to open this one. Start as CLAUDE.md there "
            "says, then carry on from the handover: do its next step without waiting to be told, unless it needs "
            "Squirrel's word, and ask him if it does.")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_conductors_own_session_checks_its_handover_opens_the_form_once_and_sees_the_new_session(world):
    folder = maestro(world)
    sleep = coming(world, folder)
    code, out, err = restart(world, sleep=sleep)
    assert (code, err) == (0, "")
    assert out.splitlines() == [
        ("09:40Z Restart of maestro by its own session, step 1 of 3: its handover is waiting (h1, sent 09:38Z, after this "
        "session started at 07:00Z)."),
        f"09:40Z Step 2 of 3: open the form for its next session, \"maestro · 18 October\", in {folder}, to run on Fable at Extra High effort.",
        ("Opened the form for maestro's next session: Squirrel must set the model to Fable and the effort to Extra High in it (the form cannot), "
         "confirm its folder and press send."),
        "09:40Z Step 3 of 3: wait up to 900 seconds for the new session to be alive in its folder.",
        '09:40Z Started, in the right folder: "maestro · next".',
        "09:40Z Its model and effort, by the app's record: claude-fable-5-2, xhigh (asked for: fable, xhigh).",
        "Its next session is up: archive this one now.",
    ]
    assert len(opened(world)) == 1 and sleep.calls == [10] and sleep.opened == [1]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_link_is_the_apps_new_session_form_with_the_conductors_folder_and_its_own_first_line(world):
    folder = maestro(world)
    restart(world, sleep=coming(world, folder))
    link = link_of(world)
    assert link.startswith("claude://code/new?folder=")
    assert urllib.parse.parse_qsl(link.split("?", 1)[1], strict_parsing=True) == [("folder", folder), ("q", first_line(folder))]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_folder_with_quotes_a_dollar_and_an_accent_goes_into_the_link_as_data(world):
    folder = maestro(world, under='so "né" $HOME')
    code, _, err = restart(world, sleep=coming(world, folder))
    assert (code, err) == (0, "")
    link = link_of(world)
    assert '"' not in link and "$" not in link and " " not in link and "é" not in link
    assert urllib.parse.parse_qsl(link.split("?", 1)[1], strict_parsing=True) == [("folder", folder), ("q", first_line(folder))]


def test_it_sends_nothing_and_writes_nothing_in_the_conductors_folder_or_the_mail(world):
    folder = maestro(world)
    before = tree(folder), tree(world.mail)
    assert restart(world, "--dry-run")[0] == 0
    assert restart(world, sleep=coming(world, folder))[0] == 0
    assert (tree(folder), tree(world.mail)) == before
    assert set(asked(world)) == {("lobster-mail", "check"), ("claude", "agents"), ("open", link_of(world))}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_dry_run_checks_the_handover_says_each_step_with_the_link_and_opens_nothing(world):
    folder = maestro(world)
    code, out, err = restart(world, "--dry-run")
    assert (code, err) == (0, "")
    link = "claude://code/new?" + urllib.parse.urlencode([("folder", folder), ("q", first_line(folder))],
                                                         quote_via=urllib.parse.quote)
    assert out.splitlines() == [
        "Would restart maestro, as its own session's last step after its handover.",
        "Its handover is waiting: h1, sent 09:38Z, after this session started at 07:00Z.",
        (f"Would open the form for its next session, \"maestro · 18 October\", in {folder}, for Squirrel to confirm its folder "
        "and press send:"),
        f"  {link}",
        ("Would ask for Fable at Extra High effort (MODEL and EFFORT in its lobster.conf; opus and high where a line is missing): the form's "
         "first line names them, and cannot set them: Squirrel must choose them before pressing send."),
        ("Would wait up to 900 seconds for the new session to be alive in its folder, and open the same link once more if "
        "none is alive anywhere after 60 seconds."),
        "Dry run: nothing was opened.",
    ]
    assert opened(world) == []
    assert set(asked(world)) == {("lobster-mail", "check"), ("claude", "agents")}


@pytest.mark.parametrize("handovers, why", [
    ((), ("maestro has no handover of its own waiting in its mailbox: hand over first (lobster-mail handover), then run this "
         "again; nothing was opened")),
    ((("x1", "maestro-tools", "2026-10-18T09:38:00Z", "Handover 2026-10-18 09:38Z"),
      ("x2", "maestro", "2026-10-18T09:39:00Z", "Re: Handover 2026-10-18 09:38Z")),
     ("maestro has no handover of its own waiting in its mailbox: hand over first (lobster-mail handover), then run this "
     "again; nothing was opened")),
    ((("h0", "maestro", "2026-10-18T06:30:00Z", "Handover 2026-10-18 06:30Z"),),
     ("the handover waiting in maestro's mailbox (h0) was sent 06:30Z, before this session started (07:00Z): it is an "
     "earlier session's. Hand over first (lobster-mail handover), then run this again; nothing was opened")),
    ((("h0", "maestro", "2026-10-17T22:05:00Z", "Handover 2026-10-17 22:05Z"),),
     ("the handover waiting in maestro's mailbox (h0) was sent 22:05Z on 17 October, before this session started (07:00Z): "
     "it is an earlier session's. Hand over first (lobster-mail handover), then run this again; nothing was opened")),
])
@pytest.mark.parametrize("flags", [(), ("--dry-run",)])
def test_without_a_handover_of_this_session_waiting_it_refuses_and_opens_nothing(world, handovers, why, flags):
    maestro(world, handovers=handovers)
    code, out, err = restart(world, *flags)
    assert (code, out, err) == (3, "", f"conduct: {why}\n")
    assert opened(world) == []


@pytest.mark.parametrize("flags", [(), ("--dry-run",)])
def test_run_in_no_session_at_all_it_refuses_a_conductor_and_reads_nothing(world, flags):
    maestro(world)
    code, out, err = restart(world, *flags, sid=None)
    assert (code, out) == (3, "")
    assert err == f"conduct: {RULE}this run is in no Claude Code session (it has no CLAUDE_CODE_SESSION_ID); nothing was opened\n"
    assert world.calls() == []


@pytest.mark.parametrize("elsewhere", [True, False])
@pytest.mark.parametrize("flags", [(), ("--dry-run",)])
def test_run_by_a_session_that_is_not_alive_in_the_conductors_folder_it_refuses(world, elsewhere, flags):
    """Another project's session, alive in its own folder or not listed at all: a project never restarts its conductor."""
    recipes = world.project("recipes-tools", "code", sister="")
    folder = maestro(world, alive=lambda folder: [session(folder)] + (
        [session(recipes, sid=OTHER, name="recipes-tools · 18 October")] if elsewhere else []))
    code, out, err = restart(world, *flags, sid=OTHER)
    assert (code, out) == (3, "")
    assert err == (f"conduct: {RULE}the session that runs this is not alive in its folder ({folder}): a project never "
                   "restarts its conductor; nothing was opened\n")
    assert opened(world) == []


@pytest.mark.parametrize("flags", [(), ("--dry-run",)])
def test_a_second_session_alive_in_the_conductors_folder_is_refused_for_the_next_one_is_already_up(world, flags):
    maestro(world, alive=lambda folder: [session(folder), session(folder, sid=NEW, name="maestro · next", status="idle",
                                                                  started=ms(9, 39))])
    code, out, err = restart(world, *flags)
    assert (code, out) == (3, "")
    assert err == ('conduct: a session is alive in its folder ("maestro · next", idle) besides the one that runs this: '
                   "maestro's next session is already up, and another is never opened beside it; nothing was opened\n")
    assert opened(world) == []


def test_a_background_helper_alive_in_the_folder_counts_as_a_second_session_too(world):
    maestro(world, alive=lambda folder: [session(folder), session(folder, sid=NEW, name=None, status="busy", kind="bg")])
    code, _, err = restart(world)
    assert code == 3 and err.startswith("conduct: a session is alive in its folder (a session with no name, busy, bg) besides")
    assert opened(world) == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_no_new_session_in_the_wait_is_exit_8_with_the_link_after_the_same_link_was_opened_once_more(world):
    folder = maestro(world)
    calls = []
    code, out, err = restart(world, sleep=calls.append)
    assert code == 8
    link = opened(world)[0][0]
    assert opened(world) == [[link], [link]]
    assert out.splitlines()[-1] == ("09:41Z No new session is alive 60 seconds after the link was opened: opened the same "
                                    "link once more.")
    assert err == (f"conduct: no new session was opened in {folder} in 900 seconds: maestro's handover still waits in its "
                   f"mailbox; open the next session with this link, or tell Squirrel (the model to set is Fable, the effort Extra High):\n  {link}\n")
    assert calls == [10] * 90


def test_the_waits_are_the_settings_restart_open_wait_and_restart_reopen_wait(world):
    world.write_conf("RESTART_OPEN_WAIT=40\nRESTART_REOPEN_WAIT=20\n")
    folder = maestro(world)
    calls = []
    code, out, err = restart(world, sleep=calls.append)
    assert code == 8 and calls == [10] * 4 and len(opened(world)) == 2
    assert "09:40Z Step 3 of 3: wait up to 40 seconds for the new session to be alive in its folder." in out.splitlines()
    assert "09:40Z No new session is alive 20 seconds after the link was opened: opened the same link once more." in out
    assert f"no new session was opened in {folder} in 40 seconds: " in err
    code, out, _ = restart(world, "--dry-run")
    assert "Would wait up to 40 seconds for the new session to be alive in its folder, and open the same link once more if " \
           "none is alive anywhere after 20 seconds." in out.splitlines()


def test_a_new_session_in_another_folder_is_said_once_the_wait_goes_on_and_the_link_is_not_opened_again(world):
    folder = maestro(world)
    wrong = world.project("recipes-tools", "code", sister="")
    sleep = coming(world, folder, new_folder=wrong)
    code, out, err = restart(world, sleep=sleep)
    assert code == 8 and len(opened(world)) == 1 and len(sleep.calls) == 90
    said = (f"A new session, \"maestro · next\", is alive in {os.path.realpath(wrong)}, not in maestro's folder ({folder}): "
            "if it is the restarted one, it was opened in the wrong folder.")
    assert [line for line in out.splitlines() if line.endswith(said)] == [f"09:40Z {said}"]
    assert err.startswith(f"conduct: no new session was opened in {folder} in 900 seconds: ")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_new_session_that_comes_after_the_second_opening_is_still_seen(world):
    folder = maestro(world)
    sleep = coming(world, folder, after=8)
    code, out, err = restart(world, sleep=sleep)
    assert (code, err) == (0, "")
    assert len(opened(world)) == 2 and sleep.opened == [1, 1, 1, 1, 1, 1, 2, 2]
    assert out.splitlines()[-3:] == ['09:41Z Started, in the right folder: "maestro · next".',
                                     "09:41Z Its model and effort, by the app's record: claude-fable-5-2, xhigh (asked for: fable, xhigh).",
                                     "Its next session is up: archive this one now."]


@pytest.mark.parametrize("flags", [(), ("--dry-run",)])
def test_a_listing_of_live_sessions_that_cannot_be_read_is_said_and_it_goes_on(world, flags):
    folder = maestro(world, alive="not the listing")
    calls = []
    code, out, err = restart(world, *flags, sleep=calls.append)
    lines = out.splitlines()
    assert lines[0] == ("The listing of live sessions could not be read (claude agents --json did not print the expected "
                        "JSON): whether this is maestro's own session, and whether another is alive in its folder, is not "
                        "known; going on.")
    known = "h1, sent 09:38Z; when this session started is not known, so it is taken as this session's"
    if flags:
        assert (code, err) == (0, "") and lines[2] == f"Its handover is waiting: {known}." and opened(world) == []
    else:
        assert lines[1] == f"09:40Z Restart of maestro by its own session, step 1 of 3: its handover is waiting ({known})."
        assert code == 8 and len(opened(world)) == 1 and calls == [10] * 90
        assert err.startswith(f"conduct: no new session was opened in {folder} in 900 seconds (the listing of live sessions "
                              "could not be read: claude agents --json did not print the expected JSON): ")


def test_a_session_listed_with_no_start_takes_the_handover_waiting_and_says_the_start_is_not_known(world):
    folder = maestro(world, handovers=(("h0", "maestro", "2026-10-17T22:05:00Z", "Handover 2026-10-17 22:05Z"),),
                     alive=lambda folder: [session(folder, started=None)])
    code, out, err = restart(world, "--dry-run")
    assert (code, err) == (0, "")
    assert out.splitlines()[1] == ("Its handover is waiting: h0, sent 22:05Z on 17 October; when this session started is not "
                                   "known, so it is taken as this session's.")
    assert folder in out


@pytest.mark.parametrize("flags, word", [(("--brief", "next.md"), "--brief"), (("--wait", "30"), "--wait"),
                                         (("--wait", "600", "--dry-run"), "--wait")])
def test_a_projects_flags_are_refused_for_a_conductor_with_exit_2(world, flags, word):
    maestro(world)
    code, out, err = restart(world, *flags)
    assert (code, out) == (2, "")
    assert err == (f"conduct: {word} is for a project's restart: maestro is a conductor, whose next session reads its "
                   "handover and is opened at once (conduct --help shows the form)\n")
    assert world.calls() == []


def test_a_shortened_flag_is_refused(world):
    maestro(world)
    code, _, err = restart(world, "--dry")
    assert code == 2 and err.startswith("conduct: ") and world.calls() == []


def test_a_mailbox_that_cannot_be_listed_is_exit_4_and_nothing_is_opened(world):
    maestro(world)
    world.fail("lobster-mail:check")
    code, out, err = restart(world)
    assert (code, out) == (4, "") and err.startswith("conduct: lobster-mail check for maestro failed")
    assert opened(world) == []


def test_a_form_that_cannot_be_opened_is_exit_4_and_says_so(world):
    maestro(world)
    world.fail("open")
    code, out, err = restart(world)
    assert code == 4 and err.startswith("conduct: open failed")
    assert "Opened the form" not in out and "Step 3" not in out


def test_a_projects_restart_is_as_it_was_when_a_session_runs_it(world):
    """conduct restart for a claw, run by a session with an id: still a project's restart, which sends the Stop."""
    from test_conduct_restart import handing_over, soups, subjects
    folder = soups(world)
    code, out, err = restart(world, sleep=handing_over(world, folder), name="soups-tools")
    assert (code, err) == (0, "")
    assert subjects(world) == ["Stop: hand over", "Start: soups-tools"]
    assert out.splitlines()[0] == ("09:40Z Restart of soups-tools, step 1 of 3: stop its session and wait up to 600 seconds "
                                   "for its handover.")


@pytest.mark.parametrize("verb", ["start", "finish", "dormant", "wake", "dream"])
def test_the_other_verbs_go_on_refusing_a_conductor_even_from_its_own_session(world, verb):
    from bernstein import conduct
    maestro(world)
    out, err = io.StringIO(), io.StringIO()
    env = {"PATH": world.bin + os.pathsep + "/usr/bin:/bin", "HOME": world.home, "BERNSTEIN_CONF": world.conf,
           "CLAUDE_CODE_SESSION_ID": MINE}
    code = conduct.main([verb, "maestro"], env=env, today=NOW, out=out, err=err, sleep=lambda seconds: None)
    assert (code, out.getvalue()) == (3, "")
    assert err.getvalue() == (f"conduct: maestro is a conductor, the session that runs conduct: conduct {verb} has nothing "
                              "to do to it; Squirrel starts and stops it himself\n")
    assert world.calls() == []


def test_a_conductor_whose_own_settings_would_not_do_is_refused_with_the_reason_and_nothing_is_read(world):
    folder = world.conductor("maestro")                     # its claw, which SISTER names, is not there
    world.new_mail("maestro", [HANDOVER])
    world.live([session(folder)])
    code, out, err = restart(world)
    assert (code, out) == (3, "")
    assert err.startswith("conduct: the sister tools project maestro-tools is not in ")
    assert world.calls() == []


@pytest.mark.parametrize("printed", [
    "not JSON at all", '{"id": "h1"}', '[{"id": "h1", "date": "2026-10-18T09:38:00Z", "subject": "Handover"}]',
    '[{"id": "h1", "from": "maestro", "date": "2026-10-18T09:38:00Z"}]', '["h1"]',
    '[{"from": "maestro", "date": "2026-10-18T09:38:00Z", "subject": "Handover 2026-10-18 09:38Z"}]',
])
def test_a_mail_listing_that_is_not_the_expected_json_is_exit_4_and_nothing_is_opened(world, printed):
    maestro(world)
    world.new_mail("maestro", printed)
    code, out, err = restart(world)
    assert (code, out, err) == (4, "", "conduct: lobster-mail check --json did not print the expected JSON for maestro\n")
    assert opened(world) == []
