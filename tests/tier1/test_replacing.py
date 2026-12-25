"""Files put in a project's folder: written whole beside their place, the old ones copied, then each renamed into place (gardener's Request 61,
E). Whatever fails, or if the run is killed, no file is ever missing or half written."""

import os
import stat

import pytest

from bernstein import replacing

OLD = {"RULES.md": "old rules é\n", "inbox/README.md": "old inbox\n", "CLAUDE.md": "the project's own\n"}
NEW = {"RULES.md": "new rules é\n", "inbox/README.md": "new inbox\n"}
REAL_OPEN, REAL_REPLACE = os.open, os.replace


def write_tree(root, files):
    for rel, text in files.items():
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(text.encode())


def tree(root):
    """{relative path: bytes} of every file under root."""
    found = {}
    for here, _folders, names in os.walk(root):
        for name in names:
            path = os.path.join(here, name)
            with open(path, "rb") as f:
                found[os.path.relpath(path, root)] = f.read()
    return found


class Killed(BaseException):
    """The run is ended by a signal at this moment: nothing after it is done."""


def changes(folder, kept="_to_delete/before-x"):
    return [replacing.Change(os.path.join(folder, rel), text.encode(), os.path.join(folder, kept, rel)) for rel, text in NEW.items()]


def breaks(monkeypatch, name, at, why):
    """Make the at-th writing os.open, or the at-th os.replace, of a run raise."""
    seen, real = [], {"open": REAL_OPEN, "replace": REAL_REPLACE}[name]

    def broken(*args, **more):
        if name == "open" and not args[1] & os.O_CREAT:
            return real(*args, **more)
        seen.append(args)
        if len(seen) == at:
            raise why
        return real(*args, **more)
    monkeypatch.setattr(replacing.os, name, broken)


@pytest.fixture
def folder(tmp_path):
    write_tree(str(tmp_path / "p é"), OLD)
    return str(tmp_path / "p é")


def full():
    return OSError(28, "No space left on device")


def test_each_file_is_replaced_and_its_old_copy_kept_with_its_mode_and_nothing_else_is_left(folder):
    os.chmod(os.path.join(folder, "RULES.md"), 0o600)
    before = tree(folder)
    replacing.replace_all(changes(folder))
    assert tree(folder) == {**before, **{rel: text.encode() for rel, text in NEW.items()},
                            **{f"_to_delete/before-x/{rel}": before[rel] for rel in NEW}}
    for rel in ("RULES.md", "_to_delete/before-x/RULES.md"):
        assert stat.S_IMODE(os.stat(os.path.join(folder, rel)).st_mode) == 0o600


def test_a_file_with_no_old_copy_to_keep_is_written_where_nothing_is_its_folder_made(folder):
    path = os.path.join(folder, ".claude", "settings.json")
    replacing.replace_all([replacing.Change(path, b"{}\n")])
    assert tree(folder)[".claude/settings.json"] == b"{}\n" and os.listdir(os.path.dirname(path)) == ["settings.json"]
    assert stat.S_IMODE(os.stat(path).st_mode) == 0o644


def test_and_never_over_a_file_that_is_there(folder):
    before = tree(folder)
    with pytest.raises(replacing.NotReplaced) as stopped:
        replacing.replace_all([replacing.Change(os.path.join(folder, "RULES.md"), b"mine\n")])
    assert str(stopped.value) == "(File exists)" and tree(folder) == before


@pytest.mark.parametrize(("name", "at"), [("open", 1), ("open", 2), ("open", 3), ("open", 4), ("replace", 1)])
def test_a_step_that_fails_before_the_first_is_in_place_leaves_the_folder_exactly_as_it_was(folder, monkeypatch, name, at):
    before = tree(folder)
    breaks(monkeypatch, name, at, full())
    with pytest.raises(replacing.NotReplaced) as stopped:
        replacing.replace_all(changes(folder))
    assert str(stopped.value) == "(No space left on device)"
    assert tree(folder) == before and not os.path.lexists(os.path.join(folder, "_to_delete"))


def test_a_later_one_that_fails_is_as_it_was_and_the_words_say_which_is_new_and_where_its_old_copy_is(folder, monkeypatch):
    before = tree(folder)
    breaks(monkeypatch, "replace", 2, full())
    with pytest.raises(replacing.NotReplaced) as stopped:
        replacing.replace_all(changes(folder))
    assert str(stopped.value) == (f"(No space left on device); the new one is in its place already: {folder}/RULES.md (the file as it was is in "
                                  f"{folder}/_to_delete/before-x/RULES.md); every other file is as it was")
    assert tree(folder) == {**before, "RULES.md": NEW["RULES.md"].encode(), "_to_delete/before-x/RULES.md": before["RULES.md"]}


@pytest.mark.parametrize(("name", "at"), [("open", 1), ("open", 2), ("open", 3), ("open", 4), ("replace", 1), ("replace", 2)])
def test_a_run_killed_at_any_step_leaves_every_file_whole_and_the_next_run_goes_through(folder, monkeypatch, name, at):
    breaks(monkeypatch, name, at, Killed())
    with pytest.raises(Killed):
        replacing.replace_all(changes(folder))
    held = tree(folder)
    for rel, text in NEW.items():
        assert held[rel] in (OLD[rel].encode(), text.encode())
    monkeypatch.undo()
    replacing.replace_all(changes(folder, kept="_to_delete/before-y"))
    assert {rel: tree(folder)[rel] for rel in NEW} == {rel: text.encode() for rel, text in NEW.items()}


def test_what_could_not_be_taken_away_again_is_named(folder, monkeypatch):
    def stuck(path):
        raise OSError(13, "Permission denied")
    breaks(monkeypatch, "replace", 1, full())
    monkeypatch.setattr(replacing.os, "remove", stuck)
    with pytest.raises(replacing.NotReplaced) as stopped:
        replacing.replace_all(changes(folder)[:1])
    assert str(stopped.value) == ("(No space left on device); left behind, to be looked at and removed by hand: "
                                  f"{folder}/_to_delete/before-x/RULES.md, {folder}/RULES.md.bernstein-new")


def test_a_file_where_the_old_copies_go_is_said_and_nothing_is_changed(folder):
    write_tree(folder, {"_to_delete": "a file\n"})
    before = tree(folder)
    with pytest.raises(replacing.NotReplaced) as stopped:
        replacing.replace_all(changes(folder))
    assert str(stopped.value) == "(Not a directory)" and tree(folder) == before


def test_the_first_free_name(tmp_path):
    path = str(tmp_path / "a")
    assert replacing.free(path) == path
    os.symlink("nowhere", path)
    (tmp_path / "a-2").mkdir()
    assert replacing.free(path) == path + "-3"


def test_a_file_that_no_longer_holds_what_the_caller_read_is_left_as_it_is_now(folder):
    before = tree(folder)
    path, kept = os.path.join(folder, "RULES.md"), os.path.join(folder, "_to_delete", "x", "RULES.md")
    with pytest.raises(replacing.NotReplaced) as stopped:
        replacing.replace_all([replacing.Change(path, b"new\n", kept, was=b"what was read before somebody changed it\n")])
    assert str(stopped.value) == "(it has been changed since it was read)" and tree(folder) == before
    replacing.replace_all([replacing.Change(path, b"new\n", kept, was=before["RULES.md"])])
    assert tree(folder)["RULES.md"] == b"new\n"


def test_a_new_file_that_is_in_its_place_while_its_other_name_could_not_be_taken_away_is_said(folder, monkeypatch):
    def stuck(path):
        raise OSError(13, "Permission denied")
    monkeypatch.setattr(replacing.os, "remove", stuck)
    path = os.path.join(folder, "START-HERE.txt")
    with pytest.raises(replacing.NotReplaced) as stopped:
        replacing.replace_all([replacing.Change(path, b"Start.\n")])
    assert str(stopped.value) == (f"(what it was written through could not be taken away); the new one is in its place already: {path}; every other "
                                  f"file is as it was; left behind, to be looked at and removed by hand: {path}.bernstein-new")
    assert tree(folder)["START-HERE.txt"] == b"Start.\n"
