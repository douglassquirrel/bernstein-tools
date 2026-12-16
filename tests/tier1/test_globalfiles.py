import datetime
import os

import pytest

from bernstein import globalfiles
from bernstein.render import TemplateRefused, render_half

DAY = datetime.date(2026, 10, 18)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def template(tmp_path, files):
    for rel, text in files.items():
        p = tmp_path / "tmpl" / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return str(tmp_path / "tmpl")


def test_a_template_names_its_global_files_one_a_line_with_comments_and_blank_lines(tmp_path):
    t = template(tmp_path, {"common/global-files": "# owned by the template\nRULES.md\n\n  START-HERE.txt  \ninbox/README.md\n"})
    assert globalfiles.declared(t) == ["RULES.md", "START-HERE.txt", "inbox/README.md"]


def test_a_template_without_the_list_has_no_global_files(tmp_path):
    assert globalfiles.declared(template(tmp_path, {"README.md": "x\n"})) == []


@pytest.mark.parametrize("line", ["/etc/passwd", "../other/CLAUDE.md", "a/../../b", "~/x"])
def test_a_global_file_must_be_a_path_inside_the_project(tmp_path, line):
    t = template(tmp_path, {"common/global-files": line + "\n"})
    with pytest.raises(TemplateRefused) as refused:
        globalfiles.declared(t)
    assert str(refused.value) == f"common/global-files: {line} is not a path inside a project"


def test_the_templates_version_is_a_placeholder_in_every_file_and_empty_when_there_is_none(tmp_path):
    files = {"common/inbox/README.md": "i\n", "common/lobster.conf": "c\n", "code/RULES.md": "Rules, {{TEMPLATE_VERSION}}.\n"}
    t = template(tmp_path, files)
    assert render_half(t, "code", {"TOOLS": "x"}, False)["RULES.md"] == "Rules, .\n"
    template(tmp_path, {"common/version": "13 November 2026 (b)\n"})
    assert render_half(t, "code", {"TOOLS": "x"}, False)["RULES.md"] == "Rules, 13 November 2026 (b).\n"


def test_what_a_folder_lacks_of_the_global_files_is_missing_or_behind(tmp_path):
    folder = tmp_path / "p"
    (folder / "inbox").mkdir(parents=True)
    (folder / "RULES.md").write_text("old\n", encoding="utf-8")
    (folder / "inbox" / "README.md").write_text("same é\n", encoding="utf-8")
    rendered = {"RULES.md": "new\n", "START-HERE.txt": "start\n", "inbox/README.md": "same é\n"}
    assert globalfiles.state(rendered, str(folder)) == [("RULES.md", "behind"), ("START-HERE.txt", "missing")]
    assert globalfiles.is_split(rendered, str(folder)) is False
    (folder / "START-HERE.txt").write_text("anything\n", encoding="utf-8")
    assert globalfiles.is_split(rendered, str(folder)) is True
    assert globalfiles.is_split({}, str(folder)) is False


def test_bringing_up_to_date_replaces_only_what_is_behind_and_keeps_each_old_copy(tmp_path):
    folder = tmp_path / "p q"
    (folder / "inbox").mkdir(parents=True)
    (folder / "RULES.md").write_text("old rules\n", encoding="utf-8")
    (folder / "inbox" / "README.md").write_text("old inbox\n", encoding="utf-8")
    (folder / "START-HERE.txt").write_text("start\n", encoding="utf-8")
    (folder / "CLAUDE.md").write_text("the project's own\n", encoding="utf-8")
    rendered = {"RULES.md": "new rules\n", "START-HERE.txt": "start\n", "inbox/README.md": "new inbox\n"}
    done, kept = globalfiles.bring_up_to_date(rendered, str(folder), "2026-10-18-0940")
    assert done == ["RULES.md", "inbox/README.md"]
    assert kept == os.path.join(str(folder), "_to_delete", "before-global-update-2026-10-18-0940")
    assert (folder / "RULES.md").read_text(encoding="utf-8") == "new rules\n"
    assert (folder / "inbox" / "README.md").read_text(encoding="utf-8") == "new inbox\n"
    assert read(os.path.join(kept, "RULES.md")) == "old rules\n"
    assert read(os.path.join(kept, "inbox", "README.md")) == "old inbox\n"
    assert (folder / "CLAUDE.md").read_text(encoding="utf-8") == "the project's own\n"
    assert sorted(os.listdir(folder)) == ["CLAUDE.md", "RULES.md", "START-HERE.txt", "_to_delete", "inbox"]


def test_nothing_behind_writes_nothing_and_a_second_update_the_same_minute_never_overwrites_a_kept_copy(tmp_path):
    folder = tmp_path / "p"
    folder.mkdir()
    (folder / "RULES.md").write_text("one\n", encoding="utf-8")
    assert globalfiles.bring_up_to_date({"RULES.md": "one\n"}, str(folder), "s") == ([], None)
    assert os.listdir(folder) == ["RULES.md"]
    _, first = globalfiles.bring_up_to_date({"RULES.md": "two\n"}, str(folder), "s")
    _, second = globalfiles.bring_up_to_date({"RULES.md": "three\n"}, str(folder), "s")
    assert first.endswith("before-global-update-s") and second.endswith("before-global-update-s-2")
    assert read(os.path.join(first, "RULES.md")) == "one\n"
    assert read(os.path.join(second, "RULES.md")) == "two\n"


BACKLOG = 'project_name: "Recipes"\nstatuses: ["To Do", "Done"]\n{}\nzero_padded_ids: 3\n'


@pytest.mark.parametrize("config, prefix", [
    (BACKLOG.format('task_prefix: "ad"'), "AD"),                       # as backlog writes it, in small letters
    (BACKLOG.format('task_prefix: "FC"'), "FC"),
    (BACKLOG.format("task_prefix: 'op'"), "OP"),
    (BACKLOG.format("task_prefix: ba   # was BE"), "BA"),
    (BACKLOG.format('task_prefix: "r2"').replace("\n", "\r\n"), "R2"),
    ('task_prefix: "x"', "X"),                                         # the only line, with no line end
    (BACKLOG.format('task_prefix: "ab"\ntask_prefix: "cd"'), "AB"),    # the first one
    (BACKLOG.format("labels: []"), None),                              # names none
    (BACKLOG.format('task_prefix: ""'), None),
    (BACKLOG.format("task_prefix:"), None),
    (BACKLOG.format('  task_prefix: "zz"'), None),                     # some other setting's own
    (BACKLOG.format('my_task_prefix: "zz"'), None),
    (BACKLOG.format('task_prefix: "a b"'), None),                      # not letters and figures: not a prefix
    (BACKLOG.format('task_prefix: "{{NAME}}"'), None),
    (BACKLOG.format('task_prefix: "é"'), None),
    (BACKLOG.format('task_prefix: "$(id)</script>"'), None),
    ("", None),
])
def test_a_projects_ticket_prefix_is_read_from_its_backlog_settings_in_capitals(tmp_path, config, prefix):
    folder = tmp_path / "p q"
    (folder / "backlog").mkdir(parents=True)
    (folder / "backlog" / "config.yml").write_bytes(config.encode("utf-8"))
    assert globalfiles.ticket_prefix(str(folder)) == prefix
    assert (folder / "backlog" / "config.yml").read_bytes() == config.encode("utf-8")


def test_a_folder_with_no_backlog_settings_or_ones_that_are_not_text_has_no_ticket_prefix_of_its_own(tmp_path):
    assert globalfiles.ticket_prefix(str(tmp_path)) is None
    (tmp_path / "backlog").mkdir()
    assert globalfiles.ticket_prefix(str(tmp_path)) is None
    (tmp_path / "backlog" / "config.yml").write_bytes(b"\xff\xfe\x00task_prefix: \xe9\n")
    assert globalfiles.ticket_prefix(str(tmp_path)) is None
    (tmp_path / "backlog" / "config.yml").unlink()
    (tmp_path / "backlog" / "config.yml").mkdir()
    assert globalfiles.ticket_prefix(str(tmp_path)) is None


# Request 84: a global file a project lacks is added, and a file the project made itself is never written over.

MARK = "*From bernstein's lobster-project template, version 3.*\n"
WAITING = pytest.mark.xfail(strict=True, reason="waiting for the code")


def held(tmp_path, files):
    folder = tmp_path / "p q"
    folder.mkdir()
    for rel, text in files.items():
        (folder / rel).parent.mkdir(parents=True, exist_ok=True)
        (folder / rel).write_text(text, encoding="utf-8")
    return folder


@WAITING
def test_a_file_that_does_not_name_the_template_where_the_render_does_is_foreign_and_one_that_does_is_behind(tmp_path):
    folder = held(tmp_path, {"REFERENCE.md": "# my own notes\n", "RULES.md": "*From bernstein's lobster-project template, version 1.*\n",
                             "inbox/README.md": "Notes in the middle.\n" + "x\n" * 5 + MARK})
    rendered = {"REFERENCE.md": "# Reference\n" + MARK, "RULES.md": "# Rules\n" + MARK, "inbox/README.md": "# Inbox\n" + MARK}
    assert globalfiles.state(rendered, str(folder)) == [
        ("REFERENCE.md", "foreign"), ("RULES.md", "behind"), ("inbox/README.md", "foreign")]


def test_a_render_that_does_not_name_the_template_judges_nothing_foreign(tmp_path):
    folder = held(tmp_path, {"REFERENCE.md": "# my own notes\n"})
    assert globalfiles.state({"REFERENCE.md": "# Reference\n"}, str(folder)) == [("REFERENCE.md", "behind")]


@WAITING
def test_something_that_is_not_a_file_in_the_way_is_blocked_and_so_is_a_file_where_a_folder_should_be(tmp_path):
    folder = held(tmp_path, {"inbox": "a file where the folder goes\n"})
    (folder / "REFERENCE.md").mkdir()
    (folder / "notes").mkdir()
    rendered = {"REFERENCE.md": "r\n", "inbox/README.md": "i\n", "notes/README.md": "n\n"}
    assert globalfiles.state(rendered, str(folder)) == [
        ("REFERENCE.md", "blocked"), ("inbox/README.md", "blocked"), ("notes/README.md", "missing")]


@WAITING
def test_adding_what_is_missing_writes_each_file_makes_its_folder_and_touches_nothing_else(tmp_path):
    folder = held(tmp_path, {"RULES.md": "mine\n", "CLAUDE.md": "own\n"})
    rendered = {"RULES.md": "new\n", "REFERENCE.md": "Reference é\n", "inbox/README.md": "Inbox\n"}
    assert globalfiles.add_missing(rendered, str(folder)) == ["REFERENCE.md", "inbox/README.md"]
    assert (folder / "REFERENCE.md").read_bytes() == "Reference é\n".encode("utf-8")
    assert (folder / "inbox" / "README.md").read_text(encoding="utf-8") == "Inbox\n"
    assert (folder / "RULES.md").read_text(encoding="utf-8") == "mine\n"
    assert sorted(os.listdir(folder)) == ["CLAUDE.md", "REFERENCE.md", "RULES.md", "inbox"]
    assert os.listdir(folder / "inbox") == ["README.md"]
    assert globalfiles.add_missing(rendered, str(folder)) == []


@WAITING
def test_adding_never_writes_over_a_file_or_into_the_way_of_a_blocked_one(tmp_path):
    folder = held(tmp_path, {"inbox": "a file\n"})
    (folder / "REFERENCE.md").mkdir()
    assert globalfiles.add_missing({"REFERENCE.md": "r\n", "inbox/README.md": "i\n"}, str(folder)) == []
    assert (folder / "inbox").read_text(encoding="utf-8") == "a file\n" and (folder / "REFERENCE.md").is_dir()


@WAITING
def test_bringing_up_to_date_leaves_a_foreign_file_exactly_as_it_is_and_keeps_nothing_of_it(tmp_path):
    folder = held(tmp_path, {"REFERENCE.md": "# my own notes\n", "RULES.md": "*From bernstein's lobster-project template, version 1.*\n"})
    rendered = {"REFERENCE.md": "# Reference\n" + MARK, "RULES.md": "# Rules\n" + MARK}
    done, kept = globalfiles.bring_up_to_date(rendered, str(folder), "s")
    assert done == ["RULES.md"]
    assert (folder / "REFERENCE.md").read_text(encoding="utf-8") == "# my own notes\n"
    assert sorted(os.listdir(kept)) == ["RULES.md"]
