"""One stray or unreadable file stops nobody else (gardener's Request 130, points 1 and 5): Finder's .DS_Store in the template, a template file that is
no text, one project's file that cannot be read, and a global file that was emptied. Every project and file is invented."""

import os

import pytest
from conftest import tree, write_tree
from test_conform_all import TEMPLATE, lay
from test_promote_lobster import a_feeler

NOT_TEXT = b"\x00\x00\x00\x01Bud1\xff\xfe\xe9"
SHUT = pytest.mark.skipif(os.geteuid() == 0, reason="root reads any file")


def put(folder, rel, content):
    path = os.path.join(folder, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(content)
    return path


@pytest.fixture
def claws(world):
    """Two lone claws in line with the template, nobody on duty."""
    write_tree(world.template, TEMPLATE)
    found = {name: lay(world, name, "code") for name in ("soups-tools", "stews-tools")}
    world.duty({name: None for name in found})
    return found


def every_run(world):
    return [world.conform("--all"), world.conduct("start", "--dry-run", "soups-tools"), world.run("--dry-run", "salads")]


def test_finders_file_in_the_template_is_as_if_it_were_not_there(world, claws):
    before = every_run(world)
    assert [code for code, _out, _err in before] == [0, 0, 0]
    for rel in ("code/.DS_Store", "non-code/.DS_Store", "code/docs/.DS_Store", "common/.DS_Store"):
        put(world.template, rel, NOT_TEXT)
    assert every_run(world) == before


@pytest.mark.parametrize("rel, where", [("code/RULES.md", "code/RULES.md"), ("common/version", "common/version"), ("common/global-files", "common/global-files")])
def test_a_template_file_that_is_no_text_is_named_and_nothing_is_sent_or_made(world, claws, rel, where):
    put(world.template, rel, NOT_TEXT)
    why = f"{where} is not plain UTF-8 text"
    assert world.conform("soups-tools")[::2] == (4, f"conform: the template cannot be read: {why}\n")
    assert world.conduct("start", "soups-tools") == (4, "", f"conduct: the template cannot be read: {why}\n")
    if rel != "common/global-files":                            # which new-lobster does not read
        code, _out, err = world.run("salads")
        assert (code, err) == (4, f"new-lobster: the template cannot be used: {why}\n")
    assert not os.path.exists(os.path.join(world.code, "salads-tools")) and not [c for c in world.calls() if "send" in c["args"]]


def test_promote_lobster_names_a_template_file_that_is_no_text_and_changes_nothing(world):
    folder = a_feeler(world)
    put(world.template, "code/PLAN.md", NOT_TEXT)
    before = tree(folder)
    code, _out, err = world.promote("trial", "trial")
    assert code == 4 and "code/PLAN.md is not plain UTF-8 text" in err and "nothing was" in err and tree(folder) == before


@SHUT
@pytest.mark.parametrize("rel", ["CLAUDE.md", ".claude/settings.json", "RULES.md"])
def test_one_projects_unreadable_file_is_its_own_fault_and_the_rest_are_checked(world, claws, rel):
    path = os.path.join(claws["soups-tools"], rel)
    os.chmod(path, 0)
    why = f"{path} cannot be read (Permission denied): check its permissions"
    try:
        code, out, err = world.conform("--all")
        alone = world.conform("soups-tools")
    finally:
        os.chmod(path, 0o644)
    assert (code, err) == (1, "") and f"soups-tools: cannot be checked\n  {why}\n" in out
    assert f"stews-tools (code): {claws['stews-tools']}\n  in line\n" in out
    assert alone[0] == 4 and alone[2] == f"conform: {why}\n"


@SHUT
def test_a_feelers_unreadable_file_is_its_own_fault_too(world, claws):
    folder = lay(world, "agents", "feeler")
    path = os.path.join(folder, "RULES.md")
    os.chmod(path, 0)
    try:
        code, out, err = world.conform("--all")
    finally:
        os.chmod(path, 0o644)
    assert (code, err) == (1, "") and f"agents: cannot be checked\n  {path} cannot be read (Permission denied): check its permissions\n" in out


@SHUT
def test_a_start_says_which_of_the_projects_files_cannot_be_read_and_sends_nothing(world, claws):
    path = os.path.join(claws["soups-tools"], "RULES.md")
    os.chmod(path, 0)
    try:
        found = world.conduct("start", "soups-tools")
    finally:
        os.chmod(path, 0o644)
    assert found == (3, "", f"conduct: {path} cannot be read (Permission denied): check its permissions\n")
    assert not [c for c in world.calls() if "send" in c["args"] or c["prog"] == "open"]


# --- an emptied global file, where the template's names the template, as the real one does ---

@pytest.fixture
def named(world, claws):
    """The folder of a claw in line with such a template."""
    write_tree(world.template, {"code/RULES.md": "From the lobster-project template.\nRules for {{TOOLS}}.\n"})
    write_tree(claws["soups-tools"], {"RULES.md": "From the lobster-project template.\nRules for soups-tools.\n"})
    assert world.conform("soups-tools")[0] == 0
    return claws["soups-tools"]


@pytest.mark.parametrize("emptied", [b"", b" \n\t\n\n"])
def test_an_emptied_global_file_is_behind_and_a_start_puts_it_back_keeping_what_was_there(world, named, emptied):
    folder, right = named, tree(named)["RULES.md"]
    put(folder, "RULES.md", emptied)
    code, out, _err = world.conform("soups-tools")
    assert code == 1 and "missing: the template's current RULES.md (a global file: conduct start brings it up to date)" in out
    assert world.conduct("start", "soups-tools")[0] == 0
    after = tree(folder)
    kept = [rel for rel in after if rel.startswith("_to_delete/") and rel.endswith("/RULES.md")]
    assert after["RULES.md"] == right and [after[rel] for rel in kept] == [emptied]


def test_a_file_with_words_of_the_projects_own_is_still_left_alone(world, named):
    folder = named
    put(folder, "RULES.md", b"Our own rules.\n")
    assert "RULES.md, a file of the project's own" in world.conform("soups-tools")[1]
    assert world.conduct("start", "soups-tools")[0] == 0 and tree(folder)["RULES.md"] == b"Our own rules.\n"


@SHUT
def test_promote_lobster_names_the_feelers_file_that_cannot_be_read_and_changes_nothing(world):
    folder = a_feeler(world)
    path = os.path.join(folder, "START-HERE.txt")
    os.chmod(path, 0)
    try:
        code, out, err = world.promote("trial", "trial")
    finally:
        os.chmod(path, 0o644)
    assert (code, out) == (4, "") and err == f"promote-lobster: {path} cannot be read (Permission denied): check its permissions; nothing was changed\n"
