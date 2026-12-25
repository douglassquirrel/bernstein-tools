"""Request 140, read from real files and the stand-ins: `start_waiting` in conduct status --json, the setting NEEDS_ORDER, and podium's page with
them. Everything is invented."""

import json
import os

import pytest
from conftest import NOW
from test_conduct_live import listed
from test_conduct_status import entry

from bernstein import podium
from bernstein.settings import read_settings

START = ("bernstein", "2026-10-18T09:20:00Z", "Start: soups-tools")


def rows(world, mail=(START,), alive=False, new=1, kind="code", name="soups-tools"):
    folder = world.project(name, kind, sister="" if kind == "code" else "soups-tools")
    world.listing([entry(name, None, new=new)])
    world.waiting(list(mail))
    world.live([listed(folder)] if alive else [])
    code, out, err = world.conduct("status", "--json")
    assert (code, err) == (0, "")
    (row,) = [r for r in json.loads(out)["mailboxes"] if r["mailbox"] == name]
    return row


def checks(world):
    return [c for c in world.calls() if c["prog"] == "lobster-mail" and c["args"][0] == "check"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_start_still_unread_with_no_session_alive_is_given_with_the_forms_link(world):
    row = rows(world, mail=(("bernstein", "2026-10-18T09:00:00Z", "Start: soups-tools"), START))
    found = row["start_waiting"]
    assert found["sent"] == "2026-10-18T09:20:00Z" and found["link"].startswith("claude://code/new?folder=")
    assert world.conduct("start", "soups-tools", "--again", "--dry-run")[1].count(found["link"]) == 1          # the very link start opens


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_there_is_none_with_a_session_alive_or_no_such_mail_and_the_mailbox_is_read_only_where_there_is_new_mail(world):
    assert rows(world, alive=True)["start_waiting"] is None and checks(world) == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_other_mail_is_no_start(world):
    assert rows(world, mail=(("pies-tools", "2026-10-18T09:20:00Z", "Start: soups-tools"),
                             ("bernstein", "2026-10-18T09:21:00Z", "Stop: hand over")))["start_waiting"] is None


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_mailbox_with_nothing_new_is_not_read(world):
    assert rows(world, new=0)["start_waiting"] is None and checks(world) == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_mailbox_that_cannot_be_read_breaks_nothing_and_is_said(world):
    world.project("soups-tools", "code", sister="")
    world.listing([entry("soups-tools", None, new=1)])
    world.live([])
    with open(os.path.join(world.bin, "check.json"), "w", encoding="utf-8") as f:
        f.write("not json")
    code, out, err = world.conduct("status", "--json")
    assert code == 0 and json.loads(out)["mailboxes"][0]["start_waiting"] is None and "soups-tools" in err


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_with_the_listing_of_sessions_unread_nothing_is_said_to_wait(world):
    world.project("soups-tools", "code", sister="")
    world.listing([entry("soups-tools", None, new=1)])
    world.waiting([START])
    world.live("not the listing")
    assert json.loads(world.conduct("status", "--json")[1])["mailboxes"][0]["start_waiting"] is None and checks(world) == []


def panel(world, path):
    env = {"PATH": world.bin, "HOME": world.home, "BERNSTEIN_CONF": world.conf}
    return podium.Panel(os.path.join(world.bin, "conduct"), env, lambda: NOW, os.path.join(world.home, "podium.log"), needs_path=path)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_order_is_read_afresh_from_the_file_each_time(world, tmp_path):
    path = tmp_path / "an order.txt"
    path.write_text("# mine\n\npies-tools\n  soups-tools  \n", encoding="utf-8")
    p = panel(world, str(path))
    assert p.needs_order() == {"names": ["pies-tools", "soups-tools"], "why": None}
    path.write_text("soups-tools\n", encoding="utf-8")
    assert p.needs_order()["names"] == ["soups-tools"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_no_setting_and_a_file_that_cannot_be_read_say_why(world, tmp_path):
    assert panel(world, "").needs_order() == {"names": None, "why": "no order file is set (NEEDS_ORDER)"}
    assert panel(world, str(tmp_path / "none")).needs_order() == {
        "names": None, "why": "the order file could not be read (No such file or directory)"}
    (tmp_path / "latin").write_bytes(b"\xff\xfe\xff")
    assert panel(world, str(tmp_path / "latin")).needs_order() == {"names": None, "why": "the order file could not be read (it is not text)"}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_setting_reaches_the_page_on_now_and_on_the_strip(world, tmp_path):
    top = {"mailboxes": []}
    for query in ("", "&strip=1"):
        seen = []

        def order(seen=seen):
            seen.append(1)
            return {"names": [], "why": None}
        assert podium.respond("GET", f"/?t=k{query}", "k", lambda: (top, None), NOW, order=order)[0] == 200 and seen == [1]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_setting_is_a_path_empty_by_default():
    assert read_settings("", "/h")["NEEDS_ORDER"] == ""
    assert read_settings("NEEDS_ORDER=~/an order.txt\n", "/h")["NEEDS_ORDER"] == "/h/an order.txt"
