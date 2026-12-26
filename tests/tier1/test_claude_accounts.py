"""The setting ACCOUNTS: which folder of Claude Code's each further Claude account has (Request 155, piece 2). Names and folders are invented."""

import pytest

from bernstein.settings import SettingsRefused, read_settings

HOME = "/home/sq"
FORM = "line 1: ACCOUNTS must be NAME=FOLDER, several separated by colons, as in second=~/.claude-second: "


def folders(value):
    from bernstein import claude_accounts
    return claude_accounts.folders(read_settings(f"ACCOUNTS={value}\n", HOME), HOME)


def test_with_no_setting_there_is_the_first_account_alone():
    from bernstein import claude_accounts
    assert claude_accounts.folders(read_settings("", HOME), HOME) == {}
    assert folders("") == {}


@pytest.mark.parametrize("account, kinds, words", [
    ("", [], "in the app"), ("", ["background"], "in the app"), ("second", ["background"], "on claude.ai (signed in to the Claude account second)"),
    ("second", ["interactive"], "where it was opened"), ("second", [None], "where it was opened"),
    ("second", [], "where it was opened, or on claude.ai (signed in to the Claude account second)"),
    ("second", ["background", None], "where they were opened, or on claude.ai (signed in to the Claude account second)"),
    (None, [], "where it was opened"), (None, ["background"], "where it was opened"),
])
def test_only_a_session_of_the_first_account_is_said_to_be_in_the_app(account, kinds, words):
    from bernstein import claude_accounts
    assert claude_accounts.where(account, [{"kind": kind} for kind in kinds]) == words


def test_each_name_has_its_folder_with_home_filled_in():
    assert folders("second=~/.claude-second") == {"second": "/home/sq/.claude-second"}
    assert folders("second=~/.claude-second:third-one=/srv/my claude/") == {"second": "/home/sq/.claude-second", "third-one": "/srv/my claude"}
    assert folders(" second = ~/a b : third=/c=d ") == {"second": "/home/sq/a b", "third": "/c=d"}


@pytest.mark.parametrize("value, why", [
    ("second", '"second" is not NAME=FOLDER'),
    ("second=", '"second=" is not NAME=FOLDER'),
    ("=~/x", '"=~/x" is not NAME=FOLDER'),
    ("second=~/x:", '"" is not NAME=FOLDER'),
    ("Second=~/x", 'the name "Second" may have only a-z, 0-9 and -'),
    ("-x=~/x", 'the name "-x" may have only a-z, 0-9 and -, and begins with none of those dashes'),
    ("$(id)=~/x", 'the name "$(id)" may have only a-z, 0-9 and -'),
    ("second=x/y", "x/y is not a full path: start it with / or ~/"),
    ("second=~/x:second=~/y", "second is named twice"),
    ("second=~/x:third=~/x/", "/home/sq/x is the folder of two accounts"),
    ("second=~/.claude", "/home/sq/.claude is the first account's own folder"),
    ("second=~/x/../.claude/", "/home/sq/.claude is the first account's own folder"),
])
def test_a_value_that_does_not_say_which_folder_an_account_has_is_refused(value, why):
    with pytest.raises(SettingsRefused) as refused:
        read_settings(f"ACCOUNTS={value}\n", HOME)
    assert str(refused.value).startswith(FORM + why)
