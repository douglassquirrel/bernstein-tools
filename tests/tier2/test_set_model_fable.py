"""set-model takes fable, and the way back (PLAN.md, "`set-model` takes fable", Settled 245, Request 130): MODEL=fable is set and
noticed like opus or sonnet; OPUS_ONLY refuses only a model lower than opus; every other refusal stays. Invented projects only."""

import os

import pytest
from conftest import tree
from test_set_model import KEPT, body, pair, refused, sends, setmodel

WAITING = pytest.mark.xfail(strict=True, reason="waiting for the code (Request 130: fable is allowed)")


def on(folder, model):
    """Write the project's lobster.conf with MODEL=model, as if an earlier run had set it."""
    path = os.path.join(folder, "lobster.conf")
    with open(path) as f:
        text = f.read()
    with open(path, "w") as f:
        f.write(text.replace("MODEL=opus", f"MODEL={model}"))


@WAITING
def test_the_help_names_fable(world):
    code, out, _err = setmodel(world, "--help")
    assert code == 0 and "MODEL=opus, MODEL=sonnet, MODEL=fable" in " ".join(out.split())


@WAITING
def test_a_dry_run_then_a_real_run_to_fable_then_back_to_opus(world):
    folder = pair(world)
    conf = os.path.join(folder, "lobster.conf")
    before = tree(folder)
    kept = f"{folder}/{KEPT}"
    code, out, err = setmodel(world, "--dry-run", "--as", "provisioner", "recipes", "MODEL=fable")
    assert (code, err) == (0, "")
    assert out.startswith(f"recipes: {conf}\n  is:       MODEL=opus\n  would be: MODEL=fable\n")
    assert out.endswith("subject \"Notice: your MODEL is now fable\":\n\n" + body("recipes", "MODEL", "opus", "fable", kept))
    assert tree(folder) == before and sends(world) == []

    code, out, err = setmodel(world, "--as", "provisioner", "recipes", "MODEL=fable")
    assert (code, err) == (0, "")
    after = tree(folder)
    assert after.pop(KEPT) == before["lobster.conf"]
    assert after.pop("lobster.conf") == before["lobster.conf"].replace(b"MODEL=opus", b"MODEL=fable")
    (sent,) = sends(world)
    assert sent["args"][:7] == ["send", "--as", "provisioner", "--to", "recipes", "--subject", "Notice: your MODEL is now fable"]
    assert sent["stdin"] == body("recipes", "MODEL", "opus", "fable", kept)

    os.rename(os.path.join(folder, "_to_delete"), os.path.join(folder, "_to_delete-first"))     # the second run keeps its own copy
    code, out, err = setmodel(world, "--as", "provisioner", "recipes", "MODEL=opus")
    assert (code, err) == (0, "")
    with open(conf, "rb") as f:
        assert f.read() == before["lobster.conf"]
    assert sends(world)[-1]["stdin"] == body("recipes", "MODEL", "fable", "opus", kept)


@WAITING
@pytest.mark.parametrize("state", ["fresh", "stale"])
def test_to_fable_a_project_with_anyone_on_duty_is_refused(world, state):
    folder = pair(world)
    world.duty({"recipes": state})
    said = refused(world, folder, "--as", "provisioner", "recipes", "MODEL=fable")
    assert said.startswith("mac is on duty for recipes (last beat ")


@WAITING
def test_to_fable_the_mailbox_s_own_settings_and_a_conductor_are_refused(world):
    folder = pair(world)
    assert refused(world, folder, "--as", "recipes", "recipes", "MODEL=fable") == (
        "recipes cannot change its own settings: run set-model as another mailbox; nothing was changed")
    conductor = world.conductor("maestro")
    world.project("maestro-tools", "code")
    assert refused(world, conductor, "--as", "provisioner", "maestro", "MODEL=fable") == (
        "maestro is a conductor: its lobster.conf is its own, and is changed there by hand; nothing was changed")


@WAITING
def test_haiku_is_still_refused(world):
    folder = pair(world)
    assert refused(world, folder, "--as", "provisioner", "recipes", "MODEL=haiku") == (
        "MODEL must be opus, sonnet or fable, not haiku: no other model is set without Squirrel's OK; nothing was changed")


@WAITING
def test_a_project_that_must_stay_on_opus_may_go_to_fable_and_back_but_never_to_sonnet(world):
    folder = pair(world, opus_only="recipes")
    code, _out, err = setmodel(world, "--as", "provisioner", "recipes", "MODEL=fable")
    assert (code, err) == (0, "")
    assert refused(world, folder, "--as", "provisioner", "recipes", "MODEL=sonnet") == (
        "recipes must stay on opus: set-model does not lower it; nothing was changed")
    os.rename(os.path.join(folder, "_to_delete"), os.path.join(folder, "_to_delete-first"))
    code, _out, err = setmodel(world, "--as", "provisioner", "recipes", "MODEL=opus")
    assert (code, err) == (0, "")
    assert [s["args"][6] for s in sends(world)] == ["Notice: your MODEL is now fable", "Notice: your MODEL is now opus"]


def test_from_fable_to_sonnet_a_project_not_on_the_list_may_go(world):
    folder = pair(world)
    on(folder, "fable")
    code, _out, err = setmodel(world, "--as", "provisioner", "recipes", "MODEL=sonnet")
    assert (code, err) == (0, "")
    assert sends(world)[-1]["args"][6] == "Notice: your MODEL is now sonnet"
