"""conduct run apart from podium (gardener's Request 61, G, p4; bernstein/apart.py): in a session of its own, what it prints in a small file
that podium reads as it grows, and a file left over known by its first line and never by its name alone. The programs started for real are the
Mac's own echo and sleep, never conduct; every name is invented."""

import datetime
import importlib
import json
import os
import stat
import subprocess

import pytest

BEGAN = datetime.datetime(2026, 10, 18, 9, 40, 5, tzinfo=datetime.timezone.utc)
RESTART = ["restart", "soups"]
waiting = pytest.mark.xfail(strict=True, reason="waiting for the code")


@pytest.fixture
def apart():
    return importlib.import_module("bernstein.apart")


class Proc:
    """A process that writes one piece of its script (bytes) at each wait, and has ended when there is none left."""

    pid = 4321

    def __init__(self, script, kwargs):
        self.script, self.out = list(script), os.dup(kwargs["stdout"])

    def wait(self, timeout=None):
        if self.script:
            os.write(self.out, self.script.pop(0))
            raise subprocess.TimeoutExpired("conduct", timeout)
        return 0


def begun(apart, folder, *script, argv=RESTART):
    """A run of an invented conduct, begun."""
    return apart.begin(lambda full, **kwargs: Proc(script, kwargs), "/x/conduct", argv, {}, str(folder), BEGAN)


# --- beginning ---

def test_conduct_is_started_in_a_session_of_its_own_with_nothing_to_read_and_its_output_in_a_file(apart, tmp_path):
    seen = []

    def popen(full, **kwargs):
        seen.append((full, kwargs))
        return Proc([], kwargs)
    apart.begin(popen, "/x y/conduct", RESTART, {"HOME": "/h"}, str(tmp_path / "state"), BEGAN)
    ((full, kwargs),) = seen
    assert full == ["/x y/conduct", "restart", "soups"] and kwargs["env"] == {"HOME": "/h", "PYTHONUNBUFFERED": "1"}
    assert kwargs["start_new_session"] is True and kwargs["stdin"] == subprocess.DEVNULL and kwargs["stderr"] == subprocess.STDOUT
    assert kwargs["stdout"] >= 0 and "shell" not in kwargs


def test_the_files_first_line_says_what_it_is_the_action_the_process_and_when_and_only_he_can_read_it(apart, tmp_path):
    run = begun(apart, tmp_path / "state", b"one\n")
    assert os.listdir(tmp_path / "state") == [os.path.basename(run.path)] and os.path.dirname(run.path) == str(tmp_path / "state")
    with open(run.path, encoding="utf-8") as f:
        assert json.loads(f.readline()) == {"podium": "what a conduct that podium started prints", "argv": ["restart", "soups"],
                                            "begun": "2026-10-18T09:40:05Z", "process": 4321}
        assert f.read() == ""
    assert stat.S_IMODE(os.stat(run.path).st_mode) == 0o600


def test_a_real_program_runs_in_a_session_that_is_not_ours_and_what_it_prints_is_read(apart, tmp_path):
    run = apart.begin(subprocess.Popen, "/bin/sleep", ["30"], {}, str(tmp_path), BEGAN)
    try:
        assert os.getsid(run.proc.pid) == run.proc.pid != os.getsid(0)
    finally:
        run.proc.kill()
        run.proc.wait()
    run = apart.begin(subprocess.Popen, "/bin/echo", ["soups has", "handed over."], {}, str(tmp_path), BEGAN)
    assert list(apart.lines(run)) == ["soups has handed over.\n"] and run.proc.returncode == 0


def test_a_conduct_that_cannot_be_run_is_said_and_leaves_no_file(apart, tmp_path):
    def popen(full, **kwargs):
        raise FileNotFoundError(2, "No such file or directory")
    with pytest.raises(apart.NotBegun, match=r"^/x/conduct could not be run \(No such file or directory\)$"):
        apart.begin(popen, "/x/conduct", RESTART, {}, str(tmp_path), BEGAN)
    assert os.listdir(tmp_path) == []


def test_where_the_file_cannot_be_made_nothing_is_run_and_it_says_so(apart, tmp_path):
    (tmp_path / "state").write_text("a file, not a folder")
    ran = []
    with pytest.raises(apart.NotBegun) as why:
        apart.begin(lambda *a, **k: ran.append(a), "/x/conduct", RESTART, {}, str(tmp_path / "state"), BEGAN)
    assert ran == [] and str(why.value) == (f"nothing was run: what conduct prints is kept in a file in {tmp_path / 'state'}, and it could not be "
                                            "made (File exists)")


def test_a_full_disk_when_the_first_line_is_written_leaves_no_file_and_nothing_is_run(apart, tmp_path, monkeypatch):
    def full(fd, data):
        raise OSError(28, "No space left on device")
    monkeypatch.setattr(apart.os, "write", full)
    ran = []
    with pytest.raises(apart.NotBegun, match=r"could not be made \(No space left on device\)$"):
        apart.begin(lambda *a, **k: ran.append(a), "/x/conduct", RESTART, {}, str(tmp_path), BEGAN)
    assert ran == [] and os.listdir(tmp_path) == []


def test_a_file_that_cannot_be_opened_to_be_read_is_said_in_the_same_way_and_nothing_is_run(apart, tmp_path, monkeypatch):
    def none_left(*args, **kwargs):
        raise OSError(24, "Too many open files")
    monkeypatch.setattr(apart, "open", none_left, raising=False)
    ran = []
    with pytest.raises(apart.NotBegun, match=r"could not be made \(Too many open files\)$"):
        apart.begin(lambda *a, **k: ran.append(a), "/x/conduct", RESTART, {}, str(tmp_path), BEGAN)
    assert ran == [] and os.listdir(tmp_path) == []


def test_a_text_given_to_conduct_is_read_from_its_standard_input_and_has_no_name(apart, tmp_path, monkeypatch):
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path / "temporary"))
    (tmp_path / "temporary").mkdir()
    text = "a brief, café\n" * 9000                          # more than a pipe holds
    run = apart.begin(subprocess.Popen, "/bin/cat", [apart.STDIN], {}, str(tmp_path / "state"), BEGAN, given=text)
    assert os.listdir(tmp_path / "temporary") == []
    assert "".join(apart.lines(run)) == text


# --- reading ---

def test_each_line_is_given_once_it_is_whole_and_the_last_one_even_without_its_end(apart, tmp_path):
    run = begun(apart, tmp_path, b"one\ntw", b"", b"o\n\ncaf\xc3", b"\xa9\nlast \xff")
    lines = apart.lines(run)
    assert next(lines) == "one\n"
    assert run.proc.script == [b"", b"o\n\ncaf\xc3", b"\xa9\nlast \xff"]          # given at once, not when more has come
    assert list(lines) == ["two\n", "\n", "café\n", "last \ufffd"]


def test_the_file_is_taken_away_and_one_that_is_gone_already_is_no_fault(apart, tmp_path):
    run = begun(apart, tmp_path)
    assert list(apart.lines(run)) == []
    apart.drop(run)
    assert os.listdir(tmp_path) == []
    apart.drop(run)


def test_a_file_that_cannot_be_taken_away_is_said_to_be_there_still(apart, tmp_path):
    (tmp_path / "a folder").mkdir()
    assert apart.clear(str(tmp_path / "a folder")) is False and apart.clear(str(tmp_path / "gone")) is True


# --- what an earlier podium left ---

def test_a_file_left_over_is_known_by_its_first_line(apart, tmp_path):
    run = begun(apart, tmp_path, b"Restart of soups, step 1 of 3\n", b"half")
    list(apart.lines(run))
    (left,) = apart.left(str(tmp_path))
    assert (left.path, left.argv, left.begun, left.process) == (run.path, RESTART, "2026-10-18T09:40:05Z", 4321)
    run.reader.close()
    with apart.taken(left) as printed:
        assert printed == "Restart of soups, step 1 of 3\nhalf"


@pytest.mark.parametrize("held", [
    b"", b"my own notes\n", b"{}\n", b"[]\n", b"\xff\xfe\n", b'{"podium": "what a conduct that podium started prints"}\n',
    b'{"podium": "something else", "argv": ["restart", "soups"], "begun": "2026-10-18T09:40:05Z", "process": 1}\n',
    b'{"podium": "what a conduct that podium started prints", "argv": "restart soups", "begun": "2026-10-18T09:40:05Z", "process": 1}\n',
    b'{"podium": "what a conduct that podium started prints", "argv": ["restart"], "begun": "2026-10-18T09:40:05Z", "process": 1}\n',
    b'{"podium": "what a conduct that podium started prints", "argv": [], "begun": "2026-10-18T09:40:05Z", "process": 1}\n',
    b'{"podium": "what a conduct that podium started prints", "argv": ["restart", 5], "begun": "2026-10-18T09:40:05Z", "process": 1}\n',
    b'{"podium": "what a conduct that podium started prints", "argv": ["restart", "soups"], "begun": 5, "process": 1}\n',
    b'{"podium": "what a conduct that podium started prints", "argv": ["restart", "soups"], "begun": "x", "process": true}\n'])
def test_a_file_with_the_name_and_not_the_first_line_is_none_of_podiums(apart, tmp_path, held):
    run = begun(apart, tmp_path)
    with open(run.path, "wb") as f:
        f.write(held)
    assert apart.left(str(tmp_path)) == []


def test_nor_is_one_with_the_first_line_and_another_name_a_link_or_a_folder(apart, tmp_path):
    run = begun(apart, tmp_path / "state")
    name = os.path.basename(run.path)
    os.rename(run.path, tmp_path / "state" / "podium.log")
    os.symlink(tmp_path / "state" / "podium.log", run.path)
    os.mkdir(tmp_path / "state" / name.replace("podium-run-", "podium-run-2"))
    assert apart.left(str(tmp_path / "state")) == [] and apart.left(str(tmp_path / "not there")) == []


@pytest.mark.parametrize("listing, going", [
    ("  4321 /usr/bin/python3 /x/conduct restart soups\n", True),
    ("  4321 /usr/bin/python3 /x/conduct restart soups-tools\n", False),        # another run has that number now
    ("  4321 /usr/bin/vim notes.txt\n", False),
    ("  4321 (python3.9)\n", True),                                            #  ps could not read its command: it may be that conduct
    ("  4321 /usr/bin/python3 /x/misconduct restart soups\n", False),
    ("  999 /usr/bin/python3 /x/conduct restart soups\n", False),               # that one is somebody else's
    ("", False)])
def test_a_run_goes_on_only_while_its_process_is_still_that_conduct(apart, tmp_path, listing, going):
    begun(apart, tmp_path)
    (left,) = apart.left(str(tmp_path))
    assert apart.goes_on(left, "    1 /sbin/launchd\n" + listing) is going


def test_a_podium_killed_before_it_wrote_the_process_number_leaves_a_run_known_by_its_command(apart, tmp_path):
    run = begun(apart, tmp_path)
    with open(run.path, encoding="utf-8") as f:
        first = f.read()
    with open(run.path, "w", encoding="utf-8") as f:
        f.write(first.replace("4321", "null"))
    (left,) = apart.left(str(tmp_path))
    assert left.process is None
    assert apart.goes_on(left, "  77 /usr/bin/python3 /x/conduct restart soups\n") is True
    assert apart.goes_on(left, "  77 /usr/bin/python3 /x/conduct restart stews\n") is False


def test_a_file_is_taken_by_one_podium_at_a_time_and_not_from_one_that_still_reads_it(apart, tmp_path):
    run = begun(apart, tmp_path, b"step 1\n")
    list(apart.lines(run))
    (left,) = apart.left(str(tmp_path))
    with apart.taken(left) as printed:
        assert printed is None                              # the podium that began it is alive
    run.reader.close()                                      # as its end closes it
    with apart.taken(left) as printed:
        assert printed == "step 1\n"
        with apart.taken(left) as second:
            assert second is None
    apart.clear(left.path)
    with apart.taken(left) as printed:
        assert printed is None


def test_a_file_cleared_by_another_between_its_opening_and_its_taking_is_not_taken(apart, tmp_path, monkeypatch):
    run = begun(apart, tmp_path)
    run.reader.close()
    (left,) = apart.left(str(tmp_path))
    monkeypatch.setattr(apart.fcntl, "flock", lambda f, how: os.unlink(left.path))
    with apart.taken(left) as printed:
        assert printed is None


@pytest.mark.parametrize("printed", [pytest.param("--name=CafM-CM-) M-BM-7 25", marks=waiting), "--name=Café · 25"])
def test_a_name_that_ps_prints_in_its_own_way_does_not_make_a_run_that_goes_on_an_ended_one(apart, tmp_path, printed):
    begun(apart, tmp_path, argv=["start", "soups", "--name=Café · 25"])
    (left,) = apart.left(str(tmp_path))
    assert apart.goes_on(left, f" 4321 python3 /x/conduct start soups {printed}\n") is True
    assert apart.goes_on(left, " 4321 python3 /x/conduct start soups-tools --name=x\n") is False


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("how", [{"argv": ["start", "soups", "--name=a\0b"]}, {"given": "half a pair: \ud83d"}])
def test_a_text_that_cannot_be_given_to_a_program_leaves_no_file(apart, tmp_path, how):
    argv, given = how.get("argv", RESTART), how.get("given")
    with pytest.raises(apart.NotBegun, match="^/bin/echo could not be run "):
        apart.begin(subprocess.Popen, "/bin/echo", argv, {}, str(tmp_path), BEGAN, given=given)
    assert os.listdir(tmp_path) == []
