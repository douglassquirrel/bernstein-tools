"""What a command does not know, or did not do, is said and never taken for well (gardener's I2, I5 and S2 to S4 of 30 December 2026): the duty after a
reset, a handover on an account that cannot be looked at, a rename on GitHub cut short, a note of which no answer came, a history cut short, and a hook of
the template's that no name is known for. Everything is invented."""

import json
import os
import subprocess

import pytest
from conftest import tree, write_tree
from test_conduct_reset import answers, lost, writes
from test_conduct_status import entry
from test_other_account import SOUPS, STEWS, both
from test_rename_lobster import TOKEN, curls, hub, voice
from test_start_hook import FULL, REL, on_the_mac
from test_writers_say_what_stands import raising, told

from bernstein import conduct, localhistory, newlobster

# --- I2: what became of the duty is read again where lobster-mail's words are not known ---


@pytest.mark.parametrize("after, code, ends", [
    (None, 0, "and gave up the duty of mac (last beat 2026-10-18T09:30:00Z).\nrecipes is reset: conduct start recipes will start it afresh.\n"),
    pytest.param("stale", 3, "Left a note for recipes's next session.\n", marks=pytest.mark.xfail(strict=True, reason="waiting for the code"))])
def test_other_words_of_lobster_mails_are_not_taken_for_a_duty_given_up(world, monkeypatch, after, code, ends):
    lost(world)
    answers(world, "The duty of recipes was looked at.")
    real = conduct.given_up
    monkeypatch.setattr(conduct, "given_up", lambda *given: (world.duty({"recipes": after}), real(*given))[1])
    got, out, err = world.conduct("reset", "recipes")
    assert got == code and out.endswith(ends)
    assert ("its duty was not given up (mac is on duty)" in err) is (code == 3)


# --- S3: no answer to the note ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_where_no_answer_came_to_the_note_it_is_not_said_that_none_was_left(world, monkeypatch):
    lost(world)
    real = subprocess.run

    def hanging(argv, **how):
        if argv[1:2] == ["handover"]:
            raise subprocess.TimeoutExpired(argv, how.get("timeout"))
        return real(argv, **how)
    monkeypatch.setattr(subprocess, "run", hanging)
    code, _out, err = world.conduct("reset", "recipes")
    assert code == 4 and "no note was left" not in err
    assert err == ("conduct: lobster-mail handover for recipes gave no answer in 60 seconds: whether it arrived is not known\n  6 messages were closed. Look "
                   f"in {world.mail}/recipes/new before you run conduct reset recipes again: where a handover of now lies there the note was left, and a second "
                   "reset would leave a second one; conduct status says whether the duty of mac was given up\n")
    assert "handover" not in [args[0] for args in writes(world)]


# --- I5: a handover on an account that cannot be looked at ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("dry", [(), ("--dry-run",)])
def test_stop_all_names_last_who_has_handed_over_where_a_session_opened_since_would_not_be_seen(world, dry):
    both(world)
    world.listing([entry(STEWS, None, handover=True), entry(SOUPS)])
    world.live([])
    code, out, _err = world.conduct("stop", "--all", *dry)
    assert code == 0 and out.splitlines()[-1] == (
        f"HANDED OVER, on a Claude account that is not known, not set up or could not be listed: {STEWS}: a session opened there since would not be seen.")
    assert "NOT SEEN" not in out and "NOT BE SEEN" not in out


# --- S2: Ctrl-C while GitHub is asked ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_rename_on_github_cut_short_says_that_it_may_have_happened(world, monkeypatch):
    folder = voice(world)
    hub(world)
    real = newlobster.GitHub.call

    def cut(self, method, *given, **how):
        if method == "PATCH":
            raise KeyboardInterrupt
        return real(self, method, *given, **how)
    monkeypatch.setattr(newlobster.GitHub, "call", cut)
    code, _out, err = told(lambda: world.rename("voice-tools", "cast-tools", "--github", token=TOKEN))
    assert code == 130 and os.path.isdir(folder) and not [c for c in curls(world) if "PATCH" in c["args"]]
    assert err == ("rename-lobster: stopped by Ctrl-C; whether douglassquirrel/voice-tools was renamed is not known: look at "
                   "https://github.com/douglassquirrel/cast-tools. Nothing on this Mac was changed. If it was renamed, run this again without --github, then set "
                   "the origin as it says; if not, run it again as it was\n")


# --- S4: local-history cut short, and every hook of the template's ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("what, code, words", [(KeyboardInterrupt(), 130, "stopped by Ctrl-C"),
                                               (OSError(28, "No space left on device"), 5, "a file could not be written (No space left on device)")])
def test_a_history_cut_short_says_what_stands_and_who_was_not_reached(world, monkeypatch, what, code, words):
    folders = [world.outer("pat"), world.outer("sam")]
    world.duty({"pat": None, "sam": None})
    monkeypatch.setattr(localhistory, "write_exclude", raising(what))
    got, _out, err = told(lambda: world.local_history(*folders))
    assert got == code and err == (f"local-history: {words}\nAlready made, and left as it is: {folders[0]}/.git\nNot attempted: {folders[1]}\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_history_cut_short_before_anything_is_made_says_so(world, monkeypatch):
    folder = world.outer("pat")
    world.duty({"pat": None})
    before = tree(folder)
    monkeypatch.setattr(localhistory, "look", raising(KeyboardInterrupt()))
    assert told(lambda: world.local_history(folder)) == (130, "", "local-history: stopped by Ctrl-C; nothing was made\n") and tree(folder) == before


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_every_hook_of_the_templates_goes_in_also_one_that_conduct_has_no_name_for(world):
    bell = {"hooks": [{"type": "command", "command": "/l/ring-bell"}]}
    template = dict(FULL, hooks=dict(FULL["hooks"], Stop=[bell], PreToolUse=[*FULL["hooks"]["PreToolUse"], bell]))
    own = {"hooks": {"PreToolUse": [bell]}}
    folder, _hook = on_the_mac(world, json.dumps(own))
    write_tree(world.template, {"non-code/" + REL: json.dumps(template).replace("ROOT", "{{MAIL_ROOT_SHELL}}")})
    code, _out, err = world.conduct("start", "recipes")
    hooks = json.loads(tree(folder)[REL])["hooks"]
    assert (code, err) == (0, "") and hooks["Stop"] == [bell]
    assert hooks["PreToolUse"] == [bell, FULL["hooks"]["PreToolUse"][0]]          # its own is the same one, and is not put in twice
