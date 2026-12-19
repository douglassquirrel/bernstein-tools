import json
import os

import pytest

from bernstein import conduct

A = "local_11111111-1111-4111-8111-111111111111"
B = "local_22222222-2222-4222-8222-222222222222"
C = "local_33333333-3333-4333-8333-333333333333"
D = "local_44444444-4444-4444-8444-444444444444"


def session(store, sid, cwd, last, archived=False, account="acct/org", **more):
    """One session file as the desktop app keeps it (invented): only the fields conduct reads, and one it must not need."""
    folder = os.path.join(store, account)
    os.makedirs(folder, exist_ok=True)
    data = {"sessionId": sid, "cwd": cwd, "originCwd": cwd, "isArchived": archived, "lastActivityAt": last,
            "postTurnSummary": "private words conduct never passes on"}
    data.update(more)
    with open(os.path.join(folder, sid + ".json"), "w", encoding="utf-8") as f:
        json.dump(data, f)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_newest_session_that_is_not_archived_is_found_for_each_folder(tmp_path):
    store, tools, other = str(tmp_path / "store"), str(tmp_path / "recipes-tools"), str(tmp_path / "other")
    os.makedirs(tools)
    os.makedirs(other)
    session(store, A, tools, 1794401000000)
    session(store, B, tools, 1794401892175)                    # the newest for recipes-tools
    session(store, C, tools, 1794409999999, archived=True)     # newer still, but archived
    session(store, D, other, 1794300000000, account="acct2/org2")
    assert conduct.app_sessions(store) == {
        os.path.realpath(tools): {"id": B, "link": "claude://claude.ai/epitaxy/" + B, "app": "code",
                                  "last_activity": "2026-11-11T12:58:12Z", "focused": None, "summary": None},
        os.path.realpath(other): {"id": D, "link": "claude://claude.ai/epitaxy/" + D, "app": "code",
                                  "last_activity": "2026-11-10T08:40:00Z", "focused": None, "summary": None}}


def test_a_folder_reached_through_a_link_is_the_same_folder(tmp_path):
    store, real, alias = str(tmp_path / "store"), str(tmp_path / "real"), str(tmp_path / "alias")
    os.makedirs(real)
    os.symlink(real, alias)
    session(store, A, alias, 1794401892175)
    assert list(conduct.app_sessions(store)) == [os.path.realpath(real)]


def test_files_that_are_not_sessions_are_passed_over_and_a_missing_store_gives_nothing(tmp_path):
    store, tools = str(tmp_path / "store"), str(tmp_path / "recipes-tools")
    os.makedirs(tools)
    session(store, A, tools, 1794401892175)
    folder = os.path.join(store, "acct", "org")
    for name, text in (("local_not-json.json", "{"), ("archived-sessions.idx", "x"), ("scheduled-tasks.json", "[]"),
                       (B + ".json", json.dumps(["a list"])),
                       (C + ".json", json.dumps({"sessionId": C, "cwd": 7, "isArchived": False, "lastActivityAt": 9})),
                       (D + ".json", json.dumps({"sessionId": "local_other", "cwd": tools, "isArchived": False,
                                                 "lastActivityAt": 1794409999999}))):
        with open(os.path.join(folder, name), "w") as f:
            f.write(text)
    session(store, "local_55555555-5555-4555-8555-555555555555", tools, "yesterday")       # no time: passed over
    session(store, "local_66666666-6666-4666-8666-666666666666", tools, 1794409999999, archived="no")
    session(store, "evil_66666666-6666-4666-8666-666666666666", tools, 1794409999999)
    assert [s["id"] for s in conduct.app_sessions(store).values()] == [A]
    assert conduct.app_sessions(str(tmp_path / "nowhere")) == {}
    assert conduct.app_sessions(os.path.join(folder, A + ".json")) == {}       # a file, not a folder


def test_reading_the_store_changes_nothing_in_it(tmp_path):
    store, tools = str(tmp_path / "store"), str(tmp_path / "recipes-tools")
    os.makedirs(tools)
    session(store, A, tools, 1794401892175)
    path = os.path.join(store, "acct", "org", A + ".json")

    def seen():
        with open(path, "rb") as f:
            return f.read(), os.stat(path).st_mtime_ns, sorted(os.listdir(os.path.dirname(path)))

    before = seen()
    conduct.app_sessions(store)
    assert seen() == before


def test_a_row_carries_its_project_s_session_or_none():
    from types import SimpleNamespace

    def lookup(name):
        if name == "bernstein":
            raise conduct.ProjectRefused("no lobster.conf")
        return SimpleNamespace(name=name, kind="code", folder="/p/" + name, checkout="/p/" + name, sister="",
                               claws=[], claw_names=[], model="opus", effort="high")

    found = {"/p/recipes-tools": {"id": A, "link": "claude://claude.ai/epitaxy/" + A,
                                  "last_activity": "2026-11-11T12:58:12Z"},
             "/p/bernstein-code": {"id": B, "link": "claude://claude.ai/epitaxy/" + B,
                                   "last_activity": "2026-11-11T12:00:00Z"}}
    boxes = {n: {"mailbox": n, "duty": None} for n in ("bernstein", "lone-tools", "recipes-tools")}
    rows = {r["mailbox"]: r for r in conduct.status_rows(
        boxes, lookup, sessions=found, folder_of=lambda n: "/p/bernstein-code" if n == "bernstein" else None)}
    assert rows["recipes-tools"]["session"] == found["/p/recipes-tools"]
    assert rows["lone-tools"]["session"] is None
    assert rows["bernstein"]["kind"] is None and rows["bernstein"]["folder"] == "/p/bernstein-code"
    assert rows["bernstein"]["session"] == found["/p/bernstein-code"]
    plain = conduct.status_rows(boxes, lookup)
    assert all(r["session"] is None for r in plain) and plain[0]["folder"] is None


S1, S2, S3 = "session_01AAAAAAAAAAAAAAAAAAAAAA", "session_01BBBBBBBBBBBBBBBBBBBBBB", "session_01CCCCCCCCCCCCCCCCCCCCCC"


def cowork(store, entries, account="acct/org"):
    """The app's list of Claude (cowork) sessions, invented: [(session id, [folders])], oldest first."""
    folder = os.path.join(store, account)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "remote-session-spaces.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"entries": [{"sessionId": sid, "folders": folders, "memoryEnabled": False}
                               for sid, folders in entries]}, f)
    return path


def test_the_last_cowork_session_listed_for_a_folder_is_its_newest(tmp_path):
    store, recipes, menus = str(tmp_path / "store"), str(tmp_path / "recipes"), str(tmp_path / "menus")
    os.makedirs(recipes)
    os.makedirs(menus)
    cowork(store, [(S1, [recipes, "/m/mail"]), (S2, [menus, "/m/mail", recipes]), (S3, [recipes, "/m/mail"])])
    assert conduct.cowork_sessions(store) == {
        os.path.realpath(recipes): {"id": S3, "link": "claude://claude.ai/cowork/" + S3, "app": "cowork",
                                    "last_activity": None},
        os.path.realpath(menus): {"id": S2, "link": "claude://claude.ai/cowork/" + S2, "app": "cowork",
                                  "last_activity": None}}


def test_a_cowork_list_that_is_not_as_expected_gives_what_it_can_and_never_an_error(tmp_path):
    store, recipes = str(tmp_path / "store"), str(tmp_path / "recipes")
    os.makedirs(recipes)
    folder = os.path.join(store, "acct", "org")
    os.makedirs(folder)
    with open(os.path.join(folder, "remote-session-spaces.json"), "w") as f:
        json.dump({"entries": [
            {"sessionId": S1, "folders": [recipes]},
            "not an entry", {"sessionId": "local_x", "folders": [recipes]}, {"sessionId": S2, "folders": []},
            {"sessionId": S2, "folders": [7]}, {"sessionId": S2}, {"folders": [recipes]},
            {"sessionId": S2 + '"><script>', "folders": [recipes]}]}, f)
    assert [s["id"] for s in conduct.cowork_sessions(store).values()] == [S1]
    for text in ("not json", "[]", json.dumps({"entries": 3}), json.dumps({"other": []})):
        with open(os.path.join(folder, "remote-session-spaces.json"), "w") as f:
            f.write(text)
        assert conduct.cowork_sessions(store) == {}
    assert conduct.cowork_sessions(str(tmp_path / "nowhere")) == {}


def test_reading_the_cowork_list_changes_nothing_in_it(tmp_path):
    store, recipes = str(tmp_path / "store"), str(tmp_path / "recipes")
    os.makedirs(recipes)
    path = cowork(store, [(S1, [recipes])])
    with open(path, "rb") as f:
        before = (f.read(), os.stat(path).st_mtime_ns, sorted(os.listdir(os.path.dirname(path))))
    conduct.cowork_sessions(store)
    with open(path, "rb") as f:
        assert (f.read(), os.stat(path).st_mtime_ns, sorted(os.listdir(os.path.dirname(path)))) == before


def test_a_non_code_project_gets_its_cowork_session_and_a_code_project_its_claude_code_one():
    from types import SimpleNamespace

    def lookup(name):
        kind = "code" if name.endswith("-tools") else "non-code"
        return SimpleNamespace(name=name, kind=kind, folder="/p/" + name, checkout="/p/" + name, sister="x",
                               claws=[], claw_names=[], model="opus", effort="high")

    code = {"/p/recipes": {"id": A, "app": "code"}, "/p/recipes-tools": {"id": B, "app": "code"},
            "/p/menus": {"id": C, "app": "code"}}
    desk = {"/p/recipes": {"id": S1, "app": "cowork"}, "/p/recipes-tools": {"id": S2, "app": "cowork"},
            "/p/lone-tools": {"id": S3, "app": "cowork"}}
    boxes = {n: {"mailbox": n, "duty": None} for n in ("recipes", "recipes-tools", "menus", "lone-tools", "stews")}
    rows = {r["mailbox"]: r["session"] for r in conduct.status_rows(boxes, lookup, sessions=code, cowork=desk)}
    assert rows["recipes"]["id"] == S1              # a non-code project: its cowork session first
    assert rows["recipes-tools"]["id"] == B         # a tools project: its Claude Code session first
    assert rows["menus"]["id"] == C                 # no cowork session: the Claude Code one will do
    assert rows["lone-tools"]["id"] == S3           # and the other way round
    assert rows["stews"] is None


def test_with_two_cowork_lists_the_one_changed_last_wins_and_one_that_vanishes_is_no_error(tmp_path, monkeypatch):
    store, recipes = str(tmp_path / "store"), str(tmp_path / "recipes")
    os.makedirs(recipes)
    older = cowork(store, [(S1, [recipes])], account="acct-a/org")
    newer = cowork(store, [(S2, [recipes])], account="acct-b/org")
    os.utime(older, (1000, 1000))
    os.utime(newer, (2000, 2000))
    assert conduct.cowork_sessions(store)[os.path.realpath(recipes)]["id"] == S2
    os.utime(older, (3000, 3000))
    assert conduct.cowork_sessions(store)[os.path.realpath(recipes)]["id"] == S1

    def gone(path):
        raise FileNotFoundError(2, "No such file or directory")

    monkeypatch.setattr(conduct.os.path, "getmtime", gone)
    assert conduct.cowork_sessions(store)[os.path.realpath(recipes)]["id"] in (S1, S2)
