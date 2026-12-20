"""Keeping a file that several runs of `conduct status` read, change and write at the same time (Request 108, PLAN.md question 160):
`keeping.locked` holds a lock for the read, the change and the write, tried for a short while only; `keeping.write_whole` writes through a
temporary of the run's own. Two runs meeting never lose what the other has just kept and never leave the file damaged; a run that cannot have its turn
gives its answer all the same and keeps nothing, saying nothing. Folders, sessions and words are invented."""

import fcntl
import json
import os
import subprocess
import sys
import threading

import pytest

from bernstein import accounts, keeping, moving, stuck

SID = "local_11111111-1111-4111-8111-111111111111"
OTHER = "local_22222222-2222-4222-8222-222222222222"
THIRD = "local_33333333-3333-4333-8333-333333333333"


@pytest.fixture
def path(tmp_path):
    return str(tmp_path / "home" / ".bernstein" / "looks.json")


def hold(path):
    """Another run holding the lock: its open file, to be closed to let go."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    held = open(path + ".lock", "w")  # noqa: SIM115 (held open on purpose, closed by the test)
    fcntl.flock(held, fcntl.LOCK_EX)
    return held


def free(path):
    """Whether the lock can be had at once by someone else."""
    other = open(path + ".lock", "w")  # noqa: SIM115 (closed in the finally below)
    try:
        fcntl.flock(other, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return False
    finally:
        other.close()
    return True


class Clock:
    """A clock that only moves when it is slept on: no test waits for real."""

    def __init__(self, on_sleep=None):
        self.now, self.slept, self.on_sleep = 0.0, [], on_sleep

    def clock(self):
        return self.now

    def sleep(self, seconds):
        self.slept.append(seconds)
        self.now += seconds
        if self.on_sleep:
            self.on_sleep(len(self.slept))


def one(sid, real="u-1", newest=True):
    summary = {"category": "blocked", "detail": "Two proposals put", "needs_action": "Say yes to each", "asks_user": True,
               "newest": newest, "passed_over": False, "real": real}
    return {"id": sid, "link": "claude://claude.ai/epitaxy/" + sid, "summary": summary}


def kept(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# --- the lock ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_lock_is_a_file_beside_the_file_and_the_folder_is_made(path):
    with keeping.locked(path) as got:
        assert got is True
        assert os.path.isfile(path + ".lock") and not free(path)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_lock_is_let_go_at_the_end_of_the_block_and_when_the_block_fails(path):
    with keeping.locked(path):
        pass
    assert free(path)
    with pytest.raises(ZeroDivisionError), keeping.locked(path):
        _ = 1 / 0
    assert free(path)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_lock_another_run_holds_is_tried_for_the_wait_and_then_not_had(path):
    held = hold(path)
    time = Clock()
    with keeping.locked(path, wait=2.0, sleep=time.sleep, clock=time.clock) as got:
        assert got is False
    assert len(time.slept) > 1 and 2.0 <= sum(time.slept) < 2.2
    held.close()


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_wait_is_the_modules_own_when_none_is_given(path, monkeypatch):
    monkeypatch.setattr(keeping, "LOCK_WAIT", 0.5)
    held = hold(path)
    time = Clock()
    with keeping.locked(path, sleep=time.sleep, clock=time.clock) as got:
        assert got is False
    assert 0.5 <= sum(time.slept) < 0.7
    held.close()


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_wait_of_nothing_tries_once_and_never_sleeps(path):
    held = hold(path)

    def never(seconds):
        raise AssertionError("slept")

    with keeping.locked(path, wait=0, sleep=never) as got:
        assert got is False
    held.close()


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_lock_let_go_while_waiting_is_had(path):
    held = hold(path)
    time = Clock(on_sleep=lambda n: held.close() if n == 3 else None)
    with keeping.locked(path, wait=2.0, sleep=time.sleep, clock=time.clock) as got:
        assert got is True
    assert len(time.slept) == 3


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_run_holding_the_lock_shares_it_with_itself_and_keeps_it_to_the_end(path):
    with keeping.locked(path) as outer:
        with keeping.locked(path, wait=0) as inner:
            assert (outer, inner) == (True, True)
        assert not free(path)
    assert free(path)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_another_thread_does_not_share_it(path):
    found = []

    def other():
        with keeping.locked(path, wait=0) as got:
            found.append(got)

    with keeping.locked(path):
        thread = threading.Thread(target=other)
        thread.start()
        thread.join(5)
    assert found == [False]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_lock_file_left_behind_is_no_hindrance(path):
    os.makedirs(os.path.dirname(path))
    with open(path + ".lock", "w") as f:
        f.write("left by a run that was killed")
    with keeping.locked(path, wait=0) as got:
        assert got is True


HOLDER = "import fcntl, sys\nf = open(sys.argv[1], 'w')\nfcntl.flock(f, fcntl.LOCK_EX)\nprint('held', flush=True)\nsys.stdin.read()\n"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_lock_held_by_a_process_that_is_killed_is_let_go_with_it(path):
    os.makedirs(os.path.dirname(path))
    run = subprocess.Popen([sys.executable, "-I", "-c", HOLDER, path + ".lock"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        assert run.stdout.readline() == "held\n"
        with keeping.locked(path, wait=0) as got:
            assert got is False
        run.kill()
        run.wait(10)
        with keeping.locked(path, wait=0) as got:
            assert got is True
    finally:
        run.kill()
        run.wait(10)
        run.stdin.close()
        run.stdout.close()


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_folder_that_cannot_be_made_is_an_error_to_be_said_not_a_lost_lock(tmp_path):
    blocked = tmp_path / "a file"
    blocked.write_text("x")
    with pytest.raises(OSError), keeping.locked(str(blocked / "looks.json")):
        pass


# --- the writing ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_file_is_written_whole_and_nothing_is_left_beside_it(path):
    os.makedirs(os.path.dirname(path))
    keeping.write_whole(path, '{"a": "café\\n"}')
    with open(path, encoding="utf-8") as f:
        assert f.read() == '{"a": "café\\n"}'
    assert os.listdir(os.path.dirname(path)) == ["looks.json"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_file_written_over_is_replaced_whole(path):
    os.makedirs(os.path.dirname(path))
    with open(path, "w") as f:
        f.write("a much longer text than the new one")
    keeping.write_whole(path, "new")
    with open(path) as f:
        assert f.read() == "new"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_old_part_files_name_is_no_longer_used(path):
    """A run no longer writes to `looks.json.part`: a folder of that name does not hinder it, and is left as it is."""
    os.makedirs(path + ".part")
    keeping.write_whole(path, "{}")
    assert kept(path) == {} and os.path.isdir(path + ".part") and os.listdir(path + ".part") == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_write_that_fails_is_an_error_and_leaves_no_temporary(path):
    os.makedirs(os.path.join(path, "inside"))
    with pytest.raises(OSError):
        keeping.write_whole(path, "{}")
    assert os.listdir(os.path.dirname(path)) == ["looks.json"] and os.listdir(path) == ["inside"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_folder_is_made_when_it_is_not_there(path):
    keeping.write_whole(path, "{}")
    assert kept(path) == {}


# --- what the others keep with it ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_look_of_the_jobs_is_kept_through_a_temporary_of_its_own_and_the_old_part_file_name_is_free(path):
    os.makedirs(path + ".part")
    look = {"at": "2026-10-18T09:30:00Z", "procs": {}, "moved": {}, "verdicts": {}}
    assert moving.save(path, look) is None
    assert kept(path)["at"] == "2026-10-18T09:30:00Z"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_accounts_are_kept_through_a_temporary_of_its_own_and_the_old_part_file_name_is_free(path):
    os.makedirs(path + ".part")
    assert accounts.settle(path, [one(SID)]) is None
    assert kept(path)["accounts"][SID]["for"] == "u-1"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_watch_state_is_kept_through_a_temporary_of_its_own(tmp_path):
    state = str(tmp_path / "watch-state.json")
    os.makedirs(state + ".new")
    stuck.save(state, {"recipes": {"project": "recipes", "needs": ["a handover"]}})
    assert stuck.load(state)[1] is None and stuck.load(state)[0]["recipes"]["needs"] == ["a handover"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_look_that_meets_another_in_the_middle_of_keeping_it_is_not_kept_and_says_nothing(path, monkeypatch, request):
    """The first run is held between reading the accounts and writing; the second comes then and finds the file in use. With the lock it waits its
    turn (here: not at all) and keeps nothing, where it used to write at once, so that the first run's move failed for want of its part file."""
    monkeypatch.setattr(keeping, "LOCK_WAIT", 0)
    reached, go, first = threading.Event(), threading.Event(), []
    request.addfinalizer(go.set)
    real = accounts.carry

    def stopped(where, state):
        if threading.current_thread().name == "first":
            reached.set()
            assert go.wait(10)
        return real(where, state)

    monkeypatch.setattr(accounts, "carry", stopped)
    mine = {"at": "2026-10-18T09:30:00Z", "procs": {}, "moved": {}, "verdicts": {}}
    theirs = dict(mine, at="2026-10-18T09:31:00Z")
    thread = threading.Thread(target=lambda: first.append(moving.save(path, mine)), name="first", daemon=True)
    thread.start()
    assert reached.wait(10)
    assert moving.save(path, theirs) is None
    assert not os.path.exists(path)
    go.set()
    thread.join(10)
    assert first == [None] and kept(path)["at"] == "2026-10-18T09:30:00Z"
    assert sorted(os.listdir(os.path.dirname(path))) == ["looks.json", "looks.json.lock"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_an_account_kept_by_a_run_that_has_not_finished_is_not_lost_to_one_that_comes_in_the_middle(path, monkeypatch, request):
    """The first run is held between deciding what to keep and writing it; the second, which sees the first's session as it was, must wait for the
    first to finish and then keep its own account and the first's, where it used to read before the first had written and write over it."""
    reached, go = threading.Event(), threading.Event()
    request.addfinalizer(go.set)
    real = accounts.write

    def stopped(where, whole, found):
        if threading.current_thread().name == "first":
            reached.set()
            assert go.wait(10)
        return real(where, whole, found)

    monkeypatch.setattr(accounts, "write", stopped)
    first = threading.Thread(target=accounts.settle, args=(path, [one(SID)]), name="first", daemon=True)
    first.start()
    assert reached.wait(10)
    second = threading.Thread(target=accounts.settle, args=(path, [one(OTHER), one(SID, real="u-0", newest=False)]), name="second", daemon=True)
    second.start()
    second.join(0.3)
    assert second.is_alive()
    go.set()
    first.join(10)
    second.join(10)
    assert sorted(kept(path)["accounts"]) == sorted([SID, OTHER]) and kept(path)["accounts"][SID]["for"] == "u-1"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_accounts_not_kept_for_want_of_the_lock_are_not_an_error_nor_a_word(path, monkeypatch):
    monkeypatch.setattr(keeping, "LOCK_WAIT", 0)
    held = hold(path)
    sessions = [one(SID)]
    assert accounts.settle(path, sessions) is None
    assert not os.path.exists(path) and sessions[0]["summary"]["real"] == "u-1"
    held.close()


def test_an_account_about_a_keep_warm_turn_is_still_passed_over_when_the_lock_does_not_come(path, monkeypatch):
    accounts.settle(path, [one(SID)])
    monkeypatch.setattr(keeping, "LOCK_WAIT", 0)
    held = hold(path)
    warm = one(SID, real="u-1")
    warm["summary"]["passed_over"] = True
    assert accounts.settle(path, [warm]) is None
    assert warm["summary"]["remembered"] is True and warm["summary"]["detail"] == "Two proposals put"
    held.close()


@pytest.mark.skipif(os.geteuid() == 0, reason="a superuser can write anywhere")
def test_a_folder_that_is_not_writable_is_still_a_fault_said_in_words(path):
    os.makedirs(os.path.dirname(path))
    os.chmod(os.path.dirname(path), 0o500)
    try:
        problem = accounts.settle(path, [one(SID)])
        saved = moving.save(path, {"at": "2026-10-18T09:30:00Z", "procs": {}, "moved": {}, "verdicts": {}})
    finally:
        os.chmod(os.path.dirname(path), 0o700)
    assert "could not be kept in" in problem and "Permission denied" in problem
    assert "the last look could not be kept in" in saved and "Permission denied" in saved
