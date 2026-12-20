"""What a session at work is working on (Request 111, PLAN.md question 162): a few words from the turn under way, read from the end of the session's
transcript and no further back than that turn (and, for a plan moved on in it, the plan's own call). The first of: a status the session reported
about work, of this turn; its plan's step under way (else the task, its `intro`); the description of its newest call, held steady for a minute;
else nothing. Only text leaves here: no command, no path, nothing a call was given but its `description`. Transcripts, plans and words are
invented; the app's plan tool and its calls are as a transcript of the app records them. Now is 18 October 2026 09:40:00 UTC and the turn under
way began at 09:30."""

import datetime
import json
import os

import pytest

from bernstein import doing

TID = "11111111-1111-4111-8111-111111111111"
NOW = datetime.datetime(2026, 10, 18, 9, 40, 0, tzinfo=datetime.timezone.utc)
PLAN = "mcp__ccd_turn__update_plan"
SECRET = "rm -rf /private/folder/with/a/secret"


def at(minute, second=0):
    return f"2026-10-18T09:{minute:02d}:{second:02d}.000Z"


def user(when, text="please do the work", side=False):
    return {"type": "user", "isSidechain": side, "timestamp": when, "message": {"role": "user", "content": text}}


def result(when):
    return {"type": "user", "isSidechain": False, "timestamp": when,
            "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t", "content": "fine"}]}}


def call(when, name, inputs, side=False):
    return {"type": "assistant", "isSidechain": side, "timestamp": when, "message": {"content": [
        {"type": "text", "text": "words the session wrote that are never printed"},
        {"type": "tool_use", "id": "t", "name": name, "input": inputs}]}}


def made(when, intro, steps, side=False):
    return call(when, PLAN, {"intro": intro, "items": [{"content": c, "status": s} for c, s in steps], "scope": "first_task"}, side)


def moved(when, **short):
    return call(when, PLAN, short)


def bash(when, description, side=False):
    return call(when, "Bash", {"command": SECRET, **({} if description is None else {"description": description})}, side)


def written(tmp_path, *rows, tail=""):
    folder = tmp_path / "projects" / "-an-invented-folder"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{TID}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows) + tail, encoding="utf-8")
    return str(tmp_path / "projects")


def doing_of(tmp_path, *rows, reported=None, tail="", **more):
    return doing.of(written(tmp_path, *rows, tail=tail), TID, reported, NOW, **more)


STEPS = [("Write the tests", "completed"), ("Write the code", "in_progress"), ("Run the suite", "pending")]
TURN = user(at(30))


# --- the plan ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_plan_made_in_this_turn_says_the_step_under_way_and_the_task_and_the_place_in_it(tmp_path):
    got = doing_of(tmp_path, TURN, made(at(31), "Building the export, tests first", STEPS))
    assert got == {"words": "Write the code", "kind": "plan", "task": "Building the export, tests first", "step": 2, "of": 3,
                   "step_words": "Write the code", "call": None, "reported": None}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_plan_moved_on_by_the_short_forms_says_the_step_then_under_way(tmp_path):
    base = [TURN, made(at(31), "The task", STEPS)]
    assert doing_of(tmp_path, *base, moved(at(32), advance=True))["words"] == "Run the suite"
    assert doing_of(tmp_path, *base, moved(at(32), done=[2], start=3))["step"] == 3
    assert doing_of(tmp_path, *base, moved(at(32), start=1))["words"] == "Write the tests"
    assert doing_of(tmp_path, *base, moved(at(32), done=[1, 2]))["step"] is None


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_done_and_start_at_once_and_numbers_that_name_no_item_are_taken_as_far_as_they_go(tmp_path):
    base = [TURN, made(at(31), "The task", STEPS)]
    got = doing_of(tmp_path, *base, moved(at(32), done=[5, 6, 2], start=3))
    assert (got["step"], got["words"]) == (3, "Run the suite")
    far = doing_of(tmp_path, *base, moved(at(32), done=[9], start=7))
    assert (far["step"], far["words"]) == (2, "Write the code")           # nothing named an item: the plan stays as it was


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_plan_made_anew_in_the_same_turn_is_the_plan(tmp_path):
    new = made(at(33), "A new task", [("Only step", "in_progress")])
    got = doing_of(tmp_path, TURN, made(at(31), "The task", STEPS), moved(at(32), advance=True), new)
    assert (got["task"], got["words"], got["step"], got["of"]) == ("A new task", "Only step", 1, 1)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_plan_whose_steps_are_all_done_while_the_session_works_says_the_task(tmp_path):
    done = [("One", "completed"), ("Two", "completed")]
    got = doing_of(tmp_path, TURN, made(at(31), "Wrapping the task up", done))
    assert (got["words"], got["kind"], got["step"], got["of"]) == ("Wrapping the task up", "plan", None, 2)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_plan_with_no_intro_and_no_step_under_way_says_nothing_of_itself(tmp_path):
    got = doing_of(tmp_path, TURN, made(at(31), None, [("One", "pending")]), bash(at(32), "Run the tests"))
    assert (got["kind"], got["words"]) == ("call", "Run the tests")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_plan_of_an_earlier_turn_is_not_shown_for_new_work(tmp_path):
    old = [user(at(10)), made(at(11), "Yesterday's task", STEPS), user(at(30)), bash(at(31), "Reading the new request")]
    got = doing_of(tmp_path, *old)
    assert got["kind"] == "call" and got["task"] is None and got["step"] is None


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_plan_made_in_an_earlier_turn_and_moved_on_in_this_one_is_shown(tmp_path):
    rows = [user(at(10)), made(at(11), "The long task", STEPS), result(at(12)), user(at(30)), moved(at(31), advance=True)]
    got = doing_of(tmp_path, *rows)
    assert (got["kind"], got["task"], got["words"], got["step"]) == ("plan", "The long task", "Run the suite", 3)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_short_form_with_no_plan_to_move_is_nothing_not_an_error(tmp_path):
    assert doing_of(tmp_path, user(at(30)), moved(at(31), advance=True)) is None


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_helper_agents_plan_and_calls_are_not_the_sessions(tmp_path):
    rows = [TURN, made(at(31), "The helper's task", STEPS, side=True), bash(at(32), "The helper's call", side=True)]
    assert doing_of(tmp_path, *rows) is None


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_plan_tool_of_another_name_or_shape_falls_to_the_next_source_and_never_raises(tmp_path):
    odd = [call(at(31), PLAN, {"intro": 7, "items": "no"}), call(at(32), PLAN, {"items": [1, {"content": 3, "status": None}]}),
           call(at(33), "some_other_update_plan", {"items": [{"content": "x", "status": "in_progress"}]}),
           call(at(34), PLAN, {"done": "three", "start": [1]}), bash(at(35), "Run the tests")]
    assert doing_of(tmp_path, TURN, *odd)["words"] == "Run the tests"


# --- the call ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_with_no_plan_the_description_of_the_newest_call_is_the_words_and_never_its_command(tmp_path):
    got = doing_of(tmp_path, TURN, bash(at(31), "Run the whole suite and lint"), result(at(32)), bash(at(33), "Check the diff"))
    assert got["kind"] == "call" and got["words"] == "Run the whole suite and lint" and got["call"] == "Check the diff"
    assert SECRET not in json.dumps(got) and "private" not in json.dumps(got)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_call_with_no_description_gives_nothing_not_its_command(tmp_path):
    assert doing_of(tmp_path, TURN, bash(at(31), None)) is None
    assert doing_of(tmp_path, TURN, bash(at(31), "   ")) is None


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_words_are_held_to_the_newest_call_a_minute_old_so_that_they_do_not_change_at_every_refresh(tmp_path):
    rows = [TURN, bash(at(31), "Older one"), bash(at(37, 30), "A minute old"), bash(at(39, 10), "Newer"), bash(at(39, 50), "Newest")]
    got = doing_of(tmp_path, *rows)
    assert (got["words"], got["call"]) == ("A minute old", "Newest")
    young = doing_of(tmp_path, TURN, bash(at(39, 20), "First of the turn"), bash(at(39, 50), "Second"))
    assert (young["words"], young["call"]) == ("First of the turn", "Second")          # none a minute old yet: the first, not the newest
    exactly = doing_of(tmp_path, TURN, bash(at(38, 59), "Old enough"), bash(at(39, 59), "New"))
    assert exactly["words"] == "Old enough"                                              # 61 seconds old
    edge = doing_of(tmp_path, TURN, bash(at(39), "Exactly a minute"), bash(at(39, 59), "New"))
    assert edge["words"] == "Exactly a minute"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_turn_that_has_just_begun_and_has_called_nothing_has_nothing_to_say(tmp_path):
    assert doing_of(tmp_path, user(at(39, 55))) is None


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_calls_of_an_earlier_turn_are_not_this_turns(tmp_path):
    assert doing_of(tmp_path, user(at(10)), bash(at(11), "Yesterday's work"), user(at(39, 55))) is None


# --- what the session reported ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_status_the_session_reported_about_work_in_this_turn_comes_first(tmp_path):
    rows = [TURN, made(at(31), "The task", STEPS), bash(at(32), "Run the tests")]
    said = {"status": "running: the nightly build", "set": "2026-10-18T09:35:00Z"}
    got = doing_of(tmp_path, *rows, reported=said)
    assert (got["kind"], got["words"], got["reported"]) == ("reported", "running: the nightly build", "running: the nightly build")
    assert (got["step"], got["task"], got["call"]) == (2, "The task", "Run the tests")          # the rest is for the hover


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("said", [
    {"status": "waiting for user: a yes", "set": "2026-10-18T09:35:00Z"},
    {"status": "waiting on the card", "set": "2026-10-18T09:35:00Z", "waiting_for": ["bernstein"]},
    {"status": "dormant", "set": "2026-10-18T09:35:00Z"},
    {"status": "idle: nothing to do", "set": "2026-10-18T09:35:00Z"},
    {"status": "working on the old thing", "set": "2026-10-18T09:20:00Z"},          # before this turn began
    {"status": "working on a thing", "set": "not a time"}, {"status": "working on a thing"}, {"status": 7, "set": "2026-10-18T09:35:00Z"},
    {"status": "   ", "set": "2026-10-18T09:35:00Z"}, "text", 5, []])
def test_a_status_that_waits_is_old_or_is_not_the_shape_is_not_used(tmp_path, said):
    got = doing_of(tmp_path, TURN, bash(at(32), "Run the tests"), reported=said)
    assert got["kind"] == "call"


# --- the turn ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_keep_warm_turn_says_nothing_whatever_the_session_did_before(tmp_path):
    warm = user(at(39), "Keep-warm check (set at bernstein's notice). Look back over this conversation")
    rows = [user(at(10)), made(at(11), "The task", STEPS), bash(at(12), "Real work"), warm]
    assert doing_of(tmp_path, *rows, reported={"status": "running: x", "set": "2026-10-18T09:39:30Z"}) is None


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_tool_result_does_not_begin_a_turn_and_a_helpers_user_line_does_not_either(tmp_path):
    rows = [TURN, made(at(31), "The task", STEPS), result(at(32)), user(at(33), "a helper's brief", side=True), result(at(34))]
    assert doing_of(tmp_path, *rows)["task"] == "The task"


# --- as text ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_words_are_one_line_as_typed_and_cut_with_an_ellipsis_with_the_whole_kept_apart(tmp_path):
    odd = "Fix <b>the</b> \"quote\" & the\nline   break"
    assert doing_of(tmp_path, TURN, bash(at(31), odd))["words"] == 'Fix <b>the</b> "quote" & the line break'
    long = "word " * 200
    got = doing_of(tmp_path, TURN, made(at(31), long, [("Step " + long, "in_progress")]))
    assert len(got["words"]) == doing.WORDS + 1 and got["words"].endswith("…") and got["words"].startswith("Step word word")
    assert len(got["task"]) <= doing.WHOLE + 1 and len(got["step_words"]) <= doing.WHOLE + 1 and got["task"].endswith("…")


# --- the file ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_line_half_written_or_damaged_is_passed_over(tmp_path):
    got = doing_of(tmp_path, TURN, bash(at(31), "Run the tests"), tail='{"type": "assistant", "message": {"content": [{"type": "tool_use", "inp')
    assert got["words"] == "Run the tests"
    mid = written(tmp_path, TURN, bash(at(31), "Before"), tail="this is not json\n")
    assert doing.of(mid, TID, None, NOW)["words"] == "Before"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_no_transcript_two_of_a_name_a_name_that_is_not_an_id_or_a_folder_that_is_not_there_is_nothing(tmp_path):
    assert doing.of(str(tmp_path / "nothing"), TID, None, NOW) is None
    assert doing.of(written(tmp_path, TURN, bash(at(31), "x")), "not-an-id", None, NOW) is None
    assert doing.of(written(tmp_path, TURN, bash(at(31), "x")), None, None, NOW) is None
    assert doing.of("", TID, None, NOW) is None and doing.of(None, TID, None, NOW) is None
    other = tmp_path / "projects" / "-another"
    other.mkdir()
    (other / f"{TID}.jsonl").write_text(json.dumps(bash(at(31), "again")) + "\n")
    assert doing.of(str(tmp_path / "projects"), TID, None, NOW) is None


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_transcript_that_cannot_be_read_is_nothing(tmp_path):
    root = written(tmp_path, TURN, bash(at(31), "x"))
    os.chmod(os.path.join(root, "-an-invented-folder", f"{TID}.jsonl"), 0)
    try:
        assert doing.of(root, TID, None, NOW) is None or os.geteuid() == 0
    finally:
        os.chmod(os.path.join(root, "-an-invented-folder", f"{TID}.jsonl"), 0o644)


# --- what it costs ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_big_transcript_is_read_from_the_end_and_no_further_than_the_turn_when_there_is_no_plan_to_find(tmp_path, monkeypatch):
    filler = [bash(at(10), "x" * 80) for _ in range(500)]
    read = []
    real = doing.backwards

    def counting(path, block, limit):
        for line in real(path, block, limit):
            read.append(line)
            yield line

    monkeypatch.setattr(doing, "backwards", counting)
    root = written(tmp_path, *filler, TURN, bash(at(31), "Run the tests"), bash(at(32), "Look again"))
    assert doing.of(root, TID, None, NOW, block=4096)["words"] == "Look again"
    assert len(read) <= 4          # the two calls, the turn's first line, and the line before it at the most


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_looking_back_is_bounded_and_a_turn_longer_than_that_is_taken_as_far_as_it_is_read(tmp_path):
    filler = [bash(at(11), f"Filler call {n}") for n in range(300)]
    root = written(tmp_path, made(at(5), "Ancient plan", STEPS), user(at(10)), *filler, moved(at(31), advance=True))
    short = doing.of(root, TID, None, NOW, block=4096, look_back=2048)          # neither the turn nor the plan's own call is in reach
    assert (short["kind"], short["task"], short["step"], short["words"]) == ("call", None, None, "Filler call 299")
    assert doing.of(root, TID, None, NOW, block=4096)["task"] == "Ancient plan"
