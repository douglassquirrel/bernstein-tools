"""The form that conduct start and conduct restart open for a Claude Code session begins with the model and effort to set in it, which its link cannot
carry (PLAN.md, Request 162). Everything is invented."""

import os

import pytest
from conftest import tree
from test_conduct import opened, sent
from test_conduct_restart import handing_over, soups
from test_conduct_restart_model import text_of
from test_feeler_on_the_mac import mac_feeler
from test_needs_order import rows
from test_no_form import claw, link_in, run, values
from test_session_setting import ganglion
from test_start_beside import left

BEFORE = "Before you press send: "
OPUS = f"{BEFORE}set the model to Opus and the effort to High."
NONE_OF = "{} in its lobster.conf is none of {}, the names the form offers: the form will name it as it stands."
MODELS = "haiku, sonnet, opus or fable"
EFFORTS = "low, medium, high, xhigh or max"


def asking(folder, model, effort):
    """The project's lobster.conf with this MODEL and EFFORT in place of its own."""
    path = os.path.join(folder, "lobster.conf")
    with open(path, encoding="utf-8") as f:
        kept = [line for line in f.read().splitlines() if not line.startswith(("MODEL=", "EFFORT="))]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join([*kept, f"MODEL={model}", f"EFFORT={effort}"]) + "\n")
    return folder


def opened_text(world):
    ((link,),) = opened(world)
    return text_of(link)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("model, effort, sentence", [
    ("sonnet", "high", f"{BEFORE}set the model to Sonnet and the effort to High."),
    ("opus", "medium", f"{BEFORE}set the model to Opus and the effort to Medium."),
    ("fable", "xhigh", f"{BEFORE}set the model to Fable and the effort to Extra High."),
])
def test_the_form_begins_with_the_model_and_effort_of_lobster_conf_and_the_dry_run_says_so_on_a_line_of_its_own(world, model, effort, sentence):
    folder = asking(claw(world), model, effort)
    before = tree(world.home)
    code, dry, err = world.conduct("start", "soups-tools", "--dry-run")
    assert (code, err) == (0, "") and opened(world) == sent(world) == [] and tree(world.home) == before
    assert dry.splitlines().count(f"The form will say: {sentence}") == 1 and "none of" not in dry
    code, _out, err = world.conduct("start", "soups-tools")
    assert (code, err) == (0, "") and opened(world) == [[link_in(dry)]]
    assert opened_text(world) == (
        f"{sentence} Session title: soups-tools · 18 October. This session must work in {folder}. If your working folder is anything else, say "
        "\"the app opened me in the wrong folder\" and stop. Otherwise read START-HERE.txt there and do what it says, starting with its step 0 "
        "before anything else.")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("model, effort, named, notes", [
    ("gpt", "high", "the model to gpt and the effort to High", [NONE_OF.format("MODEL=gpt", MODELS)]),
    ("claude-opus-5-6", "high", "the model to claude-opus-5-6 and the effort to High", [NONE_OF.format("MODEL=claude-opus-5-6", MODELS)]),
    ("opus", 'very "é" $HOME', 'the model to Opus and the effort to very "é" $HOME', [NONE_OF.format('EFFORT=very "é" $HOME', EFFORTS)]),
    ("gpt", "very", "the model to gpt and the effort to very", [NONE_OF.format("MODEL=gpt", MODELS), NONE_OF.format("EFFORT=very", EFFORTS)]),
])
def test_a_word_the_form_does_not_offer_is_named_as_it_stands_which_the_dry_run_says_and_nothing_is_refused(world, model, effort, named, notes):
    asking(claw(world), model, effort)
    code, dry, err = world.conduct("start", "soups-tools", "--dry-run")
    assert (code, err) == (0, "") and f"The form will say: {BEFORE}set {named}." in dry.splitlines()
    assert [line for line in dry.splitlines() if "none of" in line] == notes
    assert world.conduct("start", "soups-tools")[0] == 0
    assert opened_text(world).startswith(f"{BEFORE}set {named}. Session title: ")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("make, argv", [
    (lambda world: left(world), ("soups-tools", "--beside")),
    (lambda world: claw(world), ("soups-tools", "--again")),
    (lambda world: mac_feeler(world), ("agents",)),
    (lambda world: ganglion(world, "SESSION=code"), ("recipes",)),
], ids=["beside", "again", "feeler", "ganglion"])
def test_whatever_is_started_in_claude_code_its_form_has_the_sentence_once_and_first(world, make, argv):
    make(world)
    code, _out, err = world.conduct("start", *argv)
    assert (code, err) == (0, "")
    assert opened_text(world).startswith(f"{OPUS} Session title: ") and opened_text(world).count(BEFORE) == 1


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_restart_opens_a_form_that_begins_with_it_and_its_dry_run_says_it(world):
    folder = asking(soups(world), "sonnet", "xhigh")
    sentence = f"{BEFORE}set the model to Sonnet and the effort to Extra High."
    code, dry, err = world.conduct("restart", "soups-tools", "--dry-run")
    assert (code, err) == (0, "") and dry.splitlines().count(f"The form will say: {sentence}") == 1
    assert world.conduct("restart", "soups-tools", sleep=handing_over(world, folder))[0] == 0
    assert opened_text(world).startswith(f"{sentence} Session title: ")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("flags", [(), ("--dry-run",)])
def test_without_a_form_it_is_in_the_link_for_a_refusal_and_not_in_the_prompt(world, flags):
    claw(world)
    code, out, err = run(world, "start", "soups-tools", "--no-form", *flags)
    assert (code, err) == (0, "") and opened(world) == []
    assert text_of(link_in(out)).startswith(f"{OPUS} Session title: ")
    assert values(out)["prompt"].startswith("Session title: ") and BEFORE not in values(out)["prompt"]
    assert "The form will say" not in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_link_of_a_start_that_still_waits_has_it_too(world):
    assert text_of(rows(world)["start_waiting"]["link"]).startswith(f"{OPUS} Session title: ")


def test_a_cowork_form_is_as_it_was(world):
    ganglion(world)
    code, dry, err = world.conduct("start", "recipes", "--dry-run")
    assert (code, err) == (0, "") and "The form will say" not in dry
    assert text_of(link_in(dry)).startswith("Session title: recipes · 18 October. Read START-HERE.txt ")


def test_a_background_session_is_given_its_first_line_without_it(world):
    claw(world)
    code, dry, err = world.conduct("start", "soups-tools", "--background", "--dry-run")
    assert (code, err) == (0, "") and BEFORE not in dry and "Session title: soups-tools" in dry


@pytest.mark.parametrize("model, effort, key", [("", "high", "MODEL"), ("opus", "", "EFFORT")])
def test_a_project_that_names_no_model_or_no_effort_is_refused_as_before(world, model, effort, key):
    asking(claw(world), model, effort)
    code, _out, err = world.conduct("start", "soups-tools")
    assert (code, _out) == (3, "") and f"has no {key}, which START-HERE.txt step 0 reads" in err and opened(world) == sent(world) == []
