"""promote-lobster: turn a feeler into a ganglion with a sister claw, in place (PLAN.md, "`promote-lobster`", Settled 211).
git, lobster-mail, python3 and claude are the stand-ins; every project, mailbox and file is invented."""

import os
import re

import pytest
from conftest import tree, write_tree
from test_conduct_status import entry
from test_rename_lobster import mailbox

STAMP = "2026-10-18-0940"
SENTINEL = "PRIVATE-SENTINEL-é-never-read-or-listed\n"
TEMPLATE_CONF = "KIND={{KIND}}\nSELF={{SELF}}\nSISTER={{SISTER}}\nMODEL={{MODEL_SETTING}}\nEFFORT={{EFFORT}}\n"
OWN = {"CLAUDE.md": "# trial, a feeler\n\n## The brief\n\nFind out, é.\nNames trial twice: trial.\n", "DIARY.md": "# diary of trial\n",
       "START-HERE.txt": "old start\n", "LOBSTER-RULES.md": "old rules\n", ".gitignore": "_to_delete/\n",
       ".claude/settings.json": "{}\n", "answered-questions.md": "q\n", "archive/old.md": "old\n",
       "results/squirrel-squared/photo.bin": SENTINEL}


def template(world):
    write_tree(world.template, {
        "common/lobster.conf": TEMPLATE_CONF, "common/global-files": "RULES.md\nSTART-HERE.txt\ninbox/README.md\n",
        "non-code/START-HERE.txt": "Start {{NAME}}.\n", "non-code/RULES.md": "Rules of {{NAME}}.\n",
        "code/RULES.md": "Rules of {{TOOLS}}.\n", "code/START-HERE.txt": "Start {{TOOLS}}.\n",
        "non-code/CLAUDE.md": "# {{NAME}}\n\n## The pair: {{NAME}} and {{TOOLS}}\n\n{{to fill: purpose}}\n"})


def a_feeler(world, name="trial", claws=("lobster-tools",), session="code", changed=(), extra=None, absent=()):
    """A feeler as new-lobster --feeler makes it, with a mailbox, a clean git repository and its claws."""
    template(world)
    folder = os.path.join(world.non_code, name)
    write_tree(folder, {"lobster.conf": f"KIND=feeler\nSELF={name}\nSISTER=\nCLAWS={' '.join(claws)}\nFOLDERS=\nMODEL=opus\n"
                                        f"EFFORT=high\nSESSION={session}\n", **OWN, **(extra or {})})
    world.repo(folder, remote="", changed=changed)
    for claw in claws:
        if claw not in absent:
            world.project(claw, "code", sister="")
    mailbox(world, name)
    mailbox(world, "bernstein", ("new/x.md",))
    world.listing([entry(name, None), entry("bernstein", None)] + [entry(c, None) for c in claws])
    return folder


def conf(folder):
    with open(os.path.join(folder, "lobster.conf"), encoding="utf-8") as f:
        return f.read()


def history_of(world, folder, files=None):
    """Claude Code's folder for sessions opened in folder: transcripts and memory, as it names it."""
    base = os.path.join(world.home, ".claude", "projects", re.sub(r"[^A-Za-z0-9]", "-", folder))
    write_tree(base, files or {"abc.jsonl": '{"invented": true}\n', "memory/MEMORY.md": "- a note\n"})
    return base


def calls(world, prog):
    return [c["args"] for c in world.calls() if c["prog"] == prog]


NEW = "qiang"


def test_a_feeler_becomes_a_ganglion_with_a_sister_claw_and_its_own_files_are_untouched(world):
    folder = a_feeler(world)
    before = tree(folder)
    code, out, err = world.promote("trial", NEW)
    assert (code, err) == (0, ""), out
    new = os.path.join(world.non_code, NEW)
    assert not os.path.exists(folder) and os.path.isdir(new)
    after = tree(new)
    kept = f"_to_delete/before-promote-{STAMP}/lobster.conf"
    for rel, data in before.items():
        if rel != "lobster.conf":
            assert after[rel] == data, rel                                  # byte for byte, git history and results too
    assert sorted(set(after) - set(before)) == [kept]
    assert after[kept] == before["lobster.conf"]
    assert conf(new) == ("KIND=non-code\nSELF=qiang\nSISTER=qiang-tools\nCLAWS=lobster-tools\nFOLDERS=\nMODEL=opus\n"
                         "EFFORT=high\nSESSION=code\n")
    assert sorted(tree(os.path.join(world.mail, NEW))) == ["done/m3.md", "duty/.keep", "new/m1.md", "open/m2.md"]
    assert not os.path.exists(os.path.join(world.mail, "trial"))
    assert out.endswith("Nothing was committed or sent: qiang, qiang-tools and each project changed are owed a notice.\n")


def test_the_sister_claw_is_made_as_a_claw_half_is_with_the_ganglion_as_its_sister(world):
    a_feeler(world)
    assert world.promote("trial", NEW)[0] == 0
    claw = os.path.join(world.code, "qiang-tools")
    files = tree(claw)
    assert files["START-HERE.txt"] == b"Start qiang-tools.\n" and files["RULES.md"] == b"Rules of qiang-tools.\n"
    assert files["lobster.conf"] == b"KIND=code\nSELF=qiang-tools\nSISTER=qiang\nMODEL=opus\nEFFORT=high\n"
    git = [c for c in world.calls() if c["prog"] == "git"]
    assert [c["cwd"] for c in git if c["args"] == ["init", "-b", "main"]] == [claw]
    assert [c["cwd"] for c in git if c["args"][:1] == ["commit"]] == [claw]
    git = [c["args"] for c in git]
    assert ["init", "--root", world.mail, "qiang-tools"] in calls(world, "lobster-mail")
    assert any(a[:2] == ["-m", "venv"] for a in calls(world, "python3"))
    assert not [a for a in git if a[:1] == ["push"]] and not [a for a in calls(world, "curl")]


def test_a_public_claw_has_its_checkout_inside_its_folder(world):
    a_feeler(world)
    assert world.promote("--public", "trial", NEW)[0] == 0
    outer = os.path.join(world.code, "qiang-tools-code")
    assert "START-HERE.txt" in tree(outer) and "lobster.conf" in tree(outer)
    assert "pyproject.toml" in tree(os.path.join(outer, "qiang-tools"))
    assert "pyproject.toml" not in tree(outer)


def test_other_projects_lines_that_name_the_feeler_are_changed_each_with_its_old_file_kept(world):
    a_feeler(world)
    film = world.project("film", "non-code", claws=("trial", "lobster-tools"))
    with open(os.path.join(film, "lobster.conf"), "a") as f:
        f.write("FOLDERS=~/projects/non-code/trial/results:~/models/kokoro\n")
    world.listing([entry("trial", None), entry("film", None), entry("bernstein", None), entry("lobster-tools", None)])
    code, out, err = world.promote("trial", NEW)
    assert (code, err) == (0, ""), out
    assert "CLAWS=qiang lobster-tools\n" in conf(film)
    assert "FOLDERS=~/projects/non-code/qiang/results:~/models/kokoro\n" in conf(film)
    kept = os.path.join(film, "_to_delete", f"before-rename-{STAMP}", "lobster.conf")
    assert "CLAWS=trial lobster-tools" in conf(os.path.dirname(kept))
    assert f"film: CLAWS=trial lobster-tools -> CLAWS=qiang lobster-tools in {film}/lobster.conf" in out


def test_claude_codes_history_for_the_folder_moves_with_it_and_is_never_copied(world):
    folder = a_feeler(world)
    old = history_of(world, folder)
    before = tree(old)
    code, out, err = world.promote("trial", NEW)
    assert (code, err) == (0, ""), out
    new = os.path.join(world.home, ".claude", "projects", re.sub(r"[^A-Za-z0-9]", "-", os.path.join(world.non_code, NEW)))
    assert not os.path.exists(old) and tree(new) == before
    assert f"Moved Claude Code's history: {old} -> {new}\n" in out


def test_a_feeler_with_no_claude_code_history_says_so_and_it_is_not_a_fault(world):
    a_feeler(world)
    code, out, _err = world.promote("trial", NEW)
    assert code == 0
    assert f"No Claude Code history for trial under {world.home}/.claude/projects: nothing to move.\n" in out


def test_a_dry_run_says_every_step_and_changes_nothing_anywhere(world):
    folder = a_feeler(world)
    old = history_of(world, folder)
    film = world.project("film", "non-code", claws=("trial",))
    def changes():                       # reading git's status is the check, not a change
        return [a for a in calls(world, "git") if a != ["status", "--porcelain"]]

    before = (tree(world.home), changes())
    code, out, err = world.promote("--dry-run", "trial", NEW)
    assert (code, err) == (0, "")
    assert (tree(world.home), changes()) == before
    claw = os.path.join(world.code, "qiang-tools")
    new = os.path.join(world.non_code, NEW)
    for line in (f"Make the claw qiang-tools: {claw}\n",
                 f"Then: git init -b main; lobster-mail init qiang-tools in {world.mail}; a first commit; the .venv.\n",
                 f"Would rename the folder: {folder} -> {new}\n",
                 f"Would move the mailbox: {world.mail}/trial -> {world.mail}/qiang\n",
                 f"Would move Claude Code's history: {old} -> ",
                 f"Would change qiang: KIND=feeler -> KIND=non-code in {new}/lobster.conf\n",
                 f"Would change qiang: SELF=trial -> SELF=qiang in {new}/lobster.conf\n",
                 f"Would change qiang: SISTER= -> SISTER=qiang-tools in {new}/lobster.conf\n",
                 f"Would change film: CLAWS=trial -> CLAWS=qiang in {film}/lobster.conf\n",
                 "Left for qiang's own session:\n"):
        assert line in out, line
    assert out.endswith("Dry run: nothing was changed.\n")
    assert "PRIVATE-SENTINEL" not in out and "squirrel-squared" not in out and "results" not in out.replace("Left for", "")


def test_every_path_the_real_run_changes_is_named_by_the_dry_run(world):
    folder = a_feeler(world)
    history_of(world, folder)
    world.project("film", "non-code", claws=("trial",))
    world.listing([entry("trial", None), entry("film", None), entry("bernstein", None), entry("lobster-tools", None)])
    dry = world.promote("--dry-run", "trial", NEW)[1]
    before = tree(world.home)
    code, out, err = world.promote("trial", NEW)
    assert (code, err) == (0, ""), out
    after = tree(world.home)
    changed = [p for p in after if before.get(p) != after[p]]
    moved = {p.replace("projects/non-code/trial/", "projects/non-code/qiang/", 1) for p in before}
    changed = [p for p in changed if p not in moved or before.get(p) != after[p]]
    assert changed
    for rel in changed:
        path = os.path.join(world.home, rel)
        while path != world.home:
            if re.search(r"(?<![\w/.-])" + re.escape(path) + r"(?![\w./-])", dry):
                break
            path = os.path.dirname(path)
        else:
            pytest.fail(f"{rel} is changed by the real run and no line of the dry run names it or a folder above it")
    assert "Would " not in out


def test_the_notice_facts_say_what_was_done_for_the_ganglion_and_each_project_changed(world, tmp_path):
    import json
    a_feeler(world)
    world.project("film", "non-code", claws=("trial",))
    world.listing([entry("trial", None), entry("film", None), entry("bernstein", None), entry("lobster-tools", None)])
    facts = str(tmp_path / "facts.json")
    code, out, err = world.promote("--dry-run", "--facts-to", facts, "trial", NEW)
    assert (code, err) == (0, "") and not os.path.exists(facts)
    code, out, err = world.promote("--facts-to", facts, "trial", NEW)
    assert (code, err) == (0, ""), out
    with open(facts, encoding="utf-8") as f:
        data = json.load(f)
    assert data["qiang"]["OLD"] == "trial" and data["qiang"]["NEW"] == "qiang" and data["qiang"]["CLAW"] == "qiang-tools"
    assert data["qiang"]["KEPT"].endswith(f"before-promote-{STAMP}/lobster.conf") and "LEFT" in data["qiang"]
    assert data["film"]["KEY"] == "CLAWS" and data["film"]["WAS"] == "CLAWS=trial" and data["film"]["NOW"] == "CLAWS=qiang"
    assert f"The facts for the notices are in {facts}.\n" in out


def test_what_is_left_for_the_ganglions_own_session_and_its_next_start_is_said(world):
    a_feeler(world, extra={"notes.md": "trial one\nand trial two\n", ".gitignore": "_to_delete/\n"})
    code, out, _err = world.promote("--dry-run", "trial", NEW)
    assert code == 0
    new = os.path.join(world.non_code, NEW)
    left = out.split("Left for qiang's own session:\n")[1]
    assert ("  its next conduct start (dry run it first) will: add RULES.md, inbox/README.md; bring START-HERE.txt up to "
            "date; put in .claude/settings.json the hooks a ganglion on the Mac has\n") in left
    assert '  as a ganglion its CLAUDE.md lacks the section "## The pair: qiang and qiang-tools" in CLAUDE.md\n' in left
    assert "  .gitignore lacks, for its own session to add: inbox/*\n" in left
    assert f"  {new}/notes.md names trial on 2 lines\n" in left and f"  {new}/CLAUDE.md names trial on 2 lines\n" in left
    assert "  Claude Code keeps the trust of a folder by its path: it will ask again at the first session\n" in left
    assert "DIARY.md" not in left and "answered-questions.md" not in left


def test_a_feeler_the_template_has_lines_for_the_start_to_leave_is_said(world):
    a_feeler(world, extra={"RULES.md": "my own rules\n"})
    template_text = "# Rules\n*From bernstein's lobster-project template, version 1.*\n"
    write_tree(world.template, {"non-code/RULES.md": template_text})
    out = world.promote("--dry-run", "trial", NEW)[1]
    assert "leave RULES.md as it is" in out


# --- every refusal changes nothing ---

def nothing(world, folder, before, code, out, err, want, message):
    assert (code, out) == (want, "")
    assert message in err and err.endswith("nothing was changed\n")
    assert tree(folder) == before and not os.path.exists(os.path.join(world.code, "qiang-tools"))
    assert not os.path.exists(os.path.join(world.non_code, NEW))
    assert not [a for a in calls(world, "git") if a[:1] in (["init"], ["commit"])]


def test_only_a_feeler_is_promoted(world):
    a_feeler(world)
    for name, kind, said in (("chef", "non-code", "is a non-code project"), ("soups-tools", "code", "is a tools project")):
        world.project(name, kind, sister="" if kind == "code" else None)
        if kind == "non-code":
            world.project(name + "-tools", "code")
        world.listing([entry(name, None), entry("bernstein", None)])
        code, out, err = world.promote(name, "zzz")
        assert (code, out) == (3, "") and f"{name} {said}" in err and "only a feeler is promoted" in err


def test_a_conductor_is_not_promoted(world):
    a_feeler(world)
    world.conductor("maestro", claw="maestro-tools")
    world.listing([entry("maestro", None), entry("bernstein", None)])
    code, _out, err = world.promote("maestro", "zzz")
    assert code == 3 and "maestro is a conductor" in err


def test_a_feeler_that_runs_in_cowork_is_refused_saying_so(world):
    folder = a_feeler(world, session="cowork")
    before = tree(folder)
    code, out, err = world.promote("trial", NEW)
    nothing(world, folder, before, code, out, err, 3, "trial runs as a Claude Cowork session: only a feeler on the Mac")


def test_a_feeler_with_no_mailbox_is_refused(world):
    folder = a_feeler(world)
    import shutil
    shutil.rmtree(os.path.join(world.mail, "trial"))
    before = tree(folder)
    code, out, err = world.promote("trial", NEW)
    nothing(world, folder, before, code, out, err, 3, f"trial has no mailbox in {world.mail}")


def test_a_feeler_with_uncommitted_changes_is_refused_and_so_is_a_folder_that_is_not_a_repository(world):
    folder = a_feeler(world, changed=(" M CLAUDE.md", "?? notes.md"))
    before = tree(folder)
    code, out, err = world.promote("trial", NEW)
    nothing(world, folder, before, code, out, err, 3, "trial has uncommitted changes in git (2 files): commit them first")
    import shutil
    shutil.rmtree(os.path.join(folder, ".git"))
    before = tree(folder)
    code, out, err = world.promote("trial", NEW)
    nothing(world, folder, before, code, out, err, 3, f"{folder} is not a git repository")


def test_a_feeler_on_duty_or_with_a_session_alive_is_refused(world):
    folder = a_feeler(world)
    before = tree(folder)
    world.listing([entry("trial", "fresh"), entry("bernstein", None), entry("lobster-tools", None)])
    code, out, err = world.promote("trial", NEW)
    nothing(world, folder, before, code, out, err, 3, "mac is on duty for trial")
    world.listing([entry("trial", None), entry("bernstein", None), entry("lobster-tools", None)])
    world.live([{"pid": 1, "cwd": folder, "kind": "interactive", "startedAt": 1, "sessionId": "s", "name": "v",
                 "status": "idle", "id": "abcd"}])
    code, out, err = world.promote("trial", NEW)
    nothing(world, folder, before, code, out, err, 3, "stop it first")


def test_a_project_changed_by_it_that_is_on_duty_is_refused(world):
    folder = a_feeler(world)
    world.project("film", "non-code", claws=("trial",))
    world.listing([entry("trial", None), entry("film", "fresh"), entry("bernstein", None), entry("lobster-tools", None)])
    before = tree(folder)
    code, out, err = world.promote("trial", NEW)
    nothing(world, folder, before, code, out, err, 3, "mac is on duty for film, whose lobster.conf would change")


@pytest.mark.parametrize("make, said", [
    ("folder", "is there already"), ("claw folder", "is there already"), ("mailbox", "a mailbox qiang is there already"),
    ("claw mailbox", "a mailbox qiang-tools is there already"), ("project", "a project qiang is there already"),
    ("claw project", "a project qiang-tools is there already"), ("history", "is there already")])
def test_a_name_that_is_taken_anywhere_is_refused(world, make, said):
    folder = a_feeler(world)
    before = tree(folder)
    if make == "folder":
        os.makedirs(os.path.join(world.non_code, NEW))
        said = f"{os.path.join(world.non_code, NEW)} is there already"
    if make == "claw folder":
        os.makedirs(os.path.join(world.code, "qiang-tools"))
    if make == "mailbox":
        mailbox(world, NEW)
    if make == "claw mailbox":
        mailbox(world, "qiang-tools")
    if make == "project":
        world.project(NEW, "non-code", under="elsewhere", sister="x-tools")
    if make == "claw project":
        world.project("qiang-tools", "code", under="elsewhere", sister="")
    if make == "history":
        history_of(world, os.path.join(world.non_code, NEW))
    code, out, err = world.promote("trial", NEW)
    assert (code, out) == (3, "") and said in err and err.endswith("nothing was changed\n")
    assert tree(folder) == before


@pytest.mark.parametrize("argv, said", [
    (("trial", "trial"), "trial is its name already"),
    (("trial", "Bad Name"), "Bad Name cannot be a name: use only lower-case letters, digits and hyphens"),
    (("trial", "x"), "x cannot be a name"),
    (("trial", "chef-tools"), "chef-tools cannot be a name"),
    (("trial",), "the following arguments are required: NEW"),
    (("--bogus", "trial", NEW), "unrecognized arguments: --bogus"),
    (("--dry", "trial", NEW), "unrecognized arguments: --dry"),
    (("--github", "trial", NEW), "unrecognized arguments: --github"),
    (("--fact", "f", "trial", NEW), "unrecognized arguments"),
])
def test_a_bad_name_or_form_is_exit_2_and_nothing_happens(world, argv, said):
    folder = a_feeler(world)
    before = tree(folder)
    code, out, err = world.promote(*argv)
    assert (code, out) == (2, "") and said in err and err.startswith("promote-lobster: ")
    assert tree(folder) == before and not os.path.exists(os.path.join(world.code, "qiang-tools"))


def test_a_claw_the_feeler_names_that_is_not_there_is_refused(world):
    folder = a_feeler(world, claws=("lobster-tools", "ghost-tools"), absent=("ghost-tools",))
    before = tree(folder)
    code, out, err = world.promote("trial", NEW)
    nothing(world, folder, before, code, out, err, 3, "the claw ghost-tools is not in")


def test_a_template_that_cannot_be_used_is_exit_4_and_nothing_happens(world):
    folder = a_feeler(world)
    write_tree(world.template, {"code/RULES.md": "Rules of {{DATE}}.\n"})
    before = tree(folder)
    code, out, err = world.promote("trial", NEW)
    nothing(world, folder, before, code, out, err, 4, "the template cannot be used")


def test_the_listing_of_live_sessions_that_cannot_be_read_is_exit_4(world):
    folder = a_feeler(world)
    world.live("not json")
    before = tree(folder)
    code, out, err = world.promote("trial", NEW)
    nothing(world, folder, before, code, out, err, 4, "whether a session is alive in its folder is not known")


def test_the_duty_listing_that_cannot_be_read_is_exit_5(world):
    folder = a_feeler(world)
    world.fail("lobster-mail:duty")
    before = tree(folder)
    code, out, err = world.promote("trial", NEW)
    nothing(world, folder, before, code, out, err, 5, "lobster-mail duty status --all failed")


def test_a_program_that_fails_after_the_claw_is_begun_says_what_was_done_and_what_is_left(world):
    folder = a_feeler(world)
    world.fail("git:commit")
    code, _out, err = world.promote("trial", NEW)
    assert code == 5 and "git commit failed" in err
    assert "Already made, and left as it is:" in err and f"{world.code}/qiang-tools" in err
    assert os.path.isdir(folder) and not os.path.exists(os.path.join(world.non_code, NEW))     # the feeler is untouched


def test_arguments_are_data_never_code(world):
    a_feeler(world, name="trial")
    tricky = "x$(id)`y"
    code, _out, err = world.promote("trial", tricky)
    assert code == 2 and "cannot be a name" in err and not os.path.exists(os.path.join(world.code, tricky))


# --- failures after the claw is begun, and odd folders (added after the code, for its branches: the diary says so) ---

ROOT = pytest.mark.skipif(os.geteuid() == 0, reason="root writes anywhere")


def test_facts_to_a_folder_that_is_not_there_is_exit_2_before_anything_is_done(world, tmp_path):
    folder = a_feeler(world)
    before = tree(folder)
    code, out, err = world.promote("--facts-to", str(tmp_path / "nowhere" / "f.json"), "trial", NEW)
    assert (code, out) == (2, "") and err.startswith("promote-lobster: ") and err.endswith("nothing was changed\n")
    assert tree(folder) == before and not os.path.exists(os.path.join(world.code, "qiang-tools"))


def test_git_that_cannot_say_what_is_uncommitted_is_exit_5(world):
    folder = a_feeler(world)
    world.fail("git:status")
    before = tree(folder)
    code, out, err = world.promote("trial", NEW)
    nothing(world, folder, before, code, out, err, 5, "git status failed (exit 1)")


def test_a_feeler_with_no_gitignore_and_odd_files_is_described_without_a_fault(world):
    folder = a_feeler(world)
    os.remove(os.path.join(folder, ".gitignore"))
    with open(os.path.join(folder, "binary.md"), "wb") as f:
        f.write(b"\xff\xfe not utf-8 trial\n")
    os.makedirs(os.path.join(folder, "folder.md"))
    code, out, _err = world.promote("--dry-run", "trial", NEW)
    assert code == 0
    assert "  .gitignore lacks, for its own session to add: inbox/*\n" in out
    assert "binary.md" not in out and "folder.md" not in out


@ROOT
def test_a_folder_that_cannot_be_renamed_says_what_was_done_and_what_is_left(world):
    folder = a_feeler(world)
    os.chmod(world.non_code, 0o500)
    try:
        code, _out, err = world.promote("trial", NEW)
    finally:
        os.chmod(world.non_code, 0o700)
    assert code == 4 and f"the folder {folder} could not be renamed to {world.non_code}/qiang (Permission denied)" in err
    assert "Done: the claw qiang-tools made." in err and "Left: the folder, the mailbox, " in err
    assert os.path.isdir(folder) and os.path.isdir(os.path.join(world.code, "qiang-tools"))


@ROOT
def test_a_mailbox_that_cannot_be_moved_says_the_folder_was_renamed(world):
    a_feeler(world)
    os.chmod(world.mail, 0o500)
    try:
        code, _out, err = world.promote("trial", NEW)
    finally:
        os.chmod(world.mail, 0o700)
    assert code == 4 and "could not be moved to" in err
    assert f"Done: the claw qiang-tools made. the folder renamed to {world.non_code}/qiang." in err


@ROOT
def test_claude_codes_history_that_cannot_be_moved_says_so(world):
    folder = a_feeler(world)
    base = history_of(world, folder)
    os.chmod(os.path.dirname(base), 0o500)
    try:
        code, _out, err = world.promote("trial", NEW)
    finally:
        os.chmod(os.path.dirname(base), 0o700)
    assert code == 4 and "could not be moved to" in err and "Claude Code's history" in err and "the mailbox moved to" in err


def test_a_lobster_conf_that_cannot_be_kept_first_says_the_folder_and_mailbox_were_moved(world):
    a_feeler(world, extra={"_to_delete": "a file where the folder for kept copies goes\n"})
    code, _out, err = world.promote("trial", NEW)
    assert code == 4 and err.startswith("promote-lobster: ")
    assert "Done: the claw qiang-tools made. the folder renamed to" in err and "its lobster.conf made a ganglion's" not in err
    assert conf(os.path.join(world.non_code, NEW)).startswith("KIND=feeler\n")           # the file was not touched


def test_another_projects_lobster_conf_that_cannot_be_kept_first_says_what_was_done(world):
    a_feeler(world)
    film = world.project("film", "non-code", claws=("trial",))
    write_tree(film, {"_to_delete": "a file\n"})
    world.listing([entry("trial", None), entry("film", None), entry("bernstein", None), entry("lobster-tools", None)])
    code, _out, err = world.promote("trial", NEW)
    assert code == 4 and "its lobster.conf made a ganglion's." in err and "Left: the lines in other projects" in err


@ROOT
def test_facts_that_cannot_be_written_after_the_promotion_are_exit_4_saying_it_was_made(world, tmp_path):
    a_feeler(world)
    shut = tmp_path / "shut"
    shut.mkdir()
    os.chmod(shut, 0o555)
    try:
        code, _out, err = world.promote("--facts-to", str(shut / "f.json"), "trial", NEW)
    finally:
        os.chmod(shut, 0o755)
    assert code == 4 and "could not be written" in err and os.path.isdir(os.path.join(world.non_code, NEW))
