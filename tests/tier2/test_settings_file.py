"""Which settings file a command goes by (PLAN.md, gardener's Request 61, C): the one BERNSTEIN_CONF names, which must be there and readable, or
~/.bernstein.conf, which may be missing. A name that leads nowhere stops every command, for the defaults are the real mail root and the real projects."""

import datetime
import importlib
import inspect
import io
import os

import pytest
from conftest import NOW

from bernstein import settings

waiting = pytest.mark.xfail(strict=True, reason="waiting for the code")
COMMANDS = {
    "conduct": ("conduct", ["stop", "--all"]),
    "conduct reset": ("conduct", ["reset", "soups-tools"]),
    "conform": ("conform", ["soups-tools"]),
    "drop-backlog": ("dropbacklog", ["soups-tools"]),
    "local-history": ("localhistory", ["soups-tools"]),
    "manifest": ("manifest", ["save", "/no/such/folder/out.txt", "soups-tools"]),
    "new-lobster": ("newlobster", ["stews"]),
    "new-lobster --check-template": ("newlobster", ["--check-template"]),
    "notice": ("notice", ["--subject", "x", "--body", "BODY", "soups-tools"]),
    "podium": ("podium", []),
    "promote-lobster": ("promote", ["soups-tools", "stews"]),
    "rename-lobster": ("rename", ["soups-tools", "stews-tools"]),
    "set-conf": ("setconf", ["soups-tools", "PACE=x"]),
    "set-model": ("setmodel", ["--as", "stews", "soups-tools", "MODEL=sonnet"]),
}
EVERY = pytest.mark.parametrize("name", COMMANDS)


def run(world, name, conf, argv=None):
    """The command's own main, with BERNSTEIN_CONF as given (None: not set)."""
    module, usual = COMMANDS[name]
    main = importlib.import_module(f"bernstein.{module}").main
    env = {"PATH": world.bin + os.pathsep + "/usr/bin:/bin", "HOME": world.home}
    if conf is not None:
        env["BERNSTEIN_CONF"] = conf
    out, err = io.StringIO(), io.StringIO()
    given = {"env": env, "out": out, "err": err, "today": datetime.date(2026, 10, 18) if module == "newlobster" else NOW, "now": NOW, "sleep": lambda s: None,
             "serve": lambda server: None, "conduct": os.path.join(world.bin, "conduct")}
    code = main(list(usual if argv is None else argv), **{key: value for key, value in given.items() if key in inspect.signature(main).parameters})
    return code, out.getvalue(), err.getvalue()


@pytest.fixture
def real(world):
    """What stands for the real factory: a project and a session on duty in the folders the defaults name."""
    world.project("soups-tools", "code", sister="")
    world.duty({"soups-tools": "fresh"})
    return world


def write(path, data):
    with open(path, "wb") as f:
        f.write(data)


def everything(world):
    """Every file under the home folder, with its bytes."""
    found = {}
    for folder, _folders, files in os.walk(world.home):
        for name in files:
            with open(os.path.join(folder, name), "rb") as f:
                found[os.path.join(folder, name)] = f.read()
    return found


@waiting
@EVERY
def test_a_name_that_leads_nowhere_stops_every_command_with_nothing_run_or_written(real, name):
    before, path = everything(real), os.path.join(real.home, "scrach", "bernstein.conf")
    code, out, err = run(real, name, path)
    assert (code, out) == (2, "") and "Traceback" not in err
    assert err.endswith(f"BERNSTEIN_CONF names {path}, which cannot be read (No such file or directory): nothing was done. "
                        "Name a settings file that is there, or unset it to go by ~/.bernstein.conf\n")
    assert real.calls() == [] and everything(real) == before


@waiting
@pytest.mark.parametrize("spoil, why", [
    (lambda path: os.mkdir(path), "Is a directory"),
    (lambda path: write(path, b"# caf\xe9\n"), "it is not text"),
    (lambda path: (write(path, b""), os.chmod(path, 0)), "Permission denied")], ids=["a folder", "not text", "shut"])
def test_one_that_cannot_be_read_stops_it_too(real, tmp_path, spoil, why):
    path = str(tmp_path / "mine.conf")
    spoil(path)
    code, out, err = run(real, "conduct", path)
    assert (code, out) == (2, "") and f"BERNSTEIN_CONF names {path}, which cannot be read ({why})" in err and real.calls() == []


@waiting
@EVERY
def test_an_empty_name_is_not_taken_for_none(real, name):
    code, out, err = run(real, name, "")
    assert (code, out) == (2, "") and err.endswith("BERNSTEIN_CONF is set and names no file: nothing was done. Name a settings file that is there, or unset it "
                                                   "to go by ~/.bernstein.conf\n")
    assert real.calls() == []


@waiting
def test_with_no_name_the_usual_file_is_gone_by_and_may_be_missing(real):
    assert settings.settings_of({"HOME": real.home})["MAIL_ROOT"] == real.mail
    with open(os.path.join(real.home, ".bernstein.conf"), "w", encoding="utf-8") as f:
        f.write("MAIL_ROOT=~/another\n")
    assert settings.settings_of({"HOME": real.home})["MAIL_ROOT"] == os.path.join(real.home, "another")


@waiting
@pytest.mark.parametrize("text, why", [(b"# caf\xe9\n", "it is not text"), (None, "Is a directory")])
def test_the_usual_file_when_it_is_there_and_cannot_be_read_stops_it_in_words(real, text, why):
    path = os.path.join(real.home, ".bernstein.conf")
    if text is None:
        os.mkdir(path)
    else:
        with open(path, "wb") as f:
            f.write(text)
    code, out, err = run(real, "conduct", None)
    assert (code, out) == (2, "") and err.endswith(f"{path} cannot be read ({why}): nothing was done\n") and real.calls() == []


@waiting
def test_a_setting_that_cannot_be_used_is_said_with_the_file_it_is_in(tmp_path):
    path = tmp_path / "mine.conf"
    path.write_text("NO_SUCH=1\n", encoding="utf-8")
    with pytest.raises(settings.SettingsRefused, match="unknown setting NO_SUCH") as refused:
        settings.settings_of({"HOME": "/h", "BERNSTEIN_CONF": str(path)})
    assert str(refused.value) == f"{path}: line 1: unknown setting NO_SUCH"


@pytest.mark.parametrize("name", [n for n in COMMANDS if n != "conduct reset"])
def test_help_is_given_whatever_the_name(real, name):
    code, out, err = run(real, name, "/no/such/file", ["--help"])
    assert (code, err) == (0, "") and out.startswith("usage: ")


@waiting
def test_no_command_reads_the_settings_file_in_a_way_of_its_own():
    """The fault came from the same lines in twelve places, so this one looks at the code: only settings.py may ask for the variable."""
    import bernstein
    folder = os.path.dirname(bernstein.__file__)
    named = {}
    for name in sorted(os.listdir(folder)):
        if name.endswith(".py"):
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                count = f.read().count('env.get("BERNSTEIN_CONF")')
            if count:
                named[name] = count
    assert named == {"settings.py": 1}
