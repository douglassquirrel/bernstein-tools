"""promote-lobster FEELER FEELER: a feeler promoted under its own name, in place (Request 120, PLAN.md Settled 237).
git, lobster-mail, python3 and claude are the stand-ins; every project, mailbox and file is invented."""

import json
import os

import pytest
from conftest import tree
from test_conduct_status import entry
from test_promote_lobster import NEW, STAMP, a_feeler, calls, conf, history_of
from test_rename_lobster import mailbox

CLAW = "trial-tools"


def inodes(*paths):
    return [os.stat(p).st_ino for p in paths]


def test_a_feeler_promoted_under_its_own_name_is_changed_in_place(world):
    folder = a_feeler(world)
    box = os.path.join(world.mail, "trial")
    history = history_of(world, folder)
    before, boxes, hist = tree(folder), tree(box), tree(history)
    same = inodes(folder, box, history)
    code, out, err = world.promote("trial", "trial")
    assert (code, err) == (0, ""), out
    assert inodes(folder, box, history) == same
    after = tree(folder)
    kept = f"_to_delete/before-promote-{STAMP}/lobster.conf"
    for rel, data in before.items():
        if rel != "lobster.conf":
            assert after[rel] == data, rel
    assert sorted(set(after) - set(before)) == [kept] and after[kept] == before["lobster.conf"]
    assert conf(folder) == ("KIND=non-code\nSELF=trial\nSISTER=trial-tools\nCLAWS=lobster-tools\nFOLDERS=\nMODEL=opus\n"
                            "EFFORT=high\nSESSION=code\n")
    assert tree(box) == boxes and tree(history) == hist
    claw = os.path.join(world.code, CLAW)
    assert tree(claw)["lobster.conf"] == b"KIND=code\nSELF=trial-tools\nSISTER=trial\nMODEL=opus\nEFFORT=high\n"
    assert ["init", "--root", world.mail, "trial-tools"] in calls(world, "lobster-mail")
    assert f"Made the claw trial-tools: {claw}\n" in out
    assert "Renamed" not in out and "Moved" not in out and "No Claude Code history" not in out
    assert f"trial: KIND=feeler -> KIND=non-code in {folder}/lobster.conf" in out
    assert "SELF=trial -> " not in out
    assert "No other project's lobster.conf needs to change: the name is the same.\n" in out
    assert out.endswith("Nothing was committed or sent: trial and trial-tools are owed a notice.\n")
    assert not [a for a in calls(world, "git") if a[:1] == ["push"]]


def test_the_dry_run_of_a_promotion_under_its_own_name_changes_nothing_and_says_what_it_would_do(world):
    folder = a_feeler(world, extra={"notes.md": "trial one\n"})
    history_of(world, folder)
    world.project("film", "non-code", claws=("trial",))
    world.listing([entry("trial", None), entry("film", None), entry("bernstein", None), entry("lobster-tools", None)])
    before = tree(world.home)
    code, out, err = world.promote("--dry-run", "trial", "trial")
    assert (code, err) == (0, "") and tree(world.home) == before
    claw = os.path.join(world.code, CLAW)
    for line in (f"Make the claw trial-tools: {claw}\n",
                 f"Would change trial: KIND=feeler -> KIND=non-code in {folder}/lobster.conf\n",
                 f"Would change trial: SISTER= -> SISTER=trial-tools in {folder}/lobster.conf\n",
                 f"Would keep the file as it is now in {folder}/_to_delete/before-promote-{STAMP}/lobster.conf\n",
                 "No other project's lobster.conf needs to change: the name is the same.\n",
                 "Left for trial's own session:\n"):
        assert line in out, line
    assert "SELF=trial -> " not in out and "Would rename" not in out and "Would move" not in out
    left = out.split("Left for trial's own session:\n")[1]
    assert "names trial on" not in left and "Claude Code keeps the trust" not in left
    assert "  its next conduct start (dry run it first) will: " in left
    assert 'as a ganglion its CLAUDE.md lacks the section "## The pair: trial and trial-tools"' in left
    assert "Would change film" not in out
    assert out.endswith("Dry run: nothing was changed.\n")


@pytest.mark.parametrize("make, said", [
    ("claw folder", "is there already"), ("claw mailbox", "a mailbox trial-tools is there already"),
    ("claw project", "a project trial-tools is there already"),
    ("claw history", "is there already (Claude Code's history for a folder of that name)")])
def test_a_promotion_under_its_own_name_is_refused_when_the_claws_name_is_taken(world, make, said):
    folder = a_feeler(world)
    before = tree(folder)
    if make == "claw folder":
        os.makedirs(os.path.join(world.code, CLAW))
        said = f"{os.path.join(world.code, CLAW)} is there already; nothing was changed"
    if make == "claw mailbox":
        mailbox(world, CLAW)
    if make == "claw project":
        world.project(CLAW, "code", under="elsewhere", sister="")
    if make == "claw history":
        history_of(world, os.path.join(world.code, CLAW))
    for argv in (("trial", "trial"), ("--dry-run", "trial", "trial")):
        code, out, err = world.promote(*argv)
        assert (code, out) == (3, "") and said in err and err.endswith("nothing was changed\n"), (argv, err)
        assert tree(folder) == before
    assert not [a for a in calls(world, "git") if a[:1] in (["init"], ["commit"])]


@pytest.mark.parametrize("kind, said", [("non-code", "is a non-code project"), ("code", "is a tools project")])
def test_only_a_feeler_is_promoted_under_its_own_name_too(world, kind, said):
    a_feeler(world)
    world.project("chef", kind, sister="" if kind == "code" else None)
    if kind == "non-code":
        world.project("chef-tools", "code")
    world.listing([entry("chef", None), entry("bernstein", None)])
    before = tree(world.home)
    for argv in (("chef", "chef"), ("--dry-run", "chef", "chef")):
        code, out, err = world.promote(*argv)
        assert (code, out) == (3, "") and f"chef {said}: only a feeler is promoted" in err, (argv, err)
        assert tree(world.home) == before


@pytest.mark.parametrize("new", ["trial", NEW])
def test_a_dry_run_says_it_would_refuse_for_a_session_alive_or_on_duty_and_the_real_run_refuses(world, new):
    folder = a_feeler(world)
    before = tree(world.home)
    world.listing([entry("trial", "fresh"), entry("bernstein", None), entry("lobster-tools", None)])
    code, out, err = world.promote("--dry-run", "trial", new)
    assert (code, out) == (3, "")
    assert err.startswith("promote-lobster: would refuse: mac is on duty for trial (last beat ")
    assert err.endswith("stop it with conduct stop first; nothing was changed\n")
    code, out, err = world.promote("trial", new)
    assert (code, out) == (3, "") and err.startswith("promote-lobster: mac is on duty for trial")
    world.listing([entry("trial", None), entry("bernstein", None), entry("lobster-tools", None)])
    world.live([{"pid": 1, "cwd": folder, "kind": "interactive", "startedAt": 1, "sessionId": "s", "name": "v",
                 "status": "idle", "id": "abcd"}])
    code, out, err = world.promote("--dry-run", "trial", new)
    assert (code, out) == (3, "")
    assert err.startswith("promote-lobster: would refuse: ") and "stop it first (conduct stop trial)" in err
    code, out, err = world.promote("trial", new)
    assert (code, out) == (3, "") and err.startswith("promote-lobster: ") and "would refuse" not in err
    assert "stop it first" in err and tree(world.home) == before


def test_a_feeler_whose_name_is_too_long_for_its_claw_is_refused_under_its_own_name_too(world):
    name = "a" + "b" * 35                                         # 36 characters: a name, but its claw is 42
    a_feeler(world, name=name)
    before = tree(world.home)
    for argv in ((name, name), ("--dry-run", name, name)):
        code, out, err = world.promote(*argv)
        assert (code, out) == (2, "") and err == (f"promote-lobster: {name}-tools cannot be a name: the name must be 2 to "
                                                  "40 characters long; nothing was changed\n"), (argv, err)
        assert tree(world.home) == before


def test_a_lobster_conf_that_cannot_be_kept_first_says_the_claw_was_made_and_nothing_else(world):
    folder = a_feeler(world, extra={"_to_delete": "a file where the folder for kept copies goes\n"})
    code, _out, err = world.promote("trial", "trial")
    assert code == 4 and err.startswith("promote-lobster: ")
    done, left = err.split(" Done: ")[1].split(" Left: ")
    assert done == "the claw trial-tools made.." and left == "its lobster.conf, and what its own session does.\n"
    assert conf(folder).startswith("KIND=feeler\n")                                  # the file was not touched
    assert os.path.isdir(os.path.join(world.code, CLAW))


def test_a_dry_run_that_is_refused_for_another_reason_does_not_say_would_refuse(world):
    a_feeler(world, changed=("M x",))
    code, _out, err = world.promote("--dry-run", "trial", NEW)
    assert code == 3 and "would refuse" not in err and "commit them first" in err


def test_a_promotion_under_its_own_name_gives_notice_facts_for_the_ganglion_alone(world, tmp_path):
    a_feeler(world)
    world.project("film", "non-code", claws=("trial",))
    world.listing([entry("trial", None), entry("film", None), entry("bernstein", None), entry("lobster-tools", None)])
    facts = str(tmp_path / "facts.json")
    code, out, err = world.promote("--facts-to", facts, "trial", "trial")
    assert (code, err) == (0, ""), out
    with open(facts, encoding="utf-8") as f:
        data = json.load(f)
    assert list(data) == ["trial"]
    assert data["trial"]["OLD"] == "trial" and data["trial"]["NEW"] == "trial" and data["trial"]["CLAW"] == "trial-tools"
    assert data["trial"]["KEPT"].endswith(f"before-promote-{STAMP}/lobster.conf") and "LEFT" in data["trial"]


def test_after_a_promotion_under_its_own_name_conduct_sees_a_non_code_project_with_its_claw(world):
    from bernstein import conduct
    folder = a_feeler(world)
    assert world.promote("trial", "trial")[0] == 0
    project = conduct.find_project("trial", world.non_code, world.code, world.home)
    assert (project.kind, project.folder) == ("non-code", folder)
    assert conf(folder).count("SISTER=trial-tools\n") == 1


def test_a_promotion_under_its_own_name_with_a_public_claw_has_its_checkout_inside_its_folder(world):
    a_feeler(world)
    code, out, err = world.promote("--public", "trial", "trial")
    assert (code, err) == (0, ""), out
    outer = os.path.join(world.code, "trial-tools-code")
    assert "START-HERE.txt" in tree(outer) and "lobster.conf" in tree(outer)
    assert "pyproject.toml" in tree(os.path.join(outer, "trial-tools"))
    assert "pyproject.toml" not in tree(outer)
