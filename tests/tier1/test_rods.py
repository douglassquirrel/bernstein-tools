"""What conduct rods keeps, and what it says where it cannot (Settled 265). Every name is invented."""

import datetime
import fcntl
import json

import pytest

from bernstein import rods

NOW = datetime.datetime(2026, 10, 18, 9, 40, 5, tzinfo=datetime.timezone.utc)


def test_with_no_file_the_rods_are_out(tmp_path):
    assert rods.load(str(tmp_path / "none.json")) == ({"in": False, "since": None, "set": []}, None)


def test_what_is_kept_is_what_is_read(tmp_path):
    path = str(tmp_path / "state" / "rods.json")
    for state in (rods.went_in(rods.OUT, ["soups", "café"], NOW), rods.went_out(NOW)):
        rods.keep(path, state)
        assert rods.load(path) == (state, None)


@pytest.mark.parametrize("held", [
    "", "[]", "{}", '{"in": true, "since": "yesterday", "set": []}', '{"in": "yes", "since": "2026-10-18T09:40:05Z", "set": []}',
    '{"in": true, "since": null, "set": []}', '{"in": true, "since": "2026-10-18T09:40:05Z", "set": "soups"}',
    '{"in": true, "since": "2026-10-18T09:40:05Z", "set": [1]}', '{"in": true, "since": "2026-10-18T09:40:05Z"}'])
def test_a_file_that_is_something_else_is_not_taken_for_in_or_out(tmp_path, held):
    path = tmp_path / "rods.json"
    path.write_text(held)
    assert rods.load(str(path)) == (None, f"{path} is not what conduct rods keeps")


def test_a_file_that_cannot_be_read_or_written_or_that_another_run_holds_is_said(tmp_path, monkeypatch):
    folder = tmp_path / "rods.json"
    folder.mkdir()
    assert rods.load(str(folder)) == (None, f"{folder} cannot be read (Is a directory)")
    with pytest.raises(rods.NotKept, match=r"cannot be written \("):
        rods.keep(str(folder), rods.went_out(NOW))
    monkeypatch.setattr(rods, "WAIT", 0)
    path = tmp_path / "held.json"
    with open(f"{path}.lock", "w") as other:
        fcntl.flock(other, fcntl.LOCK_EX)
        with pytest.raises(rods.NotKept, match=rf"^another run holds {path}$"):
            rods.keep(str(path), rods.went_out(NOW))
    assert not path.exists()


def test_a_second_in_keeps_the_first_time_and_joins_the_names():
    first = rods.went_in(rods.OUT, ["b"], NOW)
    assert rods.went_in(first, ["a"], NOW + datetime.timedelta(hours=1)) == {"in": True, "since": "2026-10-18T09:40:05Z", "set": ["a", "b"]}
    assert json.loads(json.dumps(first)) == first
