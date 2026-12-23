"""set-model: set a project's MODEL or EFFORT and send it the notice, as the mailbox the command is run as
(PLAN.md, Settled 239, Request 121)."""

import datetime
import io
import os
import subprocess
import sys

import pytest
from conftest import tree, write_tree

NOW = datetime.datetime(2026, 10, 18, 9, 40, tzinfo=datetime.timezone.utc)
KEPT = os.path.join("_to_delete", "before-conf-change-2026-10-18-0940", "lobster.conf")


def setmodel(world, *argv):
    from bernstein import setmodel as command
    out, err = io.StringIO(), io.StringIO()
    env = {"PATH": world.bin + os.pathsep + "/usr/bin:/bin", "HOME": world.home, "BERNSTEIN_CONF": world.conf}
    code = command.main(list(argv), env=env, today=NOW, out=out, err=err, sleep=lambda seconds: None)
    return code, out.getvalue(), err.getvalue()


def pair(world, opus_only="stonework"):
    """recipes and recipes-tools, nobody on duty, on opus at high; the settings name who must stay on opus."""
    folder = world.project("recipes", "non-code")
    world.project("recipes-tools", "code")
    write_tree(folder, {"CLAUDE.md": "Ours.\n", "notes/keep.md": "kept é\n"})
    world.duty({"recipes": None, "recipes-tools": None, "stonework": None})
    if opus_only is not None:
        world.write_conf(f"OPUS_ONLY={opus_only}\n")
    return folder


def sends(world):
    return [c for c in world.calls() if c["prog"] == "lobster-mail" and c["args"][:1] == ["send"]]


def body(name, key, was, now, kept, mailbox="provisioner"):
    return (f"To {name}, from {mailbox}.\n\nOn 18 October 2026, 09:40Z your lobster.conf was changed with set-model: "
            f"{key} was {was} and is now {now}. The new setting counts from your next start; nothing else in your "
            f"project changed. The file as it was is kept in {kept}.\n")


def test_help_names_the_command_and_its_form(world):
    code, out, err = setmodel(world, "--help")
    assert (code, err) == (0, "")
    assert "usage: set-model [-h] [--dry-run] --as MAILBOX PROJECT KEY=VALUE" in out
    for word in ("MODEL", "EFFORT", "opus", "sonnet", "OPUS_ONLY", "_to_delete", "notice"):
        assert word in out


@pytest.mark.parametrize("argv, said", [
    ((), "the following arguments are required: --as, PROJECT, KEY=VALUE"),
    (("recipes", "MODEL=sonnet"), "the following arguments are required: --as"),
    (("--as", "provisioner", "recipes"), "the following arguments are required: KEY=VALUE"),
    (("--as", "provisioner", "recipes", "MODEL=sonnet", "EFFORT=low"), "unrecognized arguments: EFFORT=low"),
    (("--dr", "--as", "provisioner", "recipes", "MODEL=sonnet"), "unrecognized arguments: --dr"),
    (("--as", "Quarter Master", "recipes", "MODEL=sonnet"),
     "--as: use only lower-case letters, digits and hyphens"),
    (("--as", "provisioner", "recipes", "MODEL"),
     "'MODEL' is not KEY=VALUE: give MODEL=opus, MODEL=sonnet or EFFORT=high, for example"),
])
def test_a_run_that_is_not_exactly_one_mailbox_one_project_and_one_setting_is_exit_2_and_looks_at_nothing(
        world, argv, said):
    folder = pair(world)
    before = tree(folder)
    code, out, err = setmodel(world, *argv)
    assert (code, out, err) == (2, "", f"set-model: {said} (set-model --help shows the form)\n")
    assert tree(folder) == before and world.calls() == []


def test_a_real_run_changes_one_line_keeps_the_old_file_and_sends_the_notice_as_the_mailbox_it_is_run_as(world):
    folder = pair(world)
    conf = os.path.join(folder, "lobster.conf")
    before = tree(folder)
    code, out, err = setmodel(world, "--as", "provisioner", "recipes", "MODEL=sonnet")
    assert (code, err) == (0, "")
    after = tree(folder)
    was = before["lobster.conf"]
    assert after.pop(KEPT) == was
    assert after.pop("lobster.conf") == was.replace(b"MODEL=opus", b"MODEL=sonnet")
    del before["lobster.conf"]
    assert after == before
    kept = f"{folder}/{KEPT}"
    assert out == (f"recipes: {conf}\n  was: MODEL=opus\n  now: MODEL=sonnet\n"
                   f"  the file as it was is kept in {kept}\n"
                   "Nothing was committed. The notice was sent to recipes as provisioner: "
                   "2026-10-18-0940-bernstein-to-recipes\n")
    assert [(c["prog"], c["args"][:1]) for c in world.calls()] == [("lobster-mail", ["duty"]), ("lobster-mail", ["send"])]
    (sent,) = sends(world)
    assert sent["args"] == ["send", "--as", "provisioner", "--to", "recipes", "--subject",
                            "Notice: your MODEL is now sonnet", "--root", world.mail, "--json", "-"]
    assert sent["stdin"] == body("recipes", "MODEL", "opus", "sonnet", kept)


def test_dry_run_prints_the_notice_whole_changes_nothing_and_sends_nothing(world):
    folder = pair(world)
    conf = os.path.join(folder, "lobster.conf")
    before = tree(folder)
    code, out, err = setmodel(world, "--dry-run", "--as", "provisioner", "recipes", "MODEL=sonnet")
    assert (code, err) == (0, "")
    kept = f"{folder}/{KEPT}"
    assert out == (f"recipes: {conf}\n  is:       MODEL=opus\n  would be: MODEL=sonnet\n"
                   f"  the file as it is would be kept in {kept}\n"
                   "Dry run: nothing was changed and nothing was sent. After the real run recipes is sent this notice, "
                   "as provisioner, subject \"Notice: your MODEL is now sonnet\":\n\n"
                   + body("recipes", "MODEL", "opus", "sonnet", kept))
    assert tree(folder) == before and not os.path.lexists(os.path.join(folder, "_to_delete"))
    assert sends(world) == []


def test_effort_is_set_the_same_way(world):
    folder = pair(world)
    code, _out, err = setmodel(world, "--as", "provisioner", "recipes", "EFFORT=xhigh")
    assert (code, err) == (0, "")
    with open(os.path.join(folder, "lobster.conf"), "rb") as f:
        assert b"EFFORT=xhigh\n" in f.read()
    (sent,) = sends(world)
    assert sent["args"][sent["args"].index("--subject") + 1] == "Notice: your EFFORT is now xhigh"
    assert sent["stdin"] == body("recipes", "EFFORT", "high", "xhigh", f"{folder}/{KEPT}")


def test_a_project_already_at_the_value_is_exit_0_and_nothing_is_looked_up_or_sent(world):
    folder = pair(world)
    before = tree(folder)
    world.duty({"recipes": "fresh"})
    for argv in (("--as", "provisioner", "recipes", "MODEL=opus"),
                 ("--dry-run", "--as", "provisioner", "recipes", "MODEL=opus")):
        code, out, err = setmodel(world, *argv)
        assert (code, err) == (0, "")
        assert out == f"recipes: MODEL is already opus in {folder}/lobster.conf: nothing to change\n"
    assert tree(folder) == before and world.calls() == []


def refused(world, folder, *argv, code=3):
    """Run it for real and as a dry run: the same refusal, nothing printed, nothing changed, made or sent."""
    before = tree(folder) if os.path.isdir(folder) else None
    said = set()
    for run in (argv, ("--dry-run",) + argv):
        got, out, err = setmodel(world, *run)
        assert (got, out) == (code, "")
        assert err.startswith("set-model: ") and err.endswith("\n") and err.count("\n") == 1
        said.add(err[len("set-model: "):-1])
    if before is not None:
        assert tree(folder) == before and not os.path.lexists(os.path.join(folder, "_to_delete"))
    assert sends(world) == [] and len(said) == 1
    return said.pop()


@pytest.mark.parametrize("key", ["SISTER", "CLAWS", "FOLDERS", "SESSION", "KIND", "SELF", "PACE"])
def test_any_setting_but_model_and_effort_is_refused_before_anything_is_looked_at(world, key):
    folder = pair(world)
    assert refused(world, folder, "--as", "provisioner", "recipes", f"{key}=x") == (
        f"set-model changes only MODEL and EFFORT, not {key}; nothing was changed")
    assert world.calls() == []


@pytest.mark.xfail(strict=True, reason="waiting for the code (Request 130: fable is allowed)")
@pytest.mark.parametrize("model", ["haiku", "Fable", "Opus", "opus-4", "", "opus sonnet", "fable opus"])
def test_a_model_other_than_opus_sonnet_or_fable_is_refused(world, model):
    folder = pair(world)
    shown = model if model else "empty"
    assert refused(world, folder, "--as", "provisioner", "recipes", f"MODEL={model}") == (
        f"MODEL must be opus, sonnet or fable, not {shown}: no other model is set without Squirrel's OK; nothing was changed")
    assert world.calls() == []


def test_an_effort_that_is_not_one_of_the_five_is_refused(world):
    folder = pair(world)
    assert refused(world, folder, "--as", "provisioner", "recipes", "EFFORT=extreme") == (
        "EFFORT must be one of low, medium, high, xhigh, max, not extreme; nothing was changed")
    assert world.calls() == []


@pytest.mark.parametrize("opus_only", [None, ""])
def test_with_no_list_of_projects_that_must_stay_on_opus_every_run_is_refused(world, opus_only):
    folder = pair(world, opus_only=opus_only)
    assert refused(world, folder, "--as", "provisioner", "recipes", "MODEL=sonnet") == (
        f"OPUS_ONLY is not set in {world.conf}: say which projects must stay on opus (names separated by spaces, "
        "or none), so that set-model knows what it must not lower; nothing was changed")
    assert world.calls() == []


def test_none_in_the_list_means_nobody_and_a_run_then_goes_on(world):
    pair(world, opus_only="none")
    code, _out, err = setmodel(world, "--as", "provisioner", "recipes", "MODEL=sonnet")
    assert (code, err) == (0, "")
    assert len(sends(world)) == 1


def test_a_project_on_the_list_is_not_lowered_but_may_be_raised_and_its_effort_changed(world):
    pair(world)
    stone = world.project("stonework", "non-code")
    world.project("stonework-tools", "code")
    with open(os.path.join(stone, "lobster.conf"), "w") as f:
        f.write("KIND=non-code\nSELF=stonework\nSISTER=stonework-tools\nMODEL=sonnet\nEFFORT=high\n")
    world.duty({"recipes": None, "recipes-tools": None, "stonework": None, "stonework-tools": None})
    assert refused(world, stone, "--as", "provisioner", "stonework", "MODEL=sonnet") == (
        "stonework must stay on opus: set-model does not lower it; nothing was changed")
    assert world.calls() == []
    code, _out, err = setmodel(world, "--as", "provisioner", "stonework", "MODEL=opus")
    assert (code, err) == (0, "")
    code, _out, err = setmodel(world, "--as", "provisioner", "stonework", "EFFORT=low")
    assert (code, err) == (0, "")
    assert len(sends(world)) == 2


def test_a_conductor_is_refused(world):
    pair(world)
    folder = world.conductor("maestro")
    world.project("maestro-tools", "code")
    assert refused(world, folder, "--as", "provisioner", "maestro", "MODEL=sonnet") == (
        "maestro is a conductor: its lobster.conf is its own, and is changed there by hand; nothing was changed")


def test_a_project_cannot_change_its_own_settings(world):
    folder = pair(world)
    assert refused(world, folder, "--as", "recipes", "recipes", "MODEL=sonnet") == (
        "recipes cannot change its own settings: run set-model as another mailbox; nothing was changed")
    assert world.calls() == []


@pytest.mark.parametrize("state", ["fresh", "stale"])
def test_a_project_with_anyone_on_duty_is_refused_and_nothing_is_sent(world, state):
    folder = pair(world)
    world.duty({"recipes": state})
    said = refused(world, folder, "--as", "provisioner", "recipes", "MODEL=sonnet")
    assert said.startswith("mac is on duty for recipes (last beat ") and said.endswith("; nothing was changed")


def test_a_notice_that_cannot_be_sent_is_exit_4_says_the_file_was_changed_and_gives_the_notice(world):
    folder = pair(world)
    world.fail("lobster-mail:send:1")
    code, out, err = setmodel(world, "--as", "provisioner", "recipes", "MODEL=sonnet")
    kept = f"{folder}/{KEPT}"
    assert code == 4 and out.startswith(f"recipes: {folder}/lobster.conf\n  was: MODEL=opus\n")
    assert err.startswith("set-model: lobster-mail send to recipes failed (exit 1)\n")
    assert f"lobster.conf WAS changed (the old file is kept in {kept}); the notice was NOT sent. " in err
    assert "Send it as provisioner:\n\n" + body("recipes", "MODEL", "opus", "sonnet", kept) in err
    with open(os.path.join(folder, "lobster.conf"), "rb") as f:
        assert b"MODEL=sonnet\n" in f.read()


def test_a_notice_delivered_but_not_kept_by_the_sender_is_said_and_is_not_sent_again(world):
    pair(world)
    world.fail("lobster-mail:send:7")
    code, out, err = setmodel(world, "--as", "provisioner", "recipes", "MODEL=sonnet")
    assert code == 0
    assert err.startswith("set-model: the notice reached recipes, but provisioner's own copy of it could not be kept "
                          "(lobster-mail exit 7); it was not sent again\n")
    assert len(sends(world)) == 1 and out.endswith("The notice was sent to recipes as provisioner.\n")


def test_arguments_with_quotes_dollars_newlines_and_accents_are_data(world):
    folder = pair(world)
    before = tree(folder)
    for odd in ("MODEL=$(id)", "MODEL='opus'", "MODEL=opus\nKIND=code", "MODEL=é"):
        code, out, err = setmodel(world, "--as", "provisioner", "recipes", odd)
        assert code == 3 and out == "" and err.startswith("set-model: ")
    assert tree(folder) == before and sends(world) == []


def test_the_command_file_runs_as_a_program(world, tmp_path):
    pair(world)
    here = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    env = {"PATH": world.bin + os.pathsep + "/usr/bin:/bin", "HOME": world.home, "BERNSTEIN_CONF": world.conf}
    done = subprocess.run([sys.executable, os.path.join(here, "set-model"), "--dry-run", "--as", "provisioner",
                           "recipes", "MODEL=sonnet"], env=env, capture_output=True, text=True, check=False)
    assert (done.returncode, done.stderr) == (0, "")
    assert "Dry run: nothing was changed and nothing was sent." in done.stdout


def test_a_bad_line_in_bernsteins_own_settings_is_exit_2(world):
    folder = pair(world)
    before = tree(folder)
    world.write_conf("OPUS_ONLY=Stone Work\n")
    code, out, err = setmodel(world, "--as", "provisioner", "recipes", "MODEL=sonnet")
    assert (code, out) == (2, "")
    assert err == f"set-model: {world.conf}: line 7: OPUS_ONLY must be project names separated by spaces, or none\n"
    assert tree(folder) == before and world.calls() == []


def test_with_no_settings_file_there_is_no_list_and_the_run_is_refused_naming_the_default_file(world):
    folder = pair(world)
    before = tree(folder)
    env = {"PATH": world.bin + os.pathsep + "/usr/bin:/bin", "HOME": world.home}
    from bernstein import setmodel as command
    out, err = io.StringIO(), io.StringIO()
    code = command.main(["--as", "provisioner", "recipes", "MODEL=sonnet"], env=env, today=NOW, out=out, err=err,
                        sleep=lambda seconds: None)
    assert (code, out.getvalue()) == (3, "")
    assert err.getvalue().startswith(f"set-model: OPUS_ONLY is not set in {world.home}/.bernstein.conf: ")
    assert tree(folder) == before and world.calls() == []


@pytest.mark.parametrize("answer", ["not json\n", "{}\n", "[]\n", '{"id": null}\n'])
def test_a_notice_whose_answer_has_no_id_is_said_to_be_sent_all_the_same(world, monkeypatch, answer):
    from bernstein import conduct
    pair(world)
    real = conduct.run
    monkeypatch.setattr(conduct, "run", lambda argv, *rest, **kw: answer if argv[1] == "send" else real(argv, *rest, **kw))
    code, out, err = setmodel(world, "--as", "provisioner", "recipes", "MODEL=sonnet")
    assert (code, err) == (0, "") and out.endswith("The notice was sent to recipes as provisioner.\n")


def test_a_project_called_none_is_not_the_word_none_in_the_list(world):
    pair(world, opus_only="none")
    world.project("none", "non-code")
    world.project("none-tools", "code")
    world.duty({"none": None, "none-tools": None})
    code, _out, err = setmodel(world, "--as", "provisioner", "none", "MODEL=sonnet")
    assert (code, err) == (0, "")


def test_a_setting_the_file_lacks_is_added_and_the_notice_says_it_was_not_set(world):
    folder = pair(world)
    with open(os.path.join(folder, "lobster.conf"), "w") as f:
        f.write("KIND=non-code\nSELF=recipes\nSISTER=recipes-tools\nEFFORT=high\n")
    code, out, err = setmodel(world, "--as", "provisioner", "recipes", "MODEL=sonnet")
    assert (code, err) == (0, "")
    assert "  was: (no MODEL line)\n  now: MODEL=sonnet (added as the last line)\n" in out
    (sent,) = sends(world)
    assert sent["stdin"] == body("recipes", "MODEL", "not set", "sonnet", f"{folder}/{KEPT}")
