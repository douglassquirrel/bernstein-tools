"""new-lobster: make a new lobster project, a non-code project and its tools project.

PLAN.md ("The command", "How it works") is the specification. Exit codes: 0 done (or a dry run),
2 bad arguments or settings, 3 something already in the way, 4 the template cannot be used,
5 a program it ran failed.
"""

import json
import os
import shlex
import subprocess

from bernstein import checktemplate, conduct, hook
from bernstein.globalfiles import declared
from bernstein.render import TemplateRefused, render_half, values_for
from bernstein.settings import (
    SettingsRefused,
    options_for_new_lobster,
    parser_for_new_lobster,
    read_settings,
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


def read_conf(env):
    path = env.get("BERNSTEIN_CONF") or os.path.join(env["HOME"], ".bernstein.conf")
    if not os.path.exists(path):
        return path, ""
    with open(path, encoding="utf-8") as f:
        return path, f.read()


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
    if conduct.conf_settings(files["lobster.conf"].splitlines()).get("SESSION") != "code":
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


def claw_report(o, outer, repo, out):
    visibility = "public" if o.public else "private"
    out.write(f"Made the claw {o.name}: {outer}\n")
    out.write(f"Mailbox {o.name} in {o.mail_root}\n\n")
    out.write("GitHub is left to you. Create one repository on github.com, empty:\n")
    out.write(f"  douglassquirrel/{o.name} ({visibility})\n")
    out.write("then push it:\n")
    out.write(f"  git -C {quote(repo)} remote add origin git@github.com:douglassquirrel/{o.name}.git\n")
    out.write(f"  git -C {quote(repo)} push -u origin main\n")
    out.write("\nIts first session asks you which lobster projects will use it, and for its purpose.\n")


def report(o, nc, tools_outer, tools_repo, out):
    visibility = "public" if o.public else "private"
    out.write(f"Made {o.name}: {nc}\n")
    if o.session == "code":
        out.write(f"  Its session is {ON_THE_MAC}\n")
    out.write(f"Made {o.name}-tools: {tools_outer}\n")
    out.write(f"Mailboxes {o.name} and {o.name}-tools in {o.mail_root}\n\n")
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
    in_the_way(o, env, (outer,), (o.name,))
    rendered = render_code_half(o, None, o.name, env, today)
    beside = global_names(o)
    if o.dry_run:
        for line in claw_plan(o, outer, repo):
            out.write(line + "\n")
        out.write("Dry run: nothing was made.\n")
        return
    outer_files, repo_files = split_public(rendered, beside) if o.public else ({}, rendered)
    made = []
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
    claw_report(o, outer, repo, out)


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
        os.makedirs(o.render_into)
        write_files(o.render_into, {f"feeler/{rel}": text for rel, text in rendered.items()})
        out.write(f"Rendered the template for the feeler {o.name} into {o.render_into}: {len(rendered)} files. "
                  "Nothing else was written.\n")
        return
    folder = os.path.join(o.non_code_dir, o.name)
    in_the_way(o, env, (folder,), (o.name,))
    if o.dry_run:
        out.write(f"Make the feeler {o.name}: {folder}\n")
        if o.session == "code":
            out.write(f"  Its session would be {ON_THE_MAC}\n")
        out.write(f"Then: git init -b main; lobster-mail init {o.name} in {o.mail_root}, pace relaxed; a first commit.\n")
        out.write("Dry run: nothing was made.\n")
        return
    made = []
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


def make(o, env, today, out):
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

    if o.dry_run:
        for line in plan(o, nc, tools_outer, tools_repo):
            out.write(line + "\n")
        out.write("Dry run: nothing was made.\n")
        return

    if o.public:
        outer_files, repo_files = split_public(rendered["code"], beside)
    else:
        outer_files, repo_files = {}, rendered["code"]

    made = []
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
    report(o, nc, tools_outer, tools_repo, out)


def main(argv, env, today, out, err):
    """Run new-lobster; return its exit code."""
    if "-h" in argv or "--help" in argv:
        out.write(parser_for_new_lobster().format_help())
        return 0
    if "--check-template" in argv:
        return checktemplate.main(argv, env, today, out, err)
    try:
        path, text = read_conf(env)
        try:
            settings = read_settings(text, env["HOME"])
        except SettingsRefused as why:
            raise Stop(2, f"{path}: {why}")
        try:
            o = options_for_new_lobster(argv, settings)
        except SettingsRefused as why:
            raise Stop(2, f"{why} (new-lobster --help shows the form)")
        make(o, env, today, out)
    except Stop as stop:
        err.write(f"new-lobster: {stop.message}\n")
        return stop.code
    return 0
