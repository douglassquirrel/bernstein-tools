"""One reader of what lobster-mail lists of a mailbox: a message with no sender is a message too (Request 111, point 1)."""

import importlib

import pytest

from tests.stray import stray_file, stray_folder

SENT = {"id": "m1", "from": "bernstein", "date": "2026-10-18T08:00:00Z", "subject": "Notice: rules", "box": "new", "urgent": True}


def read(listed):
    return importlib.import_module("bernstein.maillist").read(listed)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_message_is_kept_as_it_is_listed():
    assert read([SENT]) == [{"id": "m1", "from": "bernstein", "date": "2026-10-18T08:00:00Z", "subject": "Notice: rules", "urgent": True,
                             "unreadable": False}]
    assert read([]) == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_one_with_no_sender_says_so_and_the_rest_of_the_list_stands():
    found = read([stray_file("note"), SENT, stray_folder("folder")])
    assert [(m["id"], m["from"], m["subject"], m["unreadable"]) for m in found] == [
        ("note", "no sender", "note.md", False), ("m1", "bernstein", "Notice: rules", False),
        ("folder", "no sender", "folder cannot be read: Is a directory", True)]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("listed", [
    {"id": "m1"}, "text", None, 3, [["m1"]], ["m1"], [None], [{k: v for k, v in SENT.items() if k != "from"}],
    [{k: v for k, v in SENT.items() if k != "date"}], [dict(SENT, id=None)], [dict(SENT, date=None)], [dict(SENT, subject=None)],
    [dict(SENT, **{"from": 3})],
])
def test_what_lobster_mail_never_lists_is_refused(listed):
    with pytest.raises(ValueError, match="not what lobster-mail lists"):
        read(listed)
