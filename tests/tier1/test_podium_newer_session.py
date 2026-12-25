"""podium's link to a newer session that has not the project's name (Request 151, gardener's mend): beside the first, and only the app's own kind of link."""

import pytest
from test_podium_view import NOW, row, with_session

from bernstein import podium

LINK = "claude://claude.ai/epitaxy/local_22222222-2222-4222-8222-222222222222"


def page(newer):
    r = with_session(row("lone-tools", "running", duty="mac"))
    r["session"] = dict(r["session"], titled=True, newer=newer)
    return podium.view([r], NOW)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_newer_session_has_a_link_of_its_own_beside_the_first():
    html = page({"id": "x", "link": LINK, "last_activity": "2026-10-18T09:33:21Z"})
    assert (f'">Open</a> <a class="open" href="{LINK}" title="A newer session in its folder, with another title: it may have just begun, or be a chat of '
            'your own (last active 09:33 UTC)">Open the newer one</a>') in html


@pytest.mark.parametrize("newer", [None, "x", {}, {"link": 7}, {"link": "https://example.com/"}, {"link": LINK + "&x=1"}])
def test_with_none_or_another_kind_of_link_there_is_the_first_alone(newer):
    html = page(newer)
    assert '">Open</a>' in html and "Open the newer one" not in html
