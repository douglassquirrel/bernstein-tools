import pytest

from bernstein.settings import SettingsRefused, options_for_new_lobster, read_settings

HOME = "/home/sq"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_an_empty_file_gives_the_defaults_with_home_filled_in():
    assert read_settings("", HOME) == {
        "TEMPLATE": "/home/sq/projects/code/bernstein-code/templates/lobster",
        "NON_CODE_DIR": "/home/sq/projects/non-code",
        "CODE_DIR": "/home/sq/projects/code",
        "MODEL": "opus",
        "EFFORT": "high",
        "LOBSTER_MAIL": "/home/sq/projects/code/lobster-tools-code/lobster-tools/lobster-mail",
        "MAIL_ROOT": "/home/sq/projects/mail",
        "PYTHON": "/usr/bin/python3",
        "PODIUM_PORT": "8417",
        "PODIUM_LOG": "/home/sq/.bernstein/podium.log",
        "APP_SESSIONS": "/home/sq/Library/Application Support/Claude/claude-code-sessions",
        "APP_COWORK_SESSIONS": "/home/sq/Library/Application Support/Claude/local-agent-mode-sessions",
        "APP_TRANSCRIPTS": "/home/sq/.claude/projects",
        "CONTEXT_WINDOW": "1000000",
        "CONTEXT_WARN": "60",
        "CLAUDE": "claude",
        "IDLE_WARN": "60",
        "BACKGROUND_MODE": "auto",
        "BACKGROUND_ISOLATION": "none",
        "MODEL_IDS": "",
        "PS": "/bin/ps",
        "SERVER_TOOLS": "",
        "SERVER_SETTINGS": "",
        "SERVER_EVERY": "15",
        "SERVER_IDLE_WARN": "60",
        "WATCH_STATE": "/home/sq/.bernstein/watch-state.json",
        "WATCH_EVERY": "10",
        "WATCH_CARD_EVERY": "2",
        "CARD_WAIT": "10",
        "CARD_SHORT": "30",
        "RESTART_OPEN_WAIT": "900",
        "MAIL_UNREAD_WARN": "10",
        "PROBLEM_CONTEXT": "80",
        "QUESTION_WAIT": "60",
        "RESTART_GONE_WAIT": "120",
        "RESTART_REOPEN_WAIT": "60",
        "TOKEN_PRICES": "/home/sq/.bernstein/token-prices.conf",
        "SESSION_CHECK": "/home/sq/projects/code/lobster-tools-code/lobster-tools/session-check",
        "CLAUDE_MD_WARN": "40000",
        "MEMORY_WARN": "20000",
        "USAGE_READINGS": "/home/sq/.bernstein/usage-readings.jsonl",
        "USAGE_STALE": "6",
        "USD_PER_GBP": "1.33",
        "USAGE_CACHE": "5",
        "LOGIN_WARN": "3",
        "FIXED_LOAD_BUDGET": "0",
        "STARTUP_BUDGET": "0",
        "REQUEST_BUDGET": "250000",
        "GROWTH_BUDGET": "0",
        "GROWTH_STRETCH": "50",
        "LOBSTER_TOOLS_CONF": "/home/sq/.lobster-tools.conf",
        "BACKGROUND_LINKS": "/home/sq/.bernstein/background-links.json",
        "MOVE_CPU": "0.1",
        "MOVE_BYTES": "100000",
        "STILL_MINUTES": "5",
        "HELPER_MINUTES": "3",
        "LOOKS": "/home/sq/.bernstein/looks.json",
        "FIGURES": "/home/sq/.bernstein/figures.json",
        "STARTS": "/home/sq/.bernstein/starts",
        "RODS": "/home/sq/.bernstein/rods.json",
        "NETTOP": "/usr/bin/nettop",
        "OPUS_ONLY": "",
        "RATE_CHANGED": "",
        "USAGE_SOURCE": "",
        "AT_WORK": "/home/sq/.bernstein/at-work.json",
        "CHECK_STATE": "/home/sq/.bernstein/check-state.json",
        "CHECK_LOG": "/home/sq/.bernstein/check.log",
        "CHECK_EVERY": "0",
        "CHECK_LETTER": "",
        "PROJECT_ORDER": "",
        "NEEDS_ORDER": "",
        "LOAD_WORD": "",
        "ACCOUNTS": "",
    }


def test_a_setting_overrides_its_default_and_comments_blank_lines_and_quotes_are_handled():
    text = "# my settings\n\nCODE_DIR = ~/work/code\nMODEL='sonnet'\nEFFORT=\"max\"\n"
    got = read_settings(text, HOME)
    assert (got["CODE_DIR"], got["MODEL"], got["EFFORT"]) == ("/home/sq/work/code", "sonnet", "max")
    assert got["NON_CODE_DIR"] == "/home/sq/projects/non-code"


def test_a_path_with_spaces_and_non_ascii_letters_is_kept_whole():
    got = read_settings('TEMPLATE="~/My Drive/modèles"\n', HOME)
    assert got["TEMPLATE"] == "/home/sq/My Drive/modèles"


@pytest.mark.parametrize(
    "text, why",
    [
        ("CODE_DIR=~/x\nFOO=1\n", "line 2: unknown setting FOO"),
        ("just words\n", "line 1: not a KEY=value line: just words"),
        ("EFFORT=extreme\n", "line 1: EFFORT must be one of low, medium, high, xhigh, max"),
        ("MODEL=\n", "line 1: MODEL is empty"),
        ("MODEL=opus 5\n", "line 1: MODEL must be one word, such as opus or sonnet"),
        ("PODIUM_PORT=web\n", "line 1: PODIUM_PORT must be a whole number from 0 to 65535"),
        ("# c\nPODIUM_PORT=65536\n", "line 2: PODIUM_PORT must be a whole number from 0 to 65535"),
        ("PODIUM_PORT=-1\n", "line 1: PODIUM_PORT must be a whole number from 0 to 65535"),
        ("PODIUM_PORT=80.5\n", "line 1: PODIUM_PORT must be a whole number from 0 to 65535"),
        ("PODIUM_PORT=\n", "line 1: PODIUM_PORT must be a whole number from 0 to 65535"),
        ("CONTEXT_WARN=sixty\n", "line 1: CONTEXT_WARN must be a whole number from 1 to 100"),
        ("CONTEXT_WARN=0\n", "line 1: CONTEXT_WARN must be a whole number from 1 to 100"),
        ("CONTEXT_WARN=101\n", "line 1: CONTEXT_WARN must be a whole number from 1 to 100"),
        ("CONTEXT_WARN=60%\n", "line 1: CONTEXT_WARN must be a whole number from 1 to 100"),
        ("CONTEXT_WARN=59.5\n", "line 1: CONTEXT_WARN must be a whole number from 1 to 100"),
        ("CONTEXT_WARN=\n", "line 1: CONTEXT_WARN must be a whole number from 1 to 100"),
        ("# c\nCONTEXT_WINDOW=1,000,000\n", "line 2: CONTEXT_WINDOW must be a whole number from 1000 to 100000000"),
        ("CONTEXT_WINDOW=999\n", "line 1: CONTEXT_WINDOW must be a whole number from 1000 to 100000000"),
        ("CONTEXT_WINDOW=100000001\n", "line 1: CONTEXT_WINDOW must be a whole number from 1000 to 100000000"),
        ("CONTEXT_WINDOW=1M\n", "line 1: CONTEXT_WINDOW must be a whole number from 1000 to 100000000"),
        ("CONTEXT_WINDOW=-200000\n", "line 1: CONTEXT_WINDOW must be a whole number from 1000 to 100000000"),
        ("CONTEXT_WINDOW=\n", "line 1: CONTEXT_WINDOW must be a whole number from 1000 to 100000000"),
        ("CONTEXT_WINDOW=٢٠٠٠٠٠\n", "line 1: CONTEXT_WINDOW must be a whole number from 1000 to 100000000"),
    ],
)
def test_refuses_a_bad_settings_line_naming_it(text, why):
    with pytest.raises(SettingsRefused) as refused:
        read_settings(text, HOME)
    assert str(refused.value) == why


def test_the_name_and_the_settings_make_the_options():
    o = options_for_new_lobster(["recipes"], read_settings("", HOME))
    assert (o.name, o.public, o.dry_run, o.model, o.effort) == ("recipes", False, False, "opus", "high")
    assert o.code_dir == "/home/sq/projects/code"


def test_flags_win_over_settings():
    settings = read_settings("MODEL=sonnet\nCODE_DIR=~/a\n", HOME)
    o = options_for_new_lobster(
        ["--public", "--dry-run", "--model", "opus", "--effort", "low", "--code-dir", "/b",
         "--non-code-dir", "/c", "--template", "/t", "recipes"], settings)
    assert (o.public, o.dry_run, o.model, o.effort) == (True, True, "opus", "low")
    assert (o.code_dir, o.non_code_dir, o.template) == ("/b", "/c", "/t")


def test_refuses_a_bad_effort_flag():
    with pytest.raises(SettingsRefused) as refused:
        options_for_new_lobster(["--effort", "huge", "recipes"], read_settings("", HOME))
    assert str(refused.value) == "--effort must be one of low, medium, high, xhigh, max"


def test_refuses_a_bad_name_with_the_rule():
    with pytest.raises(SettingsRefused) as refused:
        options_for_new_lobster(["Recipes"], read_settings("", HOME))
    assert str(refused.value) == "the name Recipes cannot be used: use only lower-case letters, digits and hyphens"


def test_an_absolute_path_is_kept_as_it_is():
    assert read_settings("CODE_DIR=/srv/code\n", HOME)["CODE_DIR"] == "/srv/code"


def test_claw_takes_a_tools_name_and_refuses_the_pair_flags():
    o = options_for_new_lobster(["--claw", "word-tools"], read_settings("", HOME))
    assert (o.claw, o.name, o.claws) == (True, "word-tools", [])
    for flag in ("--tools", "--non-code-path"):
        with pytest.raises(SettingsRefused) as refused:
            options_for_new_lobster(["--claw", "--render-into", "/d", flag, "x", "word-tools"], read_settings("", HOME))
        assert str(refused.value) == f"{flag} cannot be used with --claw, which has no non-code half"
    with pytest.raises(SettingsRefused) as refused:
        options_for_new_lobster(["--claw", "Word Tools"], read_settings("", HOME))
    assert str(refused.value) == "the claw name Word Tools cannot be used: use only lower-case letters, digits and hyphens"


def test_claws_lists_the_further_claws_a_non_code_project_uses_and_needs_render_into():
    o = options_for_new_lobster(["--render-into", "/d", "--claws", "word-tools  google-docs-tools", "beyond-ai"],
                                read_settings("", HOME))
    assert (o.claw, o.claws) == (False, ["word-tools", "google-docs-tools"])
    assert options_for_new_lobster(["recipes"], read_settings("", HOME)).claws == []
    with pytest.raises(SettingsRefused) as refused:
        options_for_new_lobster(["--claws", "word-tools", "recipes"], read_settings("", HOME))
    assert str(refused.value) == "--claws needs --render-into"
    with pytest.raises(SettingsRefused) as refused:
        options_for_new_lobster(["--render-into", "/d", "--claws", "word-tools Bad", "recipes"], read_settings("", HOME))
    assert str(refused.value) == "the claw name Bad cannot be used: use only lower-case letters, digits and hyphens"
    with pytest.raises(SettingsRefused) as refused:
        options_for_new_lobster(["--render-into", "/d", "--claws", "word-tools", "--claw", "x-tools"], read_settings("", HOME))
    assert str(refused.value) == "--claws cannot be used with --claw, which has no non-code half"


def test_the_podium_port_setting_is_kept_when_it_is_a_port_number():
    assert read_settings("PODIUM_PORT=9000\n", HOME)["PODIUM_PORT"] == "9000"
    assert read_settings('PODIUM_PORT="0"\n', HOME)["PODIUM_PORT"] == "0"
    assert read_settings("PODIUM_PORT=65535\n", HOME)["PODIUM_PORT"] == "65535"


def test_the_podium_log_setting_is_a_path_with_home_filled_in():
    assert read_settings("PODIUM_LOG=~/logs/my podium.log\n", HOME)["PODIUM_LOG"] == "/home/sq/logs/my podium.log"
    assert read_settings("PODIUM_LOG=/var/tmp/p.log\n", HOME)["PODIUM_LOG"] == "/var/tmp/p.log"



def test_the_context_window_and_the_warning_level_are_kept_when_they_are_whole_numbers_in_range():
    got = read_settings("CONTEXT_WINDOW=200000\nCONTEXT_WARN='75'\n", HOME)
    assert (got["CONTEXT_WINDOW"], got["CONTEXT_WARN"]) == ("200000", "75")
    edges = read_settings("CONTEXT_WINDOW=1000\nCONTEXT_WARN=1\n", HOME)
    assert (edges["CONTEXT_WINDOW"], edges["CONTEXT_WARN"]) == ("1000", "1")
    tops = read_settings("CONTEXT_WINDOW=100000000\nCONTEXT_WARN=100\n", HOME)
    assert (tops["CONTEXT_WINDOW"], tops["CONTEXT_WARN"]) == ("100000000", "100")


def test_where_the_transcripts_are_is_a_path_with_home_filled_in():
    assert read_settings("APP_TRANSCRIPTS=~/my claude/projects\n", HOME)["APP_TRANSCRIPTS"] == "/home/sq/my claude/projects"


def test_the_claude_command_is_a_name_path_finds_or_a_path_with_home_filled_in():
    assert read_settings("", HOME)["CLAUDE"] == "claude"
    assert read_settings("CLAUDE=~/my tools/claude\n", HOME)["CLAUDE"] == "/home/sq/my tools/claude"
    assert read_settings("CLAUDE='/opt/odd bin/claude'\n", HOME)["CLAUDE"] == "/opt/odd bin/claude"


@pytest.mark.parametrize("value", ["0", "100001", "an hour", "60.5", "-5", "", "1h"])
def test_the_idle_level_must_be_a_whole_number_of_minutes_in_range(value):
    with pytest.raises(SettingsRefused) as refused:
        read_settings(f"IDLE_WARN={value}\n", HOME)
    assert str(refused.value) == "line 1: IDLE_WARN must be a whole number from 1 to 100000"


def test_the_idle_level_is_sixty_minutes_unless_set():
    assert read_settings("", HOME)["IDLE_WARN"] == "60"
    assert read_settings("IDLE_WARN=1\nCLAUDE=x\n", HOME)["IDLE_WARN"] == "1"
    assert read_settings("IDLE_WARN='100000'\n", HOME)["IDLE_WARN"] == "100000"


def test_background_mode_is_auto_unless_a_line_says_otherwise():
    assert read_settings("", HOME)["BACKGROUND_MODE"] == "auto"
    for mode in ("acceptEdits", "auto", "manual", "plan"):
        assert read_settings(f"BACKGROUND_MODE={mode}\n", HOME)["BACKGROUND_MODE"] == mode


@pytest.mark.parametrize("mode", ["bypassPermissions", "dontAsk"])
def test_background_mode_refuses_by_name_a_mode_that_skips_permissions(mode):
    with pytest.raises(SettingsRefused) as refused:
        read_settings(f"BACKGROUND_MODE={mode}\n", HOME)
    assert str(refused.value) == (f"line 1: BACKGROUND_MODE must not be {mode}: it starts a session that never asks "
                                  "for permission; use acceptEdits, auto, manual or plan")


@pytest.mark.parametrize("mode", ["", "Auto", "default", "auto manual"])
def test_background_mode_refuses_a_mode_claude_has_not(mode):
    with pytest.raises(SettingsRefused) as refused:
        read_settings(f"BACKGROUND_MODE={mode}\n", HOME)
    assert str(refused.value) == "line 1: BACKGROUND_MODE must be one of acceptEdits, auto, manual, plan"


def test_background_isolation_is_none_unless_a_line_says_worktree():
    assert read_settings("", HOME)["BACKGROUND_ISOLATION"] == "none"
    assert read_settings("BACKGROUND_ISOLATION=worktree\n", HOME)["BACKGROUND_ISOLATION"] == "worktree"


@pytest.mark.parametrize("value", ["", "None", "off", "worktree none", '{"x": 1}'])
def test_background_isolation_refuses_anything_else(value):
    with pytest.raises(SettingsRefused) as refused:
        read_settings(f"BACKGROUND_ISOLATION={value}\n", HOME)
    assert str(refused.value) == "line 1: BACKGROUND_ISOLATION must be worktree or none"


def test_the_process_listing_command_is_bin_ps_or_a_path_with_home_filled_in():
    assert read_settings("", HOME)["PS"] == "/bin/ps"                          # Settled 189
    assert read_settings("PS=~/my tools/ps\n", HOME)["PS"] == "/home/sq/my tools/ps"


def test_the_server_settings_are_paths_with_home_filled_in_and_two_whole_numbers():   # Settled 194
    got = read_settings("SERVER_TOOLS=~/code/server tools\nSERVER_SETTINGS=~/servers/servers.conf\n"
                        "SERVER_EVERY=5\nSERVER_IDLE_WARN=90\n", HOME)
    assert (got["SERVER_TOOLS"], got["SERVER_SETTINGS"], got["SERVER_EVERY"], got["SERVER_IDLE_WARN"]) == (
        "/home/sq/code/server tools", "/home/sq/servers/servers.conf", "5", "90")


@pytest.mark.parametrize("line, why", [
    ("SERVER_EVERY=0", "line 1: SERVER_EVERY must be a whole number from 1 to 1440"),
    ("SERVER_EVERY=1441", "line 1: SERVER_EVERY must be a whole number from 1 to 1440"),
    ("SERVER_EVERY=a while", "line 1: SERVER_EVERY must be a whole number from 1 to 1440"),
    ("SERVER_IDLE_WARN=0", "line 1: SERVER_IDLE_WARN must be a whole number from 1 to 100000"),
    ("SERVER_IDLE_WARN=100001", "line 1: SERVER_IDLE_WARN must be a whole number from 1 to 100000")])
def test_a_server_time_that_is_not_a_whole_number_in_its_range_is_refused(line, why):
    with pytest.raises(SettingsRefused) as refused:
        read_settings(line + "\n", HOME)
    assert str(refused.value) == why


@pytest.mark.parametrize("line, why", [
    ("RESTART_GONE_WAIT=0", "line 1: RESTART_GONE_WAIT must be a whole number from 1 to 3600"),
    ("RESTART_GONE_WAIT=3601", "line 1: RESTART_GONE_WAIT must be a whole number from 1 to 3600"),
    ("RESTART_REOPEN_WAIT=0", "line 1: RESTART_REOPEN_WAIT must be a whole number from 1 to 3600"),
    ("RESTART_REOPEN_WAIT=a minute", "line 1: RESTART_REOPEN_WAIT must be a whole number from 1 to 3600")])
def test_the_restart_waits_must_be_whole_numbers_of_seconds_up_to_an_hour(line, why):   # Settled 208
    with pytest.raises(SettingsRefused) as refused:
        read_settings(line + "\n", HOME)
    assert str(refused.value) == why
    assert read_settings("RESTART_GONE_WAIT=3600\nRESTART_REOPEN_WAIT=1\n", HOME)["RESTART_GONE_WAIT"] == "3600"


@pytest.mark.parametrize("name", ["CLAUDE_MD_WARN", "MEMORY_WARN"])
@pytest.mark.parametrize("value", ["0", "-1", "1000000001", "40k", "40,000", "", "4.5"])
def test_the_start_up_size_warnings_are_whole_numbers_from_1_to_a_thousand_million(name, value):
    with pytest.raises(SettingsRefused) as refused:
        read_settings(f"{name}={value}\n", HOME)
    assert str(refused.value) == f"line 1: {name} must be a whole number from 1 to 1000000000"


def test_the_start_up_size_warnings_can_be_set():
    got = read_settings("CLAUDE_MD_WARN=30000\nMEMORY_WARN='5000'\n", HOME)
    assert (got["CLAUDE_MD_WARN"], got["MEMORY_WARN"]) == ("30000", "5000")


@pytest.mark.parametrize("name, value, why", [
    ("USAGE_STALE", "0", "line 1: USAGE_STALE must be a whole number from 1 to 168"),
    ("USAGE_STALE", "169", "line 1: USAGE_STALE must be a whole number from 1 to 168"),
    ("USAGE_STALE", "6h", "line 1: USAGE_STALE must be a whole number from 1 to 168"),
    ("USAGE_CACHE", "61", "line 1: USAGE_CACHE must be a whole number from 0 to 60"),
    ("USAGE_CACHE", "-1", "line 1: USAGE_CACHE must be a whole number from 0 to 60"),
    ("USD_PER_GBP", "0", "line 1: USD_PER_GBP must be a number over 0, such as 1.33"),
    ("USD_PER_GBP", "-1.3", "line 1: USD_PER_GBP must be a number over 0, such as 1.33"),
    ("USD_PER_GBP", "pounds", "line 1: USD_PER_GBP must be a number over 0, such as 1.33"),
    ("USD_PER_GBP", "nan", "line 1: USD_PER_GBP must be a number over 0, such as 1.33"),
    ("USD_PER_GBP", "inf", "line 1: USD_PER_GBP must be a number over 0, such as 1.33"),
    ("USD_PER_GBP", "1,33", "line 1: USD_PER_GBP must be a number over 0, such as 1.33"),
])
def test_the_usage_settings_are_refused_when_not_in_range_naming_the_line(name, value, why):
    with pytest.raises(SettingsRefused) as refused:
        read_settings(f"{name}={value}\n", HOME)
    assert str(refused.value) == why


def test_the_usage_settings_can_be_set_and_the_readings_file_is_a_path_with_home_filled_in():
    got = read_settings("USAGE_STALE=12\nUSAGE_CACHE=0\nUSD_PER_GBP='1.27'\nUSAGE_READINGS=~/mine/readings.jsonl\n", HOME)
    assert (got["USAGE_STALE"], got["USAGE_CACHE"], got["USD_PER_GBP"]) == ("12", "0", "1.27")
    assert got["USAGE_READINGS"] == "/home/sq/mine/readings.jsonl"


@pytest.mark.parametrize("value", ["0", "61", "-1", "3d", "", "1.5"])
def test_the_login_warning_days_are_a_whole_number_from_1_to_60(value):
    with pytest.raises(SettingsRefused) as refused:
        read_settings(f"LOGIN_WARN={value}\n", HOME)
    assert str(refused.value) == "line 1: LOGIN_WARN must be a whole number from 1 to 60"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_time_for_the_day_s_letter_that_is_none_is_left_to_conduct_check_to_say():
    """Refused here it would stop every command, and the letters that wait for it (Request 164)."""
    assert read_settings("CHECK_LETTER=25:00\n", HOME)["CHECK_LETTER"] == "25:00"


def test_the_login_warning_is_three_days_unless_set():
    assert read_settings("", HOME)["LOGIN_WARN"] == "3" and read_settings("LOGIN_WARN=10\n", HOME)["LOGIN_WARN"] == "10"


def test_the_request_budget_is_a_whole_number_from_1000_to_100000000_and_refused_otherwise():
    name = "REQUEST_BUDGET"
    assert read_settings(f"{name}=1000\n", HOME)[name] == "1000"
    assert read_settings(f"{name}=100000000\n", HOME)[name] == "100000000"
    for bad in ("999", "100000001", "ninety", "90000.5", "90k", "", "-5"):
        with pytest.raises(SettingsRefused) as refused:
            read_settings(f"# c\n{name}={bad}\n", HOME)
        assert str(refused.value) == f"line 2: {name} must be a whole number from 1000 to 100000000"


# what moving means for a job under a session (Request 100)
@pytest.mark.parametrize("name, value, why", [
    ("MOVE_CPU", "0", "line 1: MOVE_CPU must be a number over 0, such as 0.1"),
    ("MOVE_CPU", "-0.1", "line 1: MOVE_CPU must be a number over 0, such as 0.1"),
    ("MOVE_CPU", "fast", "line 1: MOVE_CPU must be a number over 0, such as 0.1"),
    ("MOVE_BYTES", "0", "line 1: MOVE_BYTES must be a whole number from 1 to 100000000"),
    ("MOVE_BYTES", "100k", "line 1: MOVE_BYTES must be a whole number from 1 to 100000000"),
    ("STILL_MINUTES", "0", "line 1: STILL_MINUTES must be a whole number from 1 to 1440"),
    ("STILL_MINUTES", "1441", "line 1: STILL_MINUTES must be a whole number from 1 to 1440"),
])
def test_the_moving_settings_are_refused_when_not_in_range_naming_the_line(name, value, why):
    with pytest.raises(SettingsRefused) as refused:
        read_settings(f"{name}={value}\n", HOME)
    assert str(refused.value) == why


def test_the_moving_settings_can_be_changed_and_the_paths_start_from_the_home_folder():
    got = read_settings("MOVE_CPU=0.25\nMOVE_BYTES=50000\nSTILL_MINUTES=10\nLOOKS=~/mine/looks.json\nNETTOP=/opt/nettop\n", HOME)
    assert (got["MOVE_CPU"], got["MOVE_BYTES"], got["STILL_MINUTES"]) == ("0.25", "50000", "10")
    assert (got["LOOKS"], got["NETTOP"]) == ("/home/sq/mine/looks.json", "/opt/nettop")


# how long a helper agent may be quiet and still count as working (Request 100, slice 2)
@pytest.mark.parametrize("value", ["0", "1441", "3m", "-1", ""])
def test_helper_minutes_is_refused_when_not_in_range_naming_the_line(value):
    with pytest.raises(SettingsRefused) as refused:
        read_settings(f"HELPER_MINUTES={value}\n", HOME)
    assert str(refused.value) == "line 1: HELPER_MINUTES must be a whole number from 1 to 1440"


def test_helper_minutes_can_be_changed():
    assert read_settings("HELPER_MINUTES=20\n", HOME)["HELPER_MINUTES"] == "20"
