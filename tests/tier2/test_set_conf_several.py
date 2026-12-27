"""set-conf with KEEP_OUTPUT, and with several projects in one run: set-conf KEY=VALUE PROJECT ... (Request 159). Every project is invented."""

import json
import os

import pytest
from conftest import tree
from test_set_conf import KEPT, OWED, setconf

KEEP = "KEEP_OUTPUT=yes"
LINES = {"soups-tools": "", "stews-tools": "KEEP_OUTPUT=no\n", "pies-tools": "KEEP_OUTPUT=yes\n"}
ON_DUTY = ("set-conf: {0} was passed over: mac is on duty for {0} (last beat 2026-10-18T09:30:00Z): a project's files are not changed under a session. "
           "Stop it with conduct stop, or conduct reset if it is gone\n")


def claws(world, **on_duty):
    """Three lone claws, the first without a KEEP_OUTPUT line, the second with no, the third with yes: {name: folder}."""
    folders = {name: world.project(name, "code", sister="") for name in LINES}
    for name, line in LINES.items():
        with open(os.path.join(folders[name], "lobster.conf"), "a", encoding="utf-8") as f:
            f.write(line)
    world.duty({name: on_duty.get(name.split("-")[0]) for name in LINES})
    return folders


def conf(folder):
    with open(os.path.join(folder, "lobster.conf"), encoding="utf-8", newline="") as f:
        return f.read()


def kept(folder):
    return os.path.join(folder, KEPT)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("value", ["yes", "no"])
def test_keep_output_is_set_as_the_other_settings_are(world, value):
    folder = claws(world)["soups-tools"]
    before = conf(folder)
    code, out, err = setconf(world, "soups-tools", f"KEEP_OUTPUT={value}")
    assert (code, err) == (0, "") and conf(folder) == before + f"KEEP_OUTPUT={value}\n"
    assert out == (f"soups-tools: {folder}/lobster.conf\n  was: (no KEEP_OUTPUT line)\n  now: KEEP_OUTPUT={value} (added as the last line)\n"
                   f"  the file as it was is kept in {kept(folder)}\n" + OWED.format("soups-tools"))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("value", ["", "Yes", "YES", "true", "1", "y", "yes no", "yes # keep"])
def test_any_other_word_is_refused_before_a_project_is_looked_at(world, value):
    folders = claws(world)
    before = [tree(folder) for folder in folders.values()]
    for argv in (("soups-tools", f"KEEP_OUTPUT={value}"), (f"KEEP_OUTPUT={value}", *folders)):
        code, out, err = setconf(world, *argv)
        assert (code, out) == (3, "")
        assert err == (f"set-conf: KEEP_OUTPUT is yes or no, written so, not {value or 'empty'}: lobster-tools' job turn keeps nothing for any "
                       "other word; nothing was changed\n")
    assert [tree(folder) for folder in folders.values()] == before and world.calls() == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("before, after", [
    ("KIND=code\nSELF=soups-tools\nSISTER=\nMODEL=opus\nEFFORT=high", "KIND=code\nSELF=soups-tools\nSISTER=\nMODEL=opus\nEFFORT=high\nKEEP_OUTPUT=yes\n"),
    ("KIND=code\r\nSELF=soups-tools\r\nMODEL=opus\r\nEFFORT=high\r\n", "KIND=code\r\nSELF=soups-tools\r\nMODEL=opus\r\nEFFORT=high\r\nKEEP_OUTPUT=yes\r\n"),
    ("KEEP_OUTPUT=no\nKIND=code\nSELF=soups-tools\nMODEL=opus\nEFFORT=high\nKEEP_OUTPUT=no\n",
     "KEEP_OUTPUT=no\nKIND=code\nSELF=soups-tools\nMODEL=opus\nEFFORT=high\nKEEP_OUTPUT=yes\n")])
def test_a_file_with_no_line_end_with_crlf_or_with_the_line_twice(world, before, after):
    """job turn reads the last line for the key, whatever the line ends are, as conduct does (tried with the real one, 27 December 2026)."""
    folder = claws(world)["soups-tools"]
    with open(os.path.join(folder, "lobster.conf"), "w", encoding="utf-8", newline="") as f:
        f.write(before)
    assert setconf(world, "soups-tools", KEEP)[0] == 0 and conf(folder) == after


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_setting_first_and_one_project_is_the_same_run(world):
    folder = claws(world)["soups-tools"]
    first = setconf(world, "--dry-run", "soups-tools", KEEP)
    assert first[0] == 0 and setconf(world, KEEP, "soups-tools", "--dry-run") == first == setconf(world, KEEP, "--dry-run", "soups-tools")
    assert "KEEP_OUTPUT" not in conf(folder)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_several_projects_each_in_a_line_of_its_own(world):
    folders = claws(world)
    before = {name: conf(folder) for name, folder in folders.items()}
    code, out, err = setconf(world, KEEP, *folders)
    assert (code, err) == (0, "")
    assert out == (
        f"soups-tools: {KEEP} added (there was no KEEP_OUTPUT line); the file as it was is kept in {kept(folders['soups-tools'])}\n"
        f"stews-tools: KEEP_OUTPUT=no is now {KEEP}; the file as it was is kept in {kept(folders['stews-tools'])}\n"
        f"pies-tools: KEEP_OUTPUT is already yes in {folders['pies-tools']}/lobster.conf: nothing to change\n"
        "Nothing was committed and nothing was sent: soups-tools and stews-tools are owed a notice by mail of this change.\n")
    assert conf(folders["soups-tools"]) == before["soups-tools"] + KEEP + "\n"
    assert conf(folders["stews-tools"]) == before["stews-tools"].replace("KEEP_OUTPUT=no", KEEP)
    assert conf(folders["pies-tools"]) == before["pies-tools"]
    for name in ("soups-tools", "stews-tools"):
        with open(kept(folders[name]), encoding="utf-8") as f:
            assert f.read() == before[name]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_dry_run_of_several_changes_nothing_and_says_what_the_real_run_does(world):
    folders = claws(world, stews="fresh")
    before = [tree(folder) for folder in folders.values()]
    code, out, err = setconf(world, KEEP, *folders, "--dry-run")
    assert code == 3 and err == ON_DUTY.format("stews-tools")
    assert out == (
        f"soups-tools: {KEEP} would be added (there is no KEEP_OUTPUT line); the file as it is would be kept in {kept(folders['soups-tools'])}\n"
        f"pies-tools: KEEP_OUTPUT is already yes in {folders['pies-tools']}/lobster.conf: nothing to change\n"
        "Dry run: nothing was changed. After the real run soups-tools is owed a notice by mail of the change.\n")
    assert [tree(folder) for folder in folders.values()] == before


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("state", ["fresh", "stale"])
def test_one_with_somebody_on_duty_is_passed_over_and_named_and_a_second_run_does_it(world, state):
    folders = claws(world, soups=state)
    was = tree(folders["soups-tools"])
    code, out, err = setconf(world, KEEP, *folders)
    assert code == 3 and err == ON_DUTY.format("soups-tools") and tree(folders["soups-tools"]) == was
    assert out.startswith("stews-tools: KEEP_OUTPUT=no is now") and "soups-tools" not in out
    world.duty(dict.fromkeys(LINES))
    code, out, err = setconf(world, KEEP, *folders)
    assert (code, err) == (0, "") and out.count("is already yes") == 2 and f"soups-tools: {KEEP} added" in out
    assert out.endswith(OWED.format("soups-tools"))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_project_that_is_not_there_and_a_conductor_are_passed_over_too(world):
    folders = claws(world)
    boss = world.conductor("boss", claw="soups-tools")
    was = tree(boss)
    code, out, err = setconf(world, KEEP, "sopus-tools", "boss", "stews-tools")
    assert code == 3 and out.startswith("stews-tools: ") and KEEP in conf(folders["stews-tools"]) and tree(boss) == was
    first, second = err.splitlines()
    assert first.startswith("set-conf: sopus-tools was passed over: no project sopus-tools in ") and "nothing was changed" not in err
    assert second == "set-conf: boss was passed over: boss is a conductor: its lobster.conf is its own, and is changed there by hand"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_with_all_passed_over_or_nothing_to_change_nobody_is_owed_a_notice(world):
    claws(world, soups="fresh", stews="stale")
    code, out, err = setconf(world, KEEP, "soups-tools", "stews-tools")
    assert (code, out) == (3, "") and err.count("was passed over") == 2
    code, out, err = setconf(world, KEEP, "pies-tools", "pies-tools")
    assert (code, err) == (0, "") and out.count("\n") == 1 and "owed" not in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_failure_stops_the_run_and_names_those_not_looked_at(world):
    folders = claws(world, soups="fresh")
    os.mkdir(os.path.join(folders["stews-tools"], "_to_delete"))
    os.chmod(os.path.join(folders["stews-tools"], "_to_delete"), 0o500)
    was = {name: conf(folder) for name, folder in folders.items()}
    code, out, err = setconf(world, KEEP, "soups-tools", "stews-tools", "pies-tools")
    os.chmod(os.path.join(folders["stews-tools"], "_to_delete"), 0o700)
    assert (code, out) == (4, "")
    passed, failed, rest = err.splitlines()
    assert passed + "\n" == ON_DUTY.format("soups-tools") and rest == "set-conf: not looked at: pies-tools"
    assert failed.startswith(f"set-conf: stews-tools: {folders['stews-tools']}/lobster.conf could not be changed (")
    assert {name: conf(folder) for name, folder in folders.items()} == was


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_what_was_changed_before_a_failure_is_still_owed_a_notice(world):
    folders = claws(world)
    os.mkdir(os.path.join(folders["stews-tools"], "_to_delete"))
    os.chmod(os.path.join(folders["stews-tools"], "_to_delete"), 0o500)
    code, out, err = setconf(world, KEEP, "soups-tools", "stews-tools")
    os.chmod(os.path.join(folders["stews-tools"], "_to_delete"), 0o700)
    assert code == 4 and "not looked at" not in err and out.endswith(OWED.format("soups-tools"))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_line_written_twice_is_said_and_the_last_is_changed(world):
    folders = claws(world)
    with open(os.path.join(folders["stews-tools"], "lobster.conf"), "a", encoding="utf-8") as f:
        f.write("KEEP_OUTPUT=no\n")
    code, out, _err = setconf(world, KEEP, "stews-tools", "soups-tools")
    assert code == 0 and out.splitlines()[0] == (
        f"stews-tools: KEEP_OUTPUT=no is now {KEEP} (KEEP_OUTPUT is set on lines 6 and 7: conduct reads the last, and that is the line changed); "
        f"the file as it was is kept in {kept(folders['stews-tools'])}")
    assert conf(folders["stews-tools"]).endswith(f"KEEP_OUTPUT=no\n{KEEP}\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_facts_file_has_a_block_for_each_that_was_changed(world, tmp_path):
    folders, facts = claws(world), str(tmp_path / "facts.json")
    code, out, _err = setconf(world, "--facts-to", facts, KEEP, *folders, "--dry-run")
    assert code == 0 and out.endswith(f"The facts for a notice would be written to {facts}.\n") and not os.path.exists(facts)
    code, out, _err = setconf(world, "--facts-to", facts, KEEP, *folders)
    assert code == 0 and out.endswith(f"The facts for a notice are in {facts}.\n") and out.count(facts) == 1
    with open(facts, encoding="utf-8") as f:
        assert {name: (block["KEY"], block["WAS"], block["NOW"]) for name, block in json.load(f).items()} == {
            "soups-tools": ("KEEP_OUTPUT", "", KEEP), "stews-tools": ("KEEP_OUTPUT", "KEEP_OUTPUT=no", KEEP)}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_any_other_setting_may_be_set_for_several_too(world):
    folders = claws(world)
    code, out, _err = setconf(world, "EFFORT=max", "soups-tools", "pies-tools")
    assert code == 0 and "soups-tools: EFFORT=high is now EFFORT=max; " in out and all("EFFORT=max\n" in conf(folders[n]) for n in ("soups-tools", "pies-tools"))
    assert "EFFORT=high\n" in conf(folders["stews-tools"])


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("argv, said", [
    ((KEEP,), "the following arguments are required: PROJECT"),
    ((KEEP, "MODEL=opus", "soups-tools"), "unrecognized arguments: MODEL=opus")])
def test_a_run_without_a_project_or_with_two_settings_is_exit_2_and_looks_at_nothing(world, argv, said):
    claws(world)
    assert setconf(world, *argv) == (2, "", f"set-conf: {said} (set-conf --help shows the form)\n") and world.calls() == []


@pytest.mark.parametrize("argv, said", [
    ((KEEP, "soups-tools", "MODEL=opus"), "unrecognized arguments: MODEL=opus"),
    (("soups-tools", KEEP, "stews-tools"), "unrecognized arguments: stews-tools"),
    ((KEEP, "soups-tools", "--dry"), "unrecognized arguments: --dry; a flag is written in full: --dry-run")])
def test_a_run_of_another_form_is_still_exit_2(world, argv, said):
    claws(world)
    assert setconf(world, *argv) == (2, "", f"set-conf: {said} (set-conf --help shows the form)\n") and world.calls() == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_help_gives_both_forms_and_the_new_setting(world):
    code, out, _err = setconf(world, "--help")
    assert code == 0 and "KEY=VALUE PROJECT [PROJECT ...]\n" in out and "KEEP_OUTPUT" in out


def test_conform_says_nothing_of_the_line(world):
    from test_conform import pair_in_line
    _folder, tools, _checkout = pair_in_line(world)
    with open(os.path.join(tools, "lobster.conf"), "a", encoding="utf-8") as f:
        f.write(KEEP + "\n")
    code, out, _err = world.conform("recipes", "recipes-tools")
    assert code == 0 and out.endswith("Both halves are in line.\n")
