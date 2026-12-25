import os

import pytest
from conftest import tree, write_tree


def test_help_describes_the_command_and_exits_0(world):
    code, out, _err = world.run("--help")
    assert code == 0
    assert "usage: new-lobster" in out and "--dry-run" in out and "--public" in out
    assert world.calls() == []


def test_a_bad_name_is_refused_with_exit_2_and_nothing_is_touched(world):
    code, _out, err = world.run("Recipes")
    assert code == 2
    assert err == ("new-lobster: the name Recipes cannot be used: use only lower-case letters, "
                   "digits and hyphens (new-lobster --help shows the form)\n")
    assert world.calls() == [] and os.listdir(world.non_code) == [] and os.listdir(world.code) == []


def test_a_bad_settings_line_is_refused_with_exit_2_naming_the_file(world):
    world.write_conf("EFFORT=extreme\n")
    code, _out, err = world.run("recipes")
    assert code == 2
    assert err == f"new-lobster: {world.conf}: line 7: EFFORT must be one of low, medium, high, xhigh, max\n"


def test_an_existing_folder_is_refused_with_exit_3_and_left_exactly_as_it_was(world):
    existing = os.path.join(world.code, "recipes-tools")
    os.makedirs(existing)
    with open(os.path.join(existing, "keep.txt"), "w") as f:
        f.write("mine\n")
    before = tree(world.code), tree(world.template)
    code, _out, err = world.run("recipes")
    assert code == 3
    assert err == f"new-lobster: {existing} already exists; nothing was made\n"
    assert (tree(world.code), tree(world.template)) == before
    assert not os.path.exists(os.path.join(world.non_code, "recipes"))
    assert world.calls() == []


def test_an_existing_mailbox_is_refused_with_exit_3(world):
    world.mailboxes(["recipes"])
    code, _out, err = world.run("recipes")
    assert code == 3
    assert err == f"new-lobster: the mailbox recipes already exists in {world.mail}; nothing was made\n"
    assert os.listdir(world.non_code) == []


def test_a_folder_of_that_name_in_the_mail_root_counts_as_in_the_way(world):
    world.mailboxes([], skipped=["recipes-tools"])
    code, _out, err = world.run("recipes")
    assert code == 3
    assert "the mailbox recipes-tools already exists" in err


def test_a_template_with_an_unknown_placeholder_is_refused_with_exit_4_before_anything_is_written(world):
    with open(os.path.join(world.template, "code", "PLAN.md"), "w") as f:
        f.write("{{WHO}}\n")
    code, _out, err = world.run("recipes")
    assert code == 4
    assert err == "new-lobster: the template cannot be used: code/PLAN.md: unknown placeholder {{WHO}}\n"
    assert os.listdir(world.non_code) == [] and os.listdir(world.code) == []


def test_a_missing_template_is_refused_with_exit_4(world):
    code, _out, err = world.run("--template", os.path.join(world.home, "nowhere"), "recipes")
    assert code == 4
    assert "has no non-code/ folder" in err


def test_dry_run_writes_nothing_and_runs_only_the_duty_listing(world):
    code, out, err = world.run("--dry-run", "recipes")
    assert code == 0, err
    assert os.listdir(world.non_code) == [] and os.listdir(world.code) == []
    assert [c["prog"] for c in world.calls()] == ["lobster-mail"]
    assert "Dry run: nothing was made." in out
    assert os.path.join(world.non_code, "recipes") in out
    assert "git init -b main" in out and "lobster-mail init" in out


def made(world, name="recipes"):
    return os.path.join(world.non_code, name), os.path.join(world.code, name + "-tools")


def test_a_private_pair_is_made_with_both_folders_filled_in(world):
    code, _out, err = world.run("recipes")
    assert code == 0, err
    nc, tools = made(world)
    nc_files, tools_files = tree(nc), tree(tools)
    assert nc_files["CLAUDE.md"] == b"# recipes\n\nRule for recipes, sister recipes-tools.\n\n{{to fill: the purpose}}\n"
    assert nc_files["START-HERE.txt"] == b"Start recipes on 18 October 2026.\n"
    assert nc_files["lobster.conf"] == b"KIND=non-code\nMODEL=opus\nEFFORT=high\n"
    assert nc_files["inbox/README.md"] == b"Inbox of recipes.\n"
    assert tools_files["CLAUDE.md"] == b"# recipes-tools\nrecipes-tools is private.\n"
    assert tools_files["recipes-tools.conf.example"] == b"# ~/.recipes-tools.conf\n"
    assert tools_files["recipestools/__init__.py"] == b""
    assert "LICENSE" not in tools_files
    for empty in (os.path.join(nc, "reference"), os.path.join(nc, "_to_delete"),
                  os.path.join(tools, "tests", "tier1"), os.path.join(tools, "tests", "tier2")):
        assert os.path.isdir(empty)


def test_the_programs_run_in_order_in_the_right_folders(world):
    code, _out, err = world.run("--backlog", "recipes")
    assert code == 0, err
    nc, tools = made(world)
    lm = os.path.join(world.bin, "lobster-mail")
    got = [(c["prog"], c["args"], c["cwd"]) for c in world.calls()]
    nc_add = sorted(["CLAUDE.md", "START-HERE.txt", ".gitignore", "inbox/README.md", "lobster.conf"])
    tools_add = sorted(["CLAUDE.md", "START-HERE.txt", "PLAN.md", "pyproject.toml", "requirements-dev.txt",
                        "recipes-tools.conf.example", "inbox/README.md", "lobster.conf", "recipestools/__init__.py"])
    assert got == [
        ("lobster-mail", ["duty", "status", "--all", "--json", "--root", world.mail], os.getcwd()),
        ("git", ["init", "-b", "main"], nc),
        ("git", ["config", "user.name", "Claude"], nc),
        ("git", ["config", "user.email", "claude@douglassquirrel.com"], nc),
        ("git", ["init", "-b", "main"], tools),
        ("git", ["config", "user.name", "Claude"], tools),
        ("git", ["config", "user.email", "claude@douglassquirrel.com"], tools),
        ("backlog", ["init", "recipes", "--defaults", "--no-git", "--integration-mode", "none",
                     "--task-prefix", "re", "--zero-padded-ids", "3"], nc),
        ("backlog", ["init", "recipes-tools", "--defaults", "--no-git", "--integration-mode", "none",
                     "--task-prefix", "re", "--zero-padded-ids", "3"], tools),
        ("lobster-mail", ["init", "--root", world.mail, "recipes"], os.getcwd()),
        ("lobster-mail", ["init", "--root", world.mail, "recipes-tools"], os.getcwd()),
        ("git", ["add", "--"] + nc_add + ["backlog"], nc),
        ("git", ["commit", "-q", "-m", "Start recipes from bernstein's lobster-project template"], nc),
        ("git", ["add", "--"] + tools_add + ["backlog"], tools),
        ("git", ["commit", "-q", "-m", "Start recipes-tools from the lobster-project template"], tools),
        ("python3", ["-m", "venv", ".venv"], tools),
        ("pip", ["install", "-q", "-r", "requirements-dev.txt"], tools),
    ]
    assert lm == os.path.join(world.bin, "lobster-mail")


def test_the_report_names_both_folders_and_gives_the_github_steps(world):
    _code, out, _err = world.run("recipes")
    nc, tools = made(world)
    assert f"Made recipes: {nc}" in out
    assert f"Made recipes-tools: {tools}" in out
    assert f"Mailboxes recipes and recipes-tools in {world.mail}" in out
    assert "git@github.com:douglassquirrel/recipes.git" in out
    assert "git@github.com:douglassquirrel/recipes-tools.git" in out
    assert f"git -C '{nc}' push -u origin main" in out
    assert "(private)" in out


def test_a_public_tools_project_gets_the_outer_folder_with_the_checkout_inside(world):
    code, out, err = world.run("--public", "--backlog", "recipes")
    assert code == 0, err
    outer = os.path.join(world.code, "recipes-tools-code")
    checkout = os.path.join(outer, "recipes-tools")
    outer_files, checkout_files = tree(outer), tree(checkout)
    assert {"CLAUDE.md", "START-HERE.txt", "PLAN.md", "inbox/README.md", "lobster.conf"} <= set(outer_files)
    assert outer_files["CLAUDE.md"] == b"# recipes-tools\nrecipes-tools is public.\n"
    assert checkout_files["LICENSE"] == b"MIT 2026\n"
    assert "recipes-tools/CLAUDE.md" not in outer_files and "CLAUDE.md" not in checkout_files
    inits = [c["cwd"] for c in world.calls() if c["prog"] == "git" and c["args"][:1] == ["init"]]
    assert inits == [os.path.join(world.non_code, "recipes"), checkout, outer]      # the outer folder's own history, last
    backlogs = [c["cwd"] for c in world.calls() if c["prog"] == "backlog"]
    assert backlogs == [os.path.join(world.non_code, "recipes"), outer]
    adds = [c for c in world.calls() if c["prog"] == "git" and c["args"][:1] == ["add"]]
    assert adds[1]["cwd"] == checkout and "backlog" not in adds[1]["args"] and "LICENSE" in adds[1]["args"]
    assert "(public)" in out


def test_a_failing_program_stops_with_exit_5_saying_what_failed_and_what_was_made(world):
    world.fail("backlog")
    code, _out, err = world.run("--backlog", "recipes")
    assert code == 5
    nc, tools = made(world)
    assert err.startswith(f"new-lobster: backlog init recipes failed (exit 1) in {nc}\n")
    assert f"Already made, and left as it is: {nc}, {tools}" in err
    assert os.path.isfile(os.path.join(nc, "CLAUDE.md"))
    assert [c["prog"] for c in world.calls()][-1] == "backlog"


def test_the_template_is_byte_for_byte_unchanged_after_a_run(world):
    before = tree(world.template)
    world.run("recipes")
    assert tree(world.template) == before


def test_model_and_effort_come_from_the_settings_or_the_flags(world):
    world.write_conf("MODEL=sonnet\n")
    world.run("--effort", "max", "recipes")
    conf = tree(os.path.join(world.non_code, "recipes"))["lobster.conf"]
    assert conf == b"KIND=non-code\nMODEL=sonnet\nEFFORT=max\n"


def test_without_a_settings_file_the_defaults_are_used_and_a_missing_lobster_mail_is_a_plain_error(world):
    world.conf = None
    code, _out, err = world.run("recipes")
    assert code == 5
    assert err.startswith("new-lobster: lobster-mail duty status --all could not be run in ")
    assert "Traceback" not in err
    assert os.listdir(world.non_code) == []


def test_unexpected_output_from_the_mailbox_listing_is_a_plain_error(world):
    with open(os.path.join(world.bin, "duty.json"), "w") as f:
        f.write("not json")
    code, _out, err = world.run("recipes")
    assert code == 5
    assert err == "new-lobster: lobster-mail duty status --all --json did not print the expected JSON\n"


def test_a_template_without_a_common_file_is_refused_with_exit_4(world):
    os.remove(os.path.join(world.template, "common", "lobster.conf"))
    code, _out, err = world.run("recipes")
    assert code == 4
    assert err == "new-lobster: the template cannot be used: the template has no common/lobster.conf\n"


def test_the_command_file_runs_as_a_program(tmp_path):
    import subprocess
    import sys
    here = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    done = subprocess.run([sys.executable, os.path.join(here, "new-lobster"), "--help"],
                          capture_output=True, text=True, check=False,
                          env={"HOME": str(tmp_path), "PATH": "/usr/bin:/bin"})
    assert done.returncode == 0, done.stderr
    assert done.stdout.startswith("usage: new-lobster")


def test_paths_with_quotes_dollars_and_non_ascii_letters_are_data_never_code(world):
    odd = os.path.join(world.home, "it's $HOME \"code\" — ünïcode")
    os.makedirs(odd)
    code, out, err = world.run("--code-dir", odd, "recipes")
    assert code == 0, err
    tools = os.path.join(odd, "recipes-tools")
    assert os.path.isfile(os.path.join(tools, "CLAUDE.md"))
    assert "git -C '{}' push -u origin main".format(tools.replace("'", "'\"'\"'")) in out
    assert {c["cwd"] for c in world.calls() if c["prog"] == "git"} >= {tools}


def test_no_name_or_an_unknown_flag_is_refused_with_exit_2(world):
    assert world.run() == (2, "", ("new-lobster: the following arguments are required: name "
                                  "(new-lobster --help shows the form)\n"))
    code, _out, err = world.run("--colour", "recipes")
    assert code == 2 and err == "new-lobster: unrecognized arguments: --colour (new-lobster --help shows the form)\n"


def test_render_into_writes_both_halves_into_the_folder_and_nothing_else(world, tmp_path):
    out_dir = str(tmp_path / "rendered")
    code, out, err = world.run("--render-into", out_dir, "recipes")
    assert (code, err) == (0, "")
    files = tree(out_dir)
    assert files["non-code/START-HERE.txt"] == b"Start recipes on 18 October 2026.\n"
    assert files["code/CLAUDE.md"] == b"# recipes-tools\nrecipes-tools is private.\n"
    assert files["code/recipes-tools.conf.example"] == b"# ~/.recipes-tools.conf\n"
    assert sorted(files) == sorted(["non-code/CLAUDE.md", "non-code/START-HERE.txt", "non-code/.gitignore",
                                    "non-code/inbox/README.md", "non-code/lobster.conf", "code/CLAUDE.md",
                                    "code/START-HERE.txt", "code/PLAN.md", "code/pyproject.toml",
                                    "code/requirements-dev.txt", "code/recipes-tools.conf.example",
                                    "code/inbox/README.md", "code/lobster.conf"])
    assert world.calls() == [] and os.listdir(world.non_code) == [] and os.listdir(world.code) == []
    assert out == f"Rendered the template for recipes and recipes-tools into {out_dir}: 13 files. Nothing else was written.\n"


def test_render_into_refuses_a_folder_that_exists_and_leaves_it_as_it_was(world, tmp_path):
    out_dir = tmp_path / "rendered"
    out_dir.mkdir()
    (out_dir / "keep.txt").write_text("mine\n")
    code, out, err = world.run("--render-into", str(out_dir), "recipes")
    assert (code, out, err) == (3, "", f"new-lobster: {out_dir} already exists; nothing was written\n")
    assert tree(str(out_dir)) == {"keep.txt": b"mine\n"}


def test_render_into_takes_the_pairs_own_tools_name_and_folders(world, tmp_path):
    with open(os.path.join(world.template, "non-code", "paths.txt"), "w") as f:
        f.write("{{SISTER}} at {{TOOLS_PATH}}; {{NAME}} at {{NONCODE_PATH}}\n")
    out_dir = str(tmp_path / "rendered")
    nc = os.path.join(world.home, "projects", "non-code", "videos", "training-video")
    tools = os.path.join(world.home, "projects", "code", "videos", "video-tools-code", "video-tools")
    code, _out, err = world.run("--render-into", out_dir, "--tools", "video-tools", "--non-code-path", nc,
                                "--tools-path", tools, "--public", "training-video")
    assert (code, err) == (0, "")
    files = tree(out_dir)
    assert files["non-code/paths.txt"] == (b"video-tools at ~/projects/code/videos/video-tools-code/video-tools; "
                                           b"training-video at ~/projects/non-code/videos/training-video\n")
    assert files["code/CLAUDE.md"] == b"# video-tools\nvideo-tools is public.\n"
    assert "code/video-tools.conf.example" in files and "code/LICENSE" in files


def test_render_into_refuses_a_bad_tools_name_and_the_pair_flags_alone(world, tmp_path):
    out_dir = str(tmp_path / "rendered")
    code, _out, err = world.run("--render-into", out_dir, "--tools", "videos", "training-video")
    assert (code, err) == (2, "new-lobster: the tools name videos must end in -tools (new-lobster --help shows the form)\n")
    code, _out, err = world.run("--render-into", out_dir, "--tools", "Bad Name-tools", "training-video")
    assert code == 2 and err.startswith("new-lobster: the tools name Bad Name-tools cannot be used: ")
    for flag in ("--tools", "--non-code-path", "--tools-path"):
        code, _out, err = world.run(flag, "x-tools", "recipes")
        assert (code, err) == (2, f"new-lobster: {flag} needs --render-into (new-lobster --help shows the form)\n")
    assert not os.path.exists(out_dir) and world.calls() == []


def test_render_into_dry_run_lists_the_files_and_writes_nothing(world, tmp_path):
    out_dir = str(tmp_path / "rendered")
    code, out, err = world.run("--render-into", out_dir, "--dry-run", "recipes")
    assert (code, err) == (0, "")
    assert out.startswith(f"Would render the template for recipes and recipes-tools into {out_dir}: 13 files\n"
                          "  code/CLAUDE.md\n")
    assert "  non-code/START-HERE.txt\n" in out and out.endswith("Dry run: nothing was written.\n")
    assert not os.path.exists(out_dir) and world.calls() == []


def test_render_into_refuses_a_template_with_an_unknown_placeholder_and_writes_nothing(world, tmp_path):
    with open(os.path.join(world.template, "code", "PLAN.md"), "w") as f:
        f.write("{{NOT_A_PLACEHOLDER}}\n")
    out_dir = str(tmp_path / "rendered")
    code, out, err = world.run("--render-into", out_dir, "recipes")
    assert code == 4 and out == "" and err.startswith("new-lobster: the template cannot be used: ")
    assert not os.path.exists(out_dir)


def test_render_into_a_claw_renders_the_code_half_only(world, tmp_path):
    with open(os.path.join(world.template, "common", "lobster.conf"), "a") as f:
        f.write("SISTER={{SISTER}}\nCLAWS={{CLAWS}}\n")
    out_dir = str(tmp_path / "rendered")
    code, out, err = world.run("--render-into", out_dir, "--claw", "--public", "word-tools")
    assert (code, err) == (0, "")
    files = tree(out_dir)
    assert all(rel.startswith("code/") for rel in files), sorted(files)
    assert files["code/CLAUDE.md"] == b"# word-tools\nword-tools is public.\n"
    assert files["code/lobster.conf"] == b"KIND=code\nMODEL=opus\nEFFORT=high\nSISTER=\nCLAWS=\n"
    assert files["code/word-tools.conf.example"] == b"# ~/.word-tools.conf\n" and "code/LICENSE" in files
    assert out == f"Rendered the template for the claw word-tools into {out_dir}: 9 files. Nothing else was written.\n"
    assert world.calls() == []


def test_render_into_passes_the_further_claws_to_the_template(world, tmp_path):
    with open(os.path.join(world.template, "non-code", "claws.txt"), "w") as f:
        f.write("{{CLAWS}}; {{CLAW_NAMES}}; {{SISTER}}\n")
    out_dir = str(tmp_path / "rendered")
    code, _out, err = world.run("--render-into", out_dir, "--tools", "book-tools", "--claws",
                                "word-tools google-docs-tools", "beyond-ai")
    assert (code, err) == (0, "")
    assert tree(out_dir)["non-code/claws.txt"] == (
        b"word-tools google-docs-tools; book-tools, word-tools and google-docs-tools; book-tools\n")


def test_a_claw_is_made_on_its_own_with_one_mailbox_and_one_repository(world):
    code, out, err = world.run("--claw", "--public", "--backlog", "word-tools")
    assert code == 0, err
    outer = os.path.join(world.code, "word-tools-code")
    checkout = os.path.join(outer, "word-tools")
    assert os.listdir(world.non_code) == [] and os.listdir(world.code) == ["word-tools-code"]
    outer_files, checkout_files = tree(outer), tree(checkout)
    assert outer_files["CLAUDE.md"] == b"# word-tools\nword-tools is public.\n"
    assert outer_files["lobster.conf"] == b"KIND=code\nMODEL=opus\nEFFORT=high\n"
    assert checkout_files["LICENSE"] == b"MIT 2026\n" and checkout_files["wordtools/__init__.py"] == b""
    assert os.path.isdir(os.path.join(checkout, "tests", "tier2"))
    got = [(c["prog"], c["args"][:2], c["cwd"]) for c in world.calls()]
    assert got == [
        ("lobster-mail", ["duty", "status"], os.getcwd()),
        ("git", ["init", "-b"], checkout),
        ("git", ["config", "user.name"], checkout),
        ("git", ["config", "user.email"], checkout),
        ("backlog", ["init", "word-tools"], outer),
        ("lobster-mail", ["init", "--root"], os.getcwd()),
        ("git", ["add", "--"], checkout),
        ("git", ["commit", "-q"], checkout),
        ("python3", ["-m", "venv"], checkout),
        ("pip", ["install", "-q"], checkout),
        ("git", ["init", "-b"], outer),
        ("git", ["config", "user.name"], outer),
        ("git", ["config", "user.email"], outer),
        ("git", ["add", "-A"], outer),
        ("git", ["commit", "-q"], outer),
    ]
    backlog = next(c["args"] for c in world.calls() if c["prog"] == "backlog")
    assert backlog[-4:] == ["--task-prefix", "wo", "--zero-padded-ids", "3"]
    assert f"A local history, with no remote, was started in {outer} for the files beside the checkout.\n" in out
    commit = next(c["args"] for c in world.calls() if c["prog"] == "git" and c["args"][:1] == ["commit"])
    assert commit[-1] == "Start the claw word-tools from the lobster-project template"
    assert f"Made the claw word-tools: {outer}\n" in out and f"Mailbox word-tools in {world.mail}\n" in out
    assert "Create one repository on github.com, empty:\n  douglassquirrel/word-tools (public)\n" in out
    assert f"git -C '{checkout}' push -u origin main" in out and "recipes" not in out
    assert out.endswith("Its first session asks you which lobster projects will use it, and for its purpose.\n")


def test_a_claw_dry_run_and_its_refusals_name_only_the_claw(world):
    code, out, err = world.run("--claw", "--dry-run", "word-tools")
    assert (code, err) == (0, "")
    assert out == (f"Make the claw word-tools: {os.path.join(world.code, 'word-tools')}\n"
                   f"Then: git init -b main; lobster-mail init word-tools in {world.mail}; a first commit; "
                   "the .venv.\nDry run: nothing was made.\n")
    assert os.listdir(world.code) == [] and [c["prog"] for c in world.calls()] == ["lobster-mail"]
    world.mailboxes(["word-tools"])
    code, _out, err = world.run("--claw", "word-tools")
    assert (code, err) == (3, f"new-lobster: the mailbox word-tools already exists in {world.mail}; nothing was made\n")
    world.mailboxes(["word"])
    code, _out, err = world.run("--claw", "word-tools")
    assert code == 0, err


def test_a_global_file_of_a_public_tools_project_goes_beside_the_checkout_and_is_never_committed_in_it(world):
    write_tree(world.template, {"common/global-files": "RULES.md\n", "code/RULES.md": "Rules for {{TOOLS}}.\n",
                                "non-code/RULES.md": "Rules for {{NAME}}.\n"})
    code, _out, err = world.run("--public", "recipes")
    assert code == 0, err
    outer = os.path.join(world.code, "recipes-tools-code")
    assert tree(outer)["RULES.md"] == b"Rules for recipes-tools.\n"
    assert "RULES.md" not in tree(os.path.join(outer, "recipes-tools"))
    adds = [c for c in world.calls() if c["prog"] == "git" and c["args"][:1] == ["add"]]
    assert "RULES.md" not in adds[1]["args"]
    assert tree(os.path.join(world.non_code, "recipes"))["RULES.md"] == b"Rules for recipes.\n"


def test_a_list_of_global_files_that_names_a_path_outside_a_project_is_exit_4_and_nothing_is_made(world):
    write_tree(world.template, {"common/global-files": "../CLAUDE.md\n"})
    for argv in (("--public", "recipes"), ("--public", "--claw", "knives"), ("--dry-run", "recipes")):
        code, out, err = world.run(*argv)
        assert (code, out) == (4, "")
        assert err == ("new-lobster: the template cannot be used: common/global-files: ../CLAUDE.md is not a "
                       "path inside a project\n")
    assert os.listdir(world.non_code) == [] and os.listdir(world.code) == []


FEELER = {
    "common/global-files": "RULES.md\nSTART-HERE.txt\n",
    "feeler/CLAUDE.md": "# {{NAME}}\n\n{{to fill: what this is for}}\n\n{{FEELER_CLAWS}}\n",
    "feeler/RULES.md": "Rules for the feeler {{NAME}}.\n",
    "feeler/START-HERE.txt": "Start {{NAME}}.\n",
    "feeler/DIARY.md": "# Diary of {{NAME}}\n",
    "feeler/.gitignore": "_to_delete/\n",
}


def test_a_feeler_is_one_folder_with_its_files_a_repository_and_a_relaxed_mailbox_and_nothing_else(world):
    write_tree(world.template, FEELER)
    code, out, err = world.run("--feeler", "--claws", "knives word-tools", "agents")
    assert code == 0, err
    folder = os.path.join(world.non_code, "agents")
    assert tree(folder) == {
        "CLAUDE.md": b"# agents\n\n{{to fill: what this is for}}\n\nIt uses the claws `knives` and `word-tools`: tools "
                     b"projects of Squirrel's, connected to its session by `conduct start`.\n",
        "RULES.md": b"Rules for the feeler agents.\n", "START-HERE.txt": b"Start agents.\n",
        "DIARY.md": b"# Diary of agents\n", ".gitignore": b"_to_delete/\n",
        "lobster.conf": b"KIND=feeler\nMODEL=opus\nEFFORT=high\n",
    }
    assert os.listdir(world.code) == [] and os.listdir(world.non_code) == ["agents"]
    calls = [(c["prog"], c["args"][:5], c["cwd"]) for c in world.calls() if c["args"][:2] != ["duty", "status"]]
    assert calls == [
        ("git", ["init", "-b", "main"], folder),
        ("git", ["config", "user.name", "Claude"], folder),
        ("git", ["config", "user.email", "claude@douglassquirrel.com"], folder),
        ("lobster-mail", ["init", "--root", world.mail, "agents"], calls[3][2]),
        ("lobster-mail", ["pace", "--as", "agents", "relaxed", "--root"], calls[4][2]),
        ("git", ["add", "--", ".gitignore", "CLAUDE.md", "DIARY.md"], folder),
        ("git", ["commit", "-q", "-m", "Start the feeler agents from bernstein's lobster-project template"], folder),
    ]
    assert out == (f"Made the feeler agents: {folder}\n"
                   f"Mailbox agents in {world.mail}, at the relaxed pace\n\n"
                   "Start it with: conduct start agents\n"
                   "Its first session asks you what it is for.\n")


def test_a_feeler_dry_run_says_what_would_be_made_and_makes_and_runs_nothing(world):
    write_tree(world.template, FEELER)
    code, out, err = world.run("--feeler", "--dry-run", "agents")
    assert (code, err) == (0, "")
    assert out == (f"Make the feeler agents: {os.path.join(world.non_code, 'agents')}\n"
                   f"Then: git init -b main; lobster-mail init agents in {world.mail}, pace relaxed; a first commit.\n"
                   "Dry run: nothing was made.\n")
    assert os.listdir(world.non_code) == []
    assert [c["args"][:2] for c in world.calls()] == [["duty", "status"]]


@pytest.mark.parametrize("argv, why", [
    (("--feeler", "--claw", "agents"), "--feeler cannot be used with --claw: a feeler is not a tools project"),
    (("--feeler", "--public", "agents"), "--feeler cannot be used with --public: a feeler has no tools project to publish"),
    (("--feeler", "--tools", "x-tools", "--render-into", "/tmp/x", "agents"),
     "--tools cannot be used with --feeler, which has no home claw"),
    (("--feeler", "agents-tools"), "the feeler name agents-tools cannot be used: "),
    (("--feeler", "--claws", "Bad_Name", "agents"), "the claw name Bad_Name cannot be used: "),
])
def test_a_feeler_refuses_flags_and_names_that_belong_to_a_tools_project(world, argv, why):
    write_tree(world.template, FEELER)
    code, out, err = world.run(*argv)
    assert (code, out) == (2, "") and err.startswith("new-lobster: " + why), err
    assert os.listdir(world.non_code) == []


def test_a_feeler_is_refused_when_its_folder_or_its_mailbox_exists_and_nothing_is_touched(world):
    write_tree(world.template, FEELER)
    os.makedirs(os.path.join(world.non_code, "agents"))
    code, _out, err = world.run("--feeler", "agents")
    assert code == 3 and "already exists" in err
    os.rmdir(os.path.join(world.non_code, "agents"))
    world.mailboxes(["agents"])
    code, _out, err = world.run("--feeler", "agents")
    assert code == 3 and err == f"new-lobster: the mailbox agents already exists in {world.mail}; nothing was made\n"
    assert os.listdir(world.non_code) == []


def test_a_feeler_can_be_rendered_into_a_new_folder_for_an_existing_one_off_folder(world, tmp_path):
    write_tree(world.template, FEELER)
    into = str(tmp_path / "render")
    code, out, err = world.run("--feeler", "--render-into", into, "--non-code-path", "/elsewhere/agents", "agents")
    assert code == 0, err
    assert sorted(tree(into)) == ["feeler/.gitignore", "feeler/CLAUDE.md", "feeler/DIARY.md", "feeler/RULES.md",
                                  "feeler/START-HERE.txt", "feeler/lobster.conf"]
    assert out == f"Rendered the template for the feeler agents into {into}: 6 files. Nothing else was written.\n"
    assert os.listdir(world.non_code) == [] and [c["prog"] for c in world.calls()] == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_dry_run_of_a_feeler_s_rendering_lists_the_files_and_writes_nothing(world, tmp_path):
    write_tree(world.template, FEELER)
    into = str(tmp_path / "render")
    code, out, err = world.run("--feeler", "--render-into", into, "--dry-run", "agents")
    assert (code, err) == (0, "") and not os.path.exists(into) and world.calls() == []
    assert out == (f"Would render the template for the feeler agents into {into}: 6 files\n  feeler/.gitignore\n  feeler/CLAUDE.md\n  feeler/DIARY.md\n"
                   "  feeler/RULES.md\n  feeler/START-HERE.txt\n  feeler/lobster.conf\nDry run: nothing was written.\n")


def test_a_public_tools_project_gets_a_local_history_for_its_outer_folder_last_of_all(world):
    from bernstein import localhistory
    code, out, err = world.run("--public", "recipes")
    assert code == 0, err
    outer = os.path.join(world.code, "recipes-tools-code")
    calls = [(c["prog"], c["args"], c["cwd"]) for c in world.calls()]
    assert calls[-5:] == [
        ("git", ["init", "-b", "main"], outer),
        ("git", ["config", "user.name", "Claude"], outer),
        ("git", ["config", "user.email", "claude@douglassquirrel.com"], outer),
        ("git", ["add", "-A"], outer),
        ("git", ["commit", "-q", "-m", "Start of this folder's local history (no remote)"], outer),
    ]
    with open(os.path.join(outer, ".git", "info", "exclude"), encoding="utf-8") as f:
        assert f.read() == "\n".join(localhistory.exclude_lines(["recipes-tools"])) + "\n"
    assert f"A local history, with no remote, was started in {outer} for the files beside the checkout.\n" in out
    assert not [c for c in world.calls() if c["prog"] == "git" and c["args"][0] in ("remote", "push")]


def test_a_private_pair_and_a_private_claw_get_no_outer_history(world):
    code, pair_out, _ = world.run("recipes")
    assert code == 0 and "local history" not in pair_out
    code, out, _ = world.run("--claw", "knives")
    assert code == 0
    assert not [c for c in world.calls() if c["prog"] == "git" and c["args"] == ["add", "-A"]]
    assert "local history" not in out
    assert not os.path.exists(os.path.join(world.code, "recipes-tools", ".git", "info", "exclude"))


def test_a_dry_run_says_a_public_tools_project_would_get_its_outer_history_and_a_private_one_would_not(world):
    outer = os.path.join(world.code, "recipes-tools-code")
    line = f"And: a local history, with no remote, in {outer} for the files beside the checkout.\n"
    assert line in world.run("--dry-run", "--public", "recipes")[1]
    claw = os.path.join(world.code, "knives-code")
    assert (f"And: a local history, with no remote, in {claw} for the files beside the checkout.\n"
            in world.run("--dry-run", "--claw", "--public", "knives")[1])
    for argv in (("--dry-run", "recipes"), ("--dry-run", "--claw", "knives")):
        assert "local history" not in world.run(*argv)[1]
    assert os.listdir(world.code) == []
