"""podium's page script, run (gardener's Request 134, first piece): what a press sends, and where what became of it is said, when the answer comes
late, is a refusal or does not come at all. The script is taken out of a whole page as podium sends it and run against an invented browser
(pagedriver.js) in macOS's own JavaScript; nothing is fetched, every name is invented."""

import json
import os
import subprocess

import pytest
from test_podium_now import alive, without
from test_podium_strip import strip
from test_podium_view import NOW

from bernstein import podium

DRIVER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pagedriver.js")
ROWS = [alive("soups"), alive("stews"), without("salads")]
PROJECTS = podium.page(podium.view(ROWS, NOW, None, []), current="projects", token="secret")
STRIP = strip(ROWS)
NO_ANSWER = "No answer came (Load failed). It may be under way: look in Activity before you send it again."
WELL = {"command": "conduct stop soups --no-ring", "exit": 0, "output": "soups has handed over.\n", "error": "", "reminder": None, "log_error": None}


def play(tmp_path, *steps, html=PROJECTS, views=None):
    """What each step gave, in a browser that shows this page."""
    given = tmp_path / "given.json"
    given.write_text(json.dumps({"html": html, "steps": steps, "views": views or {}}), encoding="utf-8")
    done = subprocess.run(["/usr/bin/osascript", "-l", "JavaScript", DRIVER, str(given)], capture_output=True, text=True, check=False, timeout=30)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def on_strip(tmp_path, *steps):
    return play(tmp_path, *steps, html=podium.page(STRIP, current="now", token="secret", strip=True), views={"same": STRIP})


def button(verb, project, kind="act"):
    return f"""press('button.{kind}[data-verb="{verb}"][data-project="{project}"]')"""


def answer(path, status, said):
    return f"answer({json.dumps(path)}, {status}, {json.dumps(said)})"


SEND, TITLE, PROBLEM, NOTE = 'press("#act-go")', 'words("#act-title")', 'words("#act-problem")', 'words("#act-note")'


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_page_s_script_is_a_file_of_its_own_sent_as_it_is():
    with open(os.path.join(os.path.dirname(podium.__file__), "page.js"), encoding="utf-8") as f:
        script = f.read()
    assert "function refresh()" in script and f"<script>\n{script}</script>" in PROJECTS


# --- the dialog of the Projects page ---

def test_a_stop_that_went_well_says_done_in_its_own_dialog_and_can_only_be_closed(tmp_path):
    got = play(tmp_path, button("stop", "soups"), TITLE, SEND, 'sent("/run")', 'words("#act-progress")', answer("/run", 200, WELL), NOTE, 'words("#act-go")',
               'words("#act-cancel")', 'words("#act-progress")')
    assert got == ["pressed", "Stop soups", "pressed", [{"verb": "stop", "project": "soups"}], "Sending: Stop soups… 0 s", None, "Done.", None, "Close", None]


def test_a_second_press_of_send_while_it_is_sending_sends_nothing(tmp_path):
    got = play(tmp_path, button("stop", "soups"), SEND, SEND, 'press("#act-cancel")', 'sent("/run").length')
    assert got[1:] == ["pressed", "disabled", "disabled", 1]


def test_a_refusal_is_said_and_can_be_put_right_and_sent_again(tmp_path):
    got = play(tmp_path, button("stop", "soups"), SEND, answer("/run", 409, {"error": "podium is busy"}), PROBLEM, SEND, 'sent("/run").length')
    assert got[3:] == ["podium is busy", "pressed", 2]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_escape_closes_the_dialog_before_it_is_sent_and_after_and_not_while_it_is_sending(tmp_path):
    got = play(tmp_path, button("stop", "soups"), "escape()", button("stop", "soups"), SEND, "escape()", answer("/run", 200, WELL), "escape()")
    assert (got[1], got[4], got[6]) == (False, True, False)              # whether the dialog is open then


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("late", [answer("/run", 200, WELL), answer("/run", 200, dict(WELL, exit=5)), answer("/run", 409, {"error": "busy"}),
                                  'unanswered("/run")'])
def test_what_became_of_one_project_s_action_is_never_said_in_another_s_dialog(tmp_path, late):
    got = play(tmp_path, button("stop", "soups"), SEND, "escape(true)", button("stop", "stews"), late, TITLE, NOTE, PROBLEM, 'words("#act-shown")', SEND,
               'sent("/run")')
    assert got[5:9] == ["Stop stews", None, None, None]
    assert got[9:] == ["pressed", [{"verb": "stop", "project": "soups"}, {"verb": "stop", "project": "stews"}]]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_start_that_went_well_late_does_not_close_the_dialog_he_has_opened_since(tmp_path):
    got = play(tmp_path, button("start", "salads"), SEND, "escape(true)", button("stop", "stews"), answer("/run", 200, WELL), TITLE)
    assert got[-1] == "Stop stews"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_late_answer_does_not_end_the_wait_of_what_is_being_sent_now(tmp_path):
    got = play(tmp_path, button("stop", "soups"), SEND, "escape(true)", button("stop", "stews"), SEND, answer("/run", 200, WELL), 'words("#act-progress")', SEND,
               answer("/run", 200, WELL), NOTE)
    assert got[6:] == ["Sending: Stop stews… 0 s", "disabled", None, "Done."]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("ends, said", [
    ('unanswered("/run")', NO_ANSWER), ('cut("/run")', NO_ANSWER.replace("Load failed", "The network connection was lost")),
    (answer("/run", 500, "podium: something went wrong inside podium"),
     "podium: something went wrong inside podium It may be under way: look in Activity before you send it again.")])
def test_no_answer_is_not_said_as_nothing_was_run_and_there_is_no_send(tmp_path, ends, said):
    got = play(tmp_path, button("stop", "soups"), SEND, ends, PROBLEM, 'words("#act-go")', 'words("#act-cancel")', 'words("#act-progress")', "escape()")
    assert got[3:] == [said, None, "Close", None, False]


# --- the questions of the strip ---

ASK = {"soups": button("restart", "soups", "sact"), "stews": button("stop", "stews", "sact")}
SURE = {"soups": button("restart", "soups", "askgo"), "stews": button("stop", "stews", "askgo")}
SOUPS, STEWS = {"verb": "restart", "project": "soups"}, {"verb": "stop", "project": "stews"}
STRIPNOTE, QUESTION = 'words("#stripnote")', 'words(".asktext").slice(0, 16)'


def test_the_strip_s_question_sends_its_own_and_goes_once_it_was_taken(tmp_path):
    got = on_strip(tmp_path, ASK["soups"], SURE["soups"], 'sent("/strip")', answer("/strip", 202, {"started": "restart"}), 'view("same")', 'words(".ask")')
    assert got[2:] == [[SOUPS], None, None, None]


def test_a_refusal_stays_with_its_question(tmp_path):
    got = on_strip(tmp_path, ASK["soups"], SURE["soups"], answer("/strip", 409, {"error": "podium is already working on soups"}), 'view("same")', QUESTION,
                   'words(".askproblem")', STRIPNOTE)
    assert got[4:] == ["Restart soups? I", "podium is already working on soups", None]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("late, said", [(answer("/strip", 409, {"error": "podium is busy"}), "soups: podium is busy"),
                                        ('unanswered("/strip")', "soups: " + NO_ANSWER), (answer("/strip", 202, {"started": "restart"}), None)])
def test_the_button_that_is_pressed_is_what_is_sent_whatever_came_of_an_earlier_one(tmp_path, late, said):
    got = on_strip(tmp_path, ASK["soups"], SURE["soups"], ASK["stews"], late, STRIPNOTE, SURE["stews"], 'sent("/strip")')
    assert got[4:] == [said, "pressed", [SOUPS, STEWS]]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_refusal_that_comes_late_leaves_the_question_he_has_opened_since(tmp_path):
    got = on_strip(tmp_path, ASK["soups"], SURE["soups"], ASK["stews"], answer("/strip", 409, {"error": "podium is busy"}), 'view("same")', QUESTION,
                   'words(".askproblem")', SURE["stews"], 'sent("/strip")')
    assert got[5:] == ["Shut down stews?", None, "pressed", [SOUPS, STEWS]]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_no_answer_on_the_strip_closes_the_question_and_says_so_at_the_top(tmp_path):
    got = on_strip(tmp_path, ASK["soups"], SURE["soups"], 'unanswered("/strip")', 'view("same")', 'words(".ask")', STRIPNOTE)
    assert got[4:] == [None, "soups: " + NO_ANSWER]


def test_escape_takes_the_strip_s_question_away_and_nothing_is_sent(tmp_path):
    got = on_strip(tmp_path, ASK["soups"], "escape()", 'words(".ask")', 'sent("/strip")')
    assert got[2:] == [None, []]


def test_cancel_sends_its_own_project_at_once_and_a_refusal_is_said_at_the_top(tmp_path):
    says = {"soups": {"verb": "stop", "text": "sending the Stop", "failed": False, "done": False, "since": "2026-10-18T09:40:05Z"}}
    got = play(tmp_path, 'press("button.scancel")', 'press("button.scancel")', 'sent("/strip")', answer("/strip", 409, {"error": "it has handed over"}), STRIPNOTE,
               html=podium.page(strip(ROWS, says=says), current="now", token="secret", strip=True))
    assert got == ["pressed", "disabled", [{"verb": "cancel", "project": "soups"}], None, "soups: it has handed over"]
