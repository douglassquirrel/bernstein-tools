"""conduct cancel and ring, set-conf and drop-backlog take no mailbox for one with nobody on duty of which that cannot be told: one that lobster-mail
cannot read or passes over, or whose duty changes at every look. That of a project they were not asked about holds them back no more. Everything is
invented."""

import os

import pytest
from conftest import tree
from test_conduct_cancel import SUBJECT, WORKING, claw, mail, nothing_done, sends, signals  # noqa: F401
from test_conduct_live import listed
from test_conduct_status import entry
from test_conduct_waiting import lists
from test_drop_backlog import drop, unused
from test_ring_verb import NOTICE, ran
from test_set_conf import pair, setconf
from test_stop_reaches_everybody import CHANGED, PIES, SOUPS, STEWS, troubled


def in_doubt(world, name, trouble, skipped, *others):
    """This trouble, with that mailbox for the invented one's, beside others with nobody on duty."""
    world.listing([*(entry(other) for other in others), *(dict(one, mailbox=name) for one in trouble)], skipped=[name] if skipped else [])


def not_known(name, why):
    return f"whether a session is on duty for {name} is not known: {why}; "


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@troubled
def test_cancel_ends_and_sends_nothing(world, signals, trouble, skipped, why):  # noqa: F811
    claw(world)
    mail(world, ("m1", 28))
    world.processes(WORKING)
    in_doubt(world, SOUPS, trouble, skipped)
    assert world.conduct("cancel", SOUPS) == (4, "", f"conduct: {not_known(SOUPS, why)}nothing was ended or sent\n")
    nothing_done(world, signals)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_cancel_says_that_no_withdrawal_was_sent_where_it_cannot_be_told_after_a_process_was_ended(world, signals):  # noqa: F811
    claw(world)
    mail(world, ("m1", 28))
    world.processes(WORKING)
    code, _out, err = world.conduct("cancel", SOUPS, sleep=lambda seconds: world.listing([entry(SOUPS, changing=True)]))
    assert code == 4 and len(signals.sent) == 1 and sends(world) == []
    assert err.startswith(f"conduct: {not_known(SOUPS, CHANGED)}".rstrip("; ")) and "no withdrawal was sent: run conduct cancel soups-tools again" in err


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_cancel_goes_on_beside_anothers_changing_duty(world, signals):  # noqa: F811
    claw(world)
    mail(world, ("m1", 28))
    world.processes(WORKING)
    world.listing([entry(SOUPS, "fresh"), entry(PIES, changing=True)])
    code, _out, err = world.conduct("cancel", SOUPS)
    assert (code, err) == (0, "") and [c["args"][c["args"].index("--subject") + 1] for c in sends(world)] == [SUBJECT]


def rung_three(world, trouble, skipped):
    folders = {name: world.project(name, "code", sister="") for name in (PIES, SOUPS, STEWS)}
    world.listing([entry(PIES, "fresh"), *trouble, entry(STEWS, "fresh")], skipped=skipped)
    world.live([dict(listed(folders[name], name=f"{name} session", status="idle"), sessionId=f"{n:08d}-0000-4000-8000-000000000000", pid=4000 + n)
                for n, name in enumerate(folders)])
    for name in folders:
        lists(world, "new", name, NOTICE)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@troubled
@pytest.mark.parametrize("whom", [("--all",), (PIES, SOUPS, STEWS)])
def test_ring_rings_the_others_and_names_the_one_in_doubt(world, trouble, skipped, why, whom):
    rung_three(world, trouble, skipped)
    code, out, err = world.conduct("ring", *whom)
    assert (code, err) == (6, f"conduct: {SOUPS} was not rung: {why}\n") and len(ran(world, "-p")) == 2
    assert f"Rang {PIES}'s session" in out and f"Rang {STEWS}'s session" in out and SOUPS not in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@troubled
def test_set_conf_changes_nothing(world, trouble, skipped, why):
    folder = pair(world)
    before = tree(folder)
    in_doubt(world, "recipes", trouble, skipped, "recipes-tools")
    for dry in ((), ("--dry-run",)):
        assert setconf(world, *dry, "recipes", "MODEL=fable") == (4, "", f"set-conf: {not_known('recipes', why)[:-2]}\n  nothing was changed\n")
    assert tree(folder) == before


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@troubled
def test_drop_backlog_moves_nothing(world, trouble, skipped, why):
    folder = unused(world, "recipes", "non-code")
    unused(world, "recipes-tools", "code")
    before = tree(folder)
    in_doubt(world, "recipes-tools", trouble, skipped, "recipes")
    code, out, err = drop(world, "recipes", "recipes-tools")
    assert (code, out) == (4, "") and err.startswith(f"drop-backlog: {not_known('recipes-tools', why)}") and tree(folder) == before


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_both_go_on_beside_anothers_changing_duty(world):
    pair(world)
    world.listing([entry("recipes"), entry(PIES, changing=True)])
    assert setconf(world, "recipes", "MODEL=fable")[0] == 0
    folder = unused(world, "menus", "non-code")
    world.listing([entry("menus"), entry(PIES, changing=True)])
    assert drop(world, "menus")[0] == 0 and not os.path.isdir(os.path.join(folder, "backlog"))
