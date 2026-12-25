"""No command takes a flag from its first letters (LOBSTER-RULES.md, non-negotiable 7): it is refused with exit 2, the whole flag is named, and nothing
is run. Each is run as the program it is."""

import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("argv, whole", [
    (("new-lobster", "--dry", "soups"), "--dry-run"),
    (("new-lobster", "--check-template", "--sho", "code", "PLAN.md"), "--show"),
    (("conform", "--siz", "--all"), "--sizes"),
    (("set-conf", "soups-tools", "SESSION=code", "--dry"), "--dry-run"),
    (("drop-backlog", "soups-tools", "--dry"), "--dry-run"),
    (("local-history", "--dry", "/no/such/folder"), "--dry-run"),
    (("manifest", "compare", "a", "b", "--expect"), "--expect-only"),
    (("notice", "--subject", "s", "--body", "b", "--dry", "soups-tools"), "--dry-run"),
    (("podium", "--no-op"), "--no-open"),
    (("podium", "--por=8500"), "--port"),
    (("set-model", "--as", "soups-tools", "--dry", "MODEL=opus"), "--dry-run"),
    (("rename-lobster", "soups-tools", "pies-tools", "--dry"), "--dry-run"),
    (("promote-lobster", "--dry", "agents", "pies"), "--dry-run"),
    (("conduct", "restart", "soups-tools", "--wai", "30"), "--wait"),
    (("conduct", "start", "soups-tools", "--b"), "--brief or --background or --beside")])
def test_a_shortened_flag_is_refused_and_the_whole_one_named(world, argv, whole):
    world.project("soups-tools", "code", sister="")
    _ = world.template
    done = subprocess.run([sys.executable, os.path.join(HERE, argv[0]), *argv[1:]], env=world.env(), capture_output=True, text=True, check=False, timeout=5)
    assert (done.returncode, done.stdout) == (2, "") and "unrecognized arguments: " in done.stderr
    assert f"; a flag is written in full: {whole} (" in done.stderr, done.stderr
    assert world.calls() == []
