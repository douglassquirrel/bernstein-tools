"""GITHUB_TOKEN reaches curl on its standard input, and no program in its environment: not pip, backlog, git and its hooks, nor curl itself
(gardener's Request 61, D). The programs are the stand-ins; every name and token is invented."""

import os

import conftest
import pytest
from test_new_lobster_for_claw import lone_claw
from test_new_lobster_github import SHA, account, claw, created, run
from test_promote_lobster import NEW, a_feeler
from test_rename_lobster import hub, voice

WAITING = "waiting for the code"
TOKEN = "ghp_invented0token"


@pytest.fixture
def started(monkeypatch):
    """[(the program, the environment it was started with)] for every program started from now on; None is this process's own."""
    seen, real = [], conftest.standin.answer

    def answer(stub, args, how, given):
        seen.append((os.path.basename(args[0]), how.get("env")))
        return real(stub, args, how, given)
    monkeypatch.setattr(conftest.standin, "answer", answer)
    return seen


def holding(started):
    """The programs that could read the token, or this process's own environment."""
    return sorted({prog for prog, env in started if env is None or TOKEN in "\n".join(env.values()) or "GITHUB_TOKEN" in env})


def on_github(world, *names):
    account(world)
    for name in names:
        created(world, name)
    world.git_answers(rev_parse=SHA + "\n", ls_remote=f"{SHA}\trefs/heads/main\n")


def told(world):
    """Whether each curl was told the token on its standard input."""
    curls = [c for c in world.calls() if c["prog"] == "curl"]
    return bool(curls) and all(TOKEN in c["stdin"] for c in curls)


@pytest.mark.xfail(strict=True, reason=WAITING)
@pytest.mark.parametrize("argv", [("brine", "--github"), ("brine-tools", "--claw", "--github")])
def test_a_making_run_with_github_gives_no_program_the_token(world, started, argv):
    on_github(world, "brine", "brine-tools")
    code, _out, err = run(world, *argv, token=TOKEN)
    assert (code, err) == (0, "") and told(world)
    assert {"git", "lobster-mail", "pip", "curl"} <= {prog for prog, _env in started} and holding(started) == []


@pytest.mark.xfail(strict=True, reason=WAITING)
def test_nor_does_one_for_a_claw(world, started):
    lone_claw(world)
    on_github(world, "soups")
    code, _out, err = run(world, "--for-claw", "soups-tools", "--github", "soups", token=TOKEN)
    assert (code, err) == (0, "") and told(world) and holding(started) == []


@pytest.mark.xfail(strict=True, reason=WAITING)
def test_nor_does_github_only(world, started):
    claw(world)
    on_github(world, "recipes-tools")
    code, _out, err = run(world, "--github-only", "recipes-tools", token=TOKEN)
    assert (code, err) == (0, "") and told(world) and holding(started) == []


@pytest.mark.xfail(strict=True, reason=WAITING)
def test_nor_does_a_run_without_github_where_the_token_happens_to_be_there(world, started):
    code, _out, err = run(world, "brine-tools", "--claw", token=TOKEN)
    assert (code, err) == (0, "") and started and holding(started) == []


@pytest.mark.xfail(strict=True, reason=WAITING)
@pytest.mark.parametrize("more", [("--github",), ()])
def test_nor_does_rename_lobster(world, started, more):
    voice(world)
    hub(world)
    code, _out, _err = world.rename("voice-tools", "cast-tools", *more, token=TOKEN)
    assert code == 0 and told(world) == bool(more) and {"git", "lobster-mail"} <= {prog for prog, _env in started} and holding(started) == []


@pytest.mark.xfail(strict=True, reason=WAITING)
def test_nor_does_promote_lobster_which_makes_a_claw_too(world, started, monkeypatch):
    a_feeler(world)
    whole = world.env
    monkeypatch.setattr(world, "env", lambda: dict(whole(), GITHUB_TOKEN=TOKEN))
    code, _out, _err = world.promote("trial", NEW)
    assert code == 0 and "pip" in {prog for prog, _env in started} and holding(started) == []
