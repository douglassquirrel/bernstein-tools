"""conduct usage record, conduct usage (PLAN.md, "`conduct usage`", Settled 214, Request 87): a reading of the weekly
allowance recorded, and the burn rate worked out from it and from the dollars of the transcripts. Every project,
transcript, price and reading is invented. The sums themselves are pinned in tests/tier1/test_usage.py, with the week
worked out by hand: the same week is set up here in files, and the words come out the same."""

import datetime
import json
import os
import subprocess
import sys

import pytest
from conftest import tree
from test_conduct_status import entry
from test_conduct_tokens import HAIKU, prices, reply, store, transcript

from bernstein import usage

HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
UTC = datetime.timezone.utc
RESETS = "2026-10-20T02:00:00Z"
NOW = datetime.datetime(2026, 10, 18, 9, 40, tzinfo=UTC)
WEEK = [("2026-10-17T09:00:00Z", 90, {}), ("2026-10-18T03:00:00Z", 94, {}),
        ("2026-10-18T08:40:00Z", 96, {"spent": 12.5, "cap": 100.0, "credits": 50.0, "currency": "GBP",
                                      "source": "bernstein by hand"})]
# the dollars of the replies set up in week(), as the timeline the sums are given
HAND = [(datetime.datetime(2026, 10, 17, 12, 0, tzinfo=UTC), "opus", 40.0),
        (datetime.datetime(2026, 10, 17, 20, 0, tzinfo=UTC), "haiku", 20.0),
        (datetime.datetime(2026, 10, 18, 5, 0, tzinfo=UTC), "opus", 20.0),
        (datetime.datetime(2026, 10, 18, 8, 50, tzinfo=UTC), "opus", 2.0),
        (datetime.datetime(2026, 10, 18, 9, 10, tzinfo=UTC), "haiku", 2.0)]
RECORD = ("usage", "record", "--weekly", "99", "--resets", "2026-10-20T02:00Z")


def readings_path(world):
    return os.path.join(world.home, ".bernstein", "usage-readings.jsonl")


def readings(world, week=WEEK, extra=()):
    lines = []
    for when, weekly, more in week:
        r = {"time": when, "weekly": weekly, "resets": RESETS, "fable": None, "spent": None, "cap": None,
             "credits": None, "currency": None, "source": None}
        r.update(more)
        lines.append(json.dumps(r))
    path = readings_path(world)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("".join(line + "\n" for line in lines + list(extra)))
    return path


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def week(world):
    """soups-tools, with the dollars of tests/tier1/test_usage.py: $40 opus and $20 haiku between the first two readings,
    $20 opus between the second and third, then $2 opus at 08:50 and $2 haiku at 09:10 (opus is $25, haiku $5 a million
    tokens of output). The readings, the prices and the listing are there too."""
    folder = world.project("soups-tools", "code", sister="")
    transcript(world, folder, "s1",
               reply("a", "2026-10-17T12:00:00Z", output=1_600_000),
               reply("b", "2026-10-17T20:00:00Z", model=HAIKU, output=4_000_000),
               reply("c", "2026-10-18T05:00:00Z", output=800_000), reply("d", "2026-10-18T08:50:00Z", output=80_000),
               reply("e", "2026-10-18T09:10:00Z", model=HAIKU, output=400_000))
    prices(world)
    readings(world)
    world.listing([entry("soups-tools")])
    return folder


def test_a_reading_is_appended_with_the_time_from_the_clock(world):
    code, out, err = world.conduct(*RECORD, "--spent", "12.5", "--cap", "100", "--credits", "50", "--currency", "gbp",
                                   "--fable", "40", "--source", "bernstein by hand")
    path = readings_path(world)
    assert (code, err) == (0, "")
    assert out == f"Recorded a reading: weekly 99% (resets 2026-10-20T02:00Z), in {path}.\n"
    assert read(path) == (
        '{"time": "2026-10-18T09:40:00Z", "weekly": 99, "resets": "2026-10-20T02:00:00Z", "fable": 40, "spent": 12.5, '
        '"cap": 100.0, "credits": 50.0, "currency": "GBP", "source": "bernstein by hand", "credits_on": null}\n')


def test_a_reading_goes_after_the_others_which_are_never_touched(world):
    path = readings(world, extra=["this line is damaged"])
    before = read(path)
    assert world.conduct(*RECORD)[0] == 0
    after = read(path)
    assert after.startswith(before) and after[len(before):].count("\n") == 1


def test_a_dry_run_says_the_line_it_would_append_and_writes_nothing_not_even_the_folder(world):
    before = tree(world.home)
    code, out, err = world.conduct(*RECORD, "--dry-run")
    path = readings_path(world)
    assert (code, err) == (0, "")
    assert out == (f"Dry run: would append to {path}:\n"
                   '{"time": "2026-10-18T09:40:00Z", "weekly": 99, "resets": "2026-10-20T02:00:00Z", "fable": null, '
                   '"spent": null, "cap": null, "credits": null, "currency": null, "source": null, "credits_on": null}\n')
    assert tree(world.home) == before and not os.path.exists(os.path.dirname(path))


def test_the_readings_file_is_a_setting_and_its_folder_is_made(world, tmp_path):
    elsewhere = tmp_path / "some folder" / "readings.jsonl"
    world.write_conf(f"USAGE_READINGS={elsewhere}\n")
    assert world.conduct(*RECORD)[0] == 0
    assert json.loads(elsewhere.read_text())["weekly"] == 99 and not os.path.exists(readings_path(world))


@pytest.mark.parametrize("argv, why", [
    (("usage", "record", "--weekly", "100.5", "--resets", "2026-10-20T02:00Z"),
     "--weekly must be a whole number from 0 to 100"),
    ((*RECORD, "--source", "two\nlines"), "--source must be one line of at most 80 characters"),
    ((*RECORD, "--spent", "lots"), "--spent must be a number of 0 or more"),
    ((*RECORD, "--currency", "pounds"), "--currency must be three letters, such as GBP"),
    (("usage", "record", "--weekly", "9", "--resets", "2026-10-18T09:40Z"),
     "--resets 2026-10-18T09:40Z is not after now (2026-10-18T09:40Z)"),
    (("usage", "record", "--weekly", "9", "--resets", "soon"),
     "--resets soon is not a time: give YYYY-MM-DDTHH:MMZ or YYYY-MM-DD (UTC)"),
])
def test_a_reading_that_is_not_right_is_exit_2_saying_which_flag_and_nothing_is_written(world, argv, why):
    before = tree(world.home)
    assert world.conduct(*argv) == (2, "", f"conduct: {why}\n")
    assert tree(world.home) == before and not os.path.exists(readings_path(world))


@pytest.mark.parametrize("argv, why", [
    (("usage", "record", "--resets", "2026-10-20T02:00Z"), "conduct usage record needs --weekly and --resets"),
    (("usage", "record", "--weekly", "5"), "conduct usage record needs --weekly and --resets"),
    (("usage", "--weekly", "5"), "--weekly is for conduct usage record"),
    (("usage", "--source", "me"), "--source is for conduct usage record"),
    (("usage", "--dry-run"), "--dry-run is for conduct usage record"),
    (("usage", "record", "--json", "--weekly", "5", "--resets", "2026-10-20T02:00Z"), "--json is for conduct usage"),
])
def test_record_needs_its_two_flags_and_its_flags_are_for_it_alone(world, argv, why):
    assert world.conduct(*argv) == (2, "", f"conduct: {why}\n")
    assert not os.path.exists(readings_path(world))


@pytest.mark.parametrize("argv", [("usage", "record", "--week", "5", "--resets", "2026-10-20T02:00Z"),
                                  ("usage", "record", "--weekly", "5", "--reset", "2026-10-20T02:00Z"),
                                  ("usage", "--js"), ("usage", "record", *RECORD[2:], "--dry")])
def test_a_shortened_flag_is_refused_with_exit_2_and_nothing_is_written(world, argv):
    code, out, err = world.conduct(*argv)
    assert (code, out) == (2, "")
    assert err.startswith("conduct: unrecognized arguments: ") and err.endswith(" (conduct --help shows the form)\n")
    assert not os.path.exists(readings_path(world))


def test_a_word_that_is_not_a_verb_of_usage_is_exit_2(world):
    code, _, err = world.conduct("usage", "forget")
    assert code == 2 and err.startswith("conduct: ") and "forget" in err


def test_a_file_whose_last_line_has_no_line_break_is_not_appended_to(world):
    path = readings_path(world)
    os.makedirs(os.path.dirname(path))
    with open(path, "w") as f:
        f.write('{"time": "2026-10-17T09:00:00Z"}')
    before = tree(world.home)
    code, out, err = world.conduct(*RECORD)
    assert (code, out) == (4, "")
    assert err == (f"conduct: {path}: its last line has no line break, so appending would join it to the new reading; "
                   "nothing was written\n")
    assert tree(world.home) == before


def test_a_readings_file_that_cannot_be_read_is_exit_4(world):
    path = readings_path(world)
    os.makedirs(path)
    for argv in (RECORD, ("usage",)):
        code, out, err = world.conduct(*argv)
        assert (code, out) == (4, "")
        assert err.startswith(f"conduct: the readings file {path} cannot be read (")


def test_arguments_are_data_never_code(world):
    word = 'bernstein "by hand" \\ $HOME `x` </script> modèle'
    assert world.conduct(*RECORD, "--source", word)[0] == 0
    assert json.loads(read(readings_path(world)))["source"] == word
    assert world.calls() == []


def test_with_no_reading_it_says_so_and_has_no_figures_to_give_and_that_is_not_a_fault(world):
    code, out, err = world.conduct("usage")
    assert (code, err) == (0, "")
    assert out.splitlines() == [
        ("No usage reading yet: bernstein records one when it reads the usage tool (conduct usage record --weekly N "
         "--resets TIME)."),
        "Last 1 h: no figures (no prices file, or no transcripts to count).",
        "Last 3 h: no figures (no prices file, or no transcripts to count).",
        "Last 24 h: no figures (no prices file, or no transcripts to count)."]


def test_the_week_is_said_in_the_words_the_sums_give_it(world):
    week(world)
    code, out, err = world.conduct("usage")
    assert (code, err) == (0, "")
    found, bad = usage.read_readings(read(readings_path(world)))
    assert out.splitlines() == usage.lines(usage.report(found, bad, HAND, NOW))
    assert ("At the last 24 h rate ($3.50 an hour): within the line, but the allowance runs out before the reset: out "
            "about 2026-10-18T23:38Z; about $92.28 of credits needed to the reset (69.38 GBP).") in out


def test_the_json_gives_the_same_as_fields_with_the_file_and_the_prices(world):
    week(world)
    code, out, err = world.conduct("usage", "--json")
    assert (code, err) == (0, "")
    got = json.loads(out)
    assert got["file"] == readings_path(world) and got["prices"]["date"] == "2026-12-01"
    assert got["readings"] == 3 and got["bad_lines"] == [] and got["newest"]["weekly"] == 96
    assert got["rates"]["24h"]["total"] == pytest.approx(3.5)
    assert got["rates"]["24h"]["by_family"] == pytest.approx({"haiku": 22 / 24, "opus": 62 / 24})
    assert got["per_point"]["median"] == pytest.approx(40 / 3) and got["per_point"]["pairs"] == 3
    assert got["projection"]["3h"]["runs_out"] == "2026-10-19T22:20:00Z"
    assert got["pace"] == "within the line, but the allowance runs out before the reset"


def test_a_damaged_line_is_named_the_rest_are_used_and_the_file_is_as_it_was(world):
    week(world)
    path = readings(world, extra=["this is not json"])
    before = read(path)
    code, out, err = world.conduct("usage")
    assert (code, err) == (0, "")
    assert out.splitlines()[0] == "Readings file: line 4 could not be read (not JSON): left as it is, not used."
    assert "Newest reading: weekly 96%" in out and read(path) == before


def test_with_one_reading_the_rates_show_and_there_is_no_projection(world):
    week(world)
    readings(world, week=WEEK[2:])
    out = world.conduct("usage")[1]
    assert "Last 3 h: $1.33 an hour (haiku $0.67, opus $0.67)." in out
    assert "not enough readings yet" in out and "At the last" not in out


def test_without_a_prices_file_the_rates_have_no_figures_and_no_dollars_per_point_are_worked_out(world):
    week(world)
    os.remove(os.path.join(world.home, ".bernstein", "token-prices.conf"))
    code, out, _ = world.conduct("usage")
    assert code == 0 and "Last 24 h: no figures" in out and "Estimated now" not in out
    assert json.loads(world.conduct("usage", "--json")[1])["rates"] is None


def test_a_transcript_not_touched_since_before_the_dollars_are_wanted_is_not_opened(world):
    folder = week(world)
    named = "".join(c if c.isascii() and c.isalnum() else "-" for c in folder)
    os.utime(os.path.join(store(world), named, "s1.jsonl"), (1_000_000_000, 1_000_000_000))          # 2001
    got = json.loads(world.conduct("usage", "--json")[1])
    assert got["rates"]["24h"]["total"] == 0.0 and got["per_point"] is None


def test_the_dollars_are_read_back_to_the_oldest_reading_even_when_it_is_more_than_a_day_old(world):
    folder = week(world)
    # $2 haiku at 09:10 on the 17th: after the first reading (09:00), 24 h 30 min before now, so before the last day's window
    transcript(world, folder, "s2", reply("z", "2026-10-17T09:10:00Z", model=HAIKU, output=400_000))
    got = json.loads(world.conduct("usage", "--json")[1])
    assert got["per_point"]["high"] == pytest.approx(62 / 4)          # the first pair is $62 over 4 points, not $60


def test_the_pound_rate_and_the_stale_hours_are_settings(world):
    week(world)
    world.write_conf("USD_PER_GBP=2\nUSAGE_STALE=1\n")
    assert "about $4.89 of credits needed to the reset (2.44 GBP)." in world.conduct("usage")[1]
    readings(world, week=[WEEK[0], WEEK[1], ("2026-10-18T08:00:00Z", 96, {"currency": "GBP"})])
    assert "(OLD: more than 1 h)" in world.conduct("usage")[1]


def test_a_prices_file_that_is_wrong_is_exit_2_as_conduct_tokens_says(world):
    week(world)
    path = prices(world, "no date here\n")
    code, out, err = world.conduct("usage")
    assert (code, out) == (2, "")
    assert err.startswith(f"conduct: the prices file {path}: ")


def test_transcripts_that_cannot_be_read_are_exit_4(world):
    week(world)
    folder = store(world)
    os.rename(folder, folder + "-gone")
    with open(folder, "w") as f:
        f.write("not a folder")
    code, out, err = world.conduct("usage")
    assert (code, out) == (4, "") and err.startswith(f"conduct: the transcripts in {folder} cannot be read (")


def shut(request, path):
    """Make a file or a folder one that may not be read, until the test ends."""
    os.chmod(path, 0)
    request.addfinalizer(lambda: os.chmod(path, 0o700))
    return path


def named_folder(world, folder):
    return os.path.join(store(world), "".join(c if c.isascii() and c.isalnum() else "-" for c in folder))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("what", ["session", "helper", "folder"])
def test_transcripts_that_may_not_be_read_are_counted_and_named_and_the_figures_said_to_be_too_low(world, request, what):
    folder = week(world)
    here = named_folder(world, folder)
    transcript(world, folder, "s2", reply("y", "2026-10-18T09:20:00Z", output=80_000))
    path = os.path.join(here, "s2.jsonl")
    if what == "helper":
        path = os.path.join(here, "s2", "subagents", "agent-1.jsonl")
        os.makedirs(os.path.dirname(path))
        with open(path, "w", encoding="utf-8") as f:
            f.write("{}\n")
    if what == "folder":
        path = here + "-part"
        os.makedirs(path)
    shut(request, path)
    code, out, err = world.conduct("usage")
    assert (code, err) == (0, "")
    assert out.splitlines()[-1] == f"Not counted, 1 transcript that cannot be read, so every figure in dollars may be too low: {path}."
    assert json.loads(world.conduct("usage", "--json")[1])["unread_transcripts"] == [path]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_several_are_counted_and_the_first_named_and_one_two_projects_might_own_is_counted_once(world, request):
    folder = week(world)
    world.project("soups", "code", sister="")
    world.listing([entry("soups"), entry("soups-tools")])
    for name in ("s2", "s3", "s4"):
        transcript(world, folder, name, reply(name, "2026-10-18T09:20:00Z", output=80_000))
        shut(request, os.path.join(named_folder(world, folder), name + ".jsonl"))
    assert world.conduct("usage")[1].splitlines()[-1].endswith(f"3 transcripts that cannot be read, so every figure in dollars may be too low: "
                                                               f"{named_folder(world, folder)}/s2.jsonl and 2 more.")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_one_that_was_last_changed_before_the_dollars_are_wanted_is_not_counted(world, request):
    folder = week(world)
    transcript(world, folder, "s2", reply("y", "2025-10-18T09:20:00Z", output=80_000))
    path = os.path.join(named_folder(world, folder), "s2.jsonl")
    os.utime(path, (1_000_000_000, 1_000_000_000))
    shut(request, path)
    assert "cannot be read" not in world.conduct("usage")[1]
    assert json.loads(world.conduct("usage", "--json")[1])["unread_transcripts"] == []


def test_a_listing_that_cannot_be_read_is_exit_4(world):
    week(world)
    world.fail("lobster-mail:duty")
    code, out, err = world.conduct("usage")
    assert (code, out) == (4, "") and err.startswith("conduct: lobster-mail duty status --all failed (exit 1)")


def test_usage_writes_nothing(world):
    week(world)
    before = tree(world.home)
    assert world.conduct("usage")[0] == 0 and world.conduct("usage", "--json")[0] == 0
    assert tree(world.home) == before


def test_help_names_usage(world):
    code, out, _ = world.conduct("--help")
    assert code == 0 and "conduct usage [--json]" in out and "conduct usage record --weekly PERCENT --resets TIME" in out


def test_the_command_runs_as_a_program(world):
    done = subprocess.run([sys.executable, os.path.join(HERE, "conduct"), "usage", "record", "--weekly", "7",
                           "--resets", "2999-01-01"], capture_output=True, text=True, check=False,
                          env={"HOME": world.home, "PATH": world.bin + ":/usr/bin:/bin", "BERNSTEIN_CONF": world.conf})
    assert done.returncode == 0, done.stderr
    assert json.loads(read(readings_path(world)))["weekly"] == 7


# Request 88: the credits week of tests/tier1/test_usage_credits.py, in files: spent 10, 25 and 40 pounds, credits 100, cap 150, and
# $20, $25 and $4 of replies (opus is $25 a million tokens of output).
CWEEK = [(when, 100, {"spent": spent, "credits": 100.0, "cap": 150.0, "currency": "GBP"})
         for when, spent in (("2026-10-18T02:00:00Z", 10.0), ("2026-10-18T05:00:00Z", 25.0), ("2026-10-18T08:40:00Z", 40.0))]
CHAND = [(datetime.datetime(2026, 10, 18, h, 0, tzinfo=UTC), "opus", dollars) for h, dollars in ((3, 20.0), (6, 25.0), (9, 4.0))]


def credits_week(world):
    folder = world.project("soups-tools", "code", sister="")
    transcript(world, folder, "s1", reply("a", "2026-10-18T03:00:00Z", output=800_000),
               reply("b", "2026-10-18T06:00:00Z", output=1_000_000), reply("c", "2026-10-18T09:00:00Z", output=160_000))
    prices(world)
    readings(world, week=CWEEK)
    world.listing([entry("soups-tools")])


def test_the_credits_are_said_in_the_words_the_sums_give_them_and_the_json_has_them(world):
    credits_week(world)
    code, out, err = world.conduct("usage")
    assert (code, err) == (0, "")
    found, bad = usage.read_readings(read(readings_path(world)))
    assert out.splitlines() == usage.lines(usage.report(found, bad, CHAND, NOW))
    assert out.splitlines()[-1] == "Credits: credits run out before the reset (about 1 d 3 h short)."
    got = json.loads(world.conduct("usage", "--json")[1])
    assert got["credits_why"] is None and got["credits"]["per_dollar"]["median"] == pytest.approx(2 / 3)
    assert got["credits"]["projection"]["words"] == "credits run out before the reset (about 1 d 3 h short)"


def test_readings_with_no_spent_say_no_credits_figure_and_the_json_has_it_too(world):
    week(world)
    readings(world, week=[WEEK[0], WEEK[1], (WEEK[2][0], WEEK[2][1], {})])
    assert world.conduct("usage")[1].splitlines()[-1] == "Credits: no credits figure in the readings."
    got = json.loads(world.conduct("usage", "--json")[1])
    assert got["credits"] is None and got["credits_why"] == "no credits figure in the readings"


def test_the_credits_follow_the_pound_rate_setting_in_dollars(world):
    credits_week(world)
    world.write_conf("USD_PER_GBP=2\n")
    assert "the credits would stop sessions first (60.00 GBP, about $120.00)." in world.conduct("usage")[1]


# Request 98: readings in files that span a reset, and a week under 100% with the spend unmoved.
def credit_line(when, weekly, spent, **more):
    return (when, weekly, dict({"spent": spent, "credits": None, "cap": 150.0, "currency": "GBP"}, **more))


def test_the_allowance_paying_is_said_in_the_text_and_the_json_and_nothing_is_forecast(world):
    credits_week(world)
    readings(world, week=[credit_line("2026-10-18T05:00:00Z", 12, 40.0), credit_line("2026-10-18T08:40:00Z", 14, 40.0)])
    code, out, err = world.conduct("usage")
    assert (code, err) == (0, "")
    assert out.splitlines()[-1] == "Credits: the allowance is paying, not the credits (week at 14%, spend unchanged)."
    assert not [line for line in out.splitlines() if line.startswith("Credits estimated now")]
    got = json.loads(world.conduct("usage", "--json")[1])["credits"]
    assert got["allowance_paying"] is True and got["projection"] is None and got["estimate"] is None and got["skipped_pairs"] == 0


def test_a_pair_across_a_reset_is_left_out_said_and_counted_in_the_text_and_the_json(world):
    credits_week(world)
    readings(world, week=[credit_line("2026-10-17T20:00:00Z", 100, 10.0, resets="2026-10-18T02:00:00Z"),
                          credit_line("2026-10-18T08:40:00Z", 14, 40.0)])
    out = world.conduct("usage")[1].splitlines()
    assert "1 pair of readings spanned a reset and was left out of the credits figures." in out
    assert out[-1].startswith("Credits: no rate yet (a pair of readings that spans a reset makes none;")
    got = json.loads(world.conduct("usage", "--json")[1])["credits"]
    assert got["skipped_pairs"] == 1 and got["rates"] == {"last_pair": None, "longer": None} and got["per_dollar"] is None


def test_the_json_gives_the_dollars_of_each_of_the_last_24_hours(world):
    week(world)
    code, out, err = world.conduct("usage", "--json")
    hours = json.loads(out)["hours"]
    assert (code, err) == (0, "")
    assert [h["dollars"] for h in hours] == pytest.approx([0.0, 0.0, 40.0] + [0.0] * 7 + [20.0] + [0.0] * 8 + [20.0, 0.0, 0.0, 0.0, 4.0])
    assert hours[0]["start"] == "2026-10-17T09:40:00Z"


def test_the_json_has_no_hours_where_there_are_no_figures(world):
    week(world)
    os.remove(os.path.join(world.home, ".bernstein", "token-prices.conf"))
    assert json.loads(world.conduct("usage", "--json")[1])["hours"] is None
