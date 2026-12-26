"""conduct start --background asks for a model by its full id (MODEL_IDS; Request 156) and says which one the session came up on; --no-form prints the
same id. claude is the stand-in; every session and transcript is invented."""

import json
import os

import pytest
from conftest import write_tree
from test_conduct_live import CLI, listed, transcript
from test_no_form import claw as no_form_claw
from test_no_form import run, values
from test_start_background import ID, NAME, claw, sent, started

IDS = "MODEL_IDS=opus=claude-opus-5-6 sonnet=claude-sonnet-5-6\n"
BY_ID = "Asked for the model claude-opus-5-6 (opus in MODEL_IDS).\n"
BY_WORD = ("Asked for the model by the word opus: MODEL_IDS in the settings has no id for it, and claude may take it for an older one than the app "
           "does.\n")
LOOK = "conduct status --json says it, as model in live, once it has replied"


def start(world, *argv, **how):
    return world.conduct("start", "soups-tools", "--background", *argv, **how)


def passed(world):
    (call,) = started(world)
    return [a for a in call["args"] if a.startswith("--model=")]


@pytest.mark.parametrize("conf, model, said", [(IDS, "claude-opus-5-6", BY_ID), ("", "opus", BY_WORD),
                                               ("MODEL_IDS=sonnet=claude-sonnet-5-6\n", "opus", BY_WORD)])
def test_the_id_is_passed_and_a_word_without_one_is_passed_as_it_is_and_said(world, conf, model, said):
    claw(world)
    world.write_conf(conf)
    code, out, _ = start(world, "--dry-run")
    assert code == 0 and f"--model={model} " in out and "Would ask" + said[len("Asked"):] in out and started(world) == []
    code, out, _ = start(world)
    assert code == 0 and passed(world) == [f"--model={model}"] and said in out and f": {model} at high, permission mode auto." in out


def test_a_full_id_in_lobster_conf_is_passed_as_it_is(world):
    folder = claw(world)
    conf = os.path.join(folder, "lobster.conf")
    with open(conf, encoding="utf-8") as f:
        text = f.read()
    with open(conf, "w", encoding="utf-8") as f:
        f.write(text.replace("MODEL=opus", "MODEL=claude-opus-5-5"))
    world.write_conf(IDS)
    code, out, _ = start(world)
    assert code == 0 and passed(world) == ["--model=claude-opus-5-5"] and "MODEL_IDS" not in out


@pytest.mark.parametrize("model", ["claude-opus-5-6", "claude-opus-5-6-20261201"])
def test_the_last_line_says_that_it_runs_on_what_was_asked_for(world, model):
    claw(world)
    world.write_conf(IDS)
    transcript(world, model=model)
    code, out, err = start(world)
    assert (code, err) == (0, "") and out.endswith(f"\nIt runs on {model}, as asked.\n")


def test_an_id_with_a_window_is_the_same_model(world):
    claw(world)
    world.write_conf("MODEL_IDS=opus=claude-opus-5-6[1m]\n")
    transcript(world, model="claude-opus-5-6")
    code, out, _ = start(world)
    assert code == 0 and passed(world) == ["--model=claude-opus-5-6[1m]"] and out.endswith("\nIt runs on claude-opus-5-6, as asked.\n")


@pytest.mark.parametrize("conf, model, how", [(IDS, "claude-opus-5-5", "another version than claude-opus-5-6"),
                                              (IDS, "claude-sonnet-5-6", "lower than claude-opus-5-6"),
                                              (IDS, "claude-fable-5-2", "another model than claude-opus-5-6"),
                                              ("", "claude-sonnet-5-5", "lower than opus")])
def test_another_model_than_was_asked_for_has_an_exit_code_of_its_own(world, conf, model, how):
    claw(world)
    world.write_conf(conf)
    transcript(world, model=model)
    code, out, err = start(world)
    assert code == 10 and err == (f"conduct: the background session of soups-tools is up, but it runs on {model}, {how}, which was asked for. It has its "
                                 "Start message and is at work: to end it, conduct stop soups-tools\n")
    assert len(sent(world)) == 1 and f"To end it:\n  claude stop {ID}\n" in out


def test_a_word_is_held_to_its_family_alone(world):
    claw(world)
    transcript(world, model="claude-opus-5-5")
    code, out, _ = start(world)
    assert code == 0 and out.endswith("\nIt runs on claude-opus-5-5.\n")


def test_an_error_of_claude_s_own_in_place_of_a_reply_is_no_model(world):
    """What an id that claude does not know may come to: the session is there, and its first answer is an error."""
    claw(world)
    world.write_conf(IDS)
    transcript(world, model="<synthetic>")
    code, out, err = start(world)
    assert code == 10 and err == ("conduct: the background session of soups-tools is up, but claude answered its first line with an error of its own and no "
                                 f"model did: it may not know claude-opus-5-6, which was asked for. What it shows: claude logs {ID}\n")
    assert "It runs on" not in out


def test_a_session_that_has_not_replied_in_time_is_said_and_waited_for_no_longer_than_before(world):
    folder = claw(world)
    world.write_conf(IDS)
    slept = []
    code, out, _ = start(world, sleep=slept.append)
    assert code == 0 and out.endswith(f"\nWhich model it runs on is not known yet: it has not replied. {LOOK}.\n") and sum(slept) == 30
    write_tree(world.bin, {"live.json": "[]", "live-after.json": json.dumps([listed(folder, name=NAME, kind="background")])})
    slept.clear()

    def replies(seconds):
        slept.append(seconds)
        if sum(slept) == 12:
            transcript(world, model="claude-opus-5-6")
    code, out, _ = start(world, "--again", sleep=replies)
    assert code == 0 and out.endswith("\nIt runs on claude-opus-5-6, as asked.\n") and sum(slept) == 12


def test_a_session_that_is_not_listed_has_no_model_that_is_known(world):
    claw(world, after=False)
    world.write_conf(IDS)
    transcript(world, CLI, model="claude-opus-5-5")
    code, out, _ = start(world)
    assert code == 0 and out.endswith(f"\nWhich model it runs on is not known: the listing does not show it. {LOOK}.\n")


def test_an_id_that_claude_refuses_is_named_and_the_word_is_not_tried(world):
    claw(world)
    world.write_conf(IDS)
    world.fail("claude:--bg")
    code, out, err = start(world)
    assert code == 6 and len(started(world)) == 1 and "claude-opus-5-6" in err and "It runs on" not in out


@pytest.mark.parametrize("value, why", [
    ("opus", '"opus" is not WORD=ID'), ("opus=", '"opus=" is not WORD=ID'), ("opus=claude-sonnet-5-6", "claude-sonnet-5-6 is no opus: the id has the word"),
    ("opus=opus", "opus is no opus: the id has the word"), ("opus=claude-opus-5-6 opus=claude-opus-5-5", "opus is named twice"),
    ("opus=claude-opus-5-6;rm", "claude-opus-5-6;rm is no opus: the id has the word"), ("Opus=claude-Opus-5", "claude-Opus-5 is no Opus: the id has the word"),
])
def test_a_setting_that_is_not_right_is_refused_before_anything_is_run(world, value, why):
    claw(world)
    world.write_conf(f"MODEL_IDS={value}\n")
    code, out, err = start(world)
    assert (code, out) == (2, "") and world.calls() == [] and "MODEL_IDS" in err and why in err


def test_no_form_prints_the_id_in_place_of_the_advice_to_find_it(world):
    no_form_claw(world)
    world.write_conf(IDS)
    for argv in (("start", "soups-tools", "--no-form", "--dry-run"), ("start", "soups-tools", "--no-form")):
        code, out, _ = run(world, *argv)
        assert code == 0 and values(out)["model"] == "claude-opus-5-6" and "pass the full id" not in out
        assert "\nThe permission mode is that of its last session. " in out


def test_no_form_with_no_id_for_the_word_is_as_it_was(world):
    no_form_claw(world)
    out = run(world, "start", "soups-tools", "--no-form", "--dry-run")[1]
    assert values(out)["model"] == "opus" and "pass the full id of the newest model of that name" in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_an_id_with_a_date_and_a_window_is_the_same_model(world):
    claw(world)
    world.write_conf("MODEL_IDS=opus=claude-opus-5-6-20261201[1m]\n")
    transcript(world, model="claude-opus-5-6-20261201")
    code, out, _ = start(world)
    assert code == 0 and out.endswith("\nIt runs on claude-opus-5-6-20261201, as asked.\n")
