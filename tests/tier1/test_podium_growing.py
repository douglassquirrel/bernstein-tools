"""podium's words for a session that grows fast (Request 150, second step): conduct's own finding, in capitals beside the token figures."""

import pytest
from test_podium_view import NOW, measured, row

from bernstein import podium


def item(growing):
    r = measured(row("lone-tools", "running", duty="mac"))
    r["context"] = dict(r["context"], growing=growing)
    return podium.view([r], NOW)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_session_that_grows_fast_is_marked_in_capitals():
    html = item({"since": "2026-10-18T09:33:00Z", "rate": 6_100})
    assert '<li class="tokens over" title="' in html and "60,000 start-up · 120,000 latest · GROWING FAST</li>" in html
    assert "; GROWING FAST since 09:33Z: 6,100 tokens a reply" in html


@pytest.mark.parametrize("growing", [None, 7, {}, {"since": "soon", "rate": 7}, {"since": "2026-10-18T09:33:00Z", "rate": "many"}])
def test_none_or_what_is_not_of_the_shape_marks_nothing(growing):
    html = item(growing)
    assert "GROWING" not in html and '<li class="tokens" title="' in html
