"""new-lobster --github-only and --github: a project's GitHub repository made, connected and pushed once
(PLAN.md, "A project's GitHub repository"; Settled 197). GitHub is the curl stub, git the git stub: no network."""

import datetime
import io
import os

from conftest import write_tree

from bernstein import newlobster

TOKEN = "tok-en-1"
SHA = "0123456789abcdef0123456789abcdef01234567"


def run(world, *argv, token=TOKEN):
    """new-lobster's main, with GITHUB_TOKEN in its environment as secrets run would put it (None: not there)."""
    out, err = io.StringIO(), io.StringIO()
    env = {"PATH": world.bin + os.pathsep + "/usr/bin:/bin", "HOME": world.home, "BERNSTEIN_CONF": world.conf}
    _ = world.template                       # laid down for a command started without the World's own help
    if token is not None:
        env["GITHUB_TOKEN"] = token
    code = newlobster.main(list(argv), env=env, today=datetime.date(2026, 10, 18), out=out, err=err)
    return code, out.getvalue(), err.getvalue()


def test_github_only_without_a_token_is_refused_with_exit_2_before_anything_is_run(world):
    code, out, err = run(world, "--github-only", "recipes-tools", token=None)
    assert code == 2
    assert err == ("new-lobster: GITHUB_TOKEN is not set: run new-lobster through lobster-tools' secrets, as "
                   "secrets run github --need GITHUB_TOKEN -- new-lobster --github-only recipes-tools\n")
    assert out == "" and world.calls() == []

CURL = ["--silent", "--show-error", "--max-time", "60", "--write-out", "\\n%{http_code}"]
CONFIG = ('header = "Authorization: Bearer tok-en-1"\nheader = "Accept: application/vnd.github+json"\n'
          'header = "X-GitHub-Api-Version: 2022-11-28"\n')


def claw(world, name="recipes-tools", public=False, rules=None, remote="", branches="main\n"):
    """A lone claw made earlier by new-lobster, as its rules and the git stub show it: (folder, checkout)."""
    folder = world.project(name, "code", public=public, sister="")
    checkout = os.path.join(folder, name) if public else folder
    said = (f"The repository is **public**\n(`git@github.com:douglassquirrel/{name}.git`, once Squirrel has made it"
            if public else
            f"This folder is the repository (`git@github.com:douglassquirrel/{name}.git`, private, once\nSquirrel has")
    write_tree(folder, {"LOBSTER-RULES.md": "# The rules\n\n" + (said if rules is None else rules) + "\n"})
    world.repo(checkout, remote=remote)
    write_tree(checkout, {".git/stub-for-each-ref": branches, ".git/stub-rev-parse": SHA + "\n",
                          ".git/stub-ls-remote": f"{SHA}\trefs/heads/main\n"})
    return folder, checkout


def account(world, login="douglassquirrel"):
    world.github("GET", "user", 200, {"login": login, "id": 7})


def asked(world):
    """Each program run, with its arguments."""
    return [[c["prog"]] + c["args"] for c in world.calls()]


def test_a_dry_run_reads_github_and_git_and_says_what_it_would_make(world):
    _folder, checkout = claw(world)
    account(world)
    code, out, err = run(world, "--github-only", "recipes-tools", "--dry-run")
    assert (code, err) == (0, "")
    assert out == ("Would make douglassquirrel/recipes-tools on GitHub, private: the name is free\n"
                   f"  then in {checkout}: git remote add origin git@github.com:douglassquirrel/recipes-tools.git\n"
                   "  and: git push -u origin main, then check that main is level with GitHub\n"
                   "Dry run: nothing was made.\n")
    assert asked(world) == [
        ["git", "remote"],
        ["git", "for-each-ref", "--format=%(refname:short)", "refs/heads"],
        ["curl"] + CURL + ["https://api.github.com/user", "--config", "-"],
        ["curl"] + CURL + ["https://api.github.com/repos/douglassquirrel/recipes-tools", "--config", "-"],
    ]
    assert [c["cwd"] for c in world.calls()[:2]] == [os.path.realpath(checkout)] * 2
    assert [c.get("stdin") for c in world.calls()[2:]] == [CONFIG, CONFIG]


def created(world, name="recipes-tools", private=True, full_name=None):
    world.github("POST", f"user/repos/{name}", 201,
                 {"full_name": full_name or f"douglassquirrel/{name}", "private": private, "id": 9})


def test_a_real_run_makes_the_repository_adds_origin_pushes_main_and_checks_it_is_level(world):
    _folder, checkout = claw(world)
    account(world)
    created(world)
    code, out, err = run(world, "--github-only", "recipes-tools")
    assert (code, err) == (0, "")
    assert out == ("Made douglassquirrel/recipes-tools on GitHub, private\n"
                   f"  {checkout}: origin is git@github.com:douglassquirrel/recipes-tools.git; main pushed, level "
                   "with GitHub at 0123456\n")
    assert asked(world)[4:] == [
        ["curl"] + CURL + ["--request", "POST", "https://api.github.com/user/repos", "--config", "-"],
        ["git", "remote", "add", "origin", "git@github.com:douglassquirrel/recipes-tools.git"],
        ["git", "push", "-u", "origin", "main"],
        ["git", "rev-parse", "main"],
        ["git", "ls-remote", "origin", "refs/heads/main"],
    ]
    assert world.calls()[4]["stdin"] == (
        CONFIG + 'header = "Content-Type: application/json"\n'
        'data-binary = "{\\"name\\": \\"recipes-tools\\", \\"private\\": true, \\"auto_init\\": false}"\n')
    assert {c["cwd"] for c in world.calls() if c["prog"] == "git"} == {os.path.realpath(checkout)}


def test_a_push_that_does_not_leave_main_level_is_exit_5_naming_what_was_made(world):
    _folder, checkout = claw(world)
    write_tree(checkout, {".git/stub-ls-remote": "fedcba9876543210fedcba9876543210fedcba98\trefs/heads/main\n"})
    account(world)
    created(world)
    code, out, err = run(world, "--github-only", "recipes-tools")
    assert code == 5
    assert out == "Made douglassquirrel/recipes-tools on GitHub, private\n"
    assert err == (f"new-lobster: main in {checkout} is at 0123456 but GitHub's is at fedcba9: look at the push "
                   "before anything else\nAlready made, and left as it is: douglassquirrel/recipes-tools on GitHub, "
                   f"origin in {checkout}\n")


def test_a_repository_github_made_otherwise_than_asked_is_exit_5_and_nothing_is_connected(world):
    claw(world)
    account(world)
    created(world, private=False)
    code, _out, err = run(world, "--github-only", "recipes-tools")
    assert code == 5
    assert err == ("new-lobster: GitHub made douglassquirrel/recipes-tools public, not douglassquirrel/recipes-tools "
                   "private: look at it on github.com before anything else\nAlready made, and left as it is: "
                   "douglassquirrel/recipes-tools on GitHub\n")
    assert [c for c in asked(world) if c[:2] == ["git", "push"] or c[1:3] == ["remote", "add"]] == []


def made_nothing(world):
    """Nothing was asked of GitHub but reads, and nothing was added or pushed in git."""
    return [c for c in asked(world) if "POST" in c or c[1:3] == ["remote", "add"] or c[1:2] == ["push"]] == []


def test_a_folder_that_already_has_an_origin_is_refused_with_exit_3_before_github_is_asked(world):
    _folder, checkout = claw(world, remote="origin")
    code, out, err = run(world, "--github-only", "recipes-tools")
    assert (code, out) == (3, "")
    assert err == (f"new-lobster: {checkout} already has a remote called origin, so its repository is not new: "
                   "nothing was made\n")
    assert [c[0] for c in asked(world)] == ["git"]


def test_a_folder_with_no_commit_on_main_is_refused_with_exit_3(world):
    _folder, checkout = claw(world, branches="")
    code, _out, err = run(world, "--github-only", "recipes-tools")
    assert code == 3
    assert err == (f"new-lobster: {checkout} has no main branch with a commit, so there is nothing to push: nothing "
                   "was made\n")
    assert [c[0] for c in asked(world)] == ["git", "git"]


def test_a_folder_with_another_branch_is_refused_with_exit_3(world):
    _folder, checkout = claw(world, branches="draft\nmain\nwip\n")
    code, _out, err = run(world, "--github-only", "recipes-tools")
    assert code == 3
    assert err == (f"new-lobster: {checkout} has branches besides main (draft, wip), and only main is pushed: take "
                   "them out or merge them first. Nothing was made\n")
    assert made_nothing(world)


def test_a_folder_that_is_not_a_git_repository_is_refused_with_exit_2(world):
    folder = world.project("recipes-tools", "code", sister="")
    write_tree(folder, {"LOBSTER-RULES.md": "This folder is the repository "
                                            "(`git@github.com:douglassquirrel/recipes-tools.git`, private, once\n"})
    code, _out, err = run(world, "--github-only", "recipes-tools")
    assert code == 2
    assert err == f"new-lobster: {folder} is not a git repository. Nothing was made\n"
    assert world.calls() == []


def test_a_repository_already_on_github_is_refused_with_exit_3_and_never_pushed_into(world):
    claw(world)
    account(world)
    world.github("GET", "repos/douglassquirrel/recipes-tools", 200, {"full_name": "douglassquirrel/recipes-tools"})
    created(world)
    code, out, err = run(world, "--github-only", "recipes-tools")
    assert (code, out) == (3, "")
    assert err == ("new-lobster: douglassquirrel/recipes-tools is on GitHub already, and new-lobster never adopts or "
                   "pushes into one that is there: nothing was made\n")
    assert made_nothing(world)


def test_a_token_of_another_account_is_refused_with_exit_2(world):
    claw(world)
    account(world, login="someone-else")
    created(world)
    code, _out, err = run(world, "--github-only", "recipes-tools")
    assert code == 2
    assert err == ("new-lobster: GITHUB_TOKEN is someone-else's, not douglassquirrel's, so a repository made with it "
                   "would be made there: set the right one with secrets set github GITHUB_TOKEN. Nothing was made\n")
    assert made_nothing(world)


def test_a_token_github_refuses_is_exit_2_saying_it_may_have_expired(world):
    claw(world)
    world.github("GET", "user", 401, {"message": "Bad credentials"})
    code, _out, err = run(world, "--github-only", "recipes-tools")
    assert code == 2
    assert err == ("new-lobster: GitHub refused GITHUB_TOKEN (401: Bad credentials): it may have expired or been "
                   "revoked. Make a new one on github.com and store it with secrets set github GITHUB_TOKEN. Nothing "
                   "was made\n")
    assert made_nothing(world)


def test_an_unexpected_answer_about_the_name_is_exit_5(world):
    claw(world)
    account(world)
    world.github("GET", "repos/douglassquirrel/recipes-tools", 500, "")
    code, _out, err = run(world, "--github-only", "recipes-tools")
    assert code == 5
    assert err == ("new-lobster: GitHub would not say whether douglassquirrel/recipes-tools is free (500). Nothing "
                   "was made\n")
    assert made_nothing(world)


def test_a_create_github_refuses_is_exit_5_with_githubs_words_and_nothing_connected(world):
    claw(world)
    account(world)
    world.github("POST", "user/repos/recipes-tools", 422, {"message": "Repository creation failed."})
    code, out, err = run(world, "--github-only", "recipes-tools")
    assert (code, out) == (5, "")
    assert err == ("new-lobster: GitHub did not make douglassquirrel/recipes-tools (422: Repository creation "
                   "failed.)\n")
    assert [c for c in asked(world) if c[1:3] == ["remote", "add"] or c[1:2] == ["push"]] == []


def test_curl_failing_is_exit_5_with_its_words(world):
    claw(world)
    world.fail("curl::6")
    code, _out, err = run(world, "--github-only", "recipes-tools")
    assert code == 5
    assert err == "new-lobster: curl could not reach GitHub (exit 6): curl: stub failure\n"


def test_curl_printing_no_status_is_exit_5(world):
    claw(world)
    world.github("GET", "user", "", '{"login": "douglassquirrel"}')
    code, _out, err = run(world, "--github-only", "recipes-tools")
    assert code == 5
    assert err == "new-lobster: curl printed no status for GET https://api.github.com/user\n"


def test_a_push_that_fails_after_the_repository_is_made_is_exit_5_naming_what_was_made(world):
    _folder, checkout = claw(world)
    account(world)
    created(world)
    world.fail("git:push:128")
    code, _out, err = run(world, "--github-only", "recipes-tools")
    assert code == 5
    assert err == (f"new-lobster: git push -u origin main failed (exit 128) in {checkout}\n  git: stub failure\n"
                   "Already made, and left as it is: douglassquirrel/recipes-tools on GitHub, "
                   f"origin in {checkout}\n")


def pair(world, name="recipes", public=False):
    """A non-code project and its home claw made earlier: (the non-code folder, the claw's checkout)."""
    folder = world.project(name, "non-code")
    world.repo(folder, remote="")
    write_tree(folder, {".git/stub-for-each-ref": "main\n", ".git/stub-rev-parse": SHA + "\n",
                        ".git/stub-ls-remote": f"{SHA}\trefs/heads/main\n"})
    _tools, checkout = claw(world, name + "-tools", public=public)
    with open(os.path.join(os.path.dirname(checkout) if public else checkout, "lobster.conf"), "w") as f:
        f.write(f"KIND=code\nSELF={name}-tools\nSISTER={name}\nMODEL=opus\nEFFORT=high\n")
    return folder, checkout


def test_a_public_claw_gets_a_public_repository_from_its_checkout(world):
    _folder, checkout = claw(world, public=True)
    account(world)
    created(world, private=False)
    code, out, err = run(world, "--github-only", "recipes-tools")
    assert (code, err) == (0, "")
    assert out.startswith("Made douglassquirrel/recipes-tools on GitHub, public\n"
                          f"  {checkout}: origin is git@github.com:douglassquirrel/recipes-tools.git;")
    assert '\\"private\\": false' in world.calls()[4]["stdin"]


def test_a_non_code_projects_name_gives_its_own_private_repository_and_its_home_claws(world):
    folder, checkout = pair(world, public=True)
    account(world)
    created(world, "recipes")
    created(world, "recipes-tools", private=False)
    code, out, err = run(world, "--github-only", "recipes")
    assert (code, err) == (0, "")
    assert out == ("Made douglassquirrel/recipes on GitHub, private\n"
                   f"  {folder}: origin is git@github.com:douglassquirrel/recipes.git; main pushed, level with GitHub "
                   "at 0123456\n"
                   "Made douglassquirrel/recipes-tools on GitHub, public\n"
                   f"  {checkout}: origin is git@github.com:douglassquirrel/recipes-tools.git; main pushed, level "
                   "with GitHub at 0123456\n")
    reads = [c[-3] for c in asked(world) if c[0] == "curl" and "POST" not in c]
    assert reads == ["https://api.github.com/user", "https://api.github.com/repos/douglassquirrel/recipes",
                     "https://api.github.com/repos/douglassquirrel/recipes-tools"]


def test_a_pair_whose_claw_is_taken_on_github_makes_neither(world):
    pair(world)
    account(world)
    world.github("GET", "repos/douglassquirrel/recipes-tools", 200, {})
    created(world, "recipes")
    code, _out, err = run(world, "--github-only", "recipes")
    assert code == 3
    assert "douglassquirrel/recipes-tools is on GitHub already" in err
    assert made_nothing(world)


def test_a_pair_whose_claw_already_has_an_origin_makes_neither_and_asks_github_nothing(world):
    _folder, checkout = pair(world)
    write_tree(checkout, {".git/stub-remote": "origin\n"})
    code, _out, err = run(world, "--github-only", "recipes")
    assert code == 3
    assert err.startswith(f"new-lobster: {checkout} already has a remote called origin")
    assert [c[0] for c in asked(world)] == ["git", "git", "git"]


def test_a_name_that_is_no_project_is_refused_with_exit_2(world):
    code, _out, err = run(world, "--github-only", "soups-tools")
    assert code == 2
    assert err == f"new-lobster: no project soups-tools in {world.code} or a folder directly inside it. Nothing was made\n"
    assert world.calls() == []


def test_a_lobster_conf_naming_another_project_is_refused_with_exit_2(world):
    folder, _checkout = claw(world)
    with open(os.path.join(folder, "lobster.conf"), "w") as f:
        f.write("KIND=code\nSELF=soups-tools\nSISTER=\nMODEL=opus\nEFFORT=high\n")
    code, _out, err = run(world, "--github-only", "recipes-tools")
    assert code == 2
    assert err == (f"new-lobster: {folder}/lobster.conf says SELF=soups-tools, not recipes-tools: is it a project "
                   "new-lobster made? Nothing was made\n")
    assert world.calls() == []


def test_a_feeler_and_a_conductor_are_refused_with_exit_2(world):
    folder = os.path.join(world.non_code, "trial")
    write_tree(folder, {"lobster.conf": "KIND=feeler\nSELF=trial\nMODEL=opus\nEFFORT=high\n",
                        "START-HERE.txt": "Start.\n"})
    world.conductor("maestro")
    assert run(world, "--github-only", "trial")[::2] == (
        2, ("new-lobster: trial is a feeler: only a tools project or a non-code project and its home claw get a "
           "repository from new-lobster. Nothing was made\n"))
    assert run(world, "--github-only", "maestro")[0] == 2
    assert world.calls() == []


def test_rules_that_say_private_beside_a_public_checkout_are_refused_with_exit_2(world):
    folder, _checkout = claw(world, public=True,
                             rules="This folder is the repository (`git@github.com:douglassquirrel/recipes-tools.git`, "
                                   "private, once")
    code, _out, err = run(world, "--github-only", "recipes-tools")
    assert code == 2
    assert err == ("new-lobster: whether recipes-tools's repository is private or public is not clear from "
                   f"{folder}/LOBSTER-RULES.md and its folders: a public one's rules say \"The repository is "
                   "**public** (`git@github.com:douglassquirrel/recipes-tools.git`\" and its checkout is inside its "
                   "folder; a private one's say \"This folder is the repository "
                   "(`git@github.com:douglassquirrel/recipes-tools.git`, private\" and its folder is the checkout. "
                   "Nothing was made\n")
    assert world.calls() == []


def test_rules_that_say_neither_or_name_another_repository_are_refused_with_exit_2(world):
    claw(world, rules="The repository is **public** (`git@github.com:douglassquirrel/soups-tools.git`, once")
    assert run(world, "--github-only", "recipes-tools")[0] == 2
    os.remove(os.path.join(world.code, "recipes-tools", "LOBSTER-RULES.md"))
    assert run(world, "--github-only", "recipes-tools")[0] == 2
    assert world.calls() == []


def test_a_pair_whose_home_claw_has_no_lobster_conf_is_refused_with_exit_2(world):
    _folder, checkout = pair(world)
    os.remove(os.path.join(checkout, "lobster.conf"))
    code, _out, err = run(world, "--github-only", "recipes")
    assert code == 2
    assert err == f"new-lobster: {checkout} has no lobster.conf: is it a lobster project? Nothing was made\n"
    assert world.calls() == []


def test_the_token_is_handed_over_only_on_standard_input_and_never_shown(world):
    claw(world)
    account(world)
    created(world)
    world.fail("git:push")
    world.github("GET", "user", 200, {"login": "douglassquirrel"})
    token = 'a"b\\c$(x)é'
    code, out, err = run(world, "--github-only", "recipes-tools", token=token)
    assert code == 5
    assert token not in out + err
    for call in world.calls():
        assert not any(token in a for a in call["args"])
    assert world.calls()[2]["stdin"].startswith('header = "Authorization: Bearer a\\"b\\\\c$(x)é"\n')


def test_githubs_words_with_the_token_in_them_are_shown_without_it(world):
    claw(world)
    world.github("GET", "user", 401, {"message": f"no such token {TOKEN}"})
    code, _out, err = run(world, "--github-only", "recipes-tools")
    assert code == 2
    assert TOKEN not in err and "no such token [GITHUB_TOKEN]" in err


def test_a_token_with_a_line_break_is_refused_with_exit_2_before_anything_is_run(world):
    claw(world)
    code, out, err = run(world, "--github-only", "recipes-tools", token="tok\nX-Other: 1")
    assert (code, out) == (2, "")
    assert err == ("new-lobster: GITHUB_TOKEN holds a line break or another control character, which no GitHub token "
                   "has: set it again with secrets set github GITHUB_TOKEN\n")
    assert "X-Other" not in err and world.calls() == []


def test_github_only_refuses_the_flags_of_a_making_run_with_exit_2(world):
    claw(world)
    for flag in (["--public"], ["--backlog"], ["--claw"], ["--feeler"], ["--session", "code"], ["--model", "opus"],
                 ["--effort", "high"], ["--template", "/t"], ["--render-into", "/r"], ["--tools", "x-tools"],
                 ["--non-code-path", "/n"], ["--tools-path", "/p"], ["--claws", "a-tools"]):
        code, out, err = run(world, "--github-only", "recipes-tools", *flag)
        assert (code, out) == (2, "")
        assert err == (f"new-lobster: {flag[0]} cannot be used with --github-only, which only gives a project made "
                       "earlier its repository (new-lobster --help shows the form)\n")
    assert world.calls() == []


def test_a_making_dry_run_with_github_reads_the_names_and_says_what_it_would_make_there(world):
    account(world)
    code, out, err = run(world, "brine-tools", "--claw", "--public", "--github", "--dry-run")
    assert (code, err) == (0, "")
    checkout = os.path.join(world.code, "brine-tools-code", "brine-tools")
    assert out.endswith(
        "Would make douglassquirrel/brine-tools on GitHub, public: the name is free\n"
        f"  then in {checkout}: git remote add origin git@github.com:douglassquirrel/brine-tools.git\n"
        "  and: git push -u origin main, then check that main is level with GitHub\n"
        "Dry run: nothing was made.\n")
    assert out.count("Dry run: nothing was made.") == 1
    assert [c[0] for c in asked(world)] == ["lobster-mail", "curl", "curl"]
    assert not os.path.exists(os.path.join(world.code, "brine-tools-code"))


def test_a_making_run_with_github_makes_the_pair_then_both_repositories(world):
    account(world)
    created(world, "brine")
    created(world, "brine-tools")
    world.git_answers(rev_parse=SHA + "\n", ls_remote=f"{SHA}\trefs/heads/main\n")
    code, out, err = run(world, "brine", "--github")
    assert (code, err) == (0, "")
    nc, checkout = os.path.join(world.non_code, "brine"), os.path.join(world.code, "brine-tools")
    assert "GitHub is left to you" not in out
    assert out.endswith(
        "Made douglassquirrel/brine on GitHub, private\n"
        f"  {nc}: origin is git@github.com:douglassquirrel/brine.git; main pushed, level with GitHub at 0123456\n"
        "Made douglassquirrel/brine-tools on GitHub, private\n"
        f"  {checkout}: origin is git@github.com:douglassquirrel/brine-tools.git; main pushed, level with GitHub "
        "at 0123456\n"
        "\nEach project's first session asks you for its purpose and brief.\n")
    progs = [c[0] for c in asked(world)]
    assert progs[:4] == ["lobster-mail", "curl", "curl", "curl"] and progs.count("curl") == 5
    first_post = progs.index("curl", 4)
    assert "commit" in [c[1] for c in asked(world)[:first_post] if c[0] == "git"]


def test_a_making_run_with_github_whose_name_is_taken_makes_nothing_at_all(world):
    account(world)
    world.github("GET", "repos/douglassquirrel/brine-tools", 200, {})
    code, out, err = run(world, "brine-tools", "--claw", "--github")
    assert (code, out) == (3, "")
    assert "douglassquirrel/brine-tools is on GitHub already" in err
    assert os.listdir(world.code) == []
    assert [c[0] for c in asked(world)] == ["lobster-mail", "curl", "curl"]


def test_a_making_run_with_github_and_no_token_makes_nothing(world):
    code, _out, err = run(world, "brine", "--github", token=None)
    assert code == 2
    assert err == ("new-lobster: GITHUB_TOKEN is not set: run new-lobster through lobster-tools' secrets, as secrets "
                   "run github --need GITHUB_TOKEN -- new-lobster brine --github\n")
    assert world.calls() == [] and os.listdir(world.non_code) == []


def test_github_cannot_go_with_a_feeler_render_into_or_github_only(world):
    for argv, flag in ((["trial", "--feeler"], "--feeler"), (["brine", "--render-into", "/r"], "--render-into"),
                       (["brine-tools", "--github-only"], "--github-only")):
        code, _out, err = run(world, *argv, "--github")
        assert code == 2
        assert err == (f"new-lobster: --github cannot be used with {flag} (new-lobster --help shows the form)\n")
    assert world.calls() == []


def test_help_names_github_only_and_github(world):
    code, out, _err = run(world, "--help")
    assert code == 0
    said = " ".join(out.split())
    assert "--github-only" in said and "secrets run github --need GITHUB_TOKEN" in said
    assert "--github " in said and "push main once in each" in said


def test_the_command_file_runs_a_github_dry_run_as_a_program(world):
    import subprocess
    import sys
    claw(world)
    account(world)
    here = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    done = subprocess.run([sys.executable, os.path.join(here, "new-lobster"), "--github-only", "recipes-tools",
                           "--dry-run"], capture_output=True, text=True, check=False,
                          env={"HOME": world.home, "PATH": world.bin + os.pathsep + "/usr/bin:/bin",
                               "BERNSTEIN_CONF": world.conf, "GITHUB_TOKEN": TOKEN})
    assert (done.returncode, done.stderr) == (0, "")
    assert done.stdout.endswith("Dry run: nothing was made.\n") and TOKEN not in done.stdout
    assert [c[0] for c in asked(world)] == ["git", "git", "curl", "curl"]


def test_a_making_run_with_github_makes_a_claw_then_its_repository(world):
    account(world)
    created(world, "brine-tools")
    world.git_answers(rev_parse=SHA + "\n", ls_remote=f"{SHA}\trefs/heads/main\n")
    code, out, err = run(world, "brine-tools", "--claw", "--github")
    assert (code, err) == (0, "")
    checkout = os.path.join(world.code, "brine-tools")
    assert out.endswith(
        "Made douglassquirrel/brine-tools on GitHub, private\n"
        f"  {checkout}: origin is git@github.com:douglassquirrel/brine-tools.git; main pushed, level with GitHub "
        "at 0123456\n\nIts first session asks you which lobster projects will use it, and for its purpose.\n")
    assert "GitHub is left to you" not in out


def test_curl_that_cannot_be_run_is_exit_5(world):
    claw(world)
    os.remove(os.path.join(world.bin, "curl"))
    out, err = io.StringIO(), io.StringIO()
    env = {"PATH": world.bin, "HOME": world.home, "BERNSTEIN_CONF": world.conf, "GITHUB_TOKEN": TOKEN}
    code = newlobster.main(["--github-only", "recipes-tools"], env=env, today=datetime.date(2026, 10, 18), out=out,
                           err=err)
    assert code == 5
    assert err.getvalue() == "new-lobster: curl could not be run (No such file or directory)\n"


def test_an_answer_that_is_not_json_is_shown_by_its_status_alone(world):
    claw(world)
    world.github("GET", "user", 502, "<html>Bad gateway</html>")
    code, _out, err = run(world, "--github-only", "recipes-tools")
    assert code == 5
    assert err == ("new-lobster: GitHub would not say whose GITHUB_TOKEN is (502): check it with secrets check github. "
                   "Nothing was made\n")


def test_github_only_with_a_bad_name_is_refused_with_exit_2(world):
    code, _out, err = run(world, "--github-only", "Recipes")
    assert code == 2
    assert err == ("new-lobster: the name Recipes cannot be used: use only lower-case letters, digits and hyphens "
                   "(new-lobster --help shows the form)\n")
    assert world.calls() == []


def test_rules_that_say_public_where_the_folder_is_the_checkout_are_refused_with_exit_2(world):
    folder, _checkout = claw(world, rules="The repository is **public** "
                                          "(`git@github.com:douglassquirrel/recipes-tools.git`, once")
    code, _out, err = run(world, "--github-only", "recipes-tools")
    assert code == 2
    assert err.startswith(f"new-lobster: whether recipes-tools's repository is private or public is not clear from "
                          f"{folder}/LOBSTER-RULES.md and its folders")
    assert world.calls() == []
