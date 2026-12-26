"""Which mail watches are running on the Mac for a mailbox, from the process listing (PLAN.md, "`conduct reset` for a
fresh duty whose session is gone", Settled 189). The listings here are invented."""

import subprocess

import pytest

from bernstein import watches

LISTING = """\
    1 /sbin/launchd
  412 /Users/sq/projects/code/lobster-tools-code/lobster-tools/lobster-mail wait --as soups --session mac --timeout 2700 --root /Users/sq/projects/mail
  413 /usr/bin/python3 /Users/sq/x y/lobster-tools/lobster-mail checkin --as=stews --session device
  414 lobster-mail wait --as soups-tools --session mac
  415 /bin/zsh -c lobster-mail wait --as soups --timeout 0
  416 /Users/sq/lobster-tools/lobster-mail start --as soups --root /m
  417 /usr/bin/grep lobster-mail wait --as soups
  418 /Users/sq/not-lobster-mail wait --as soups
  419 /Users/sq/lobster-tools/lobster-mail list --as soups wait
  420 vim notes-about-lobster-mail wait --as soups
  421 /Users/sq/lobster-tools/lobster-mail read wait --as soups
"""


def test_a_watch_is_a_lobster_mail_wait_or_checkin_with_the_mailbox_after_as():
    # a shell running one (415) is a watch; so is anything else naming one the same way (417): a false alarm only
    # makes reset refuse, which is the side to be wrong on
    assert watches.found(LISTING, "soups") == [
        (412, ("/Users/sq/projects/code/lobster-tools-code/lobster-tools/lobster-mail wait --as soups --session mac "
               "--timeout 2700 --root /Users/sq/projects/mail")),
        (415, "/bin/zsh -c lobster-mail wait --as soups --timeout 0"),
        (417, "/usr/bin/grep lobster-mail wait --as soups")]
    assert watches.found(LISTING, "stews") == [
        (413, "/usr/bin/python3 /Users/sq/x y/lobster-tools/lobster-mail checkin --as=stews --session device")]


def test_another_mailbox_whose_name_begins_the_same_is_not_this_ones():
    assert [pid for pid, _ in watches.found(LISTING, "soups-tools")] == [414]
    assert watches.found(LISTING, "soup") == [] and watches.found(LISTING, "pies") == []


def test_an_empty_listing_and_lines_with_no_process_number_have_no_watch():
    assert watches.found("", "soups") == []
    assert watches.found("lobster-mail wait --as soups\n  notanumber lobster-mail wait --as soups\n", "soups") == []


def test_a_mailbox_with_characters_a_pattern_would_misread_is_matched_as_written():
    text = "  7 lobster-mail wait --as a.b --session mac\n  8 lobster-mail wait --as aXb --session mac\n"
    assert watches.found(text, "a.b") == [(7, "lobster-mail wait --as a.b --session mac")]


class Ran:
    def __init__(self, stdout="", code=0, raises=None):
        self.stdout, self.code, self.raises, self.calls = stdout, code, raises, []

    def __call__(self, argv, **how):
        self.calls.append((argv, how))
        if self.raises:
            raise self.raises
        return subprocess.CompletedProcess(argv, self.code, self.stdout, "ps: words of its own\n")


def test_read_runs_ps_for_every_process_with_its_number_and_command_and_a_limit():
    ran = Ran(LISTING)
    env = {"PATH": "/somewhere"}
    assert watches.read("/bin/ps", env, run=ran) == (LISTING, None)
    assert ran.calls == [(["/bin/ps", "-axo", "pid=,command="],
                          {"env": env, "capture_output": True, "text": True, "check": False, "timeout": 5,
                           "stdin": subprocess.DEVNULL})]


@pytest.mark.parametrize("ran, why", [
    (Ran(raises=FileNotFoundError(2, "No such file or directory")), "/bin/ps was not found"),
    (Ran(raises=PermissionError(13, "Permission denied")), "/bin/ps could not be run (Permission denied)"),
    (Ran(code=1), "/bin/ps -axo pid=,command= failed (exit 1)"),
    (Ran(raises=subprocess.TimeoutExpired(["/bin/ps"], 5)), "/bin/ps -axo pid=,command= gave no answer in 5 seconds"),
])
def test_a_listing_that_cannot_be_read_gives_the_reason(ran, why):
    assert watches.read("/bin/ps", {}, run=ran) == (None, why)
    assert len(ran.calls) == 1


# --- a session's own watch (Request 137) ---

FAMILY = """\
    1     0 10-00:00:00 /sbin/launchd
 4242     1    02:00:00 claude --resume
  500  4242       10:00 /bin/zsh -c source /x/snapshot-zsh-a.sh && lobster-mail wait --as soups --session mac
  501   500       10:00 /usr/bin/python3 /x/lobster-mail wait --as soups --session mac
  502     1    05:00:00 /usr/bin/python3 /x/lobster-mail wait --as stews --session mac
 5151     1    02:00:00 claude --resume
"""


def test_a_session_s_own_watch_descends_from_it():
    assert watches.own(FAMILY, "soups", [4242]) is True
    assert watches.own(FAMILY, "soups", [5151]) is False
    assert watches.own(FAMILY, "soups", [5151, 4242]) is True
    assert watches.own(FAMILY, "stews", [5151]) is False             # left by a session that has ended
    assert watches.own(FAMILY, "pies", [4242]) is False


def test_with_no_process_number_for_the_session_any_watch_for_the_mailbox_counts():
    assert watches.own(FAMILY, "stews", [None]) is True
    assert watches.own(FAMILY, "pies", [None]) is False


def test_a_listing_that_is_no_text_is_said_to_be_unread():
    def run(argv, **kwargs):
        raise UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid start byte")
    assert watches.read("/bin/ps", {}, run) == (None, "/bin/ps -axo pid=,command= printed what is not text")


@pytest.mark.parametrize("count, said", [
    (0, ""), (1, "conduct watch: 1 event could not be printed and is not marked as said: the next watch says it\n"),
    (2, "conduct watch: 2 events could not be printed and are not marked as said: the next watch says them\n")])
def test_what_is_said_of_events_that_could_not_be_printed(count, said):
    from bernstein import conduct
    assert conduct.not_marked([{}] * count) == said
