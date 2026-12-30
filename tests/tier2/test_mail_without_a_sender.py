"""A file or a folder put in a mailbox by hand is listed with no sender (tests/stray.py): every command that reads the list goes on with the rest of
it (Request 111, point 1). lobster-mail, claude and ps are the stand-ins; every project, session and message is invented."""

import json
import os
import signal

import pytest
from conftest import NOW
from test_conduct_cancel import BOX, RANG, WORKING, claw, mail, sends, signals  # noqa: F401
from test_conduct_check import SOUPS, Factory, at, iso
from test_conduct_live import listed
from test_conduct_status import entry
from test_conduct_waiting import lists
from test_conduct_watch import minutes_ago, soups, watch
from test_ring_verb import NOTICE, ran

from tests.stray import BOTH, stray_file, stray_folder


def in_box(world, box, *strays):
    """Put these beside what `lobster-mail list --BOX` prints for soups-tools already."""
    path = os.path.join(world.bin, f"list-{box}-{BOX}.json")
    before = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            before = json.load(f)
    lists(world, box, BOX, [*strays, *before])


@pytest.mark.parametrize("box", ["new", "open", "done"])
def test_cancel_takes_a_stop_back_beside_them(world, signals, box):  # noqa: F811
    claw(world, "fresh", pace="relaxed")
    mail(world, ("m1", 28))
    in_box(world, box, *(dict(stray, box=box) for stray in BOTH))
    world.processes(WORKING)
    code, out, err = world.conduct("cancel", BOX)
    assert (code, err) == (0, "") and signals.sent == [(4242, signal.SIGTERM)]
    assert out == ("Ended conduct stop soups-tools (process 4242).\n"
                   "Sent the withdrawal of the Stop of 09:12Z (m1) to soups-tools.\n" + RANG)
    assert len(sends(world)) == 1


def test_ring_all_rings_the_projects_after_the_one_that_has_them(world):
    names = ["pies-tools", "soups-tools", "stews-tools"]
    folders = {name: world.project(name, "code", sister="") for name in names}
    world.listing([entry(name, "fresh") for name in names])
    world.live([dict(listed(folders[name], name=f"{name} session", status="idle"), sessionId=f"{n:08d}-0000-4000-8000-000000000000", pid=4000 + n)
                for n, name in enumerate(names)])
    for name in names:
        lists(world, "new", name, BOTH if name == "soups-tools" else NOTICE)
    code, out, err = world.conduct("ring", "--all")
    assert (code, err) == (0, "")
    assert out == ('Rang pies-tools\'s session ("pies-tools session", idle): the line was delivered.\n'
                   "Passed over: soups-tools: nothing from bernstein waits unread for it.\n"
                   'Rang stews-tools\'s session ("stews-tools session", idle): the line was delivered.\n')
    assert len(ran(world, "-p")) == 2


def test_waiting_reports_every_project_and_lists_what_bernstein_was_left(world):
    world.repo(world.project("recipes-tools", "code", sister=""))
    world.mailboxes(["bernstein", "recipes-tools"])
    lists(world, "new", "recipes-tools", [*BOTH, *NOTICE])
    lists(world, "new", "bernstein", BOTH)
    code, out, err = world.conduct("waiting")
    assert (code, err) == (0, "")
    assert out == ("no sender (put in the mailbox by hand, or not to be read)\n"
                   '  To bernstein, unread: "note.md" (sent 2026-10-18T09:00:00Z)\n'
                   '  To bernstein, unread: "folder cannot be read: Is a directory" (sent 2026-10-18T09:00:00Z)\n'
                   "\n"
                   "recipes-tools\n"
                   '  From bernstein, unread: "Notice: on battery" (sent 2026-10-18T09:30:00Z)\n'
                   "\n"
                   "Waiting: 0 commits not pushed, 0 files uncommitted, 1 message from bernstein not dealt with, "
                   "2 messages to bernstein not closed.\n"
                   "Nothing waiting in 1 project and 0 other repositories.\n")
    code, out, err = world.conduct("waiting", "--json")
    assert (code, err) == (0, "")
    assert {p["name"]: [m["id"] for m in p["to_bernstein"]] for p in json.loads(out)["projects"]} == {
        "bernstein": [], "no sender": ["note", "folder"], "recipes-tools": []}


def left(factory, *strays):
    """These wait unread in soups-tools' mailbox, with nothing else."""
    lists_new = os.path.join(factory.world.bin, f"check-{SOUPS}.json")
    with open(lists_new, "w", encoding="utf-8") as f:
        json.dump(strays, f)
    factory.boxes[SOUPS]["new"] = len(strays)


def test_check_counts_a_file_left_unread_as_mail_and_says_it_has_no_sender(world):
    factory = Factory(world).has(SOUPS, "idle")
    factory.look(0)
    left(factory, stray_file(date=iso(-30)))
    factory.look(3)
    code, out, err = factory.look(6)                    # over the five minutes that an idle session's mail may wait
    assert (code, err) == (0, "")
    assert '1 message unread, for 36 minutes ("note.md" from no sender)' in out


def test_check_wakes_nobody_for_what_nobody_can_claim(world):
    factory = Factory(world).has(SOUPS, "idle")
    factory.look(0)
    left(factory, stray_folder(date=iso(-30)))
    for minutes in (4, 8, 12, 16, 20, 24, 28):
        assert factory.look(minutes) == (0, (f"{at(minutes):%Y-%m-%dT%H:%MZ}: 1 expected at work, 1 awake.\n"
                                            "soups-tools: awake (idle, its mail watch running), 10%\nsoups-tools: 1 thing in its mailbox cannot be read, so "
                                            f"nobody is told of it: look in {world.mail}/soups-tools/new\n"), "")
    assert factory.did() == []


@pytest.mark.parametrize("count, words", [(1, "1 thing in its mailbox cannot be read"), (2, "2 things in its mailbox cannot be read")])
def test_check_says_that_something_there_cannot_be_read_and_wakes_nobody_for_it(world, count, words):
    factory = Factory(world).has(SOUPS, "idle")
    factory.look(0)
    left(factory, *[stray_folder(date=iso(-30))] * count)
    code, out, err = factory.look(28)
    assert (code, err) == (0, "") and f"soups-tools: {words}, so nobody is told of it: look in {world.mail}/soups-tools/new\n" in out
    assert factory.did() == [] and "soups-tools: awake (idle, its mail watch running)" in out
    left(factory)
    assert "cannot be read" not in factory.look(32)[1]


def test_watch_says_what_waits_unread_in_a_project_s_mailbox(world):
    soups(world)
    world.new_mail(BOX, json.dumps([stray_file(date=minutes_ago(11)), stray_folder(date=minutes_ago(12))]))
    code, out, err = watch(world, BOX)
    assert (code, err) == (0, "")
    assert 'soups-tools: mail waits unread for 11 minutes: "note.md" from no sender' in out
    assert 'soups-tools: mail waits unread for 12 minutes: "folder cannot be read: Is a directory" from no sender' in out


def test_watch_reads_bernstein_s_mail_beside_them(world):
    soups(world)
    world.new_mail("bernstein", json.dumps([*BOTH, {"id": "m1", "from": BOX, "date": f"{NOW:%Y-%m-%dT%H:%M:%SZ}", "subject": "Re: Request 7",
                                                    "box": "new"}]))
    code, out, err = watch(world, BOX)
    assert (code, err) == (0, "")
    assert 'mail to bernstein: "Re: Request 7"' in out and "note.md" not in out
