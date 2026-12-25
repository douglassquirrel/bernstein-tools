"""Request 11, read from real files: podium's page By result goes by the `== ` lines of the file NEEDS_ORDER names. All is invented."""

import json

import pytest
from test_needs_order import NOW, panel

from bernstein import podium

waiting = pytest.mark.xfail(strict=True, reason="waiting for the code")


@waiting
def test_the_results_are_read_afresh_from_the_file_each_time(world, tmp_path):
    path = tmp_path / "an order.txt"
    path.write_text("== the pond\nsoups-tools\n", encoding="utf-8")
    p = panel(world, str(path))
    assert p.results()["results"] == [("the pond", ["soups-tools"])] and p.needs_order() == {"names": ["soups-tools"], "why": None}
    path.write_text("== the stews\nsoups-tools\n", encoding="utf-8")
    assert p.results()["results"] == [("the stews", ["soups-tools"])]


@waiting
def test_no_setting_and_a_file_that_cannot_be_read_say_why(world, tmp_path):
    (tmp_path / "latin").write_bytes(b"\xff\xfe\xff")
    for path, why in (("", "no order file is set (NEEDS_ORDER)"), (str(tmp_path / "none"), "the order file could not be read (No such file or directory)"),
                      (str(tmp_path / "latin"), "the order file could not be read (it is not text)")):
        assert panel(world, path).results() == {"results": [], "twice": [], "refused": [], "why": why}


@waiting
def test_the_file_reaches_the_page(world, tmp_path):
    path = tmp_path / "order.txt"
    path.write_text("== the pond\nsoups-tools\n", encoding="utf-8")
    p = panel(world, str(path))
    p.shown = lambda: ([], json.dumps({"mailboxes": [], "live_listing": {"read": True, "why": None}}), None, None)
    code, _kind, body = podium.answer("GET", "/results?t=k", b"", "k", p, NOW)
    assert code == 200 and "the pond: no session" in body
