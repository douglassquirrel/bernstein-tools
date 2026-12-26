"""conduct tokens, startup and growth with projects on a further Claude account (Request 155, piece 4): each project's figures come from its own account's
folder, what it did on another account before it was moved is a row of its own, and each account's sum is apart, since each has an allowance of its own.
Accounts, projects, sessions and prices are invented."""

import json
import os
import shutil

import pytest
from conftest import tree
from test_conduct_growth import works
from test_conduct_startup import ONE, TWO, session
from test_conduct_tokens import named, prices, reply, store, transcript
from test_other_account import SOUPS, STEWS
from test_two_accounts import alive, asked, two

ON = f"{STEWS}, on the Claude account second"


def on_second(world, account, path):
    """Moves a transcript just made to the further account's folder."""
    there = os.path.join(account, "projects", os.path.relpath(path, store(world)))
    os.makedirs(os.path.dirname(there), exist_ok=True)
    shutil.move(path, there)
    return there


def replied(world, folder, ident, output):
    return transcript(world, folder, ident, reply(f"m-{ident}", "2026-10-18T09:00:00Z", input=0, output=output))


def spent(world):
    """stews-tools has 2,000 tokens out on the account second and soups-tools 1,000 on the first."""
    (stews, soups), account = two(world)
    prices(world)
    on_second(world, account, replied(world, stews, ONE, 2000))
    replied(world, soups, TWO, 1000)
    return stews, soups, account


def rows_of(world, *argv):
    code, out, err = world.conduct(*argv, "--json")
    assert (code, err) == (0, "")
    return json.loads(out)


# --- conduct tokens ---

def test_each_project_is_counted_from_its_own_account_and_each_account_has_its_sum(world):
    spent(world)
    before = tree(world.home)
    got = rows_of(world, "tokens", "--all")
    assert [(r["project"], r.get("account"), r["tokens"]["output"]) for r in got["projects"]] == [(STEWS, "second", 2000), (SOUPS, None, 1000)]
    assert [(one["account"], one["tokens"]["output"], one["dollars"]) for one in got["by_account"]] == [
        (None, 1000, pytest.approx(0.025)), ("second", 2000, pytest.approx(0.05))]
    assert got["total"]["tokens"]["output"] == 3000 and set(got["by_account"][0]) == {"account", *got["total"]}
    assert tree(world.home) == before and asked(world) == []


def test_the_text_says_the_account_and_the_sums_apart(world):
    spent(world)
    lines = world.conduct("tokens", "--all")[1].splitlines()[1:]
    assert [line.split(";")[0] for line in lines] == [
        f"{ON}: 1 reply in 1 session", f"{SOUPS}: 1 reply in 1 session", "all on the first Claude account: 1 reply in 1 session",
        "all on the Claude account second: 1 reply in 1 session", "all: 2 replies in 2 sessions"]


def test_what_a_project_did_on_another_account_before_it_was_moved_is_a_row_of_its_own(world):
    stews, _soups, _account = spent(world)
    replied(world, stews, TWO, 300)
    got = rows_of(world, "tokens", STEWS)
    assert [(r.get("account"), r["tokens"]["output"]) for r in got["projects"]] == [("second", 2000), (None, 300)]
    text = world.conduct("tokens", STEWS)[1]
    assert f"\n{ON}: 1 reply" in text and f"\n{STEWS}, on the first Claude account: 1 reply" in text
    code, out, _ = world.conduct("tokens", STEWS, "--session", TWO[:8])
    assert code == 0 and f"{STEWS}, on the first Claude account, session {TWO} alone: 1 reply" in out and "second" not in out
    code, out, _ = world.conduct("tokens", STEWS, "--session", ONE[:8])
    assert code == 0 and f"{ON}, session {ONE} alone: 1 reply" in out and "first Claude account" not in out
    assert world.conduct("tokens", STEWS, "--session", "99999999")[0] == 3


def test_a_project_back_on_the_first_account_keeps_what_it_did_on_the_second(world):
    stews, _soups, _account = spent(world)
    conf = os.path.join(stews, "lobster.conf")
    with open(conf, encoding="utf-8") as f:
        text = f.read()
    with open(conf, "w", encoding="utf-8") as f:
        f.write(text.replace("ACCOUNT=second\n", ""))
    got = rows_of(world, "tokens", STEWS)
    assert [(r.get("account"), r["counted"]) for r in got["projects"]] == [(None, False), ("second", True)]


def test_an_account_with_no_transcripts_yet_is_said(world):
    _folders, account = two(world)
    shutil.rmtree(os.path.join(account, "projects"))
    os.makedirs(store(world))
    (row,) = rows_of(world, "tokens", STEWS)["projects"]
    assert (row["account"], row["counted"], row["note"]) == ("second", False, f"no transcripts for its folder in {account}/projects.")


def test_an_account_that_the_settings_do_not_name_is_said_and_not_taken_for_the_first(world):
    (stews, _soups), _account = two(world)
    replied(world, stews, ONE, 500)
    world.write_conf("ACCOUNTS=third=~/.claude-third\n")
    got = rows_of(world, "tokens", STEWS)["projects"]
    assert got[0]["counted"] is False and "names no account second" in got[0]["note"] and got[1]["tokens"]["output"] == 500 and "account" not in got[1]


def test_with_every_project_on_the_first_account_nothing_is_said_of_accounts(world):
    (_stews, soups), _account = two(world)
    os.remove(os.path.join(world.code, STEWS, "lobster.conf"))
    replied(world, soups, TWO, 1000)
    got = rows_of(world, "tokens", SOUPS)
    assert "by_account" not in got and "account" not in got["projects"][0] and "account" not in world.conduct("tokens", SOUPS)[1]


def test_usage_goes_by_the_first_account_alone_whose_allowance_it_reads(world):
    """The readings are of the first account's allowance: what the second spends is no part of it."""
    spent(world)
    with open(world.conf, "a", encoding="utf-8") as f:
        f.write(f"USAGE_READINGS={world.home}/readings.jsonl\n")
    world.conduct("usage", "record", "--weekly", "10", "--resets", "2026-10-24T02:00Z")
    from bernstein import conduct
    s = conduct.settings_of(world.env())
    timeline, counted, _ = conduct.usage_timeline(s, world.env(), conduct.tokens.parse_time("2026-10-18"), conduct.load_prices(s), lambda _seconds: None)
    assert counted and [dollars for _when, _family, dollars in timeline] == [pytest.approx(0.025)]


# --- conduct startup and conduct growth ---

def started(world):
    """stews-tools' session on the account second, with its start-up; soups-tools' on the first."""
    (stews, soups), account = two(world)
    path = os.path.join(store(world), named(stews), ONE + ".jsonl")
    on_second(world, account, session(stews, name=STEWS, size=70_000).write(path))
    session(soups, size=80_000).write(os.path.join(store(world), named(soups), TWO + ".jsonl"))
    return stews, soups, account


def test_startup_reads_the_session_alive_on_the_second_account(world):
    stews, soups, _account = started(world)
    world.live([alive(soups, TWO, "soups 1")])
    world.live([alive(stews, ONE)], "second")
    got = rows_of(world, "startup")["projects"]
    assert [(r["project"], r.get("account"), r["alive"], r["fixed_load"]) for r in got] == [(STEWS, "second", True, 70_000), (SOUPS, None, True, 80_000)]
    assert f"\n{ON}: fixed load 70,000; start-up 110,000" in world.conduct("startup")[1]


def test_startup_of_a_project_named_takes_the_newest_of_its_own_account_where_none_is_alive(world):
    stews, _soups, _account = started(world)
    session(stews, name=STEWS, size=99_000, began="2026-10-18T09:30:00.000Z").write(os.path.join(store(world), named(stews), TWO + ".jsonl"))
    (row,) = rows_of(world, "startup", STEWS)["projects"]
    assert (row["session"], row["alive"], row["fixed_load"]) == (ONE, False, 70_000)


def test_startup_says_what_it_could_not_see_of_an_account(world):
    started(world)
    world.live("no JSON", "second")
    code, out, err = world.conduct("startup", STEWS, "--json")
    (row,) = json.loads(out)["projects"]
    assert code == 0 and row["alive"] is None and row["fixed_load"] == 70_000
    assert "conduct startup: the listing of live sessions on the Claude account second could not be read (" in err


def test_startup_of_a_project_whose_account_has_no_folder_or_no_transcripts(world):
    _folders, account = two(world)
    os.makedirs(store(world))
    shutil.rmtree(os.path.join(account, "projects"))
    assert rows_of(world, "startup", STEWS)["projects"][0]["note"] == f"no transcripts for its folder in {account}/projects."
    world.write_conf("ACCOUNTS=third=~/.claude-third\n")
    row = json.loads(world.conduct("startup", STEWS, "--json")[1])["projects"][0]
    assert row["note"].startswith("NOT SEEN: ACCOUNTS in ") and "names no account second" in row["note"]


def test_growth_reads_the_session_alive_on_the_second_account(world):
    one = works(world, STEWS, ONE, 60, 1_000)
    (stews, _soups), account = two(world)
    on_second(world, account, os.path.join(store(world), named(stews), ONE + ".jsonl"))
    world.live([one], "second")
    (row,) = rows_of(world, "growth")["projects"]
    assert (row["project"], row["account"], row["alive"], row["note"]) == (STEWS, "second", True, None)
    assert f"{ON}: " in world.conduct("growth")[1]


def test_an_account_s_folder_that_cannot_be_read_is_an_error_not_a_nought(world):
    _stews, _soups, account = spent(world)
    os.chmod(os.path.join(account, "projects"), 0)
    try:
        said = [world.conduct("tokens", name) for name in (STEWS, SOUPS)]
    finally:
        os.chmod(os.path.join(account, "projects"), 0o755)
    for code, out, err in said:         # soups-tools too: whether it left anything there is not known
        assert (code, out) == (4, "") and err.startswith(f"conduct: the transcripts in {account}/projects cannot be read (Permission denied)")


def test_an_account_with_nothing_counted_has_no_sum_in_the_text(world):
    (_stews, soups), _account = two(world)
    pies = world.project("pies-tools", "code", sister="")
    prices(world)
    for folder, ident in ((soups, ONE), (pies, TWO)):
        replied(world, folder, ident, 10)
    out = world.conduct("tokens", STEWS, SOUPS, "pies-tools")[1]
    assert "all on the first Claude account: 2 replies" in out and "all on the Claude account second" not in out


# --- gardener's four points on piece 4 ---



def closed(world, account, *argv):
    """conduct tokens with the further account's folder closed to it."""
    os.chmod(os.path.join(account, "projects"), 0)
    try:
        return world.conduct("tokens", *argv)
    finally:
        os.chmod(os.path.join(account, "projects"), 0o755)


def test_all_counts_the_rest_where_one_account_s_folder_cannot_be_read_and_says_that_the_sum_is_not_whole(world):
    _stews, _soups, account = spent(world)
    why = f"the transcripts in {account}/projects cannot be read (Permission denied)"
    code, out, err = closed(world, account, "--all")
    assert (code, err) == (4, f"conduct: not all was counted: {why}\n")
    assert [line.split(";")[0] for line in out.splitlines()[1:]] == [
        f"{ON}: NOT COUNTED: {why}.", f"{SOUPS}: 1 reply in 1 session", "all on the first Claude account: 1 reply in 1 session",
        "all on the Claude account second: NOT COUNTED", "all, but for what was not counted: 1 reply in 1 session"]
    code, out, _err = closed(world, account, "--all", "--json")
    got = json.loads(out)
    assert code == 4 and [(r["project"], r["counted"]) for r in got["projects"]] == [(STEWS, False), (SOUPS, True)]
    assert (got["total"]["whole"], got["total"]["tokens"]["output"]) == (False, 1000)
    assert [(one["account"], one["whole"]) for one in got["by_account"]] == [(None, True), ("second", False)]


def test_a_total_that_is_whole_says_so_only_where_a_further_account_is_in_use(world):
    spent(world)
    got = rows_of(world, "tokens", "--all")
    assert got["total"]["whole"] is True and [one["whole"] for one in got["by_account"]] == [True, True]


def test_all_with_the_first_account_s_folder_closed_ends_as_it_did(world):
    spent(world)
    os.chmod(store(world), 0)
    try:
        code, out, err = world.conduct("tokens", "--all")
    finally:
        os.chmod(store(world), 0o755)
    assert (code, out) == (4, "") and err == f"conduct: the transcripts in {store(world)} cannot be read (Permission denied)\n"


def test_a_beginning_that_fits_a_session_on_each_account_is_refused(world):
    (stews, _soups), account = two(world)
    on_second(world, account, replied(world, stews, ONE, 2000))
    replied(world, stews, ONE[:-1] + "9", 300)
    code, out, err = world.conduct("tokens", STEWS, "--session", ONE[:8])
    assert (code, out) == (3, "") and err == (f"conduct: 2 sessions of {STEWS} have an id that begins {ONE[:8]}: give more of it; nothing was counted\n")
    assert world.conduct("tokens", STEWS, "--session", ONE)[0] == 0


def test_an_account_line_with_no_accounts_set_leaves_what_the_first_holds_counted(world):
    stews, _soups, _account = spent(world)
    replied(world, stews, TWO, 300)
    world.write_conf("")
    prices(world)
    got = rows_of(world, "tokens", STEWS)["projects"]
    assert [(r.get("account"), r["counted"], r["tokens"]["output"]) for r in got] == [("second", False, 0), (None, True, 300)]


@pytest.mark.parametrize("verb", ["startup", "tokens"])
def test_a_project_whose_account_cannot_be_read_is_not_taken_for_one_of_the_first_unsaid(world, verb):
    """The project's file is read once more here, after it was found to be right: it can go bad only in between."""
    from bernstein import conduct
    _stews, _soups, _account = spent(world)
    real = conduct.account_of
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(conduct, "account_of", lambda name, s: (None, "gone bad") if name == STEWS else real(name, s))
        code, _out, err = world.conduct(verb, STEWS)
    assert code == 0 and err == f"conduct {verb}: which Claude account {STEWS} is on is not known (gone bad): it is taken for one of the first\n"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_an_account_s_folder_that_cannot_be_entered_is_not_one_without_transcripts(world):
    _stews, _soups, account = spent(world)
    os.chmod(account, 0)
    try:
        every = world.conduct("tokens", "--all", "--json")
        named_alone = world.conduct("tokens", STEWS)
        begun = world.conduct("startup", STEWS, "--json")
    finally:
        os.chmod(account, 0o755)
    why = f"the transcripts in {account}/projects cannot be read (Permission denied)"
    assert every[0] == 4 and json.loads(every[1])["projects"][0]["note"] == f"NOT COUNTED: {why}." and json.loads(every[1])["total"]["whole"] is False
    assert named_alone == (4, "", f"conduct: {why}\n")
    assert json.loads(begun[1])["projects"][0]["note"] == f"NOT SEEN: {why}."
