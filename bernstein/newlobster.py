"""new-lobster: make a new lobster project, a non-code project and its tools project.

PLAN.md ("The command", "How it works") is the specification. Exit codes: 0 done (or a dry run),
2 bad arguments or settings, 3 something already in the way, 4 the template cannot be used,
5 a program it ran failed.
"""

import contextlib
import datetime
import io
import json
import os
import re
import shlex
import subprocess
import time
from types import SimpleNamespace

from bernstein import checktemplate, conduct, globalfiles, hook, lobsterconf
from bernstein.globalfiles import declared
from bernstein.render import TemplateRefused, render_half, values_for
from bernstein.settings import (
    SettingsRefused,
    options_for_new_lobster,
    parser_for_new_lobster,
    settings_of,
)

# Files of a public tools project that stay in the outer folder, beside the checkout.
OUTER_FILES = ("CLAUDE.md", "PLAN.md", "DIARY.md", "START-HERE.txt", "lobster.conf")
OUTER_FOLDERS = ("inbox/", ".claude/")


class Stop(Exception):
    """Stop the run with an exit code and a message for standard error."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


def run_program(argv, cwd, env, what, made):
    """Run one program; stop with exit 5 if it fails or cannot be run."""
    try:
        done = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, text=True, check=False)
    except OSError as why:
        raise Stop(5, f"{what} could not be run in {cwd} ({why.strerror}){already(made)}")
    if done.returncode != 0:
        detail = (done.stderr or done.stdout).strip()
        shown = "\n  " + detail if detail else ""
        raise Stop(5, f"{what} failed (exit {done.returncode}) in {cwd}{shown}{already(made)}")
    return done.stdout


def already(made):
    return "\nAlready made, and left as it is: {}".format(", ".join(made)) if made else ""


CTRL_C = 130            # the exit code of a run that a Ctrl-C ended, as a shell gives it


@contextlib.contextmanager
def cut_short(o):
    """A Ctrl-C, or a file of our own that cannot be written (a full disk), ends the run with what stands by then (o.made), as a program that fails does."""
    try:
        yield
    except (KeyboardInterrupt, OSError) as why:
        stands = already(getattr(o, "made", [])) or "; nothing was made"
        if isinstance(why, KeyboardInterrupt):
            raise Stop(CTRL_C, f"stopped by Ctrl-C{stands}")
        raise Stop(5, f"{why.filename or 'a file'} could not be written ({why.strerror}){stands}")


def in_the_way(o, env, folders, boxes):
    for folder in folders:
        if os.path.lexists(folder):
            raise Stop(3, f"{folder} already exists; nothing was made")
    listing = run_program([o.lobster_mail, "duty", "status", "--all", "--json", "--root", o.mail_root],
                          os.getcwd(), env, "lobster-mail duty status --all", [])
    try:
        found = json.loads(listing)
        names = {m["mailbox"] for m in found.get("mailboxes", [])} | set(found.get("skipped", []))
    except (ValueError, TypeError, KeyError, AttributeError):
        raise Stop(5, "lobster-mail duty status --all --json did not print the expected JSON")
    for box in boxes:
        if box in names:
            raise Stop(3, f"the mailbox {box} already exists in {o.mail_root}; nothing was made")


def global_names(o):
    """The template's global files, which belong beside a public checkout; a bad list stops the run."""
    try:
        return declared(o.template)
    except TemplateRefused as why:
        raise Stop(4, f"the template cannot be used: {why}")


def split_public(files, also=()):
    """For a public tools project: (outer folder's files, checkout's files). `also` names further
    files that belong beside the checkout: the template's global files."""
    outer, checkout = {}, {}
    for rel, text in files.items():
        if rel in OUTER_FILES or rel.startswith(OUTER_FOLDERS) or rel in also:
            outer[rel] = text
        else:
            checkout[rel] = text
    return outer, checkout


def write_files(folder, files):
    for rel, text in sorted(files.items()):
        path = os.path.join(folder, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "x", encoding="utf-8") as f:
            f.write(text)


def quote(path):
    return shlex.quote(path)


ON_THE_MAC = "a Claude Code one on the Mac (SESSION=code in its lobster.conf)."


def says_its_session(o, files):
    """Stop unless the non-code half's (or the feeler's) rendered lobster.conf names the session asked for: a
    template that does not carry the setting would make a project that opens in Claude Cowork whatever was
    asked. A feeler for the Mac must also be given the lobster-mail start hook, which a template's feeler/ did
    not need before (PLAN.md, "A feeler on the Mac: SESSION=code")."""
    if o.session != "code":
        return
    what, made = ("a feeler", "a feeler") if o.feeler else ("a non-code project", "a project")
    if lobsterconf.conf_settings(files["lobster.conf"].splitlines()).get("SESSION") != "code":
        raise Stop(4, f"the template cannot be used: the lobster.conf it renders for {what} does not say "
                      f"SESSION=code, so {made} made from it would open in Claude Cowork: add the line "
                      "SESSION={{SESSION}} to its common/lobster.conf; nothing was made")
    if o.feeler and not hook.right(files.get(hook.REL, ""), o.mail_root):
        raise Stop(4, f"the template cannot be used: it has no feeler/{hook.REL} with the lobster-mail start hook "
                      f"for {o.mail_root}, so a feeler made from it would not read its mail when its session starts "
                      "on the Mac: add one; nothing was made")


def plan(o, nc, tools_outer, tools_repo):
    lines = [
        f"Make {o.name}: {nc}",
    ] + ([f"  Its session would be {ON_THE_MAC}"] if o.session == "code" else []) + [
        "Make {}-tools: {}{}".format(o.name, tools_repo,
                                 f" (inside {tools_outer}, which holds its guidance files)"
                                 if tools_outer != tools_repo else ""),
        (f"Then: git init -b main in each repository; {'backlog init in each half; ' if o.backlog else ''}"
         f"lobster-mail init {o.name} "
        f"and {o.name}-tools in {o.mail_root}; a first commit in each; the tools' .venv."),
    ]
    return lines + outer_history_plan(o, tools_outer)


def outer_history_plan(o, outer):
    """The dry run's line about a public tools project's outer folder; nothing for a private one."""
    if not o.public:
        return []
    return [f"And: a local history, with no remote, in {outer} for the files beside the checkout."]


def outer_history(outer, repo, env, made, out):
    """Start the local history of a public tools project's outer folder, as local-history does: everything
    beside the checkout, the checkout itself left out, no remote."""
    from bernstein import localhistory  # it imports this module, so not at the top
    localhistory.start(outer, {"exclude": localhistory.exclude_lines([os.path.basename(repo)])}, env, made)
    out.write(f"A local history, with no remote, was started in {outer} for the files beside the checkout.\n")


def claw_plan(o, outer, repo):
    return [
        "Make the claw {}: {}{}".format(o.name, repo, f" (inside {outer}, which holds its guidance files)"
                                        if outer != repo else ""),
        (f"Then: git init -b main; {'backlog init; ' if o.backlog else ''}lobster-mail init {o.name} in "
         f"{o.mail_root}; a first commit; the .venv."),
    ] + outer_history_plan(o, outer)


def claw_report(o, outer, repo, out, github):
    visibility = "public" if o.public else "private"
    out.write(f"Made the claw {o.name}: {outer}\n")
    out.write(f"Mailbox {o.name} in {o.mail_root}\n\n")
    if github:
        github()
    else:
        out.write("GitHub is left to you. Create one repository on github.com, empty:\n")
        out.write(f"  douglassquirrel/{o.name} ({visibility})\n")
        out.write("then push it:\n")
        out.write(f"  git -C {quote(repo)} remote add origin git@github.com:douglassquirrel/{o.name}.git\n")
        out.write(f"  git -C {quote(repo)} push -u origin main\n")
    out.write("\nIts first session asks you which lobster projects will use it, and for its purpose.\n")


def report(o, nc, tools_outer, tools_repo, out, github):
    visibility = "public" if o.public else "private"
    out.write(f"Made {o.name}: {nc}\n")
    if o.session == "code":
        out.write(f"  Its session is {ON_THE_MAC}\n")
    out.write(f"Made {o.name}-tools: {tools_outer}\n")
    out.write(f"Mailboxes {o.name} and {o.name}-tools in {o.mail_root}\n\n")
    if github:
        github()
    else:
        out.write("GitHub is left to you. Create two repositories on github.com, empty:\n")
        out.write(f"  douglassquirrel/{o.name} (private)\n")
        out.write(f"  douglassquirrel/{o.name}-tools ({visibility})\n")
        out.write("then push each:\n")
        for folder, repo in ((nc, o.name), (tools_repo, o.name + "-tools")):
            out.write(f"  git -C {quote(folder)} remote add origin git@github.com:douglassquirrel/{repo}.git\n")
            out.write(f"  git -C {quote(folder)} push -u origin main\n")
    out.write("\nEach project's first session asks you for its purpose and brief.\n")


def render_into(o, env, today, out):
    """Render both halves into a new folder, for an existing pair; write nothing else."""
    if o.claw:
        name, tools, halves, what = None, o.name, ("code",), f"the claw {o.name}"
    else:
        name, tools, halves = o.name, o.tools or o.name + "-tools", ("non-code", "code")
        what = f"{o.name} and {tools}"
    if os.path.lexists(o.render_into):
        raise Stop(3, f"{o.render_into} already exists; nothing was written")
    files = {}
    for half in halves:
        values = values_for(name, half, model=o.model, effort=o.effort, non_code_dir=o.non_code_dir,
                            code_dir=o.code_dir, mail_root=o.mail_root, lobster_mail=o.lobster_mail,
                            public=o.public, today=today, home=env["HOME"], tools=tools,
                            non_code_path=o.non_code_path, tools_path=o.tools_path, claws=o.claws,
                            backlog=o.backlog, session=o.session,
                            claw_paths={claw: conduct.tools_folders(claw, o.code_dir)[1] for claw in o.claws})
        try:
            rendered = render_half(o.template, half, values, o.public)
        except TemplateRefused as why:
            raise Stop(4, f"the template cannot be used: {why}")
        if half == "non-code":
            says_its_session(o, rendered)
        files.update({f"{half}/{rel}": text for rel, text in rendered.items()})
    put_rendered(o, what, files, out)


def put_rendered(o, what, files, out):
    """Write rendered files into the new folder --render-into names; a dry run lists them and writes nothing."""
    if o.dry_run:
        out.write(f"Would render the template for {what} into {o.render_into}: {len(files)} files\n")
        out.write("".join(f"  {rel}\n" for rel in sorted(files)))
        out.write("Dry run: nothing was written.\n")
        return
    os.makedirs(o.render_into)
    write_files(o.render_into, files)
    out.write(f"Rendered the template for {what} into {o.render_into}: {len(files)} files. "
              "Nothing else was written.\n")


def render_code_half(o, name, tools, env, today):
    """The tools half's files, with the empty package added; exit 4 if the template cannot be used."""
    values = values_for(name, "code", model=o.model, effort=o.effort, non_code_dir=o.non_code_dir,
                        code_dir=o.code_dir, mail_root=o.mail_root, lobster_mail=o.lobster_mail,
                        public=o.public, today=today, home=env["HOME"], tools=tools, backlog=o.backlog)
    try:
        rendered = render_half(o.template, "code", values, o.public)
    except TemplateRefused as why:
        raise Stop(4, f"the template cannot be used: {why}")
    rendered[tools.replace("-", "") + "/__init__.py"] = ""
    return rendered


def git_init(repo, env, made):
    run_program(["git", "init", "-b", "main"], repo, env, "git init", made)
    run_program(["git", "config", "user.name", "Claude"], repo, env, "git config", made)
    run_program(["git", "config", "user.email", "claude@douglassquirrel.com"], repo, env, "git config", made)


def backlog_init(folder, project, prefix, env, made):
    run_program(["backlog", "init", project, "--defaults", "--no-git", "--integration-mode", "none",
                 "--task-prefix", prefix, "--zero-padded-ids", "3"], folder, env, f"backlog init {project}", made)


def commit(repo, files, with_backlog, message, env, made):
    run_program(["git", "add", "--"] + sorted(files) + (["backlog"] if with_backlog else []), repo, env, "git add", made)
    run_program(["git", "commit", "-q", "-m", message], repo, env, "git commit", made)


def venv(o, repo, env, made):
    run_program([o.python, "-m", "venv", ".venv"], repo, env, "making the tools' .venv", made)
    run_program([os.path.join(repo, ".venv", "bin", "pip"), "install", "-q", "-r", "requirements-dev.txt"],
                repo, env, "installing the tools' dev tooling", made)


def make_claw(o, env, today, out):
    """Make a lone claw: a tools project with no non-code half."""
    outer = os.path.join(o.code_dir, o.name + "-code") if o.public else os.path.join(o.code_dir, o.name)
    repo = os.path.join(outer, o.name) if o.public else outer
    github = OnGitHub(o, env, [(o.name, repo, not o.public)], out)
    in_the_way(o, env, (outer,), (o.name,))
    rendered = render_code_half(o, None, o.name, env, today)
    beside = global_names(o)
    github.free()
    if o.dry_run:
        for line in claw_plan(o, outer, repo):
            out.write(line + "\n")
        github.plan()
        out.write("Dry run: nothing was made.\n")
        return
    outer_files, repo_files = split_public(rendered, beside) if o.public else ({}, rendered)
    made = o.made = []
    try:
        os.makedirs(outer)
    except FileExistsError:
        raise Stop(3, f"{outer} appeared while new-lobster was running; it was left alone")
    made.append(outer)
    if o.public:
        os.makedirs(repo)
        write_files(outer, outer_files)
    write_files(repo, repo_files)
    for empty in (os.path.join(repo, "tests", "tier1"), os.path.join(repo, "tests", "tier2")):
        os.makedirs(empty, exist_ok=True)
    git_init(repo, env, made)
    if o.backlog:
        backlog_init(outer, o.name, o.name.replace("-", "")[:2], env, made)
    run_program([o.lobster_mail, "init", "--root", o.mail_root, o.name], os.getcwd(), env,
                f"lobster-mail init {o.name}", made)
    commit(repo, repo_files, o.backlog and not o.public, f"Start the claw {o.name} from the lobster-project template", env, made)
    venv(o, repo, env, made)
    if o.public:
        outer_history(outer, repo, env, made, out)
    claw_report(o, outer, repo, out, github.maker(made))


def render_feeler(o, env, today):
    values = values_for(o.name, "feeler", model=o.model, effort=o.effort, non_code_dir=o.non_code_dir,
                        code_dir=o.code_dir, mail_root=o.mail_root, lobster_mail=o.lobster_mail, public=False,
                        today=today, home=env["HOME"], non_code_path=o.non_code_path, claws=o.claws,
                        session=o.session,
                        claw_paths={claw: conduct.tools_folders(claw, o.code_dir)[1] for claw in o.claws})
    try:
        rendered = render_half(o.template, "feeler", values, False)
    except TemplateRefused as why:
        raise Stop(4, f"the template cannot be used: {why}")
    says_its_session(o, rendered)
    return rendered


def make_feeler(o, env, today, out):
    """Make a feeler: a light, one-off project with a folder, a repository and a mailbox, and no tools project."""
    rendered = render_feeler(o, env, today)
    if o.render_into:
        if os.path.lexists(o.render_into):
            raise Stop(3, f"{o.render_into} already exists; nothing was written")
        return put_rendered(o, f"the feeler {o.name}", {f"feeler/{rel}": text for rel, text in rendered.items()}, out)
    folder = os.path.join(o.non_code_dir, o.name)
    in_the_way(o, env, (folder,), (o.name,))
    if o.dry_run:
        out.write(f"Make the feeler {o.name}: {folder}\n")
        if o.session == "code":
            out.write(f"  Its session would be {ON_THE_MAC}\n")
        out.write(f"Then: git init -b main; lobster-mail init {o.name} in {o.mail_root}, pace relaxed; a first commit.\n")
        out.write("Dry run: nothing was made.\n")
        return
    made = o.made = []
    try:
        os.makedirs(folder)
    except FileExistsError:
        raise Stop(3, f"{folder} appeared while new-lobster was running; it was left alone")
    made.append(folder)
    write_files(folder, rendered)
    git_init(folder, env, made)
    run_program([o.lobster_mail, "init", "--root", o.mail_root, o.name], os.getcwd(), env,
                f"lobster-mail init {o.name}", made)
    run_program([o.lobster_mail, "pace", "--as", o.name, "relaxed", "--root", o.mail_root], os.getcwd(), env,
                f"lobster-mail pace --as {o.name} relaxed", made)
    commit(folder, rendered, False, f"Start the feeler {o.name} from bernstein's lobster-project template", env, made)
    out.write(f"Made the feeler {o.name}: {folder}\n")
    if o.session == "code":
        out.write(f"  Its session is {ON_THE_MAC}\n")
    out.write(f"Mailbox {o.name} in {o.mail_root}, at the relaxed pace\n\n")
    out.write(f"Start it with: conduct start {o.name}\n")
    out.write("Its first session asks you what it is for.\n")


OWNER = "douglassquirrel"
API = "https://api.github.com/"
CURL = ["curl", "--silent", "--show-error", "--max-time", "60", "--write-out", "\\n%{http_code}"]


def token_apart(env):
    """(the token secrets run gives in GITHUB_TOKEN, or "", the environment without it). Every program is started with the second, whatever it is:
    only curl is told the token, and that on its standard input."""
    return env.get("GITHUB_TOKEN", ""), {name: value for name, value in env.items() if name != "GITHUB_TOKEN"}


def github_token(o):
    """The token of this run; exit 2 without one."""
    token = o.token
    if not token:
        raise Stop(2, "GITHUB_TOKEN is not set: run new-lobster through lobster-tools' secrets, as secrets run github "
                      "--need GITHUB_TOKEN -- new-lobster " + " ".join(quote(a) for a in o.argv))
    if any(ord(c) < 32 or ord(c) == 127 for c in token):
        raise Stop(2, "GITHUB_TOKEN holds a line break or another control character, which no GitHub token has: set "
                      "it again with secrets set github GITHUB_TOKEN")
    return token


def config_value(text):
    """text as a double-quoted value in curl's configuration file."""
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


class GitHub:
    """GitHub's API through curl, the token handed to it on standard input and never shown."""

    def __init__(self, token, env):
        self.token, self.env = token, env

    def call(self, method, path, made, data=None):
        """(status, the answer's JSON or {}) for one request; exit 5 if curl fails or prints no status."""
        lines = ["Authorization: Bearer " + self.token, "Accept: application/vnd.github+json",
                 "X-GitHub-Api-Version: 2022-11-28"] + (["Content-Type: application/json"] if data is not None else [])
        config = "".join(f"header = {config_value(line)}\n" for line in lines)
        if data is not None:
            config += f"data-binary = {config_value(json.dumps(data))}\n"
        argv = CURL + (["--request", method] if method != "GET" else []) + [API + path, "--config", "-"]
        try:
            done = subprocess.run(argv, input=config, env=self.env, capture_output=True, text=True, check=False)
        except OSError as why:
            raise Stop(5, f"curl could not be run ({why.strerror}){already(made)}")
        if done.returncode != 0:
            detail = self.hidden(done.stderr.strip())
            raise Stop(5, f"curl could not reach GitHub (exit {done.returncode}){': ' + detail if detail else ''}"
                          f"{already(made)}")
        body, _, status = done.stdout.rpartition("\n")
        if not status.strip().isdigit():
            raise Stop(5, f"curl printed no status for {method} {API + path}{already(made)}")
        try:
            answer = json.loads(body) if body.strip() else {}
        except ValueError:
            answer = {}
        return int(status), answer if isinstance(answer, dict) else {}

    def hidden(self, text):
        return text.replace(self.token, "[GITHUB_TOKEN]")

    def said(self, answer):
        message = answer.get("message")
        return f": {self.hidden(message)}" if isinstance(message, str) and message else ""


def remote_url(name):
    return f"git@github.com:{OWNER}/{name}.git"


def checked_self(name, folder):
    """Stop unless folder's lobster.conf says SELF=name, as new-lobster wrote it."""
    conf = os.path.join(folder, "lobster.conf")
    said = conduct.read_conf_file(conf).get("SELF", "")
    if said != name:
        raise Stop(2, f"{conf} says SELF={said}, not {name}: is it a project new-lobster made? Nothing was made")


def code_private(name, folder, checkout):
    """Whether a tools project made earlier has a private repository, from its rules and its folders; exit 2 if
    the two do not agree or say nothing."""
    path = os.path.join(folder, "LOBSTER-RULES.md")
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError):
        text = ""
    remote = re.escape(f"(`{remote_url(name)}`")
    public = re.search(r"The repository is\s+\*\*public\*\*\s+" + remote, text)
    private = re.search(r"This folder is the repository\s+" + remote + r",\s+private", text)
    inside = checkout != folder
    if public and not private and inside:
        return False
    if private and not public and not inside:
        return True
    raise Stop(2, f"whether {name}'s repository is private or public is not clear from {path} and its folders: a public "
                  f"one's rules say \"The repository is **public** (`{remote_url(name)}`\" and its checkout is inside "
                  f"its folder; a private one's say \"This folder is the repository (`{remote_url(name)}`, private\" "
                  "and its folder is the checkout. Nothing was made")


def found_project(name, o):
    """conduct's view of a project made earlier; exit 2 if it cannot be found or read."""
    try:
        return conduct.find_project(name, o.non_code_dir, o.code_dir)
    except conduct.ProjectRefused as why:
        said = str(why)
        raise Stop(2, said + (" " if said.endswith("?") else ". ") + "Nothing was made")


def github_targets(o):
    """[(repository name, folder, private)] for the project named, as new-lobster made it; exit 2 if it is not one."""
    project = found_project(o.name, o)
    if project.kind not in ("code", "non-code"):
        raise Stop(2, f"{o.name} is a {project.kind}: only a tools project or a non-code project and its home claw "
                      "get a repository from new-lobster. Nothing was made")
    checked_self(o.name, project.folder)
    if project.kind == "code":
        return [(o.name, project.checkout, code_private(o.name, project.folder, project.checkout))]
    claw = found_project(project.sister, o)
    checked_self(project.sister, claw.folder)
    return [(o.name, project.folder, True),
            (project.sister, claw.checkout, code_private(project.sister, claw.folder, claw.checkout))]


def git_ready(folder, env):
    """Stop unless folder is a git repository with no origin and main as its one branch, with a commit."""
    if not conduct.is_repository(folder):
        raise Stop(2, f"{folder} is not a git repository. Nothing was made")
    if "origin" in run_program(["git", "remote"], folder, env, "git remote", []).split():
        raise Stop(3, f"{folder} already has a remote called origin, so its repository is not new: nothing was made")
    branches = run_program(["git", "for-each-ref", "--format=%(refname:short)", "refs/heads"], folder, env,
                           "git for-each-ref", []).split()
    if "main" not in branches:
        raise Stop(3, f"{folder} has no main branch with a commit, so there is nothing to push: nothing was made")
    others = [b for b in branches if b != "main"]
    if others:
        raise Stop(3, f"{folder} has branches besides main ({', '.join(others)}), and only main is pushed: take them "
                      "out or merge them first. Nothing was made")


def names_free(hub, targets):
    """Stop unless the token is the owner's and no repository of these names is on GitHub."""
    status, answer = hub.call("GET", "user", [])
    if status == 401:
        raise Stop(2, f"GitHub refused GITHUB_TOKEN ({status}{hub.said(answer)}): it may have expired or been revoked. "
                      "Make a new one on github.com and store it with secrets set github GITHUB_TOKEN. Nothing was made")
    if status != 200:
        raise Stop(5, f"GitHub would not say whose GITHUB_TOKEN is ({status}{hub.said(answer)}): check it with "
                      "secrets check github. Nothing was made")
    if answer.get("login") != OWNER:
        raise Stop(2, f"GITHUB_TOKEN is {answer.get('login') or 'nobody'}'s, not {OWNER}'s, so a repository made "
                      "with it would be made there: set the right one with secrets set github GITHUB_TOKEN. "
                      "Nothing was made")
    for name, _folder, _private in targets:
        status, answer = hub.call("GET", f"repos/{OWNER}/{name}", [])
        if status == 200:
            raise Stop(3, f"{OWNER}/{name} is on GitHub already, and new-lobster never adopts or pushes into one "
                          "that is there: nothing was made")
        if status != 404:
            raise Stop(5, f"GitHub would not say whether {OWNER}/{name} is free ({status}{hub.said(answer)}). "
                          "Nothing was made")


def github_only(o, env, out):
    """Give a project made earlier its GitHub repository: PLAN.md, "A project's GitHub repository"."""
    hub = GitHub(github_token(o), env)
    targets = github_targets(o)
    for _name, folder, _private in targets:
        git_ready(folder, env)
    names_free(hub, targets)
    if o.dry_run:
        github_plan(targets, out)
        out.write("Dry run: nothing was made.\n")
        return
    made = o.made = []
    for name, folder, private in targets:
        make_on_github(hub, name, folder, private, env, made, out)


def github_plan(targets, out):
    for name, folder, private in targets:
        out.write(f"Would make {OWNER}/{name} on GitHub, {visibility(private)}: the name is free\n")
        out.write(f"  then in {folder}: git remote add origin {remote_url(name)}\n")
        out.write("  and: git push -u origin main, then check that main is level with GitHub\n")


class OnGitHub:
    """The GitHub step at the end of a making run with --github; with no --github, each step does nothing. The token
    is checked when it is made, before anything is run; the names are read before anything is made."""

    def __init__(self, o, env, targets, out):
        self.hub = GitHub(github_token(o), env) if o.github else None
        self.env, self.targets, self.out = env, targets, out

    def free(self):
        if self.hub:
            names_free(self.hub, self.targets)

    def plan(self):
        if self.hub:
            github_plan(self.targets, self.out)

    def maker(self, made):
        """What the report runs in place of "GitHub is left to you", or None."""
        if not self.hub:
            return None
        return lambda: [make_on_github(self.hub, name, folder, private, self.env, made, self.out)
                        for name, folder, private in self.targets]


def visibility(private):
    return "private" if private else "public"


def make_on_github(hub, name, folder, private, env, made, out):
    """Make OWNER/name on GitHub, add it as folder's origin, push main once and check that it is level."""
    status, answer = hub.call("POST", "user/repos", made, data={"name": name, "private": private, "auto_init": False})
    if status != 201:
        raise Stop(5, f"GitHub did not make {OWNER}/{name} ({status}{hub.said(answer)}){already(made)}")
    made.append(f"{OWNER}/{name} on GitHub")
    out.write(f"Made {OWNER}/{name} on GitHub, {visibility(private)}\n")
    if answer.get("full_name") != f"{OWNER}/{name}" or answer.get("private") is not private:
        shown = answer.get("full_name") or "a repository with no name"
        raise Stop(5, f"GitHub made {shown} {visibility(answer.get('private') is True)}, not {OWNER}/{name} "
                      f"{visibility(private)}: look at it on github.com before anything else{already(made)}")
    url = remote_url(name)
    run_program(["git", "remote", "add", "origin", url], folder, env, "git remote add origin", made)
    made.append(f"origin in {folder}")
    run_program(["git", "push", "-u", "origin", "main"], folder, env, "git push -u origin main", made)
    here = run_program(["git", "rev-parse", "main"], folder, env, "git rev-parse main", made).strip()
    there = (run_program(["git", "ls-remote", "origin", "refs/heads/main"], folder, env, "git ls-remote origin", made)
             .split() or [""])[0]
    if not here or here != there:
        raise Stop(5, f"main in {folder} is at {here[:7] or 'nothing'} but GitHub's is at {there[:7] or 'nothing'}: "
                      f"look at the push before anything else{already(made)}")
    out.write(f"  {folder}: origin is {url}; main pushed, level with GitHub at {here[:7]}\n")


def tool_settings(o):
    """The settings as set-conf and conform take them, with this run's flags over them."""
    return dict(o.settings, TEMPLATE=o.template, NON_CODE_DIR=o.non_code_dir, CODE_DIR=o.code_dir, HOME=o.home)


def lone_claw(o):
    """The claw --for-claw names, found as conduct finds a project; exit 2 unless it is a lone claw new-lobster made."""
    claw = found_project(o.for_claw, o)
    if claw.kind != "code":
        raise Stop(2, f"{o.for_claw} is a {claw.kind} project, not a claw: --for-claw takes a lone claw. Nothing was made")
    checked_self(o.for_claw, claw.folder)
    if claw.sister:
        raise Stop(2, f"{o.for_claw} already has a sister, {claw.sister} (SISTER= in its lobster.conf): --for-claw takes a "
                      "lone claw only. Nothing was made")
    for further in o.claws:
        if not os.path.isdir(conduct.tools_folders(further, o.code_dir)[1]):
            raise Stop(2, f"the claw {further} is not in {o.code_dir} or a folder directly inside it. Nothing was made")
    return claw


def claw_sister(o, env, now, dry_run, made):
    """set-conf's own run, setting the claw's SISTER to the ganglion: its lines, without its own dry-run line."""
    from bernstein import setconf
    said = io.StringIO()
    a = SimpleNamespace(setting=f"SISTER={o.name}", project=o.for_claw, dry_run=dry_run, facts_to=o.facts_to)
    try:
        setconf.run(a, tool_settings(o), env, now, said, o.sleep)
    except setconf.Stop as stop:
        raise Stop(stop.code, stop.message + already(made))
    return [line for line in said.getvalue().splitlines(keepends=True) if not line.startswith("Dry run:")]


def claude_lines(o, claw):
    """What conform would find missing in the claw's CLAUDE.md once it has the ganglion as its sister."""
    from bernstein import conform
    s = tool_settings(o)
    try:
        headings, wording = conform.required_sections(s, "code", o.name, o.for_claw, claw.folder != claw.checkout,
                                                      s["HOME"], backlog=globalfiles.keeps_tickets(claw.folder))
    except (OSError, TemplateRefused) as why:
        raise Stop(4, f"the template cannot be used: {why}")
    gaps = conform.claude_gaps(claw.folder, headings, wording)
    if not gaps:
        return [f"{o.for_claw}'s CLAUDE.md has every section conform asks of a claw with a sister.\n"]
    return ([(f"Once its SISTER is {o.name}, {o.for_claw}'s CLAUDE.md lacks, for its own session to add (say so in "
             "the notice):\n")] + [f"  {gap}\n" for gap in gaps])


def make_for_claw(o, env, today, out):
    """Make a ganglion for a lone claw that exists, then set the claw's SISTER: PLAN.md, "A ganglion for a claw that
    exists"."""
    claw = lone_claw(o)
    nc = os.path.join(o.non_code_dir, o.name)
    github = OnGitHub(o, env, [(o.name, nc, True)], out)
    in_the_way(o, env, (nc,), (o.name,))
    paths = {further: conduct.tools_folders(further, o.code_dir)[1] for further in o.claws}
    values = values_for(o.name, "non-code", model=o.model, effort=o.effort, non_code_dir=o.non_code_dir,
                        code_dir=o.code_dir, mail_root=o.mail_root, lobster_mail=o.lobster_mail,
                        public=claw.folder != claw.checkout, today=today, home=env["HOME"], tools=o.for_claw,
                        tools_path=claw.checkout, claws=o.claws, backlog=o.backlog, session=o.session,
                        claw_paths=paths)
    try:
        rendered = render_half(o.template, "non-code", values, claw.folder != claw.checkout)
    except TemplateRefused as why:
        raise Stop(4, f"the template cannot be used: {why}")
    says_its_session(o, rendered)
    claude = "".join(claude_lines(o, claw))
    if o.dry_run:
        line = claw_sister(o, env, o.now, True, [])
        github.free()
        out.write(f"Make {o.name}: {nc}\n")
        if o.session == "code":
            out.write(f"  Its session would be {ON_THE_MAC}\n")
        out.write(f"  its home claw would be {o.for_claw} ({claw.checkout})\n")
        out.write(f"Then: git init -b main; {'backlog init; ' if o.backlog else ''}lobster-mail init {o.name} in "
                  f"{o.mail_root}; a first commit.\n")
        out.write("".join(line) + claude)
        github.plan()
        out.write("Dry run: nothing was made.\n")
        return
    claw_sister(o, env, o.now, True, [])
    github.free()
    made = o.made = []
    try:
        os.makedirs(nc)
    except FileExistsError:
        raise Stop(3, f"{nc} appeared while new-lobster was running; it was left alone")
    made.append(nc)
    write_files(nc, rendered)
    for empty in (os.path.join(nc, "reference"), os.path.join(nc, "_to_delete")):
        os.makedirs(empty, exist_ok=True)
    git_init(nc, env, made)
    if o.backlog:
        backlog_init(nc, o.name, o.name.replace("-", "")[:2], env, made)
    run_program([o.lobster_mail, "init", "--root", o.mail_root, o.name], os.getcwd(), env,
                f"lobster-mail init {o.name}", made)
    made.append(f"the mailbox {o.name}")
    commit(nc, rendered, o.backlog, f"Start {o.name} from bernstein's lobster-project template", env, made)
    out.write(f"Made {o.name}: {nc}\n")
    if o.session == "code":
        out.write(f"  Its session is {ON_THE_MAC}\n")
    out.write(f"  Its home claw is {o.for_claw}\nMailbox {o.name} in {o.mail_root}\n")
    out.write("".join(claw_sister(o, env, o.now, False, made)) + claude + "\n")
    maker = github.maker(made + [f"SISTER={o.name} in {o.for_claw}'s lobster.conf"])
    if maker:
        maker()
    else:
        out.write("GitHub is left to you. Create one repository on github.com, empty:\n")
        out.write(f"  {OWNER}/{o.name} (private)\nthen push it:\n")
        out.write(f"  git -C {quote(nc)} remote add origin {remote_url(o.name)}\n")
        out.write(f"  git -C {quote(nc)} push -u origin main\n")
    out.write("\nIts first session asks you for its purpose and brief.\n")


def make(o, env, today, out):
    if o.github_only:
        return github_only(o, env, out)
    if o.for_claw:
        return make_for_claw(o, env, today, out)
    if o.feeler:
        return make_feeler(o, env, today, out)
    if o.render_into:
        return render_into(o, env, today, out)
    if o.claw:
        return make_claw(o, env, today, out)
    home = env["HOME"]
    nc = os.path.join(o.non_code_dir, o.name)
    tools = o.name + "-tools"
    tools_outer = os.path.join(o.code_dir, tools + "-code") if o.public else os.path.join(o.code_dir, tools)
    tools_repo = os.path.join(tools_outer, tools) if o.public else tools_outer
    github = OnGitHub(o, env, [(o.name, nc, True), (tools, tools_repo, not o.public)], out)

    in_the_way(o, env, (nc, tools_outer), (o.name, tools))

    rendered = {}
    for half in ("non-code", "code"):
        values = values_for(o.name, half, model=o.model, effort=o.effort, non_code_dir=o.non_code_dir,
                            code_dir=o.code_dir, mail_root=o.mail_root, lobster_mail=o.lobster_mail,
                            public=o.public, today=today, home=home, backlog=o.backlog, session=o.session)
        try:
            rendered[half] = render_half(o.template, half, values, o.public)
        except TemplateRefused as why:
            raise Stop(4, f"the template cannot be used: {why}")
    says_its_session(o, rendered["non-code"])
    package = tools.replace("-", "")
    rendered["code"][package + "/__init__.py"] = ""
    beside = global_names(o)
    github.free()

    if o.dry_run:
        for line in plan(o, nc, tools_outer, tools_repo):
            out.write(line + "\n")
        github.plan()
        out.write("Dry run: nothing was made.\n")
        return

    if o.public:
        outer_files, repo_files = split_public(rendered["code"], beside)
    else:
        outer_files, repo_files = {}, rendered["code"]

    made = o.made = []
    for folder in (nc, tools_outer):
        try:
            os.makedirs(folder)
        except FileExistsError:
            raise Stop(3, f"{folder} appeared while new-lobster was running; it was left alone{already(made)}")
        made.append(folder)
    write_files(nc, rendered["non-code"])
    if o.public:
        os.makedirs(tools_repo)
        write_files(tools_outer, outer_files)
    write_files(tools_repo, repo_files)
    for empty in (os.path.join(nc, "reference"), os.path.join(nc, "_to_delete"),
                  os.path.join(tools_repo, "tests", "tier1"), os.path.join(tools_repo, "tests", "tier2")):
        os.makedirs(empty, exist_ok=True)

    for repo in (nc, tools_repo):
        git_init(repo, env, made)
    prefix = o.name.replace("-", "")[:2]
    for folder, project in ((nc, o.name), (tools_outer, tools)) if o.backlog else ():
        backlog_init(folder, project, prefix, env, made)
    for box in (o.name, tools):
        run_program([o.lobster_mail, "init", "--root", o.mail_root, box], os.getcwd(), env,
                    f"lobster-mail init {box}", made)
    commit(nc, rendered["non-code"], o.backlog, f"Start {o.name} from bernstein's lobster-project template", env, made)
    commit(tools_repo, repo_files, o.backlog and not o.public, f"Start {tools} from the lobster-project template", env, made)
    venv(o, tools_repo, env, made)
    if o.public:
        outer_history(tools_outer, tools_repo, env, made, out)
    report(o, nc, tools_outer, tools_repo, out, github.maker(made))


def main(argv, env, today, out, err, now=None, sleep=time.sleep):
    """Run new-lobster; return its exit code. now, a datetime in UTC, names the claw's kept lobster.conf with
    --for-claw (else today at midnight); sleep is what a wait on a changing duty uses."""
    if "-h" in argv or "--help" in argv:
        out.write(parser_for_new_lobster().format_help())
        return 0
    token, env = token_apart(env)
    if "--check-template" in argv:
        return checktemplate.main(argv, env, today, out, err)
    try:
        try:
            settings = settings_of(env)
        except SettingsRefused as why:
            raise Stop(2, str(why))
        try:
            o = options_for_new_lobster(argv, settings)
        except SettingsRefused as why:
            raise Stop(2, f"{why} (new-lobster --help shows the form)")
        o.argv, o.settings, o.home, o.sleep, o.token = list(argv), settings, env["HOME"], sleep, token
        o.now = now or datetime.datetime(today.year, today.month, today.day, tzinfo=datetime.timezone.utc)
        with cut_short(o):
            make(o, env, today, out)
    except Stop as stop:
        err.write(f"new-lobster: {stop.message}\n")
        return stop.code
    return 0
