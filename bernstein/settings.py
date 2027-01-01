"""bernstein's settings: ~/.bernstein.conf, then the command line, which wins."""

import argparse
import datetime
import os
import re
from types import SimpleNamespace

from bernstein import claude_accounts
from bernstein.names import NameRefused, check_name


class SettingsRefused(ValueError):
    """A setting or argument cannot be used; the message says which and why."""


EFFORTS = ("low", "medium", "high", "xhigh", "max")
MODES = ("acceptEdits", "auto", "manual", "plan")     # the permission modes a background session may be started in
NEVER_ASKING = ("bypassPermissions", "dontAsk")       # and those it never may (PLAN.md, Settled 180)

DEFAULTS = {
    "TEMPLATE": "~/projects/code/bernstein-code/templates/lobster",
    "NON_CODE_DIR": "~/projects/non-code",
    "CODE_DIR": "~/projects/code",
    "MODEL": "opus",
    "EFFORT": "high",
    "LOBSTER_MAIL": "~/projects/code/lobster-tools-code/lobster-tools/lobster-mail",
    "MAIL_ROOT": "~/projects/mail",
    "PYTHON": "/usr/bin/python3",
    "PODIUM_PORT": "8417",
    "PODIUM_LOG": "~/.bernstein/podium.log",
    "APP_SESSIONS": "~/Library/Application Support/Claude/claude-code-sessions",
    "APP_COWORK_SESSIONS": "~/Library/Application Support/Claude/local-agent-mode-sessions",
    "APP_TRANSCRIPTS": "~/.claude/projects",
    "CONTEXT_WINDOW": "1000000",
    "CONTEXT_WARN": "60",
    "CLAUDE": "claude",
    "IDLE_WARN": "60",
    "BACKGROUND_MODE": "auto",
    "BACKGROUND_ISOLATION": "none",
    "MODEL_IDS": "",
    "PS": "/bin/ps",
    "SERVER_TOOLS": "",
    "SERVER_SETTINGS": "",
    "SERVER_EVERY": "15",
    "SERVER_IDLE_WARN": "60",
    "WATCH_STATE": "~/.bernstein/watch-state.json",
    "WATCH_EVERY": "10",
    "WATCH_CARD_EVERY": "2",
    "CARD_WAIT": "10",
    "CARD_SHORT": "30",
    "RESTART_OPEN_WAIT": "900",
    "MAIL_UNREAD_WARN": "10",
    "PROBLEM_CONTEXT": "80",
    "QUESTION_WAIT": "60",
    "RESTART_GONE_WAIT": "120",
    "RESTART_REOPEN_WAIT": "60",
    "SESSION_CHECK": "~/projects/code/lobster-tools-code/lobster-tools/session-check",
    "TOKEN_PRICES": "~/.bernstein/token-prices.conf",
    "CLAUDE_MD_WARN": "40000",
    "MEMORY_WARN": "20000",
    "USAGE_READINGS": "~/.bernstein/usage-readings.jsonl",
    "USAGE_STALE": "6",
    "USD_PER_GBP": "1.33",
    "USAGE_CACHE": "5",
    "LOGIN_WARN": "3",
    "FIXED_LOAD_BUDGET": "0",
    "STARTUP_BUDGET": "0",
    "REQUEST_BUDGET": "250000",
    "GROWTH_BUDGET": "0",
    "GROWTH_STRETCH": "50",
    "LOBSTER_TOOLS_CONF": "~/.lobster-tools.conf",
    "BACKGROUND_LINKS": "~/.bernstein/background-links.json",
    "MOVE_CPU": "0.1",
    "MOVE_BYTES": "100000",
    "STILL_MINUTES": "5",
    "HELPER_MINUTES": "3",
    "LOOKS": "~/.bernstein/looks.json",
    "FIGURES": "~/.bernstein/figures.json",
    "STARTS": "~/.bernstein/starts",
    "RODS": "~/.bernstein/rods.json",
    "NETTOP": "/usr/bin/nettop",
    "OPUS_ONLY": "",
    "RATE_CHANGED": "",
    "USAGE_SOURCE": "",
    "AT_WORK": "~/.bernstein/at-work.json",
    "CHECK_STATE": "~/.bernstein/check-state.json",
    "CHECK_LOG": "~/.bernstein/check.log",
    "CHECK_EVERY": "0",
    "CHECK_LETTER": "",
    "PROJECT_ORDER": "",
    "NEEDS_ORDER": "",
    "LOAD_WORD": "",
    "ACCOUNTS": "",
}

# settings that are whole numbers: the least and the most each may be. CHECK_EVERY: over 5 minutes between two looks is a gap to conduct check
# (factorycheck.GAP), after which every wait begins again, so that from 5 up it would never do anything; 4 leaves a look too little time.
WHOLE = {"CONTEXT_WINDOW": (1000, 100000000), "CONTEXT_WARN": (1, 100), "IDLE_WARN": (1, 100000),
         "SERVER_EVERY": (1, 1440), "SERVER_IDLE_WARN": (1, 100000), "WATCH_EVERY": (1, 600),
         "WATCH_CARD_EVERY": (1, 1440), "CARD_WAIT": (1, 1440), "CARD_SHORT": (1, 1440),
         "RESTART_OPEN_WAIT": (1, 86400), "MAIL_UNREAD_WARN": (1, 1440),
         "PROBLEM_CONTEXT": (1, 100), "QUESTION_WAIT": (1, 1440), "RESTART_GONE_WAIT": (1, 3600),
         "RESTART_REOPEN_WAIT": (1, 3600), "CLAUDE_MD_WARN": (1, 1000000000), "MEMORY_WARN": (1, 1000000000),
         "USAGE_STALE": (1, 168), "USAGE_CACHE": (0, 60), "LOGIN_WARN": (1, 60),
         "FIXED_LOAD_BUDGET": (1000, 100000000), "STARTUP_BUDGET": (1000, 100000000), "REQUEST_BUDGET": (1000, 100000000),
         "GROWTH_BUDGET": (100, 1000000), "GROWTH_STRETCH": (10, 1000), "MOVE_BYTES": (1, 100000000),
         "STILL_MINUTES": (1, 1440), "HELPER_MINUTES": (1, 1440), "CHECK_EVERY": (0, 3)}

OR_NONE = ("FIXED_LOAD_BUDGET", "STARTUP_BUDGET", "GROWTH_BUDGET")       # of these, the ones that may be 0: there is none (Request 148)

PATHS = ("TEMPLATE", "NON_CODE_DIR", "CODE_DIR", "LOBSTER_MAIL", "MAIL_ROOT", "PYTHON", "PODIUM_LOG",
         "APP_SESSIONS", "APP_COWORK_SESSIONS", "APP_TRANSCRIPTS", "CLAUDE", "PS", "SERVER_TOOLS", "SERVER_SETTINGS",
         "WATCH_STATE", "TOKEN_PRICES", "SESSION_CHECK", "USAGE_READINGS", "LOBSTER_TOOLS_CONF",
         "BACKGROUND_LINKS", "LOOKS", "FIGURES", "STARTS", "RODS", "NETTOP", "USAGE_SOURCE", "AT_WORK", "CHECK_STATE", "CHECK_LOG", "PROJECT_ORDER",
         "NEEDS_ORDER", "LOAD_WORD")


def expand(value, home):
    """A leading ~ means the home folder."""
    if value == "~" or value.startswith("~/"):
        return home + value[1:]
    return value


def unquote(value):
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        return value[1:-1]
    return value


def check_effort(effort, where):
    if effort not in EFFORTS:
        raise SettingsRefused("{} must be one of {}".format(where, ", ".join(EFFORTS)))


def check_model(model, where):
    if model == "":
        raise SettingsRefused(f"{where} is empty")
    if not re.fullmatch(r"[A-Za-z0-9.-]+", model):
        raise SettingsRefused(f"{where} must be one word, such as opus or sonnet")


def model_ids(value, where="MODEL_IDS"):
    """{word: id} of the setting MODEL_IDS: the full id that each word for a model stands for where a session is started without the app (Request 156).
    An id is one that names its own word, so that a slip cannot start a session on another family."""
    found = {}
    for part in value.split():
        word, _, ident = part.partition("=")
        if not word or not ident:
            raise SettingsRefused(f'{where} must be WORD=ID, several separated by spaces, as in opus=claude-opus-5-6: "{part}" is not WORD=ID')
        if not re.fullmatch(r"[a-z]+", word) or not re.fullmatch(rf"claude-{word}-[a-z0-9.-]+(\[1m\])?", ident):
            raise SettingsRefused(f"{where}: {ident} is no {word}: the id has the word in it, as claude-opus-5-6 has opus")
        if word in found:
            raise SettingsRefused(f"{where}: {word} is named twice")
        found[word] = ident
    return found


def check_mode(mode, where):
    """A permission mode for a background session: never one that does not ask."""
    if mode in NEVER_ASKING:
        raise SettingsRefused(f"{where} must not be {mode}: it starts a session that never asks for permission; use "
                              f"{', '.join(MODES[:-1])} or {MODES[-1]}")
    if mode not in MODES:
        raise SettingsRefused(f"{where} must be one of {', '.join(MODES)}")


def check_isolation(value, where):
    """Whether a background session is left to Claude Code's worktree guard, or may edit its folder directly."""
    if value not in ("worktree", "none"):
        raise SettingsRefused(f"{where} must be worktree or none")


def check_port(port, where, shown=False):
    """A TCP port as text: a whole number from 0 (any free port) to 65535."""
    if not re.fullmatch(r"[0-9]{1,5}", port) or int(port) > 65535:
        raise SettingsRefused(f"{where} must be a whole number from 0 to 65535" + (f", not {port}" if shown else ""))


def check_opus_only(value, where):
    """The projects set-model must not lower from opus: names separated by spaces, or none (empty is allowed here,
    and set-model refuses to run on it)."""
    names = value.split()
    if value and (not names or (len(names) > 1 and "none" in names)
                  or not all(re.fullmatch(r"[a-z0-9-]+", name) for name in names)):
        raise SettingsRefused(f"{where} must be project names separated by spaces, or none")


TIMES = ("%Y-%m-%dT%H:%MZ", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d")


def time_of(value):
    """A time in UTC as a setting gives it (YYYY-MM-DDTHH:MMZ, with seconds, or a date: its midnight); None for anything else."""
    for form in TIMES:
        try:
            return datetime.datetime.strptime(value, form).replace(tzinfo=datetime.timezone.utc)
        except ValueError:
            pass
    return None


def check_time(value, where):
    """Empty (not set), or a time in UTC."""
    if value and time_of(value) is None:
        raise SettingsRefused(f"{where} must be a time in UTC, such as 2026-12-21T19:00Z, or a date")


def check_whole(value, where, low, high, or_none=False):
    """A whole number as text, from low to high; with or_none 0 too, which is none."""
    if or_none and value == "0":
        return
    if not re.fullmatch(r"[0-9]{1,9}", value) or not low <= int(value) <= high:
        raise SettingsRefused(f"{where} must be {'0 (none) or ' if or_none else ''}a whole number from {low} to {high}")


def check_rate(value, where, example="1.33"):
    """A plain decimal number over 0, as text (an exchange rate): no sign, no exponent, no comma."""
    if not re.fullmatch(r"[0-9]+(\.[0-9]+)?", value) or float(value) <= 0:
        raise SettingsRefused(f"{where} must be a number over 0, such as " + example)


def read_settings(text, home):
    """The settings from a ~/.bernstein.conf text, over the defaults, with ~ filled in."""
    found = dict(DEFAULTS)
    for number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if stripped == "" or stripped.startswith("#"):
            continue
        if "=" not in stripped:
            raise SettingsRefused(f"line {number}: not a KEY=value line: {stripped}")
        key, value = (part.strip() for part in stripped.split("=", 1))
        if key not in DEFAULTS:
            raise SettingsRefused(f"line {number}: unknown setting {key}")
        value = unquote(value)
        if key == "EFFORT":
            check_effort(value, f"line {number}: EFFORT")
        if key == "MODEL":
            check_model(value, f"line {number}: MODEL")
        if key == "PODIUM_PORT":
            check_port(value, f"line {number}: PODIUM_PORT")
        if key == "MODEL_IDS":
            model_ids(value, f"line {number}: MODEL_IDS")
        if key == "BACKGROUND_MODE":
            check_mode(value, f"line {number}: BACKGROUND_MODE")
        if key == "BACKGROUND_ISOLATION":
            check_isolation(value, f"line {number}: BACKGROUND_ISOLATION")
        if key == "MOVE_CPU":
            check_rate(value, f"line {number}: MOVE_CPU", "0.1")
        if key == "USD_PER_GBP":
            check_rate(value, f"line {number}: USD_PER_GBP")
        if key == "RATE_CHANGED":
            check_time(value, f"line {number}: RATE_CHANGED")
        if key == "OPUS_ONLY":
            check_opus_only(value, f"line {number}: OPUS_ONLY")
        if key == "ACCOUNTS":
            try:
                claude_accounts.parsed(value, home)
            except ValueError as why:
                raise SettingsRefused(f"line {number}: {claude_accounts.FORM}: {why}")
        if key in WHOLE:
            check_whole(value, f"line {number}: {key}", *WHOLE[key], or_none=key in OR_NONE)
        found[key] = value
    for key in PATHS:
        found[key] = expand(found[key], home)
    return found


INSTEAD = "Name a settings file that is there, or unset it to go by ~/.bernstein.conf"


def conf_path(env):
    """The settings file a command goes by: the one BERNSTEIN_CONF names, else ~/.bernstein.conf."""
    named = env.get("BERNSTEIN_CONF")
    if named == "":
        raise SettingsRefused(f"BERNSTEIN_CONF is set and names no file: nothing was done. {INSTEAD}")
    return named or os.path.join(env["HOME"], ".bernstein.conf")


def settings_of(env):
    """The settings every command goes by. Only the usual ~/.bernstein.conf may be missing, which gives the defaults: the real mail root and the real
    projects. A file that BERNSTEIN_CONF names must be there, for a trial with one wrong letter in it would else be carried out on the real ones."""
    path = conf_path(env)
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except (OSError, ValueError) as why:
        reason = getattr(why, "strerror", None) or "it is not text"
        if "BERNSTEIN_CONF" in env:
            raise SettingsRefused(f"BERNSTEIN_CONF names {path}, which cannot be read ({reason}): nothing was done. {INSTEAD}")
        if not isinstance(why, FileNotFoundError):
            raise SettingsRefused(f"{path} cannot be read ({reason}): nothing was done")
        text = ""
    try:
        return read_settings(text, env["HOME"])
    except SettingsRefused as why:
        raise SettingsRefused(f"{path}: {why}")


class Parser(argparse.ArgumentParser):
    """The parser of every command: what is wrong with the arguments is raised, for the command to say in its own way. No flag is taken from its first
    letters (LOBSTER-RULES.md, non-negotiable 7): a shortened one is refused, and the whole flag is named."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("allow_abbrev", False)
        super().__init__(*args, **kwargs)

    def parse_known_args(self, args=None, namespace=None):
        found, left = super().parse_known_args(args, namespace)
        flags = re.findall(r"--[a-z][a-z-]*", self.format_usage())
        whole = [flag for word in left if word.startswith("--") and word != "--" for flag in flags if flag.startswith(word.split("=")[0])]
        if whole:
            flagged = [word for word in left if word.startswith("-")]           # what else is left may be a name that is read later
            self.error(f"unrecognized arguments: {' '.join(flagged)}; a flag is written in full: {' or '.join(dict.fromkeys(whole))}")
        return found, left

    def error(self, message):
        raise SettingsRefused(message)


def parser_for_new_lobster():
    p = Parser(
        prog="new-lobster",
        description="Make a new lobster project: a non-code project and its tools project, "
        "with a mailbox each, from bernstein's lobster-project template.",
        epilog="new-lobster --check-template [--template DIR] [--show WAY FILE] checks, writing nothing, that "
        "the template renders every way these commands can render it (each kind of project, public or "
        "private, with tickets or none, with further claws or none, a non-code project for Claude Cowork "
        "or for Claude Code on the Mac) and lists each fault; --show prints one file as one way renders it.",
    )
    p.add_argument("--session", metavar="KIND", help="cowork (the default) or code: with code, the non-code "
                   "project (or with --feeler, the feeler) runs as a Claude Code session on the Mac, for work that "
                   "needs programs there; its lobster.conf says SESSION=code and its files name real paths, not "
                   "~/mnt")
    p.add_argument("name", help="the non-code project's name; the tools project is <name>-tools")
    p.add_argument("--dry-run", action="store_true", help="check and show everything, write nothing")
    p.add_argument("--public", action="store_true", help="make the tools project public (default private)")
    p.add_argument("--backlog", action="store_true", help="the project keeps tickets: set Backlog up in each "
                   "half (default: no tickets); with --render-into, render the rules of a project that keeps them")
    p.add_argument("--template", metavar="DIR", help="the lobster-project template (setting TEMPLATE)")
    p.add_argument("--non-code-dir", metavar="DIR", help="where non-code projects go (setting NON_CODE_DIR)")
    p.add_argument("--code-dir", metavar="DIR", help="where code projects go (setting CODE_DIR)")
    p.add_argument("--model", help="the model sessions must run on (setting MODEL)")
    p.add_argument("--effort", help="the effort sessions must run at (setting EFFORT)")
    p.add_argument("--render-into", metavar="DIR", help="only render the template for the pair into DIR, "
                   "a new folder, for bringing an existing pair into line; make nothing else")
    p.add_argument("--tools", metavar="NAME", help="with --render-into: the tools project's name (default <name>-tools)")
    p.add_argument("--non-code-path", metavar="DIR", help="with --render-into: where the non-code project is")
    p.add_argument("--tools-path", metavar="DIR", help="with --render-into: where the tools checkout is")
    p.add_argument("--claw", action="store_true", help="NAME is a claw, a tools project with no non-code half: "
                   "make only it (or with --render-into, render only the code half)")
    p.add_argument("--claws", metavar="NAMES", help="with --render-into: the further claws the non-code project "
                   "uses besides its home, <name>-tools or --tools, separated by spaces; with --feeler: the "
                   "claws the feeler uses")
    p.add_argument("--feeler", action="store_true", help="NAME is a feeler, a light one-off project with no "
                   "tools project of its own: make only its folder and mailbox (or with --render-into, render "
                   "only its files)")
    p.add_argument("--github-only", action="store_true", help="NAME is a project made earlier: only make its "
                   "GitHub repository (a non-code project's name: its own and its home claw's), add origin and push "
                   "main once; run it through lobster-tools' secrets run github --need GITHUB_TOKEN")
    p.add_argument("--github", action="store_true", help="when making a pair or a claw, then make its GitHub "
                   "repositories, add origin and push main once in each, as --github-only does")
    p.add_argument("--for-claw", metavar="CLAW", help="make only the non-code project NAME, a ganglion, for CLAW, a lone "
                   "claw made earlier, and set CLAW's SISTER to NAME as set-conf does (the old lobster.conf kept in "
                   "its _to_delete/); with --session, --claws, --backlog, --github, --facts-to")
    p.add_argument("--facts-to", metavar="FILE", help="with --for-claw: write the facts of the claw's changed line "
                   "there, for notice, as set-conf --facts-to does")
    return p


def options_for_new_lobster(argv, settings):
    """The options for one run of new-lobster: the flags over the settings."""
    a = parser_for_new_lobster().parse_args(argv)
    if a.facts_to is not None and a.for_claw is None:
        raise SettingsRefused("--facts-to needs --for-claw")
    if a.for_claw is not None:
        for flag, value in (("--public", a.public), ("--claw", a.claw), ("--feeler", a.feeler),
                            ("--render-into", a.render_into), ("--tools", a.tools), ("--tools-path", a.tools_path),
                            ("--non-code-path", a.non_code_path), ("--github-only", a.github_only)):
            if value not in (None, False):
                raise SettingsRefused(f"{flag} cannot be used with --for-claw, which makes a ganglion, always "
                                      "private, for a claw that exists")
        try:
            check_name(a.for_claw, claw=True)
        except NameRefused as why:
            raise SettingsRefused(f"the claw name {a.for_claw} cannot be used: {why}")
    for flag, value in (("--github-only", a.github_only), ("--feeler", a.feeler), ("--render-into", a.render_into)):
        if a.github and value:
            raise SettingsRefused(f"--github cannot be used with {flag}")
    if a.github_only:
        for flag, value in (("--public", a.public), ("--backlog", a.backlog), ("--claw", a.claw),
                            ("--feeler", a.feeler), ("--session", a.session), ("--model", a.model),
                            ("--effort", a.effort), ("--template", a.template), ("--render-into", a.render_into),
                            ("--tools", a.tools), ("--non-code-path", a.non_code_path),
                            ("--tools-path", a.tools_path), ("--claws", a.claws)):
            if value not in (None, False):
                raise SettingsRefused(f"{flag} cannot be used with --github-only, which only gives a project made "
                                      "earlier its repository")
        try:
            check_name(a.name, claw=True)
        except NameRefused as why:
            raise SettingsRefused(f"the name {a.name} cannot be used: {why}")
        return SimpleNamespace(name=a.name, github_only=True, github=False, for_claw=None, dry_run=a.dry_run,
                               non_code_dir=a.non_code_dir or settings["NON_CODE_DIR"],
                               code_dir=a.code_dir or settings["CODE_DIR"])
    if a.feeler and a.claw:
        raise SettingsRefused("--feeler cannot be used with --claw: a feeler is not a tools project")
    if a.feeler and a.backlog:
        raise SettingsRefused("--backlog cannot be used with --feeler: a feeler keeps no tickets")
    if a.session is not None:
        if a.session not in ("cowork", "code"):
            raise SettingsRefused(f"--session must be cowork or code, not {a.session or 'an empty value'}")
        if a.claw:
            raise SettingsRefused("--session cannot be used with --claw: a tools project always runs in Claude Code")
    if a.feeler and a.public:
        raise SettingsRefused("--feeler cannot be used with --public: a feeler has no tools project to publish")
    for flag, value in (("--tools", a.tools), ("--tools-path", a.tools_path)):
        if value is not None and a.feeler:
            raise SettingsRefused(f"{flag} cannot be used with --feeler, which has no home claw")
    try:
        check_name(a.name, claw=a.claw)
    except NameRefused as why:
        kind = "claw " if a.claw else "feeler " if a.feeler else ""
        raise SettingsRefused(f"the {kind}name {a.name} cannot be used: {why}")
    for flag, value in (("--tools", a.tools), ("--non-code-path", a.non_code_path), ("--tools-path", a.tools_path),
                        ("--claws", a.claws)):
        if value is not None and a.render_into is None and not (flag == "--claws" and (a.feeler or a.for_claw)):
            raise SettingsRefused(f"{flag} needs --render-into")
    for flag, value in (("--tools", a.tools), ("--non-code-path", a.non_code_path), ("--claws", a.claws)):
        if value is not None and a.claw:
            raise SettingsRefused(f"{flag} cannot be used with --claw, which has no non-code half")
    claws = (a.claws or "").split()
    for claw in claws:
        try:
            check_name(claw, claw=True)
        except NameRefused as why:
            raise SettingsRefused(f"the claw name {claw} cannot be used: {why}")
    if a.tools is not None:
        if not a.tools.endswith("-tools"):
            raise SettingsRefused(f"the tools name {a.tools} must end in -tools")
        try:
            check_name(a.tools[: -len("-tools")])
        except NameRefused as why:
            raise SettingsRefused(f"the tools name {a.tools} cannot be used: {why}")
    if a.effort is not None:
        check_effort(a.effort, "--effort")
    if a.model is not None:
        check_model(a.model, "--model")
    return SimpleNamespace(
        name=a.name,
        dry_run=a.dry_run,
        public=a.public,
        backlog=a.backlog,
        template=a.template or settings["TEMPLATE"],
        non_code_dir=a.non_code_dir or settings["NON_CODE_DIR"],
        code_dir=a.code_dir or settings["CODE_DIR"],
        model=a.model or settings["MODEL"],
        effort=a.effort or settings["EFFORT"],
        lobster_mail=settings["LOBSTER_MAIL"],
        mail_root=settings["MAIL_ROOT"],
        python=settings["PYTHON"],
        render_into=a.render_into,
        tools=a.tools,
        non_code_path=a.non_code_path,
        tools_path=a.tools_path,
        claw=a.claw,
        claws=claws,
        feeler=a.feeler,
        session=a.session or "cowork",
        github=a.github,
        github_only=False,
        for_claw=a.for_claw,
        facts_to=a.facts_to,
    )
