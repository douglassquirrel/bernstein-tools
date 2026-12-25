import datetime
import json
import subprocess

import pytest

from bernstein import podium

NOW = datetime.datetime(2026, 10, 18, 9, 40, 5, tzinfo=datetime.timezone.utc)
ROWS = [{"mailbox": "lone-tools", "state": "off", "kind": "code", "folder": "/p/lone-tools", "model": "opus",
         "effort": "high", "sister": "", "claws": [], "serves": [], "refused": None, "duty": None,
         "pace": "normal", "new": 0, "open": 0, "handover_waiting": False, "reported": None}]
RAW = json.dumps({"root": "/m", "mailboxes": ROWS, "skipped": []}, indent=1) + "\n"


class Fetch:
    """Stands in for asking conduct: counts the calls and gives one canned answer."""

    def __init__(self, rows=ROWS, raw=RAW, error=None):
        self.answer, self.calls = (rows, raw, error), 0

    def __call__(self):
        self.calls += 1
        return self.answer


@pytest.mark.parametrize("target", [
    "/", "/?t=", "/?t=wrong", "/?t=secre", "/?t=secret1", "/?token=secret", "/view", "/status?t=nope",
    "/?t=secret&t=secret", "/?t=wrong&t=secret", "/nowhere", "/?T=secret",
])
def test_a_request_without_exactly_the_token_is_refused_403_and_conduct_is_not_asked(target):
    fetch = Fetch()
    code, kind, body = podium.respond("GET", target, "secret", fetch, NOW)
    assert (code, kind) == (403, "text/plain")
    assert body == "podium: this address needs the token: open the link podium printed when it started\n"
    assert fetch.calls == 0


def test_a_page_is_its_view_inside_the_page_and_conduct_is_asked_once():
    """Since Request 94 the front page is Now; the cards are the Projects page (tests/tier1/test_podium_pages.py has the rest)."""
    fetch = Fetch()
    marker = '<span id="needs" data-needs="0" hidden></span>'
    assert podium.respond("GET", "/projects?t=secret", "secret", fetch, NOW) == \
        (200, "text/html", podium.page(podium.view(ROWS, NOW, part="projects") + marker, "projects", "secret", 0))
    assert fetch.calls == 1


def test_view_is_the_fragment_alone_for_the_page_s_refresh():
    assert podium.respond("GET", "/view?t=secret", "secret", Fetch(), NOW) == (200, "text/html", podium.view(ROWS, NOW))


def test_status_is_what_conduct_printed_passed_through_unchanged():
    assert podium.respond("GET", "/status?t=secret", "secret", Fetch(), NOW) == (200, "application/json", RAW)


def test_when_conduct_fails_the_page_shows_why_and_status_is_502_with_the_reason():
    failed = Fetch(rows=[], raw=None, error="conduct status failed (exit 4)\n  conduct: lobster-mail is gone")
    code, kind, body = podium.respond("GET", "/?t=secret", "secret", failed, NOW)
    assert (code, kind) == (200, "text/html") and '<p class="error">conduct status failed (exit 4)' in body
    code, kind, body = podium.respond("GET", "/view?t=secret", "secret", failed, NOW)
    assert (code, kind) == (200, "text/html") and body == podium.view([], NOW, error=failed.answer[2])
    code, kind, body = podium.respond("GET", "/status?t=secret", "secret", failed, NOW)
    assert (code, kind) == (502, "application/json")
    assert json.loads(body) == {"error": "conduct status failed (exit 4)\n  conduct: lobster-mail is gone"}


@pytest.mark.parametrize("target", ["/nowhere?t=secret", "/view/?t=secret", "/status/x?t=secret", "//?t=secret",
                                    "/../etc/passwd?t=secret", "/VIEW?t=secret"])
def test_an_address_podium_does_not_have_is_404_and_conduct_is_not_asked(target):
    fetch = Fetch()
    assert podium.respond("GET", target, "secret", fetch, NOW) == \
        (404, "text/plain", "podium: there is nothing at this address\n")
    assert fetch.calls == 0


@pytest.mark.parametrize("method", ["POST", "PUT", "DELETE", "HEAD", "OPTIONS", "PATCH"])
def test_anything_but_get_is_405_and_conduct_is_not_asked(method):
    fetch = Fetch()
    assert podium.respond(method, "/?t=secret", "secret", fetch, NOW) == \
        (405, "text/plain", "podium: this address answers GET and nothing else\n")
    assert fetch.calls == 0


def test_a_token_with_awkward_characters_is_matched_as_data():
    token = "a b&c=d%/é"
    from urllib.parse import quote
    assert podium.respond("GET", "/view?t=" + quote(token, safe=""), token, Fetch(), NOW)[0] == 200
    assert podium.respond("GET", "/view?t=a", token, Fetch(), NOW)[0] == 403


class FakePanel:
    """Stands in for the panel: canned answers, and a record of what it was asked."""

    def __init__(self, rows=ROWS, raw=RAW, error=None, entries=()):
        self.answer, self.entries, self.asked = (rows, raw, error), list(entries), []

    def listing(self):
        self.asked.append("listing")
        return self.answer

    def send(self, action):
        self.asked.append(("send", action))
        if action == {"verb": "wake", "all": True}:
            return 409, {"error": "podium is busy with another action: try again when it has finished"}
        return 200, {"time": "2026-10-18T09:40:05Z", "command": "conduct stop recipes", "exit": 0,
                     "output": "Sent…\n", "error": "", "reminder": None, "log_error": None}


def body(**fields):
    return json.dumps(fields).encode("utf-8")


def test_a_fault_inside_podium_is_a_plain_500_never_a_traceback():
    class Broken(FakePanel):
        def listing(self):
            raise RuntimeError("boom")

    assert podium.answer("GET", "/?t=secret", b"", "secret", Broken(), NOW) == \
        (500, "text/plain", "podium: something went wrong inside podium (RuntimeError: boom); try Refresh\n")


def test_a_get_goes_to_the_page_with_the_panel_s_listing_and_what_it_has_run():
    run = {"time": "2026-10-18T09:38:00Z", "command": "conduct stop recipes", "exit": 0, "output": "Sent.\n",
           "error": "", "reminder": None, "log_error": None}
    panel = FakePanel(entries=[run])
    assert podium.answer("GET", "/view?t=secret", b"", "secret", panel, NOW) == \
        (200, "text/html", podium.view(ROWS, NOW, entries=[run]))
    assert panel.asked == ["listing"]
    assert podium.answer("PUT", "/view?t=secret", b"", "secret", panel, NOW)[0] == 405


def test_post_run_gives_the_action_to_the_panel_and_its_answer_as_json():
    panel = FakePanel()
    action = {"verb": "stop", "project": "recipes"}
    code, kind, text = podium.answer("POST", "/run", body(t="secret", action=action), "secret", panel, NOW)
    assert (code, kind) == (200, "application/json")
    assert json.loads(text) == {"time": "2026-10-18T09:40:05Z", "command": "conduct stop recipes", "exit": 0,
                                "output": "Sent…\n", "error": "", "reminder": None, "log_error": None}
    assert panel.asked == [("send", action)]


def test_post_run_passes_the_panel_s_status_on():
    panel = FakePanel()
    code, kind, text = podium.answer("POST", "/run", body(t="secret", action={"verb": "wake", "all": True}),
                                     "secret", panel, NOW)
    assert (code, kind) == (409, "application/json")
    assert json.loads(text) == {"error": "podium is busy with another action: try again when it has finished"}


def test_there_is_no_preview_to_post_to_and_a_ticket_is_no_action():
    panel = FakePanel()
    action = {"verb": "stop", "project": "recipes"}
    assert podium.answer("POST", "/preview", body(t="secret", action=action), "secret", panel, NOW) == (
        404, "text/plain", "podium: there is nothing to send to at this address\n")
    assert panel.asked == []
    podium.answer("POST", "/run", body(t="secret", ticket="tick"), "secret", panel, NOW)
    assert panel.asked == [("send", None)]                  # no action: the panel is asked, and refuses


@pytest.mark.parametrize("sent", [
    b"", b"not json", b"[]", b'"secret"', body(action={"verb": "stop"}), body(t="wrong", ticket="tick"),
    body(t=["secret"]), body(t=None), body(T="secret"), b'{"t": "secret"', b"\xff\xfe",
])
def test_a_post_whose_body_does_not_carry_the_token_is_403_and_the_panel_is_not_asked(sent):
    for path in ("/preview", "/run", "/run?t=secret", "/", "/nowhere"):
        panel = FakePanel()
        assert podium.answer("POST", path, sent, "secret", panel, NOW) == (
            403, "text/plain", "podium: this address needs the token: open the link podium printed when it started\n")
        assert panel.asked == []


def test_a_post_with_the_token_to_any_other_address_is_404_and_a_body_too_big_is_413():
    panel = FakePanel()
    for path in ("/", "/view", "/status", "/preview", "/preview/", "/run/x"):
        assert podium.answer("POST", path, body(t="secret"), "secret", panel, NOW) == (
            404, "text/plain", "podium: there is nothing to send to at this address\n")
    big = b" " * (podium.BODY_LIMIT + 1)
    assert podium.answer("POST", "/run", big, "secret", panel, NOW) == (
        413, "text/plain", "podium: that is more than podium takes in one request\n")
    assert panel.asked == []


def test_a_post_with_the_token_but_without_what_it_needs_goes_to_the_panel_to_refuse():
    panel = FakePanel()
    podium.answer("POST", "/run", body(t="secret"), "secret", panel, NOW)
    assert panel.asked == [("send", None)]


def ran(returncode=0, stdout="", stderr=""):
    def run(argv, **kwargs):
        run.seen = (argv, kwargs)
        return subprocess.CompletedProcess(argv, returncode, stdout, stderr)
    return run


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_asking_conduct_runs_status_json_as_an_argument_list_and_reads_the_rows():
    run = ran(stdout=RAW)
    assert podium.ask_conduct("/x y/conduct", {"HOME": "/h"}, run) == (ROWS, RAW, None)
    argv, kwargs = run.seen
    assert argv == ["/x y/conduct", "status", "--json"]
    assert kwargs == {"env": {"HOME": "/h"}, "capture_output": True, "text": True, "check": False, "timeout": 120}


def test_asking_conduct_gives_its_own_message_when_it_fails():
    run = ran(returncode=4, stderr="conduct: lobster-mail duty status --all failed (exit 1)\n  boom\n")
    assert podium.ask_conduct("/c", {}, run) == (
        [], None, "conduct status failed (exit 4)\n  conduct: lobster-mail duty status --all failed (exit 1)\n  boom")
    assert podium.ask_conduct("/c", {}, ran(returncode=2)) == ([], None, "conduct status failed (exit 2)")


@pytest.mark.parametrize("printed", ["", "not json", "[]", '{"mailboxes": 3}', '{"rows": []}', '{"mailboxes": [3]}',
                                     '{"mailboxes": [{"state": "off"}]}',
                                     '{"mailboxes": [{"mailbox": 3, "state": "off"}]}'])
def test_asking_conduct_refuses_output_that_is_not_its_json(printed):
    assert podium.ask_conduct("/c", {}, ran(stdout=printed)) == (
        [], None, "conduct status --json did not print the expected JSON")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_asking_conduct_says_so_when_it_cannot_be_run_or_does_not_answer():
    def missing(argv, **kwargs):
        raise FileNotFoundError(2, "No such file or directory")

    def hangs(argv, **kwargs):
        raise subprocess.TimeoutExpired(argv, kwargs["timeout"])

    assert podium.ask_conduct("/gone/conduct", {}, missing) == (
        [], None, "/gone/conduct could not be run (No such file or directory)")
    assert podium.ask_conduct("/c", {}, hangs) == ([], None, "conduct status did not answer within 120 seconds")


def test_when_open_is_not_there_to_run_podium_says_so_and_carries_on(monkeypatch):
    import io

    def missing(argv, **kwargs):
        raise FileNotFoundError(2, "No such file or directory")

    monkeypatch.setattr(podium.subprocess, "run", missing)
    err = io.StringIO()
    podium.open_in_browser("http://127.0.0.1:1/?t=x", {}, err)
    assert err.getvalue() == ("podium: the page could not be opened in the browser (No such file or directory); "
                              "open the link above yourself\n")


def test_a_connection_that_breaks_mid_answer_prints_nothing_in_the_terminal(capsys):
    server = podium.Server(("127.0.0.1", 0), podium.handler_for("secret", FakePanel(), lambda: NOW))
    try:
        try:
            raise BrokenPipeError(32, "Broken pipe")
        except BrokenPipeError:
            server.handle_error(None, ("127.0.0.1", 1))
    finally:
        server.server_close()
    assert capsys.readouterr() == ("", "")


def test_the_page_is_made_with_the_panel_s_idle_level_and_all_that_conduct_printed():
    alive = {"name": "x", "status": "idle", "started": None, "count": 1, "last_reply": "2026-10-18T09:10:00Z"}
    rows = [{"mailbox": "soups-tools", "state": "running", "kind": "code", "refused": None, "duty": None,
             "pace": "normal", "new": 0, "open": 0, "runs_in": "code", "live": alive, "live_note": None}]
    told = {"root": "/m", "mailboxes": rows, "skipped": [], "live_listing": {"read": False, "why": "x"}}

    class Told(FakePanel):
        idle_warn = 20

        def listing(self):
            return rows, json.dumps(told), None

    assert podium.answer("GET", "/view?t=secret", b"", "secret", Told(), NOW) == (
        200, "text/html", podium.view(rows, NOW, top=told, idle_warn=20))
    assert "long idle: 30 min" in podium.view(rows, NOW, top=told, idle_warn=20)
    assert podium.respond("GET", "/view?t=secret", "secret", lambda: (rows, "not json", None), NOW)[2] == \
        podium.view(rows, NOW)                                  # what conduct printed is the listing's to check
