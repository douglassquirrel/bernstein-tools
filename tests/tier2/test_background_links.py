"""conduct start --background keeps the claude.ai/code link it finds, and conduct status --json carries it (Request 96, PLAN.md
"`podium` in four linked pages", Settled 221). The claude here is the stand-in; every name, folder, id and link is invented."""

import json
import os

import pytest
from conftest import tree
from test_conduct_live import claw as lone_claw
from test_conduct_live import listed, row
from test_start_background import ID, LINK, NAME, claw, ran

OTHER = "https://claude.ai/code/session_02Other"


def links_file(world, name=".bernstein/background-links.json"):
    return os.path.join(world.home, name)


def text_of(world):
    with open(links_file(world), "rb") as f:
        return f.read()


def kept(world, **more):
    with open(links_file(world, **more), encoding="utf-8") as f:
        return json.load(f)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_start_keeps_the_link_it_found_and_says_where(world):
    claw(world)
    code, out, err = world.conduct("start", "soups-tools", "--background")
    assert (code, err) == (0, "")
    assert kept(world) == {ID: {"link": LINK, "project": "soups-tools", "saved": "2026-10-18T09:40:00Z"}}
    assert f"Open it on any device: {LINK}\nIts link is kept for conduct status in {links_file(world)}.\n" in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_second_start_adds_its_link_to_the_first(world):
    claw(world)
    os.makedirs(os.path.dirname(links_file(world)))
    with open(links_file(world), "w", encoding="utf-8") as f:
        json.dump({"ffffffff": {"link": OTHER, "project": "stews-tools", "saved": "2026-10-17T09:00:00Z"}}, f)
    assert world.conduct("start", "soups-tools", "--background")[0] == 0
    assert sorted(kept(world)) == sorted([ID, "ffffffff"])


def test_with_no_link_found_nothing_is_kept_and_nothing_is_said_of_it(world):
    claw(world, logs="Remote Control connecting\n")
    code, out, _err = world.conduct("start", "soups-tools", "--background")
    assert code == 0 and "is kept for conduct status" not in out and not os.path.exists(links_file(world))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_file_that_is_damaged_is_left_as_it_is_and_the_start_goes_on_saying_why(world):
    claw(world)
    os.makedirs(os.path.dirname(links_file(world)))
    with open(links_file(world), "w", encoding="utf-8") as f:
        f.write("not json {")
    code, out, err = world.conduct("start", "soups-tools", "--background")
    assert (code, err) == (0, "")
    assert f"Its link could not be kept for conduct status: {links_file(world)} is not a JSON object" in out
    assert text_of(world) == b"not json {"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_dry_run_says_where_it_would_keep_the_link_and_writes_nothing(world):
    claw(world)
    before = tree(world.home)
    code, out, err = world.conduct("start", "soups-tools", "--background", "--dry-run")
    assert (code, err) == (0, "") and tree(world.home) == before
    assert f"Would keep its link, when it is found, in {links_file(world)}.\n" in out
    assert out.endswith("Dry run: nothing was sent or started.\n")


def test_a_start_that_is_not_a_background_one_keeps_nothing(world):
    claw(world)
    world.conduct("start", "soups-tools")
    assert not os.path.exists(links_file(world)) and not [c for c in ran(world, "claude") if c["args"][0] == "--bg"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_setting_names_the_file(world):
    claw(world)
    world.write_conf("BACKGROUND_LINKS=~/elsewhere/links.json\n")
    assert world.conduct("start", "soups-tools", "--background")[0] == 0
    assert list(kept(world, name="elsewhere/links.json")) == [ID] and not os.path.exists(links_file(world))


# --- conduct status carries it ---

def background_in(world, link_file=None, **more):
    folder = lone_claw(world, "fresh")
    world.live([listed(folder, name=NAME, status="busy", kind="background", short=ID, **more)])
    if link_file is not None:
        os.makedirs(os.path.dirname(links_file(world)), exist_ok=True)
        with open(links_file(world), "w", encoding="utf-8") as f:
            f.write(link_file if isinstance(link_file, str) else json.dumps(link_file))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_status_json_gives_a_background_session_its_kept_link(world):
    background_in(world, {ID: {"link": LINK, "project": "soups-tools", "saved": "2026-10-18T09:00:00Z"}})
    assert row(world)["live"]["link"] == LINK


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("held", [None, "not json {", {"ffffffff": {"link": LINK}},
                                  {ID: {"link": 'https://claude.ai/code/session_1"x'}}])
def test_status_json_says_the_link_is_not_known_when_it_is_not(world, held):
    background_in(world, held)
    assert row(world)["live"]["link"] is None


def test_an_interactive_session_has_no_link_in_status_json(world):
    folder = lone_claw(world, "fresh")
    world.live([listed(folder, short=ID)])
    os.makedirs(os.path.dirname(links_file(world)))
    with open(links_file(world), "w", encoding="utf-8") as f:
        json.dump({ID: {"link": LINK}}, f)
    assert "link" not in row(world)["live"]


def test_status_only_reads_the_file(world):
    background_in(world, {ID: {"link": LINK, "project": "soups-tools", "saved": "2026-10-18T09:00:00Z"}})
    before = tree(world.home), text_of(world)
    row(world)
    assert (tree(world.home), text_of(world)) == before
