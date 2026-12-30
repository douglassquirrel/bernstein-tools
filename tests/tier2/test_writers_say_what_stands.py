"""A command that writes says what stands and what is left when it is cut short, and calls nothing done or empty that it could not see (gardener's Request
130, points 6 to 9). The programs are the stand-ins; every project, mailbox and file is invented."""

import json
import os

import pytest
from conftest import tree, write_tree
from test_conduct_status import entry
from test_conform_sizes import memory_of, two_claws
from test_drop_backlog import drop, unused
from test_manifest import a_pair
from test_manifest import run as manifest
from test_notice import notice, sends, three
from test_other_account import SIGNED
from test_promote_lobster import a_feeler
from test_rename_lobster import conf, mailbox, others, voice
from test_set_model import pair, setmodel
from test_set_model import sends as notices_sent

from bernstein import keeping, newlobster, promote, rename, replacing, setconf

FULL = OSError(28, "No space left on device")
CUT = [(KeyboardInterrupt(), 130, "stopped by Ctrl-C"), (FULL, 5, "a file could not be written (No space left on device)")]


def raising(what):
    def cut(*_args, **_how):
        raise what
    return cut


def told(command, *argv):
    """What the command gives; a Ctrl-C that gets out of it, which would end pytest, is a failure of the test."""
    try:
        return command(*argv)
    except KeyboardInterrupt:
        pytest.fail("the Ctrl-C was caught by nobody")


# --- 6: Ctrl-C and a full disk while a project is made ---

@pytest.mark.parametrize("what, code, words", CUT)
@pytest.mark.parametrize("argv, made", [(("recipes",), ("non-code/recipes", "code/recipes-tools")), (("--claw", "soups-tools"), ("code/soups-tools",))])
def test_a_project_cut_short_while_it_is_made_says_what_stands(world, monkeypatch, what, code, words, argv, made):
    monkeypatch.setattr(newlobster, "venv", raising(what))
    got, _out, err = told(world.run, *argv)
    stands = ", ".join(os.path.join(world.home, "projects", rel) for rel in made)
    assert (got, err) == (code, f"new-lobster: {words}\nAlready made, and left as it is: {stands}\n")


def test_cut_short_before_anything_is_made_it_says_that(world, monkeypatch):
    monkeypatch.setattr(newlobster, "in_the_way", raising(KeyboardInterrupt()))
    assert told(world.run, "recipes") == (130, "", "new-lobster: stopped by Ctrl-C; nothing was made\n")


@pytest.mark.parametrize("what, code, words", CUT)
def test_a_promotion_cut_short_while_its_claw_is_made_says_that_the_claw_stands(world, monkeypatch, what, code, words):
    folder = a_feeler(world)
    monkeypatch.setattr(newlobster, "venv", raising(what))
    got, _out, err = told(world.promote, "trial", "qiang")
    assert got == code and err == (f"promote-lobster: {words}\nAlready made, and left as it is: {os.path.join(world.code, 'qiang-tools')}\n")
    assert "KIND=feeler" in conf(folder)


@pytest.mark.parametrize("what, words, code", [(KeyboardInterrupt(), "stopped by Ctrl-C", 130),
                                               (FULL, "a file could not be read or written (No space left on device)", 4)])
def test_a_rename_and_a_promotion_cut_short_later_say_what_is_done_and_what_is_left(world, monkeypatch, what, words, code):
    voice(world)
    monkeypatch.setattr(setconf, "write", raising(what))
    got, _out, err = told(world.rename, "voice-tools", "cast-tools")
    assert got == code and err == (
        f"rename-lobster: {words}. Done: the folder renamed to {world.code}/cast-tools. the mailbox moved to {world.mail}/cast-tools. Left: SELF in its "
        "lobster.conf, the lines in other projects, and what its own session does.\n")
    a_feeler(world)
    got, _out, err = told(world.promote, "trial", "qiang")
    assert got == code and err.startswith(f"promote-lobster: {words}. Done: the claw qiang-tools made. the folder renamed to ")
    assert "Left: its lobster.conf, the lines in other projects, and what its own session does." in err


def test_a_rename_cut_short_before_anything_moves_says_that_nothing_changed(world, monkeypatch):
    voice(world)
    monkeypatch.setattr(rename, "plan", raising(KeyboardInterrupt()))
    code, out, err = told(world.rename, "voice-tools", "cast-tools")
    assert (code, out) == (130, "") and err == f"rename-lobster: stopped by Ctrl-C; {rename.NOTHING}\n"
    a_feeler(world)
    monkeypatch.setattr(promote, "plan", raising(KeyboardInterrupt()))
    code, out, err = told(world.promote, "trial", "qiang")
    assert (code, out) == (130, "") and err == f"promote-lobster: stopped by Ctrl-C; {promote.NOTHING}\n"


# --- 7: notice, run again as its own advice says ---

def test_facts_for_others_are_passed_over_and_said(world, tmp_path):
    _at, args = three(world, tmp_path)
    code, out, err = notice(world, *args, "menus")
    assert (code, err) == (0, "") and [c["args"][c["args"].index("--to") + 1] for c in sends(world)] == ["menus"]
    assert out.startswith(f"Passed over in {tmp_path}/facts.json: the blocks for recipes, recipes-tools, which are not among the projects named.\n")


def test_facts_for_a_name_that_has_no_mailbox_still_stop_the_run(world, tmp_path):
    _at, args = three(world, tmp_path, facts={"menus": {"KEPT": "/x", "WHEN": "now"}, "menuss": {"KEPT": "/x", "WHEN": "now"}})
    code, out, err = notice(world, *args, "menus")
    assert (code, out) == (3, "") and sends(world) == []
    assert err == (f"notice: {tmp_path}/facts.json has a block for menuss, which is not among the projects named and has no mailbox in {world.mail}; "
                   "nothing was sent\n")


# --- 8: what still holds the old name after a rename ---

@pytest.mark.parametrize("dry", [(), ("--dry-run",)])
def test_a_rename_says_that_opus_only_names_the_old_one(world, dry):
    voice(world)
    world.write_conf("OPUS_ONLY=recipes voice-tools\n")
    code, out, err = world.rename("voice-tools", "cast-tools", *dry)
    assert (code, err) == (0, "")
    assert (f"OPUS_ONLY in {world.conf} still names voice-tools: put cast-tools in its place there, or set-model may lower its model\n") in out


@pytest.mark.parametrize("names", ["recipes", "none", "voice-tools-more"])
def test_it_says_nothing_of_opus_only_where_the_old_name_is_not_in_it(world, names):
    voice(world)
    world.write_conf(f"OPUS_ONLY={names}\n")
    assert "OPUS_ONLY" not in world.rename("voice-tools", "cast-tools")[1]


def test_a_model_is_not_lowered_while_a_name_that_must_stay_on_opus_is_no_project(world):
    folder = pair(world, opus_only="recipes cookbook-old")
    world.project("other", "non-code")
    before = tree(folder)
    code, out, err = setmodel(world, "--as", "provisioner", "recipes-tools", "MODEL=sonnet")
    assert (code, out) == (3, "") and notices_sent(world) == [] and tree(folder) == before
    assert err == (f"set-model: OPUS_ONLY in {world.conf} names cookbook-old, which is no project: it may have been renamed, and its new name be the one to "
                   "protect. Put that right first; nothing was changed\n")
    assert setmodel(world, "--as", "provisioner", "recipes-tools", "EFFORT=low")[0] == 0


def renamed_with(world, exclude):
    """(what a rename of a public claw says, the outer history's exclude file) where that file held this."""
    outer = world.project("soups-tools", "code", public=True, sister="")
    world.repo(os.path.join(outer, "soups-tools"))
    write_tree(outer, {".git/info/exclude": exclude})
    mailbox(world, "soups-tools")
    world.listing([entry("soups-tools", None)])
    code, out, _err = world.rename("soups-tools", "stocks-tools")
    path = os.path.join(world.code, "stocks-tools-code", ".git", "info", "exclude")
    with open(path, encoding="utf-8") as f:
        assert code == 0 and f.read() == exclude
    return out, path


def test_a_rename_says_that_the_outer_history_leaves_out_the_checkout_by_its_old_name(world):
    out, path = renamed_with(world, "/soups-tools/\n/inbox/\n")
    assert f"  {path} leaves out /soups-tools/, the checkout's old name: add the line /stocks-tools/ before the next git add -A there\n" in out


def test_it_says_nothing_of_an_outer_history_that_does_not(world):
    assert "leaves out" not in renamed_with(world, "/inbox/\n")[0]


# --- 9: a rename or a promotion that stops in the lines of other projects ---

def test_a_file_left_beside_lobster_conf_by_an_earlier_kill_stops_no_rename(world):
    folder = voice(world)
    film, _speaker = others(world)
    write_tree(folder, {"lobster.conf.rename-new": "left\n"})
    write_tree(film, {"lobster.conf.rename-new": "left\n"})
    code, _out, err = world.rename("voice-tools", "cast-tools")
    assert (code, err) == (0, "") and "SELF=cast-tools" in conf(os.path.join(world.code, "cast-tools")) and "cast-tools" in conf(film)
    with open(os.path.join(film, "lobster.conf.rename-new"), encoding="utf-8") as f:
        assert f.read() == "left\n"


def stops_at(monkeypatch, name):
    real = replacing.replace_all

    def replace_all(changes, beside=None):
        if f"/{name}/" in changes[0].path:
            raise replacing.NotReplaced("No space left on device", [], [])
        return real(changes, beside)
    monkeypatch.setattr(replacing, "replace_all", replace_all)


def test_the_projects_whose_lines_were_changed_before_a_failure_are_named_and_their_facts_kept(world, tmp_path, monkeypatch):
    voice(world)
    others(world)
    stops_at(monkeypatch, "speaker")
    facts = tmp_path / "facts.json"
    code, _out, err = world.rename("voice-tools", "cast-tools", "--facts-to", str(facts))
    assert code == 4 and "SELF set. the lines in film changed. Left: the lines in other projects, and what its own session does." in err
    assert set(json.loads(facts.read_text())) == {"cast-tools", "film"}


def test_a_promotion_that_stops_there_names_them_too(world, tmp_path, monkeypatch):
    a_feeler(world)
    for name in ("film", "speaker"):
        world.project(name, "non-code", claws=("trial", "lobster-tools"))
    world.listing([entry(name, None) for name in ("trial", "film", "speaker", "bernstein", "lobster-tools")])
    stops_at(monkeypatch, "speaker")
    facts = tmp_path / "facts.json"
    code, _out, err = world.promote("trial", "qiang", "--facts-to", str(facts))
    assert code == 4 and "its lobster.conf made a ganglion's. the lines in film changed. Left: the lines in other projects, and " in err
    assert set(json.loads(facts.read_text())) == {"qiang", "film"}


# --- 9: drop-backlog, local-history, conform --sizes and manifest save ---

def test_a_backlog_folder_that_cannot_be_opened_is_not_taken_for_an_empty_one(world):
    folder = unused(world, "menus", "non-code")
    world.duty({"menus": None})
    shut = os.path.join(folder, "backlog", "tasks")
    os.chmod(shut, 0o000)
    try:
        code, out, err = drop(world, "menus")
    finally:
        os.chmod(shut, 0o755)
    assert (code, out) == (4, "") and err == (f"drop-backlog: {shut} cannot be read (Permission denied), so whether menus keeps tickets is not known; nothing "
                                              "was moved in any project\n")
    assert os.path.isdir(os.path.join(folder, "backlog"))


def test_the_projects_not_reached_after_a_failure_are_named(world):
    for name in ("menus", "recipes", "soups"):
        unused(world, name, "non-code", extra={"_to_delete/old.md": "old\n"})
    world.duty({"menus": None, "recipes": None, "soups": None})
    shut = os.path.join(world.non_code, "recipes", "_to_delete")
    os.chmod(shut, 0o555)
    try:
        code, _out, err = drop(world, "menus", "recipes", "soups")
    finally:
        os.chmod(shut, 0o755)
    assert code == 4 and err.endswith("it is where it was. Moved before that: menus. Not attempted: soups\n")


def test_local_history_names_the_folders_it_did_not_reach(world, monkeypatch):
    one, two, three_ = (world.outer(name) for name in ("pat", "quinn", "robin"))
    world.duty({"pat": None, "quinn": None, "robin": None})
    world.fail("git:commit")
    code, _out, err = world.local_history(one, two, three_)
    assert code == 5 and err.endswith(f"\nNot attempted: {two}, {three_}\n")
    code, _out, err = world.local_history(three_)
    assert "Not attempted" not in err


def test_the_memory_of_a_project_on_another_account_is_looked_for_there(world):
    _big, ok = two_claws(world)
    world.write_conf(SIGNED)
    account = world.account("second")
    with open(os.path.join(ok, "lobster.conf"), "a", encoding="utf-8") as f:
        f.write("ACCOUNT=second\n")
    first = memory_of(world, ok, {"MEMORY.md": "left on the first account\n"})
    write_tree(os.path.join(account, "projects", os.path.basename(os.path.dirname(first)), "memory"), {"MEMORY.md": "m" * 21000})
    code, out, err = world.conform("--all", "--sizes")
    assert (code, err) == (0, "") and "  large: memory is 21,000 bytes, over the 20,000 of MEMORY_WARN\n" in out
    world.write_conf("")                                                                    # the account is set up no more
    assert "  large: the size of its memory is not known: it is on the Claude account second, which is not among ACCOUNTS\n" in world.conform(
        "--all", "--sizes")[1]


def test_a_record_that_fills_the_disk_leaves_no_part_of_itself(world, monkeypatch):
    a_pair(world)
    path = os.path.join(world.home, "before.json")
    monkeypatch.setattr(json, "dump", lambda _data, f, **_how: (f.write("{"), raising(FULL)()))
    monkeypatch.setattr(keeping.os, "replace", raising(FULL))
    assert manifest(world, "save", path, "recipes") == (2, "", f"manifest: {path} cannot be written (No space left on device); nothing was saved\n")
    assert not os.path.exists(path) and [n for n in os.listdir(world.home) if "before" in n] == []


def test_a_name_that_must_stay_on_opus_and_is_in_two_places_is_a_project(world):
    pair(world, opus_only="stonework")
    world.project("stonework", "non-code", under="art")
    assert setmodel(world, "--as", "provisioner", "recipes-tools", "MODEL=sonnet")[0] == 0


# --- the handover that waits while a project is renamed (gardener's Request 111, point 2) ---

def waits_for(name):
    return [{"id": "h1", "from": name, "date": "2026-10-18T09:00:00Z", "subject": "Handover 2026-10-18 09:00Z", "box": "new"},
            {"id": "m2", "from": "bernstein", "date": "2026-10-18T09:10:00Z", "subject": "Notice: rules", "box": "new"}]


def left_line(old, new):
    return (f"  the handover that waits in its mailbox (h1) is from {old}, so the next start does not take it for one and lists it as mail from somebody "
            f"else: read it first, with lobster-mail read --as {new} h1\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("dry", [(), ("--dry-run",)])
def test_a_rename_says_that_the_waiting_handover_will_not_be_taken_for_one(world, tmp_path, dry):
    voice(world)
    world.waiting(json.dumps(waits_for("voice-tools")))
    facts = tmp_path / "facts.json"
    code, out, err = world.rename("voice-tools", "cast-tools", "--facts-to", str(facts), *dry)
    assert (code, err) == (0, "") and left_line("voice-tools", "cast-tools") in out
    if not dry:
        assert "(h1) is from voice-tools" in json.loads(facts.read_text())["cast-tools"]["LEFT"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_promotion_that_renames_says_so_too_and_one_in_place_does_not(world):
    a_feeler(world)
    world.waiting(json.dumps(waits_for("trial")))
    assert left_line("trial", "qiang") in world.promote("trial", "qiang", "--dry-run")[1]
    in_place = world.promote("trial", "trial", "--dry-run")
    assert in_place[0] == 0 and "(h1)" not in in_place[1]


def test_with_no_handover_waiting_nothing_is_said_of_one(world):
    voice(world)
    world.waiting(json.dumps(waits_for("voice-tools")[1:]))
    assert "the handover that waits" not in world.rename("voice-tools", "cast-tools", "--dry-run")[1]
