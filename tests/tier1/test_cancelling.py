"""Which processes are a `conduct stop` or `conduct restart` of one project (gardener's Request 61, F): only one whose own program is conduct, or
Python running it, and whose project is that very one; never a shell that runs it, or that names the project further on. Every line is invented."""

import pytest

from bernstein import cancelling

WAITING = "waiting for the code"
PYTHON = "/opt/homebrew/Cellar/python@3.15/3.15.2/Frameworks/Python.framework/Versions/3.15/Resources/Python.app/Contents/MacOS/Python"


@pytest.mark.parametrize(("command", "verb"), [
    ("/usr/bin/python3 /Users/x/bernstein-tools/conduct stop soups --wait 600 --no-ring", "stop"),
    ("python3 ./conduct restart soups", "restart"),
    ("python3 conduct stop soups", "stop"),
    (PYTHON + " /Users/x/bernstein-tools/conduct stop --wait 600 soups", "stop"),
    ("/usr/bin/python3 -u -B /x/conduct restart --brief /x/next.md --wait=60 soups --dry-run", "restart"),
    ("/usr/bin/python3 /Users/x/My projects/bernstein-tools/conduct stop soups", "stop"),
    ("/Users/x/bernstein-tools/conduct stop soups", "stop"),
    ("conduct stop --no-ring soups", "stop"),
])
def test_conduct_itself_is_found_for_the_project_that_is_its_argument(command, verb):
    assert cancelling.running(f"  77 {command}\n", "soups") == [(77, verb)]


@pytest.mark.xfail(strict=True, reason=WAITING)
@pytest.mark.parametrize("command", [
    "/bin/zsh -c ./conduct stop soups --wait 600 && ./conduct start stews --beside",
    "/bin/zsh -c ./conduct stop stews --wait 600",
    "/bin/sh -c /usr/bin/python3 /x/conduct stop stews",
    "sh /x/conduct stop stews",
    "vim /x/conduct stop stews",
    "/usr/bin/python3 /x/other.py /x/conduct stop stews",
    "/usr/bin/python3 -c print(1) /x/conduct stop stews",
    "/usr/bin/python3 /x/conduct stop soups stews",
    "/usr/bin/python3 /x/conduct restart soups --brief stews",
    "/usr/bin/python3 /x/conduct restart --brief stews soups",
])
def test_a_shell_that_runs_it_or_one_that_only_names_the_project_is_not(command):
    assert cancelling.running(f"  77 {command}\n", "stews") == []


@pytest.mark.parametrize("line", ["", "77", "x /x/conduct stop soups", "77 /usr/bin/python3 /x/conduct stop --all", "77 /usr/bin/python3 /x/conduct stop",
                                  "77 /usr/bin/python3 /x/conduct start soups", "77 /usr/bin/python3 /x/myconduct stop soups",
                                  "77 /usr/bin/python3 /x/conduct stop soups-tools",
                                  "77 /bin/zsh -c source /h/.claude/shell-snapshots/snapshot-zsh-1.sh && eval '/x/conduct stop soups'"])
def test_nor_any_other_line(line):
    assert cancelling.running(line + "\n", "soups") == []
