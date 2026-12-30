"""Rendering bernstein's lobster-project template for one half of a new pair."""

import json
import os
import re
import shlex


class TemplateRefused(ValueError):
    """The template cannot be used; the message says where and why."""


MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December")
PLACEHOLDER = re.compile(r"\{\{([A-Z_]+)\}\}")
INCLUDE = re.compile(r"^\{\{> (sections/[^\n]+)\}\}$", re.MULTILINE)


LEFT_OUT = (".DS_Store",)       # Finder leaves one in every folder that somebody looks at


def template_file(path, where):
    """The text of one file of the template; where names it for a person."""
    with open(path, encoding="utf-8") as f:
        try:
            return f.read()
        except UnicodeDecodeError:
            raise TemplateRefused(f"{where} is not plain UTF-8 text")


def fill(text, values, where):
    """Fill every all-capitals placeholder; leave any other {{...}} exactly as written."""
    def one(match):
        name = match.group(1)
        if name not in values:
            raise TemplateRefused(f"{where}: unknown placeholder {{{{{name}}}}}")
        return values[name]
    return PLACEHOLDER.sub(one, text)


def resolve_includes(text, template_dir, values, where):
    """Replace each include line by its section from common/, filled."""
    def one(match):
        name = fill(match.group(1), values, where)
        path = os.path.join(template_dir, "common", name)
        if not os.path.isfile(path):
            raise TemplateRefused(f"{where}: the include {name} is not in common/")
        return template_file(path, "common/" + name).rstrip("\n")
    return INCLUDE.sub(one, text)


def files_under(folder):
    """Every file under folder, as paths relative to it, in a fixed order."""
    found = []
    for root, dirs, names in os.walk(folder):
        dirs.sort()
        found += [os.path.relpath(os.path.join(root, n), folder) for n in sorted(names) if n not in LEFT_OUT]
    return found


def version(template_dir):
    """The template's own version, a line in common/version, for text that must not change with the day."""
    path = os.path.join(template_dir, "common", "version")
    if not os.path.isfile(path):
        return ""
    return template_file(path, "common/version").strip()


def render_half(template_dir, half, values, public):
    """Every file of one half, as {relative path: text}, includes resolved and placeholders filled."""
    own = os.path.join(template_dir, half)
    if not os.path.isdir(own):
        raise TemplateRefused(f"the template folder {template_dir} has no {half}/ folder")
    sources = [(rel, os.path.join(own, rel), half + "/" + rel) for rel in files_under(own)]
    for rel in ("lobster.conf",) if half == "feeler" else ("inbox/README.md", "lobster.conf"):
        sources.append((rel, os.path.join(template_dir, "common", rel), "common/" + rel))
    values = dict(values, TEMPLATE_VERSION=version(template_dir))
    rendered = {}
    for rel, path, where in sources:
        if half == "code" and rel == "LICENSE" and not public:
            continue
        if half == "code" and rel == "tools.conf.example":
            rel = values["TOOLS"] + ".conf.example"
        if not os.path.isfile(path):
            raise TemplateRefused(f"the template has no {where}")
        rendered[rel] = fill(resolve_includes(template_file(path, where), template_dir, values, where), values, where)
        if rel.endswith(".json"):
            try:
                json.loads(rendered[rel])
            except ValueError:
                raise TemplateRefused(f"{where}: not valid JSON once filled in")
    return rendered


def tilde(path, home):
    """A path under home, written with ~."""
    if path == home or path.startswith(home + "/"):
        return "~" + path[len(home):]
    return path


def listed(names, mark=True):
    """Names as prose: `a`, `b` and `c` (or plain, without the backticks)."""
    shown = [f"`{n}`" if mark else n for n in names]
    if len(shown) <= 1:
        return "".join(shown)
    return ", ".join(shown[:-1]) + " and " + shown[-1]


def feeler_values(name, model, effort, non_code_dir, mail_root, lobster_mail, today, home, non_code_path, claws,
                  session=None, code_dir="", claw_paths=None):
    """The placeholder values for a feeler: a one-off project with no home claw, which may use claws. On the Mac
    (session "code") nothing is connected, and each claw is shown at its checkout, as for a ganglion there."""
    path = non_code_path or os.path.join(non_code_dir, name)
    mac = session == "code"
    if mac:
        at = {c: tilde((claw_paths or {}).get(c) or os.path.join(code_dir, c), home) for c in claws}
        how = "each run from its checkout on the Mac." if len(claws) > 1 else "run from its checkout on the Mac."
    else:
        at = {c: f"~/mnt/{c}" for c in claws}
        how = "connected to its session by `conduct start`."
    if len(claws) > 1:
        uses = f"It uses the claws {listed(claws)}: tools projects of Squirrel's, {how}"
        the = f"the claws ({listed(claws, mark=False)})"
    elif claws:
        uses = f"It uses the claw `{claws[0]}`: a tools project of Squirrel's, {how}"
        the = f"the claw ({claws[0]})"
    else:
        uses = "It uses no claw yet; when it does, `CLAWS` in `lobster.conf` names them" + (
            "." if mac else " and `conduct start` connects them.")
        the = "no claw yet"
    return {
        "NAME": name, "SELF": name, "TOOLS": "", "SISTER": "", "KIND": "feeler", "SESSION": session or "cowork",
        "DATE": f"{today.day} {MONTHS[today.month - 1]} {today.year}", "YEAR": str(today.year),
        "MODEL": model[:1].upper() + model[1:], "MODEL_SETTING": model, "EFFORT": effort,
        "NONCODE_PATH": tilde(path, home), "MAIL_ROOT": tilde(mail_root, home),
        "MAIL_ROOT_SHELL": shlex.quote(mail_root), "LOBSTER_TOOLS": tilde(os.path.dirname(lobster_mail), home),
        "CLAWS": " ".join(claws), "CLAW_LIST": listed(claws), "CLAW_NAMES": listed(claws, mark=False),
        "THE_CLAWS": the, "FEELER_CLAWS": uses,
        "CLAW_MOUNTS": "\n".join(f"| `{at[c]}` | the claw `{c}`: read and run only |" for c in claws),
    }


def values_for(name, half, model, effort, non_code_dir, code_dir, mail_root, lobster_mail, public, today, home,
               tools=None, non_code_path=None, tools_path=None, claws=(), backlog_prefix=None,
               backlog=False, conductor=False, session=None, claw_paths=None):
    """The placeholder values for one half of the pair named `name`; an existing pair may give its own
    tools name and folders, and the prefix its tickets already carry (else it is worked out from the name).
    `backlog` says whether the project keeps tickets: BACKLOG is "yes" or "no", for a template to choose by. `claws` are the further claws a non-code project uses besides its home,
    `tools`. A lone claw (a tools project with no sister) has `name` None and gives `tools`. `conductor` says
    that the tools project's sister `name` is a conductor, the project whose session runs the commands, at
    `non_code_path`: the words that name the sister then name it, and SERVED is "conductor".
    `session` is the kind of session a non-code project or a feeler runs in, "cowork" (the default) or "code",
    a Claude Code session on the Mac: SESSION says which, for a template to choose by (it is empty in a tools
    project's half), and with "code" the values that show a claw at ~/mnt/<name> show it where it really is,
    `claw_paths` giving each further claw's checkout (else it is taken to be directly in `code_dir`).
    """
    if session not in (None, "cowork", "code"):
        raise ValueError(f"a session is cowork or code, not {session}")
    if half == "feeler":
        return feeler_values(name, model, effort, non_code_dir, mail_root, lobster_mail, today, home,
                             non_code_path, list(claws), session, code_dir, claw_paths)
    lone = name is None
    name = name or ""
    tools = tools or name + "-tools"
    if tools_path is None:
        tools_path = os.path.join(code_dir, tools + "-code", tools) if public else os.path.join(code_dir, tools)
    non_code_path = "" if lone else (non_code_path or os.path.join(non_code_dir, name))
    non_code = half == "non-code"
    nc_shown = tilde(non_code_path, home) if non_code_path else ""
    claws = list(claws)
    every = [tools] + claws
    if non_code and session == "code":          # on the Mac nothing is connected: each claw is where it is
        at = {c: tilde((claw_paths or {}).get(c) or os.path.join(code_dir, c), home) for c in claws}
        at[tools] = tilde(tools_path, home)
    else:
        at = {c: f"~/mnt/{c}" for c in every}
    mounts = [(f"| `{at[tools]}` | the home claw, `{tools}`: **read and run only**; never write, commit, install or "
               "make a `.venv` in it |")]
    mounts += [f"| `{at[c]}` | the claw `{c}`: read and run only, as above |" for c in claws]
    rows = [(f"| `{tools}` | {{{{to fill: as they are made}}}} | From `{at[tools]}`, as its README says; the home "
             "claw, where new tools are born |")]
    rows += [f"| `{c}` | {{{{to fill: as they are used}}}} | From `{at[c]}`, as its README says |" for c in claws]
    if lone:
        sister_words = {
            "SERVED": "any",
            "FOR_WHOM": "the work done in Squirrel's lobster projects (the ganglia), any of which may ask this claw "
                        "for a tool",
            "REQUESTER": "a lobster project",
            "SERVING": "Squirrel's lobster projects",
            "TALKS_TO": "the lobster projects it serves",
            "ASKING": "another project",
            "SEND_TO": "<project>",
            "OF_WHOM": f"a claw, `{tools}`: a tools project with no sister project, used by any lobster project that asks",
            "SISTER_FIRST_SESSION": "This claw has no sister project: ask Squirrel which lobster projects will use it "
                                    "first, and\n   read their CLAUDE.md (read only) for what their work is before "
                                    "offering answers for \"What this is\".",
        }
    else:
        other = tools if non_code else name  # the Mail section's words name the other half
        sister_words = {
            "SERVED": "sister",
            "FOR_WHOM": f"the work done in the sister project, `{name}` (`{nc_shown}`)",
            "REQUESTER": f"`{name}`",
            "SERVING": f"`{name}`",
            "TALKS_TO": f"its sister project, `{other}`",
            "ASKING": f"`{other}`",
            "SEND_TO": other,
            "OF_WHOM": f"the tools project of the lobster pair `{name}` and `{tools}`",
            "SISTER_FIRST_SESSION": "In this tools half, read the sister project's CLAUDE.md first (read only:\n"
                                    f"   {nc_shown}/CLAUDE.md, its Purpose and The brief) and offer its answers for "
                                    "\"What this is\",\n   so Squirrel need not say them twice.",
        }
    if conductor and not lone and not non_code:
        sister_words.update({
            "SERVED": "conductor",
            "FOR_WHOM": f"the work done by its conductor, `{name}` (`{nc_shown}`)",
            "TALKS_TO": f"its conductor, `{name}`",
            "OF_WHOM": f"the claw of the conductor `{name}`: the tools project that builds the commands `{name}` runs",
            "SISTER_FIRST_SESSION": "This claw's one customer is its conductor: read the conductor's CLAUDE.md first "
                                    f"(read only:\n   {nc_shown}/CLAUDE.md) and offer its answers for \"What this "
                                    "is\",\n   so Squirrel need not say them twice.",
        })
    built = "Claude Code builds, tests and maintains in its own repository, with its own CLAUDE.md, PLAN.md and DIARY.md"
    home_claw = f"`{tools}` (`{tilde(tools_path, home)}`)"
    if claws:           # several claws: the plural, with the home claw named
        claw_words = {
            "ITS_CLAWS": f"its claws, {listed(every)}",
            "FROM_CLAWS": f"one of its claws, {listed(every)} (tools projects; `{tools}` is the home claw)",
            "IN_CLAWS": f"one of its claws, {listed(every)} (new tools in `{tools}`, the home claw)",
            "TOOL_FROM_CLAWS": (f"a tool from one of this project's claws, {listed(every)}: each a tools project "
                                f"{built}; the home claw is {home_claw}"),
            "THE_CLAWS": f"the claws ({listed(every, mark=False)})",
            "WITH_CLAWS": f"with its claws {listed(every)} (home: `{tools}`)",
        }
    else:               # one claw, the home: the singular
        claw_words = {
            "ITS_CLAWS": f"its claw, `{tools}`",
            "FROM_CLAWS": f"its claw, `{tools}` (a tools project)",
            "IN_CLAWS": f"its claw, `{tools}`",
            "TOOL_FROM_CLAWS": f"a tool from this project's claw, {home_claw}: a tools project {built}",
            "THE_CLAWS": f"the claw ({tools})",
            "WITH_CLAWS": f"with its claw `{tools}`",
        }
    values = {
        "NAME": name,
        "TOOLS": tools,
        "SELF": name if non_code else tools,
        "SISTER": tools if non_code else name,
        "KIND": half,
        "SESSION": (session or "cowork") if non_code else "",
        "PACKAGE": tools.replace("-", ""),
        "DATE": f"{today.day} {MONTHS[today.month - 1]} {today.year}",
        "YEAR": str(today.year),
        "MODEL": model[:1].upper() + model[1:],
        "MODEL_SETTING": model,
        "EFFORT": effort,
        "NONCODE_PATH": nc_shown,
        "TOOLS_PATH": tilde(tools_path, home),
        "MAIL_ROOT": tilde(mail_root, home),
        "MAIL_ROOT_SHELL": shlex.quote(mail_root),
        "LOBSTER_TOOLS": tilde(os.path.dirname(lobster_mail), home),
        "VISIBILITY": "public" if public else "private",
        "BACKLOG": "yes" if backlog else "no",
        "BACKLOG_PREFIX": backlog_prefix or (tools if lone else name).replace("-", "")[:2].upper(),
        "QUESTIONS_AT": 'CLAUDE.md, "Open questions for Squirrel"' if non_code else 'PLAN.md, "Open questions"',
        "CLAWS": " ".join(claws) if non_code else "",
        "CLAW_LIST": listed(every),
        "CLAW_NAMES": listed(every, mark=False),
        "OTHER_CLAWS": (f"It also uses the claw{'s' if len(claws) > 1 else ''} {listed(claws)}." if claws
                        else "It uses no other claw yet; when it does, `CLAWS` in `lobster.conf` names them."),
        "CLAW_MOUNTS": "\n".join(mounts),
        "CLAW_ROWS": "\n".join(rows),
    }
    values.update(sister_words)
    values.update(claw_words)
    return values
