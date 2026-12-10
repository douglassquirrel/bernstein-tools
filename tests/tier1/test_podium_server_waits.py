"""podium's line says when a project waits on the card or the server (PLAN.md, "Waits on the card or the server, step 1",
Settled 191), from `server_waits` in conduct status --json. Every name and job here is invented."""

from test_podium_live import LIVE, a_row
from test_podium_view import NOW, row

from bernstein import podium

CARD = {"what": "card", "job": 241, "tool": "server-card wait", "pid": 4300, "since": "2026-10-18T09:12:00Z"}
SERVER = {"what": "server", "job": None, "tool": "after-job", "pid": 4301, "since": "2026-10-17T22:05:00Z"}


def waits(html):
    return [part.split(">", 1)[1].split("</li>")[0] for part in html.split('<li class="wait')[1:]]


def test_each_wait_is_said_with_its_job_and_since_when_after_the_live_facts():
    html = podium.row_html(a_row(live=LIVE, server_waits=[CARD, SERVER]), NOW)
    assert waits(html) == ["waiting for card (job 241, since 09:12 UTC)",
                           "waiting for server (since 22:05 UTC on 17 October 2026)"]
    assert html.index('<li class="live">since 07:36 UTC</li>') < html.index('<li class="wait')


def test_a_wait_with_no_job_or_no_known_time_says_only_what_it_knows():
    no_job = dict(CARD, job=None)
    no_time = dict(SERVER, since="soon")
    assert waits(podium.row_html(a_row(server_waits=[no_job, no_time]), NOW)) == [
        "waiting for card (since 09:12 UTC)", "waiting for server"]


def test_no_waits_an_unread_listing_and_an_older_conduct_add_nothing():
    plain = podium.row_html(row("soups-tools", "running", duty="mac"), NOW)
    for value in ([], None):
        assert podium.row_html(dict(row("soups-tools", "running", duty="mac"), server_waits=value), NOW) == plain


def test_what_conduct_says_is_only_data_on_the_page():
    odd = dict(CARD, what='card"><script>x</script>', job="7</li>")
    html = podium.row_html(a_row(server_waits=[odd, "not a wait", {"what": 5}]), NOW)
    assert "<script>" not in html and "7</li>" not in html
    assert waits(html) == ["waiting for card&quot;&gt;&lt;script&gt;x&lt;/script&gt; (since 09:12 UTC)"]
