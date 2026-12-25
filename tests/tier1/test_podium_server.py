"""podium's server line and each project's place in the card's queue (PLAN.md, "The server's state and the card's queue,
steps 2 and 3", Settled 194), from `server` and `card_places` in conduct status --json --server, which podium asks for at
most every SERVER_EVERY minutes. Every name, time and job here is invented."""

import datetime
import json
import subprocess

import pytest
from test_podium_live import a_row
from test_podium_view import NOW, row

from bernstein import podium

# NOW is 18 October 2026, 09:40:05 UTC
STATE = {"server": "aws", "state": "running", "since": "2026-10-17T06:35:55Z", "minutes": 1624, "cost": 190.73,
         "currency": "EUR", "read": "2026-10-18T09:35:32Z"}
BUSY = {"running": {"id": 241, "who": "soups-tools", "name": "s", "started": "2026-10-18T09:30:00Z"},
        "waiting": [{"id": 244, "who": "stews-tools", "name": "a", "started": None}], "reservation": None,
        "idle_since": None}


def found(**more):
    return dict({"set_up": True, "asked": "2026-10-18T09:40:00Z", "up": {"server": "aws", "state": "up",
                 "up_seconds": 3600}, "up_why": None, "state": STATE, "state_why": None, "queue": BUSY,
                 "queue_why": None}, **more)


def text(html):
    return html.split(">", 1)[1].rsplit("</p>", 1)[0]


def span_since(when):
    return podium.span(int((NOW - podium.stamp(when)).total_seconds() // 60))


# --- the line ---

def test_an_up_server_is_said_from_its_state_file_with_its_cost_and_the_card():
    html = podium.server_line(found(), NOW, 60)
    assert html.startswith('<p class="server">')
    assert text(html) == (f"server aws: up since 06:35 UTC on 17 October 2026 ({span_since('2026-10-17T06:35:55Z')}, "
                          "190.73 EUR at 09:35 UTC); card: job 241 for soups-tools, 1 waiting; asked 09:40 UTC")


def test_without_a_running_state_file_the_start_is_from_up_seconds_and_no_cost_is_said():
    for state in (None, dict(STATE, state="stopped")):
        assert text(podium.server_line(found(state=state, state_why="there is no file"), NOW, 60)).startswith(
            "server aws: up since 08:40 UTC (1 h); card: job 241")


def test_an_idle_card_is_said_and_marked_in_words_at_or_past_the_level():
    idle = dict(BUSY, running=None, waiting=[], idle_since="2026-10-18T07:35:00Z")
    html = podium.server_line(found(queue=idle), NOW, 60)
    assert html.startswith('<p class="server long" title="the card idle for 60 minutes or more while the server is up '
                           '(the setting SERVER_IDLE_WARN)">')
    assert f"; card idle {span_since('2026-10-18T07:35:00Z')} while the server is up;" in text(html)
    recent = dict(idle, idle_since="2026-10-18T09:15:00Z")
    html = podium.server_line(found(queue=recent), NOW, 60)
    assert html.startswith('<p class="server">') and "; card idle 25 min;" in text(html)


def test_a_queue_not_read_is_not_known_with_why():
    assert "; card: not known (server-card status --json failed (exit 143));" in text(podium.server_line(
        found(queue=None, queue_why="server-card status --json failed (exit 143)"), NOW, 60))


def test_a_server_not_answering_says_what_aws_last_said():
    stopped = dict(STATE, state="stopped", since=None, minutes=None, cost=None)
    assert text(podium.server_line(found(up={"server": "aws", "state": "not answering"}, state=stopped, queue=None,
                                         queue_why="the server is not up"), NOW, 60)) == (
        "server aws: not answering (stopped, starting or unreachable); AWS said stopped at 09:35 UTC; asked 09:40 UTC")
    assert text(podium.server_line(found(up={"server": "aws", "state": "not answering"}, state=None, queue=None),
                                   NOW, 60)) == ("server aws: not answering (stopped, starting or unreachable); "
                                                 "asked 09:40 UTC")


def test_not_set_up_not_known_and_nothing_asked():
    assert text(podium.server_line({"set_up": False}, NOW, 60)) == "server: not set up (SERVER_TOOLS, SERVER_SETTINGS)"
    assert text(podium.server_line(found(up={"server": "aws", "state": "not set up", "why": "no key"}), NOW, 60)) == (
        "server aws: not set up (no key); asked 09:40 UTC")
    assert text(podium.server_line(found(up=None, up_why="server-up --json failed (exit 9)", state=None, queue=None),
                                   NOW, 60)) == "server: not known (server-up --json failed (exit 9)); asked 09:40 UTC"
    assert podium.server_line(None, NOW, 60) == ""


def test_what_server_tools_says_is_only_data_on_the_page():
    odd = found(up={"server": "<b>aws</b>", "state": "up", "up_seconds": 60}, state=None,
                queue=dict(BUSY, running=dict(BUSY["running"], who="<script>x</script>")))
    html = podium.server_line(odd, NOW, 60)
    assert "<b>" not in html and "<script>" not in html and "&lt;script&gt;" in html


# --- each project's places ---

@pytest.mark.parametrize("place, said", [(0, "on the card (job 7)"), (1, "1st in the queue (job 7)"),
                                         (2, "2nd in the queue (job 7)"), (3, "3rd in the queue (job 7)"),
                                         (4, "4th in the queue (job 7)"), (11, "11th in the queue (job 7)"),
                                         (12, "12th in the queue (job 7)"), (13, "13th in the queue (job 7)"),
                                         (21, "21st in the queue (job 7)"), (22, "22nd in the queue (job 7)")])
def test_a_projects_place_is_said_on_its_line(place, said):
    html = podium.row_html(a_row(card_places=[{"job": 7, "place": place}]), NOW)
    assert f'<li class="wait">{said}</li>' in html


def test_no_places_or_odd_ones_add_nothing():
    plain = podium.row_html(a_row(), NOW)
    for value in (None, [], ["x", {"job": "7", "place": 1}, {"job": 7, "place": True}]):
        assert podium.row_html(a_row(card_places=value), NOW) == plain


def test_the_page_puts_the_server_line_under_the_time():
    rows = [dict(a_row(), mailbox="soups-tools")]
    made = podium.view(rows, NOW, top={"server": found()}, server_idle_warn=60)
    assert made.index('<p class="asof">') < made.index('<p class="server">') < made.index("<section")


# --- asking rarely ---

ROWS = [row("soups-tools", "running", duty="mac")]


class Conduct:
    """conduct status --json, with --server or without: records what it was asked."""

    def __init__(self):
        self.calls = []

    def __call__(self, argv, **how):
        self.calls.append((argv[1:], how["timeout"]))
        top = {"root": "/m", "mailboxes": [dict(r) for r in ROWS], "skipped": []}
        if "--server" in argv:
            top["server"] = found(asked=f"{clock.now:%Y-%m-%dT%H:%M:%SZ}")
            top["mailboxes"][0]["card_places"] = [{"job": 241, "place": 0}]
        return subprocess.CompletedProcess(argv, 0, json.dumps(top), "")


class clock:
    now = NOW


def panel(tmp_path, every):
    clock.now = NOW
    conduct = Conduct()
    return podium.Panel("/x/conduct", {}, lambda: clock.now, str(tmp_path / "podium.log"), run=conduct,
                        server_every=every), conduct


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_server_is_asked_at_the_first_look_then_only_every_so_many_minutes(tmp_path):
    p, conduct = panel(tmp_path, 15)
    rows, raw, _error = p.listing()
    assert conduct.calls[-1] == (["status", "--json", "--server"], 120 + 20 + 45)
    clock.now = NOW + datetime.timedelta(minutes=14, seconds=59)
    rows, raw, _error = p.listing()
    assert conduct.calls[-1] == (["status", "--json"], 120)
    top = json.loads(raw)
    assert top["server"]["asked"] == "2026-10-18T09:40:05Z" and rows[0]["card_places"] == [{"job": 241, "place": 0}]
    assert top["mailboxes"][0]["card_places"] == [{"job": 241, "place": 0}]
    clock.now = NOW + datetime.timedelta(minutes=15)
    p.listing()
    assert conduct.calls[-1] == (["status", "--json", "--server"], 185)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_not_set_up_is_never_asked_and_said_on_the_page_alone_and_no_setting_given_is_as_before(tmp_path):
    p, conduct = panel(tmp_path, 0)
    _rows, raw, _error = p.listing()
    assert conduct.calls == [(["status", "--json"], 120)] and "server" not in json.loads(raw)   # /status as conduct said
    assert p.server_fallback == {"set_up": False}
    _code, _kind, made = podium.respond("GET", "/view?t=k", "k", p.listing, NOW, server_fallback=p.server_fallback)
    assert '<p class="server">server: not set up (SERVER_TOOLS, SERVER_SETTINGS)</p>' in made
    p, conduct = panel(tmp_path, None)
    _rows, raw, _error = p.listing()
    assert conduct.calls == [(["status", "--json"], 120)] and "server" not in json.loads(raw)
    assert p.server_fallback is None


def test_what_is_not_known_or_not_there_is_left_out_of_the_line():
    no_start = found(up={"server": "aws", "state": "up"}, state=None)
    assert text(podium.server_line(no_start, NOW, 60)).startswith("server aws: up; card: job 241 for soups-tools, ")
    alone = found(queue=dict(BUSY, waiting=[]))
    assert "; card: job 241 for soups-tools; asked" in text(podium.server_line(alone, NOW, 60))
    queued = found(queue=dict(BUSY, running=None))
    assert "; card: 1 waiting; asked" in text(podium.server_line(queued, NOW, 60))
    odd = found(up={"server": "aws", "state": "rebooting"})
    assert text(podium.server_line(odd, NOW, 60)) == "server aws: rebooting; asked 09:40 UTC"
