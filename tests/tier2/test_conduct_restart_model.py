"""conduct restart NAME for a conductor names the model and effort its lobster.conf asks for, and says what the next session came up on
(PLAN.md, "`conduct restart` for a conductor names the model and effort", Settled 250; Request 135). The conductor, its sessions and the
app's records are invented."""

import json
import os
import urllib.parse

import pytest
from conftest import tree
from test_conduct import opened
from test_conduct_restart_conductor import (
    MINE,
    NEW,
    OTHER,
    app_record,
    coming,
    link_of,
    maestro,
    restart,
    session,
)

KNOWN = ("it must be haiku, sonnet, opus or fable", "it must be low, medium, high, xhigh or max")


def asking(world, *lines, **how):
    """The conductor maestro, whose lobster.conf has these lines in place of its MODEL and EFFORT."""
    folder = maestro(world, **how)
    path = os.path.join(folder, "lobster.conf")
    with open(path, encoding="utf-8") as f:
        kept = [line for line in f.read().splitlines() if not line.startswith(("MODEL=", "EFFORT="))]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join([*kept, *lines]) + "\n")
    return folder


def text_of(link):
    return dict(urllib.parse.parse_qsl(link.split("?", 1)[1], strict_parsing=True))["q"]


@pytest.mark.parametrize("lines, model, effort", [
    (("MODEL=fable", "EFFORT=high"), "Fable", "High"), (("MODEL=sonnet", "EFFORT=xhigh"), "Sonnet", "Extra High"),
    (("EFFORT=max",), "Opus", "Max"), (("MODEL=haiku",), "Haiku", "High"), ((), "Opus", "High"),
])
def test_the_form_and_the_lines_name_the_model_and_effort_of_lobster_conf_opus_and_high_where_a_line_is_missing(
        world, lines, model, effort):
    folder = asking(world, *lines)
    code, out, err = restart(world, "--dry-run")
    assert (code, err) == (0, "") and opened(world) == []
    assert (f"Would ask for {model} at {effort} effort (MODEL and EFFORT in its lobster.conf; opus and high where a line is missing): the "
            "form's first line names them, and cannot set them: Squirrel must choose them before pressing send.") in out.splitlines()
    dry = next(line.strip() for line in out.splitlines() if line.startswith("  claude://"))
    code, out, err = restart(world, sleep=coming(world, folder, record=(f"claude-{model.lower()}-5", "max")))
    assert (code, err) == (0, "")
    assert link_of(world) == dry
    assert text_of(dry).startswith(f"Before you press send: set the model to {model} and the effort to {effort}. Session title: maestro · ")
    assert (f"Opened the form for maestro's next session: Squirrel must set the model to {model} and the effort to {effort} in it (the form "
            "cannot), confirm its folder and press send.") in out.splitlines()


@pytest.mark.parametrize("flags", [(), ("--dry-run",)])
@pytest.mark.parametrize("lines, wrong, why", [
    (("MODEL=gpt", "EFFORT=high"), "MODEL=gpt", KNOWN[0]), (("MODEL=Fable", "EFFORT=high"), "MODEL=Fable", KNOWN[0]),
    (("MODEL=", "EFFORT=high"), "MODEL=", KNOWN[0]), (("MODEL=claude-opus-5-6",), "MODEL=claude-opus-5-6", KNOWN[0]),
    (("MODEL=opus", "EFFORT=very"), "EFFORT=very", KNOWN[1]), (("EFFORT=",), "EFFORT=", KNOWN[1]),
])
def test_a_model_or_effort_that_is_no_known_word_is_refused_with_its_line_before_anything_is_read_or_opened(world, lines, wrong, why, flags):
    folder = asking(world, *lines)
    code, out, err = restart(world, *flags)
    assert (code, out) == (3, "")
    assert err == f"conduct: {os.path.join(folder, 'lobster.conf')} says {wrong}: {why}; nothing was opened\n"
    assert world.calls() == []


def after_it_came(out):
    """The lines after the one that says the new session is there."""
    lines = out.splitlines()
    return lines[next(i for i, line in enumerate(lines) if "Started, in the right folder" in line) + 1:]


@pytest.mark.parametrize("record, said", [
    (("claude-fable-5-2", "high"), "claude-fable-5-2, high (asked for: fable, high)."),
    (("claude-fable-5-2", "max"), "claude-fable-5-2, max (asked for: fable, high)."),
    (("a-new-model", "high"), "a-new-model, high (asked for: fable, high)."),
    (("claude-fable-5-2", None), "claude-fable-5-2, effort not known (asked for: fable, high)."),
])
def test_the_new_sessions_model_and_effort_are_said_from_the_apps_record_beside_what_was_asked(world, record, said):
    folder = asking(world, "MODEL=fable", "EFFORT=high")
    sleep = coming(world, folder, record=record)
    code, out, err = restart(world, sleep=sleep)
    assert (code, err) == (0, "")
    assert after_it_came(out) == [f"09:40Z Its model and effort, by the app's record: {said}", "Its next session is up: archive this one now."]
    assert sleep.calls == [10]                                               # nothing waited for once it is known


@pytest.mark.parametrize("record, said", [
    (("claude-opus-5-6", "high"), "claude-opus-5-6, high"), (("claude-fable-5-2", "medium"), "claude-fable-5-2, medium"),
    (("claude-opus-5-6", None), "claude-opus-5-6, effort not known"),
])
def test_a_new_session_lower_than_asked_is_marked_and_squirrel_is_to_be_told_before_the_archive_and_it_is_exit_0(world, record, said):
    folder = asking(world, "MODEL=fable", "EFFORT=high")
    code, out, err = restart(world, sleep=coming(world, folder, record=record))
    assert (code, err) == (0, "")
    assert after_it_came(out) == [
        f"09:40Z Its model and effort, by the app's record: {said}: lower than asked (fable, high).",
        "Its next session is up, lower than asked: tell Squirrel to set Fable at High effort in it, then archive this one."]


def test_a_record_that_comes_a_little_later_is_waited_for(world):
    folder = asking(world, "MODEL=fable", "EFFORT=high")
    first = coming(world, folder, record=None)
    calls = []

    def sleep(seconds):
        calls.append(seconds)
        first(seconds)
        if len(calls) == 4:
            app_record(world, folder, NEW, "claude-opus-5-6", "high")
    code, out, err = restart(world, sleep=sleep)
    assert (code, err) == (0, "") and calls == [10] * 4
    assert after_it_came(out)[0].endswith("Z Its model and effort, by the app's record: claude-opus-5-6, high: lower than asked (fable, high).")


@pytest.mark.parametrize("what", ["no record", "no model in it", "a model that is no text", "an empty model", "not JSON", "a list",
                                  "another session's"])
def test_a_model_that_is_not_known_after_60_seconds_is_said_so_and_the_run_does_not_fail(world, what):
    folder = asking(world, "MODEL=fable", "EFFORT=high")
    path = app_record(world, folder, NEW, "claude-opus-5-6", "high")
    with open(path, encoding="utf-8") as f:
        row = json.load(f)
    if what == "no record":
        os.remove(path)
    else:
        if what == "no model in it":
            del row["model"]
        with open(path, "w", encoding="utf-8") as f:
            f.write({"no model in it": json.dumps(row), "a model that is no text": json.dumps(dict(row, model=5)),
                     "an empty model": json.dumps(dict(row, model="")), "not JSON": "{", "a list": "[]",
                     "another session's": json.dumps(dict(row, cliSessionId=OTHER))}[what])
    sleep = coming(world, folder, record=None)
    code, out, err = restart(world, sleep=sleep)
    assert (code, err) == (0, "")
    assert after_it_came(out) == [
        "09:41Z Its model and effort are not known: the app's record of it shows none after 60 seconds (asked for: fable, high).",
        "Its next session is up: archive this one now."]
    # where the app has records and none is of the new session, it is looked at once more before it is taken for the new one (Request 142)
    assert sleep.calls == [10] * (8 if what == "another session's" else 7)


def test_the_newest_record_of_the_new_session_is_the_one_read_and_the_store_is_only_read(world):
    folder = asking(world, "MODEL=fable", "EFFORT=high")
    old = app_record(world, folder, NEW, "claude-haiku-5-5", "low", ident=1)
    os.utime(old, (1, 1))
    app_record(world, folder, MINE, "claude-sonnet-5-6", "low", ident=2)
    app_record(world, folder, NEW, "claude-fable-5-2", "high", ident=3)
    before = tree(os.path.dirname(old)), tree(folder)
    code, out, _ = restart(world, sleep=coming(world, folder, record=None))
    assert code == 0 and after_it_came(out)[0].endswith("claude-fable-5-2, high (asked for: fable, high).")
    assert (tree(os.path.dirname(old)), tree(folder)) == before


def test_a_record_that_is_gone_when_it_is_looked_at_is_passed_over(world):
    folder = asking(world, "MODEL=fable", "EFFORT=high")
    there = app_record(world, folder, NEW, "claude-fable-5-2", "high")
    os.symlink("nowhere", os.path.join(os.path.dirname(there), "local_gone.json"))
    code, out, err = restart(world, sleep=coming(world, folder, record=None))
    assert (code, err) == (0, "") and after_it_came(out)[0].endswith("claude-fable-5-2, high (asked for: fable, high).")


def test_when_no_session_came_the_link_is_given_with_the_model_and_effort_to_choose(world):
    folder = asking(world, "MODEL=fable", "EFFORT=xhigh")
    code, _, err = restart(world)
    assert code == 8
    assert err == (f"conduct: no new session was opened in {folder} in 900 seconds: maestro's handover still waits in its mailbox; open the "
                   "next session with this link, or tell Squirrel (the model to set is Fable, the effort Extra High):\n"
                   f"  {opened(world)[0][0]}\n")


def test_what_was_refused_is_refused_still_with_no_model_named(world):
    asking(world, "MODEL=fable", "EFFORT=high", alive=lambda folder: [session(folder), session(folder, sid=NEW)])
    code, out, err = restart(world)
    assert (code, out) == (3, "") and "its next session" not in out and "Fable" not in err and opened(world) == []


@pytest.mark.parametrize("missing", ["MODEL", "EFFORT"])
def test_a_project_without_the_line_is_refused_by_restart_and_start_as_ever(world, missing):
    folder = world.project("soups-tools", "code", sister="")
    path = os.path.join(folder, "lobster.conf")
    with open(path, encoding="utf-8") as f:
        kept = [line for line in f if not line.startswith(missing + "=")]
    with open(path, "w", encoding="utf-8") as f:
        f.writelines(kept)
    for verb in ("start", "restart"):
        code, _, err = world.conduct(verb, "soups-tools", "--dry-run")
        assert code == 3 and f"has no {missing}, which START-HERE.txt step 0 reads" in err
