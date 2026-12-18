"""The context figure from lobster-tools' `session-check context` (PLAN.md, "The context figure from `session-check
context`", Settled 210): reading its answer, running it, and the id of a desktop session's transcript. The program is a
stand-in here; every id and figure is invented."""

import json
import os
import subprocess

import pytest

from bernstein import context

CLI = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
OTHER = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
SID = "local_11111111-1111-4111-8111-111111111111"
COMMAND = "/x y/lobster-tools/session-check"
GOOD = {"tokens": 135719, "window": 1000000, "percent": 14, "as_of": "2026-10-18T09:30:07Z", "warn": False}


def line(**change):
    return json.dumps(dict(GOOD, **change))


# --- reading its answer ---

@pytest.mark.parametrize("code, warn", [(0, False), (1, True)])
def test_exit_0_and_exit_1_are_both_an_answer_the_figure_passed_on_as_it_is(code, warn):
    assert context.figure_from(code, line(warn=warn) + "\n") == (dict(GOOD, warn=warn), None)


def test_only_the_five_figures_are_passed_on():
    figure, why = context.figure_from(0, json.dumps(dict(GOOD, extra="more", transcript="words")))
    assert (figure, why) == (GOOD, None) and list(figure) == ["tokens", "window", "percent", "as_of", "warn"]


@pytest.mark.parametrize("text", ["null\n", "", "not json at all", line()])
def test_exit_3_is_not_known_quietly_whatever_it_printed(text):
    assert context.figure_from(3, text) == (None, None)


@pytest.mark.parametrize("code", [2, 4, 127, -9, 255])
def test_any_other_exit_is_not_known_with_its_exit_code_as_the_reason(code):
    assert context.figure_from(code, line()) == (None, f"failed (exit {code})")


@pytest.mark.parametrize("text", [
    "", "{", "null", "[1, 2]", '"14%"', "14", line(warn=None), line(warn="yes"), line(warn=1),
    line(tokens="135719"), line(tokens=True), line(tokens=-1), line(tokens=1.5), line(tokens=None),
    line(window=0), line(window=-5), line(window="1M"), line(window=True),
    line(percent="14"), line(percent=-1), line(percent=14.0), line(percent=None),
    line(as_of=None), line(as_of=7), line(as_of=["x"]),
    json.dumps({"tokens": 1, "window": 1000, "percent": 0, "as_of": "x"}),
    json.dumps({"tokens": 1, "window": 1000, "percent": 0, "warn": False}),
])
def test_an_answer_that_is_not_the_shape_expected_is_not_known_with_that_as_the_reason(text):
    assert context.figure_from(0, text) == (None, "did not print the expected JSON")


def test_an_answer_over_the_window_is_passed_on_as_it_is():
    assert context.figure_from(1, line(tokens=1500000, percent=150, warn=True))[0]["percent"] == 150


# --- running it ---

class Runs:
    """A stand-in for subprocess.run that answers in turn: a CompletedProcess, or an exception it then raises."""

    def __init__(self, *answers):
        self.answers, self.calls = list(answers), []

    def __call__(self, argv, **kwargs):
        self.calls.append((argv, kwargs))
        answer = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        if isinstance(answer, BaseException):
            raise answer
        return answer


def said(code, out="", err=""):
    return subprocess.CompletedProcess([], code, out, err)


def figures(run, env=None, window=1000000, warn=60):
    return context.Figures(COMMAND, env if env is not None else {"HOME": "/h", "PATH": "/bin"}, window, warn, run=run)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_program_is_run_as_a_list_with_each_argument_apart_and_nothing_through_a_shell():
    run = Runs(said(0, line()))
    env = {"HOME": "/h", "PATH": "/bin", "ODD": "$(x) `y`"}
    assert figures(run, env, window=200000, warn=61).of(CLI) == GOOD
    ((argv, kwargs),) = run.calls
    assert argv == [COMMAND, "context", "--json", "--measures", "--transcript", CLI, "--window", "200000", "--warn", "61"]
    assert kwargs["env"] == env and kwargs["stdin"] == subprocess.DEVNULL and kwargs["capture_output"] is True
    assert kwargs["text"] is True and kwargs["check"] is False and kwargs["timeout"] == context.LIMIT
    assert not kwargs.get("shell")


@pytest.mark.parametrize("ident", [None, 7, "", "bad id; rm -rf /", "$(touch x)", "../" + CLI, CLI.upper(), CLI + "\n",
                                   "*", " " + CLI, "a" * 36, ["a", "list"], SID])
def test_an_id_that_is_not_a_transcript_s_name_is_never_given_to_the_program(ident):
    run = Runs(said(0, line()))
    f = figures(run)
    assert f.of(ident) is None and run.calls == [] and f.why is None


def test_each_transcript_is_asked_about_on_its_own():
    run = Runs(said(0, line(percent=14)), said(1, line(percent=61, warn=True)))
    f = figures(run)
    assert (f.of(CLI)["percent"], f.of(OTHER)["percent"]) == (14, 61)
    assert [call[0][4] for call in run.calls] == [CLI, OTHER]


def test_a_session_with_nothing_to_tell_is_not_known_and_nothing_is_said_of_it():
    f = figures(Runs(said(3, "null\n", "Cannot tell: no transcript.")))
    assert f.of(CLI) is None and f.why is None


@pytest.mark.parametrize("answer, why", [
    (FileNotFoundError(2, "No such file"), f"{COMMAND} was not found"),
    (PermissionError(13, "Permission denied"), f"{COMMAND} could not be run (Permission denied)"),
    (subprocess.TimeoutExpired([COMMAND], 10), f"{COMMAND} context gave no answer in 10 seconds"),
    (said(2, "", "bad argument"), f"{COMMAND} context failed (exit 2)"),
    (said(0, "not json"), f"{COMMAND} context did not print the expected JSON"),
    (said(0, line(percent="14")), f"{COMMAND} context did not print the expected JSON"),
])
def test_a_program_that_cannot_be_run_or_fails_gives_no_figure_and_a_reason_never_a_traceback(answer, why):
    f = figures(Runs(answer))
    assert f.of(CLI) is None and f.why == why


def test_the_reason_kept_is_the_first_and_a_later_answer_still_counts():
    f = figures(Runs(said(2), said(0, "garbage"), said(0, line())))
    assert (f.of(CLI), f.of(OTHER)) == (None, None)
    assert f.of(CLI) == GOOD and f.why == f"{COMMAND} context failed (exit 2)"


def test_the_limit_is_ten_seconds():
    assert context.LIMIT == 10


# --- the id of a desktop session's transcript ---

def store(tmp_path, sid=SID, entry=None, folder="acct"):
    """An invented store of the app's sessions with one entry; the store's folder."""
    root = tmp_path / "store"
    os.makedirs(root / folder / "org")
    data = {"sessionId": sid, "cliSessionId": CLI, "cwd": "/p/soups-tools"} if entry is None else entry
    with open(root / folder / "org" / (sid + ".json"), "w", encoding="utf-8") as f:
        f.write(data if isinstance(data, str) else json.dumps(data))
    return str(root)


def test_a_desktop_session_s_record_names_its_transcript_and_the_transcript_need_not_be_there(tmp_path):
    assert context.cli_id_of(store(tmp_path), SID) == CLI


@pytest.mark.parametrize("sid", [None, 7, "", "local_other", "*", "local_1111111-1111-4111-8111-111111111111",
                                 "../" + CLI, SID + "\n", ["a", "list"]])
def test_a_session_whose_id_is_not_the_app_s_kind_has_no_transcript_id(tmp_path, sid):
    assert context.cli_id_of(store(tmp_path), sid) is None


@pytest.mark.parametrize("cli", [None, 7, "", "*", "aaaaaaaa", "../" + CLI, CLI.upper(), CLI + "\n", ["a", "list"]])
def test_a_record_that_does_not_name_a_transcript_has_no_transcript_id(tmp_path, cli):
    assert context.cli_id_of(store(tmp_path, entry={"sessionId": SID, "cliSessionId": cli}), SID) is None


@pytest.mark.parametrize("text", ["{", "", json.dumps(["a list"]), json.dumps({"sessionId": SID}), "null"])
def test_a_record_that_is_not_json_or_not_an_object_or_names_nothing_has_no_transcript_id(tmp_path, text):
    assert context.cli_id_of(store(tmp_path, entry=text), SID) is None


def test_no_record_or_two_records_or_no_store_have_no_transcript_id(tmp_path):
    root = store(tmp_path)
    assert context.cli_id_of(root, "local_22222222-2222-4222-8222-222222222222") is None
    assert context.cli_id_of(str(tmp_path / "nowhere"), SID) is None
    os.makedirs(os.path.join(root, "acct2", "org2"))
    with open(os.path.join(root, "acct2", "org2", SID + ".json"), "w", encoding="utf-8") as f:
        json.dump({"sessionId": SID, "cliSessionId": OTHER}, f)
    assert context.cli_id_of(root, SID) is None                  # two records: which is it?


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads any file")
def test_a_record_that_cannot_be_read_has_no_transcript_id(tmp_path):
    root = store(tmp_path)
    path = os.path.join(root, "acct", "org", SID + ".json")
    os.chmod(path, 0)
    try:
        assert context.cli_id_of(root, SID) is None
    finally:
        os.chmod(path, 0o600)


def test_a_store_in_a_folder_with_an_awkward_name_is_only_ever_a_name(tmp_path):
    awkward = "it's a \"store\" $HOME `x` \\ [1] * ? <script> café été \U0001F980"
    root = tmp_path / awkward
    os.makedirs(root / "acct" / "org")
    with open(root / "acct" / "org" / (SID + ".json"), "w", encoding="utf-8") as f:
        json.dump({"sessionId": SID, "cliSessionId": CLI}, f)
    decoy = tmp_path / "decoy" / "acct" / "org"                  # what a * or a [1] in the name must not reach
    os.makedirs(decoy)
    with open(decoy / (SID + ".json"), "w", encoding="utf-8") as f:
        json.dump({"cliSessionId": OTHER}, f)
    assert context.cli_id_of(str(root), SID) == CLI


# --- the measures (Request 90, C): lobster-tools' `--measures` adds five keys to the figure ---

MEASURES = {"requests": 141, "startup": 143727, "latest": 308744, "growth": 165017, "read": 30706507}
MEASURE_KEYS = ("requests", "startup", "latest", "growth", "read")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_five_measures_are_passed_on_with_the_figure_when_session_check_gives_them():
    found = context.figure_from(0, line(**MEASURES) + "\n")
    assert found == (dict(GOOD, **MEASURES), None)
    assert list(found[0])[-5:] == list(MEASURE_KEYS)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_session_before_its_first_end_of_turn_has_a_null_startup_and_growth_and_the_rest():
    said = dict(MEASURES, startup=None, growth=None)
    assert context.figure_from(0, line(**said)) == (dict(GOOD, **said), None)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_growth_may_be_negative_after_a_compaction_and_is_passed_on_as_it_is():
    said = dict(MEASURES, latest=90000, growth=-53727)
    assert context.figure_from(0, line(**said)) == (dict(GOOD, **said), None)


def test_a_figure_with_none_of_the_measures_is_the_figure_as_before():
    assert context.figure_from(0, line()) == (GOOD, None)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("change", [
    {"requests": "141"}, {"requests": -1}, {"requests": None}, {"requests": 1.5}, {"requests": True},
    {"startup": -1}, {"startup": "143727"}, {"startup": 1.5}, {"startup": True}, {"latest": None}, {"latest": -5},
    {"read": None}, {"read": -1}, {"read": "all"}, {"growth": 1.5}, {"growth": "up"}, {"growth": False},
])
def test_a_measure_of_the_wrong_kind_makes_the_whole_answer_not_the_shape_expected(change):
    assert context.figure_from(0, line(**dict(MEASURES, **change))) == (None, context.NOT_THE_SHAPE)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("key", MEASURE_KEYS)
def test_some_of_the_measures_and_not_all_is_not_the_shape_expected(key):
    said = {k: v for k, v in MEASURES.items() if k != key}
    assert context.figure_from(0, line(**said)) == (None, context.NOT_THE_SHAPE)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_figures_pass_the_measures_on_from_the_program_s_answer_and_nothing_else_it_printed():
    run = Runs(said(0, line(**MEASURES, secret="not passed on")))
    assert figures(run).of(CLI) == dict(GOOD, **MEASURES)
