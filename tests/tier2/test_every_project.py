"""Every command that works on all projects, run over an invented factory with a project in trouble of each kind (gardener's Request 96, 26 December 2026; the
factory is inventedfactory.py). Of each run three things hold: the healthy projects are served; each one in trouble is served or named; and the run ends with 0
only if all were served. Where a command rightly does otherwise, this table says so in words."""

import argparse
import os

import pytest
from inventedfactory import ACCOUNT_KINDS, KINDS, Factory
from test_conduct_tokens import prices
from test_notice import notice

from bernstein import conduct


def named(factory, said):
    return {name for name in factory.names if name in said}


def told(factory, _said):
    return factory.told()


class Row:
    """argvs: the runs, the last of which is judged. served(factory, what it said): whom that run served. mail: whether messages lie unread before it.
    zero: {what is wrong: why the run may end with 0 though that one is named and not served}; unsaid: the same of one that is not even named; stops: the
    same of a trouble at which the run ends, so that a healthy one after it is named and not served."""

    def __init__(self, *argvs, served=told, mail=True, zero=None, unsaid=None, stops=None):
        self.argvs, self.served, self.mail, self.zero, self.unsaid, self.stops = argvs, served, mail, zero or {}, unsaid or {}, stops or {}


NOBODY = "nobody is there to be told: conduct reset is what it needs"
NO_PROJECT = "a mailbox with no project has no session that anybody could tell (gardener, 26 December 2026, 18:45Z)"
NOT_A_SCRAM = "none of these three is a SCRAM: whoever was not told is named, and the run ends with 0"
PASSES = "conduct ring says of each that it passes over why, and the mail lies there: that is all that it promises"
UNREADABLE = ("a name in two places", "a lobster.conf that cannot be read", "no START-HERE.txt")
REFUSED = ("a mailbox that refuses mail", "a send that hangs")
COWORK, NO_FOLDER = "a stale duty in Claude Cowork", "a stale duty in a mailbox with no project"
GONE = "a stale duty, its session gone"
QUIET = {GONE: NOBODY, NO_FOLDER: NO_PROJECT, COWORK: NOT_A_SCRAM}
NOT_SEEN_AT_WORK = "check and the rods go by the list of who is expected at work, which a project is put on once it is seen at work with nothing in the way"
OFF_THE_LIST = dict.fromkeys([*UNREADABLE, GONE, COWORK, NO_FOLDER, "dormant", "dormant, its duty stale", "its account signed out", "its account not known"],
                             NOT_SEEN_AT_WORK)
TABLE = {
    "stop": Row(("stop", "--all", "--keep"), zero={GONE: NOBODY, NO_FOLDER: NO_PROJECT}),
    "ring": Row(("ring", "--all"), served=lambda factory, _said: factory.rung(),
                zero=dict.fromkeys([*UNREADABLE, GONE, COWORK, NO_FOLDER, "two sessions in its folder"], PASSES)),
    "dormant": Row(("dormant", "--all"), zero=QUIET),
    "wake": Row(("wake", "--all")),
    "dream": Row(("dream", "--all"), zero=QUIET),
    "status": Row(("status",), served=named),
    "waiting": Row(("waiting",), served=named),
    "tokens": Row(("tokens", "--all"), served=named, mail=False),
    "check": Row(("check",), ("check",), served=named, mail=False, unsaid=OFF_THE_LIST),
    "rods in": Row(("check",), ("rods", "in"), served=lambda factory, _said: factory.paced(), mail=False, unsaid=OFF_THE_LIST,
                   zero={"at the relaxed pace, in a turn that does not end": "it is at that pace already, and that is said"}),
    "rods out": Row(("check",), ("rods", "in"), ("rods", "out"), served=named, mail=False, unsaid={
        **OFF_THE_LIST, "at the relaxed pace, in a turn that does not end": "rods in left it as it was, and said that rods out would"}),
    "notice": Row(("--subject", "Notice: x", "--body", "BODY"), mail=False, stops=dict.fromkeys(REFUSED, "a notice ends at the first mailbox that fails and "
                  "names who is left; the same line run again passes over those that have it")),
}
WAITING = {*((verb, what) for verb in ("dormant", "wake", "dream") for what in REFUSED), ("dormant", COWORK), ("dormant", NO_FOLDER),
           ("dream", COWORK), ("dream", NO_FOLDER), ("dream", GONE)}


def cases():
    """Each command with each trouble."""
    return [pytest.param(command, what, marks=[pytest.mark.xfail(strict=True, reason="waiting for the code")] if (command, what) in WAITING else [])
            for command in TABLE for what in KINDS]


def run(world, factory, argv):
    if argv[0] != "--subject":
        return world.conduct(*argv)
    body = os.path.join(world.home, "body.md")
    with open(body, "w", encoding="utf-8") as f:
        f.write("News.\n")
    return notice(world, *argv[:-1], body, *factory.names)


def judged(world, factory, command):
    """What is wrong with the run of a command, by the three rules; [] where nothing is."""
    row = TABLE[command]
    prices(world)
    if row.mail:
        factory.mail()
    for argv in row.argvs:
        code, out, err = run(world, factory, argv)
    said, wrong = out + err, []
    served = row.served(factory, said)
    ends = any(what in row.stops for what in factory.troubles.values())
    wrong += [f"{name}, a healthy one, was not served" for name in factory.healthy if name not in served and not (ends and name in said)]
    for name, what in factory.troubles.items():
        if name not in served and name not in said and what not in row.unsaid:
            wrong.append(f"{name}, {what}, was neither served nor named")
        elif name not in served and code == 0 and what not in row.zero and what not in row.unsaid:
            wrong.append(f"{name}, {what}, was not served, and the run ended with 0")
        if name in served and what in {**row.zero, **row.unsaid} and len(factory.troubles) == 1 and code == 0:
            wrong.append(f"{name}, {what}, was served: the table excuses what needs no excuse")
    return [*wrong, *([said] if wrong else []), *(["Traceback"] if "Traceback" in said else [])]


@pytest.mark.parametrize("command, what", cases())
def test_one_in_trouble_between_two_healthy_ones(world, monkeypatch, command, what):
    assert judged(world, Factory(world, monkeypatch, [what], accounts=what in ACCOUNT_KINDS), command) == []


@pytest.mark.parametrize("command, what", cases())
def test_one_in_trouble_before_them_with_each_healthy_one_on_an_account_of_its_own(world, monkeypatch, command, what):
    assert judged(world, Factory(world, monkeypatch, [what], first=True, accounts=True), command) == []


@pytest.mark.parametrize("command", [pytest.param(command, marks=[pytest.mark.xfail(strict=True, reason="waiting for the code")] if any(
    command == one for one, _what in WAITING) else []) for command in TABLE])
def test_all_troubles_at_once(world, monkeypatch, command):
    assert judged(world, Factory(world, monkeypatch, list(KINDS), accounts=True), command) == []


def test_every_command_with_all_is_in_the_table():
    verbs = next(action for action in conduct.parser()._actions if isinstance(action, argparse._SubParsersAction)).choices
    assert {verb for verb, one in verbs.items() if "--all" in one._option_string_actions} <= set(TABLE)
