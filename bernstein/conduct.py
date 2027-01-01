"""conduct: start a lobster project's session, or ask a running one to hand over and stop.

PLAN.md ("The start and stop tool", "As built") is the specification. Exit codes: 0 done, 2 bad
arguments or settings, 3 no such project or mailbox (or, for start, a session already running),
4 a program failed or the duty listing could not be read, 5 --wait ran out, 6 the message was sent and what
was to follow it was not (a background session not started, or a session not rung), 7 a background session was not ended. `conduct waiting` is
PLAN.md's "`conduct waiting`": it reads only, and is 0 whenever its report is made. `conduct watch` is PLAN.md's
"`conduct watch`": 0 when something needs attention, 5 when --timeout ran out first. `conduct restart` is PLAN.md's
"`conduct restart`": 5 when the handover did not come (nothing started), 8 when no new session was opened in time.
"""

import argparse
import contextlib
import datetime
import functools
import glob
import io
import json
import os
import re
import shlex
import subprocess
import textwrap
import urllib.parse
from time import monotonic
from types import SimpleNamespace

from bernstein import (
    accounts,
    askrestart,
    atwork,
    background,
    bell,
    beside,
    cancelling,
    claude_accounts,
    dayletter,
    doing,
    factorycheck,
    facts,
    filling,
    globalfiles,
    growth,
    hook,
    keeping,
    live,
    maillist,
    moving,
    noform,
    otheraccounts,
    overstarts,
    ownjobs,
    papers,
    prints,
    replacing,
    rods,
    server,
    serverwaits,
    startups,
    stuck,
    succession,
    tokenbudget,
    tokens,
    usage,
    waiting,
    watches,
    working,
)
from bernstein.context import (
    NEVER_TAKEN_UP,
    NO_MODEL,
    TRANSCRIPT_ID,
    Figures,
    cli_id_of,
    reply_of,
    turn_of,
    turn_over,
)
from bernstein.keptfigures import UNKNOWN, KeptFigures, stat_of
from bernstein.live import sessions_alive
from bernstein.lobsterconf import read_conf_file
from bernstein.ranks import MODELS, difference, shown
from bernstein.render import MONTHS, TemplateRefused
from bernstein.settings import (
    EFFORTS,
    Parser,
    SettingsRefused,
    check_isolation,
    check_mode,
    conf_path,
    model_ids,
    settings_of,
    time_of,
)
from bernstein.sight import Sight, listing_of, not_set_up, signed_out
from bernstein.usage import span

PACES = ("eager", "normal", "relaxed")
WAIT_STEP = 10
START_WAIT = datetime.timedelta(minutes=10)   # how long an unread Start holds off another (PLAN.md, Settled 140)
PROJECT_NAME = re.compile(r"[a-z0-9][a-z0-9-]*")
CONDUCT_SUBJECTS = ("Start: ", "Stop: ", "Finish: ", "Dormant: ", "Wake: ", "Dream: ")   # what conduct itself sends
CHANGING_TRIES = 3
WATCH_TIMEOUT = 2700    # conduct watch's: 45 minutes, as a mail watch's, under the hour a session's cache lasts
RESTART_WAIT = 600      # seconds conduct restart waits for the handover when it is given no --wait
DELIVERED = 7  # lobster-mail: delivered, but the sender's sent copy could not be written


class ProjectRefused(ValueError):
    """The project cannot be found; the message says why."""


class Stop(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


def day(today):
    return f"{today.day} {MONTHS[today.month - 1]} {today.year}"


NAME_LIMIT = 60


def title_begins(project):
    """How the title of a project's own session begins, by which it is known among others in its folder (Request 151)."""
    return f"{project} · "


def session_name(project, today, given=None):
    """What the session is called in the app's list: the name given, or the project and the day."""
    if given is not None:
        return given.strip()
    return f"{title_begins(project)}{today.day} {MONTHS[today.month - 1]}"


def name_refusal(text):
    """Why a name given for a session cannot be used, or None."""
    if not text.strip():
        return "the name is empty"
    if "\n" in text or "\r" in text:
        return "the name must be one line"
    if len(text.strip()) > NAME_LIMIT:
        return f"the name is longer than {NAME_LIMIT} characters"
    return None


LEFT_WHY = {"foreign": "a file of the project's own is there, not a copy of the template's",
            "blocked": "something that is not a file is in the way"}


def start_message(brief, today, name, updated=(), kept=None, can_rename=True, hook_kept=False, guard=None,
                  compact=None, added=(), left=(), old="", hooks_in=False, allowed=(), hooks_off=None):
    """The body of the Start message: follow START-HERE.txt, name the session (a Claude Code session can
    give itself its name; a Claude Cowork session cannot), say which global files bernstein has just
    replaced, and whether it has just put the mail hook in .claude/settings.json (hook_kept: None when
    there was no such file, or where in the project the file as it was is kept; hooks_in: the template's hooks went in beside
    what it held; allowed: the permissions.allow lines that went in with them; hooks_off: hook.turned_off), and what it has just done
    about the script guard and the compaction hook (guard, compact: None, or ("added" or "updated", where the file
    as it was is kept) or ("put", None)), then the brief or wait. old: beside.message, where an old session is still there."""
    text = (f"Start (from bernstein, {day(today)}).\n\n"
            "Squirrel has started this session through bernstein. Follow START-HERE.txt in this\n"
            "project's folder from the top: step 0 (the model and effort question) first, then the\n"
            "mail and the rest. If lobster-mail start says a status is being reported for this mailbox, an\n"
            "earlier session left it: clear it with the command start prints.\n\n")
    if can_rename:
        text += (f"This session's name is \"{name}\". If you have a tool that names or renames a\n"
                 "session, give this session (\"self\") exactly that title now, so Squirrel can find it in his list;\n"
                 "if you have no such tool, say so in your reply to this message.\n\n")
    else:
        text += (f"This session's name is \"{name}\": the first line Squirrel sent begins with it, so\n"
                 "that the app titles the session from it. A Claude Cowork session has no tool for naming a session,\n"
                 "so there is nothing to do or to report about the name.\n\n")
    text += old
    if added:
        text += ("bernstein added the template's global files that this project lacked, just before this session "
                 f"started:\n{', '.join(added)}. They are the template's and are never edited here. Read them as they "
                 "are now, say so in\nthe diary, and commit them with your next commit.\n\n")
    for rel, why in left:
        own = ("a file of the project's own is there under that name" if why == LEFT_WHY["foreign"]
               else "something that is not a file is in the way of it")
        text += (f"bernstein left {rel} as it is: the template names it as a global file, but {own}.\n"
                 "Say so in the diary and tell Squirrel, who decides what to do with it.\n\n")
    if updated:
        text += ("bernstein brought this project's global files up to date just before this session started:\n"
                 f"{', '.join(updated)}. They are the template's and are never edited here; the copies they "
                 f"replaced are in\n_to_delete/{os.path.basename(kept)}/. Read them as they are now, say so in "
                 "the diary,\nand commit them with your next commit.\n\n")
    if hook_kept is None:
        text += ("bernstein put the lobster-mail start hook in .claude/settings.json just before this session "
                 "started:\nthere was no such file. Say so in the diary, and commit it with your next commit.\n\n")
    elif hooks_in:
        text += ("bernstein put the template's hooks in .claude/settings.json just before this session started, keeping every\n"
                 f"other setting in it: it had no lobster-mail start hook for this mail root. The file as it was is\n{hook_kept}. "
                 "Say so in the diary, and commit it with your next commit.\n"
                 + (f"It also added this to permissions.allow, so that it runs unasked:\n{', '.join(allowed)}\n" if allowed else "") + "\n")
    elif hook_kept:
        text += ("bernstein replaced .claude/settings.json with the template's just before this session started: "
                 f"it had\nno lobster-mail start hook for this mail root. The file as it was is\n{hook_kept}: "
                 "carry across any settings of this\nproject's own that it held, say so in the diary, and "
                 "commit.\n\n")
    if guard is not None:
        done, where = guard
        if done == "put":
            text += ("bernstein put the template's .claude/settings.json, with lobster-tools' script guard (a "
                     "PreToolUse\nhook for Bash), in this project just before this session started: there was no "
                     "such file. Say so in the diary,\nand commit it with your next commit.\n\n")
        else:
            did = ("added lobster-tools' script guard (a PreToolUse hook for Bash) to .claude/settings.json just\n"
                   "before this session started" if done == "added" else
                   "brought lobster-tools' script guard (a PreToolUse hook for Bash) in .claude/settings.json up to\n"
                   "date just before this session started")
            text += (f"bernstein {did}, keeping every other setting in it. The file as it was is\n{where}. "
                     "Say so in the diary, and commit it with your next commit.\n\n")
    if compact is not None:
        done, where = compact
        if done == "put":
            text += ("bernstein put the template's .claude/settings.json, with lobster-tools' compaction hook (a "
                     "SessionStart\nhook running session-check compacted), in this project just before this session "
                     "started: there was no such file. Say so in the diary,\nand commit it with your next commit.\n\n")
        else:
            did = ("added lobster-tools' compaction hook (a SessionStart hook running session-check compacted) to\n"
                   ".claude/settings.json just before this session started" if done == "added" else
                   "brought lobster-tools' compaction hook (a SessionStart hook running session-check compacted) in\n"
                   ".claude/settings.json up to date just before this session started")
            text += (f"bernstein {did}, keeping every other setting in it. The file as it was is\n{where}. "
                     "Say so in the diary, and commit it with your next commit.\n\n")
    if hooks_off:
        text += (f'NO HOOK RUNS IN THIS PROJECT: "disableAllHooks" is true in {hooks_off}. So nothing read your mail as this\n'
                 "session started: run lobster-mail start yourself, as START-HERE.txt says, and nothing guards your commands. bernstein left\n"
                 "that line as it is. Tell Squirrel, who decides whether it goes.\n\n")
    if brief is None:
        return text + "Then wait for Squirrel.\n"
    return text + "Then this brief, from Squirrel:\n\n" + brief


def finish_message(today):
    """The body of the Finish message: a feeler's one job is done; write it up, offer its scripts, hand over."""
    return (f"Finish (from bernstein, {day(today)}).\n\n"
            "Squirrel has asked this feeler to finish: its one job is done, or as done as it will be. At the\n"
            "next safe point:\n\n"
            "1. Write what was found, plainly, in CLAUDE.md under \"What was found\": the answer first, then\n"
            "   what it rests on, what is unsure, and where each file is.\n"
            "2. List every script in tools/ with what it did and a proposal for each: offer it to a claw (name\n"
            "   the claw; the request goes by mail on Squirrel's OK), or leave it here as a record. Run nothing\n"
            "   new for this.\n"
            "3. Bring \"Where things stand\" up to date, commit, and send the handover as START-HERE.txt says.\n"
            "4. Reply to this message with what was found in two lines and the scripts you propose to offer.\n"
            "5. Last of all, archive this session if you have a tool that archives a session; if you have\n"
            "   none, say so in your last line to him.\n\n"
            "Squirrel moves the folder to not-current/ himself when he has read the reply.\n")


# What a session is asked to do to its rules before it hands over for good (Request 160): every reply of the next one reads them again.
SHORTER_RULES = ("Before you hand over, take out of your CLAUDE.md what a new session does not need to act: history, answered questions, a rule said "
                 "twice. Move it to the diary, or leave it to git. Take out no rule that still holds. Say in your handover, in a line each, what you "
                 "took out. If nothing can go, or your window is at 80% or over, leave it.")


def asked_to_shorten(name, s):
    """Whether a project is asked for that: not a conductor or a feeler, nor one of which it is not known what it is."""
    try:
        found = find_folder(name, s["NON_CODE_DIR"], s["CODE_DIR"])
        return found is not None and read_conf_file(os.path.join(found[0], "lobster.conf")).get("KIND", found[2]) in ("code", "non-code")
    except (ProjectRefused, UnicodeDecodeError, OSError):
        return False


def stop_message(today, shorten=False):
    """The body of the Stop message: hand over at the next safe point, then archive the session. shorten: ask for a shorter CLAUDE.md first."""
    first = f"\n\n{textwrap.fill(SHORTER_RULES, 90)}\n\n" if shorten else " "
    return (f"Stop (from bernstein, {day(today)}).\n\n"
            f"Squirrel has asked this session to hand over and stop.{first}At the next safe point (nothing\n"
            "half-edited, nothing half-committed): bring the record up to date, send the handover with\n"
            "lobster-mail handover, stop watching mail and stop the check-in chain, tell Squirrel in\n"
            "chat that bernstein asked you to hand over, and do nothing more unless he says.\n\n"
            "Then, as the very last thing, after your reply to this message: archive this session, so it\n"
            "leaves his list of sessions. In Claude Code in the desktop app that is the archive tool with\n"
            "the session \"self\", which he approves on the card the app shows; nothing may still be\n"
            "running in the background when you call it. If you have no tool that archives a session, say\n"
            "so in your last line to him instead.\n")


def reset_note(today, closed, duty, note):
    """The note `conduct reset` leaves in a project's mailbox as a handover: who reset it, the (id, subject)
    of each message closed, the duty given up (its entry in the listing, or None), and the lost session's
    own note when there is one."""
    lines = [f"Reset by bernstein (conduct reset, {day(today)}), at Squirrel's word: the session that was working",
             "here ended without handing over. This note stands in for its handover.", ""]
    if closed:
        count = "1 message" if len(closed) == 1 else f"{len(closed)} messages"
        lines.append(f"- Closed, so that nobody acts on them now: {count} from bernstein to that session, moved "
                     "to done/:")
        lines += [f"  {ident} (\"{subject}\")" for ident, subject in closed]
    else:
        lines.append("- Closed: nothing. No message from bernstein to that session was waiting.")
    if duty:
        lines.append(f"- Given up with this note: the duty of {duty['holder']}, whose last beat was "
                     f"{duty['last_beat']}.")
    else:
        lines.append("- Nobody was on duty: no duty was given up.")
    if note is None:
        lines.append("- That session left no note: go by DIARY.md and the project's own files.")
    else:
        lines.append("- What that session left for you follows the line below, as it was given to bernstein.")
    lines += ["- Say in your diary that the mailbox was reset, and check DIARY.md against what you find: its last",
              "  entries may be missing."]
    text = "\n".join(lines) + "\n"
    if note is not None:
        text += "\n---\n\n" + note.rstrip("\n") + "\n"
    return text


ON_THE_MAC = "mac"      # the duty's holder for a Claude Code session on the Mac, which can keep a watch running


def quiet_watch(project, lobster_mail, root):
    """The one command a dormant session on the Mac leaves running: a watch that counts only bernstein's
    mail and never gives up, so it ends, and Claude Code gives the session a turn, only when bernstein
    writes. One line to type, each part quoted for the shell."""
    return " ".join(shlex.quote(part) for part in (
        lobster_mail, "wait", "--as", project, "--session", ON_THE_MAC, "--root", root, "--from", "bernstein",
        "--timeout", "0"))


def dormant_message(project, today, watch=None):
    """The body of the Dormant message: keep running, stop watching mail, no handover. watch is the quiet
    watch for a session on the Mac, which keeps it; any other session gets the words that work anywhere."""
    if watch:
        return (f"Dormant (from bernstein, {day(today)}).\n\n"
                "Squirrel has asked this session to go dormant until he comes back: keep running, keep\n"
                f"everything as it is, and do not hand over. First say so: run lobster-mail status --as {project}\n"
                f"--session {ON_THE_MAC} dormant. Then stop your ordinary watch of the mail (the background wait) "
                "and start one\n"
                "quiet watch in its place, as a background command, word for word:\n\n"
                f"    {watch}\n\n"
                "It counts only bernstein's mail and never gives up, so it returns only when bernstein writes. "
                "Run no\n"
                "other mail check, and leave this mailbox's pace as it is. Ask Squirrel nothing until he next "
                "speaks\n"
                "to you: no question, no offer, no reminder.\n\n"
                "When the quiet watch returns, claim what it lists with ack, and:\n"
                "- a Wake: do as it says, and you are awake;\n"
                "- a Stop: hand over, as it says;\n"
                "- anything else from bernstein: deal with it as your rules say, then start the quiet watch again,\n"
                "  word for word as above, and stay dormant.\n"
                "Mail from other projects stays unread until you wake. If the quiet watch ends in any other way "
                "(an\n"
                "error, or exit 6 because the pace changed), start it again.\n\n"
                "When Squirrel next speaks to you, you are awake too: stop the quiet watch, run lobster-mail "
                "status --as\n"
                f"{project} --session {ON_THE_MAC} --clear, start watching again as lobster-mail pace --as {project}\n"
                "prints, read the mail that arrived meanwhile, and tell him you are back.\n"
                "Nothing else changes.\n")
    return (f"Dormant (from bernstein, {day(today)}).\n\n"
            "Squirrel has asked this session to go dormant until he comes back: keep running, keep\n"
            f"everything as it is, and do not hand over. First say so: run lobster-mail status --as {project}\n"
            "--session <your session> dormant. Then stop watching mail (stop the background wait, or the\n"
            "check-in chain) and run no mail checks; this mailbox's pace is being set to relaxed, so\n"
            f"lobster-mail pace --as {project} shows it. Ask Squirrel nothing until he next speaks to you: no\n"
            f"question, no offer, no reminder. When he does, run lobster-mail status --as {project} --session\n"
            f"<your session> --clear and lobster-mail pace --as {project} normal, start watching again as that\n"
            "prints, read the mail that arrived meanwhile, and tell him you are back.\n"
            "Nothing else changes.\n")


def wake_message(project, today):
    """The body of the Wake message: the pace is normal again, watch mail again."""
    return (f"Wake (from bernstein, {day(today)}).\n\n"
            f"Squirrel is back: this mailbox's pace is normal again. Run lobster-mail status --as {project}\n"
            "--session <your session> --clear, so you no longer report dormant; then lobster-mail pace --as\n"
            f"{project}, and do what it prints (start the background wait, or the check-in chain), read the\n"
            "mail that arrived while you were dormant, report it, and carry on.\n")


def until(now, minutes):
    """When a dream that starts now ends: "HH:MM UTC", with the day when it is not today's."""
    end = now + datetime.timedelta(minutes=minutes)
    text = f"{end:%H:%M} UTC"
    return text if end.date() == now.date() else f"{text} on {day(end)}"


def dream_subject(now, minutes):
    return f"Dream: until {until(now, minutes)}"


class Kept(dict):
    """Fields for format_map that leaves every other field in the text as it is."""

    def __missing__(self, key):
        return "{" + key + "}"


DREAM_STEPS = """{read}. Read what has happened since your last dream (the newest file in dreams/, dreams/done/ or
   dreams/discarded/), or in the last seven days if there is none: the diary's log, your handovers and
   finished mail, the git log, inbox/done/, and your own rules (CLAUDE.md, START-HERE.txt, PLAN.md's
   decisions).
{look}. Look for anything that would make this project work better or faster: rules to merge (one concise rule
   is better than two or more verbose ones, and shorter reading at startup is a main aim), repeated
   actions to make into tools, corrections Squirrel has given more than once, surprises that keep coming
   back, and anything else. Be expansive and creative: a few silly ideas are better than filtering out a
   good one that seems extravagant at first. In a non-code project, draft each tool idea as a request to
   its tools project or a claw, in the usual form (the need, the ask, test ideas), but do not send it.
{write}. Write one file per topic in dreams/ in this project's folder, named {date}-<topic>.md: what you
   propose, why (with evidence: diary dates, message ids), the exact change (the full text of a new or
   merged rule, the request as it would be sent), and how many words it adds to or takes off what a
   session reads at startup. A file holds everything that belongs together, such as a tool request and
   the startup step that would use it. Write nothing else: no change to CLAUDE.md, START-HERE.txt,
   PLAN.md or any other rule, no request sent, no ticket, no commit; dreams/ stays out of git.
{time}. Check the time (date -u) between steps and stop by {until}, sooner if you run out of ideas.
"""

DREAM_BODY = """Squirrel has asked this session to dream until {until} ({minutes} minutes): to look back over its recent work
and write down proposals for him to review. Proposals only: change nothing else.

1. Say so, then mail while dreaming. Run lobster-mail status --as {project} --session <your session>
   dreaming --until {stamp}. Stop the background wait or the check-in chain, and watch for
   bernstein only:
   lobster-mail wait --as {project} --session <your session> --from bernstein in the background, or
   lobster-mail checkin --as {project} --session <your session> --from bernstein between steps where a
   background command cannot run. Claim and act on bernstein's mail only; leave every other message
   unclaimed and unread until the dream is over. A Stop from bernstein ends the dream early: write what
   you have, then do the Stop.
""" + DREAM_STEPS.format_map(Kept(read=2, look=3, write=4, time=5)) + """6. At the end, reply to this message with the files written and a line on each, and tell Squirrel in
   chat, in a line, with no question. Then """

DREAM_WORK_BODY = """Squirrel has asked this session to dream until {until} ({minutes} minutes) while it has nothing else to do: to look
back over its recent work and write down proposals for him to review. Proposals only: change nothing else.
**This dream gives way to real work.** In his words: "we should interrupt the dreams (wake the dreamer) as
soon as real work arrives".

1. Say so, and keep your ordinary mail watch. Note the status you report now, if any, then run
   lobster-mail status --as {project} --session <your session>
   dreaming --until {stamp}. Leave your watch or your check-ins as they are, for every
   sender and at your own pace; where a background command cannot run, run
   lobster-mail checkin --as {project} --session <your session> between steps.
2. Real work breaks the dream off at once: mail you would act on or report (a request, a reply you were
   waiting for, a job's result, a notice, anything from bernstein), a word from Squirrel in your chat, or
   a command of your own coming back with something to do. Finish the sentence you are writing in the
   dream file, run lobster-mail status --as {project} --session <your session> --clear, and do the work as
   your rules say. A watch that returns with nothing new is not work: start it again and dream on. A Stop
   from bernstein ends the dream: write what you have, then do the Stop.
3. When you are idle again before {until}, take the dream up where you left off, not from the top: report
   dreaming again as in step 1, with the same time. The finish time does not move.
""" + DREAM_STEPS.format_map(Kept(read=4, look=5, write=6, time=7)) + """8. Note the times as you go (date -u): when the dream began, broke off, was taken up again and ended.
   Times only, never what the work was. At {until}, or when the work that broke it off ends after that,
   the dream is over. Do not go dormant and do not hand over. Clear the status, or set again the one
   you noted in step 1 if it still holds. Reply to this message with the files written, a line on each,
   and those times, and tell Squirrel in chat, in a line, with no question. Then go back to what you were
   doing before: your ordinary watch and pace, and your questions to him as they stood.
"""

DREAM_ENDS = {
    "dormant": """go dormant: run lobster-mail status --as {project} --session
   <your session> dormant (it replaces dreaming) and lobster-mail pace --as {project} relaxed, run no
   watch or check-in, do not hand over, and ask Squirrel nothing until he next speaks to you: no
   question, no offer, no reminder. When he does, run lobster-mail status --as {project} --session
   <your session> --clear and lobster-mail pace --as {project} normal, start watching again as that
   prints, read the mail that arrived meanwhile, and offer to go through the dreams.
""",
    "dormant on the Mac": """go dormant: run lobster-mail status --as {project} --session
   mac dormant (it replaces dreaming), stop the watch the dream used, and start one quiet watch in its
   place, as a background command, word for word:

       {watch}

   It counts only bernstein's mail and never gives up. Leave this mailbox's pace as it is, run no other
   mail check, do not hand over, and ask Squirrel nothing until he next speaks to you: no question, no
   offer, no reminder. When the quiet watch returns, claim what it lists with ack: a Wake, do as it
   says; a Stop, hand over; anything else from bernstein, deal with it as your rules say and start the
   quiet watch again. If it ends in any other way, start it again. When you wake, by a Wake or because
   Squirrel speaks to you, stop the quiet watch, run lobster-mail status --as {project} --session mac
   --clear, start watching again as lobster-mail pace --as {project} prints, read the mail that
   arrived meanwhile, and offer to go through the dreams.
""",
    "stop": """hand over and stop: bring the record up to date, send the handover with lobster-mail
   handover (it ends the dreaming status with the duty), stop watching mail, and tell Squirrel you
   have stopped. Last of all, archive this session, so it leaves his list (in Claude Code in the
   desktop app, the archive tool with the session "self", which he approves on the card it shows;
   if you have no such tool, say so in your last line to him).
""",
}


def dream_message(project, now, minutes, then, watch=None, shorten=False):
    """The body of the Dream message: the whole routine, so a project whose rules predate dreaming can follow it.
    watch is the quiet watch for a session on the Mac: a dream that ends dormant there ends with it. shorten: ask for a shorter CLAUDE.md
    before the handover, where the dream ends in one."""
    end = now + datetime.timedelta(minutes=minutes)
    fields = {"until": until(now, minutes), "minutes": minutes, "project": project, "date": f"{now:%Y-%m-%d}",
              "stamp": f"{end:%Y-%m-%dT%H:%M:%SZ}", "watch": watch}
    if then == "work":          # the dream that breaks off for real work (Settled 248): its own watch, and no quiet one
        return f"Dream (from bernstein, {day(now)}).\n\n" + DREAM_WORK_BODY.format(**fields)
    ending = "dormant on the Mac" if watch and then == "dormant" else then
    over = ("the dream is over, and its\n   rule to change nothing else with it:\n\n"
            + textwrap.fill(SHORTER_RULES, 100, initial_indent="   ", subsequent_indent="   ") + "\n\n   Then ") if shorten and then == "stop" else ""
    return f"Dream (from bernstein, {day(now)}).\n\n" + (DREAM_BODY + over + DREAM_ENDS[ending]).format(**fields)


def subfolders(base):
    """The folders directly inside base, by name, leaving out hidden ones."""
    try:
        names = sorted(os.listdir(base))
    except OSError:
        return []
    return [os.path.join(base, n) for n in names if not n.startswith(".") and os.path.isdir(os.path.join(base, n))]


def tools_folders_in(name, base):
    """(folder holding START-HERE.txt and lobster.conf, checkout) for a tools project in base, or None."""
    outer = os.path.join(base, name + "-code")
    if os.path.isdir(outer):
        return outer, os.path.join(outer, name)
    plain = os.path.join(base, name)
    return (plain, plain) if os.path.isdir(plain) else None


def non_code_folder_in(name, base):
    folder = os.path.join(base, name)
    return folder if os.path.isdir(folder) else None


def locate(name, base, found_in):
    """What found_in finds directly in base, else in the one subfolder holding it; None if none."""
    direct = found_in(name, base)
    if direct:
        return direct
    found = [f for f in (found_in(name, d) for d in subfolders(base)) if f]
    if len(found) > 1:
        places = [f[0] if isinstance(f, tuple) else f for f in found]
        count = {2: "two", 3: "three"}.get(len(places), str(len(places)))
        raise ProjectRefused(f"{name} is in {count} places, {', '.join(places[:-1])} and {places[-1]}: "
                             "keep one, or rename the other")
    return found[0] if found else None


def discovered(s):
    """{name: [(folder, the kind its place suggests)]} for every folder holding a lobster.conf, directly in
    the non-code or the code folder or one folder down. A folder that is a project is not looked into."""
    found = {}
    for base, placed in ((s["NON_CODE_DIR"], "non-code"), (s["CODE_DIR"], "code")):
        for top in subfolders(base):
            for folder in [top] if os.path.isfile(os.path.join(top, "lobster.conf")) else subfolders(top):
                if os.path.isfile(os.path.join(folder, "lobster.conf")):
                    name = os.path.basename(folder)
                    if placed == "code" and name.endswith("-code"):
                        name = name[: -len("-code")]
                    found.setdefault(name, []).append((folder, placed))
    return found


def checkout_inside(folder):
    """The folder <x> inside a folder named <x>-code, where a public checkout is; None for any other name."""
    name = os.path.basename(folder)
    return os.path.join(folder, name[: -len("-code")]) if name.endswith("-code") else None


def is_repository(folder):
    return os.path.lexists(os.path.join(folder, ".git"))


def other_repositories(s):
    """The git repositories that are not lobster projects: each folder with a .git directly in the non-code
    or the code folder or one folder down, and the <x> inside one named <x>-code. A lobster project is not
    looked into, nor is a repository."""
    found = []

    def look(folder):
        """Note what is a repository here; whether to leave the folders inside alone."""
        if os.path.isfile(os.path.join(folder, "lobster.conf")):
            return True
        inner = checkout_inside(folder)
        here = [f for f in (folder, inner) if f and is_repository(f)]
        found.extend(here)
        return bool(here)

    for base in (s["NON_CODE_DIR"], s["CODE_DIR"]):
        for top in subfolders(base):
            if not look(top):
                for sub in subfolders(top):
                    look(sub)
    return sorted(found)


def tools_folders(name, code_dir):
    """(folder, checkout) for a tools project in code_dir or one of its subfolders; where it would be if neither."""
    plain = os.path.join(code_dir, name)
    return locate(name, code_dir, tools_folders_in) or (plain, plain)


def find_folder(name, non_code_dir, code_dir):
    """(folder, checkout, the kind its place suggests) for a project, looking in both bases when the name does
    not say; None if it is in neither. In both: refused."""
    if name.endswith("-tools"):
        folder, checkout = tools_folders(name, code_dir)
        return (folder, checkout, "code") if os.path.isdir(folder) else None
    nc = locate(name, non_code_dir, non_code_folder_in)
    code = locate(name, code_dir, tools_folders_in)
    if nc and code:
        raise ProjectRefused(f"{name} is in two places, {nc} and {code[0]}: keep one, or rename the other")
    if nc:
        return nc, nc, "non-code"
    return (code[0], code[1], "code") if code else None


def claw_folders(claw, code_dir, conf, key):
    """(checkout, secrets folder or None) for a claw a non-code project names in lobster.conf; refused if missing."""
    outer, checkout = tools_folders(claw, code_dir)
    if not os.path.isdir(checkout):
        what = "sister tools project" if key == "SISTER" else "claw"
        raise ProjectRefused(f"the {what} {claw} is not in {code_dir} or a folder directly inside it: make it, "
                             f"or correct {key} in {conf}")
    secrets = os.path.join(os.path.dirname(outer), claw + "-secrets")
    return checkout, secrets if os.path.isdir(secrets) else None


def further_folders(settings, conf, kind, home, connected, session="cowork"):
    """The folders FOLDERS in a project's lobster.conf names besides the usual ones, as full paths: separated
    by colons, ~/ for the home folder. Refused: a tools project naming any, a path that is not full or not
    a folder, and one whose last name another connected folder has (a session sees each as ~/mnt/<name>).
    A non-code project whose session is a Claude Code one on the Mac has nothing connected: its folders are
    simply there, so two with one last name are no clash."""
    raw = settings.get("FOLDERS", "")
    named = [part.strip() for part in raw.split(":") if part.strip()]
    if not named:
        return []
    if kind in ("code", "conductor"):
        raise ProjectRefused(f"{conf} says KIND={kind} and FOLDERS={raw}: a Claude Code session opens in one "
                             "folder, so only a non-code project or a feeler can name further folders")
    folders, seen = [], {os.path.basename(path.rstrip("/")): path for path in connected}
    for part in named:
        path = os.path.join(home, part[2:]) if part.startswith("~/") and home else part
        if not os.path.isabs(path):
            raise ProjectRefused(f"{conf} names the folder {part} in FOLDERS, which is not a full path: start it "
                                 "with / or ~/")
        path = os.path.normpath(path)
        if not os.path.isdir(path):
            raise ProjectRefused(f"{conf} names the folder {path} in FOLDERS, which is not a folder on this Mac: "
                                 "make it, or correct the line")
        last = os.path.basename(path)
        if last in seen and session == "cowork":
            raise ProjectRefused(f"{conf} names the folder {path} in FOLDERS, but {seen[last]} is connected too: a "
                                 f"session sees each as ~/mnt/{last}, so their last names must differ")
        seen[last] = path
        folders.append(path)
    return folders


def find_project(name, non_code_dir, code_dir, home=None, lacking=None):
    """Where a lobster project is, and what lobster.conf says about it. `home` fills ~/ in FOLDERS. lacking: the MODEL and EFFORT to
    take where it has no such line; without it, such a project is refused."""
    found = find_folder(name, non_code_dir, code_dir)
    if found is None:
        if name.endswith("-tools"):
            raise ProjectRefused(f"no project {name} in {code_dir} or a folder directly inside it")
        raise ProjectRefused(f"no project {name} in {non_code_dir} or {code_dir}, or a folder directly inside either")
    folder = found[0]
    conf = os.path.join(folder, "lobster.conf")
    if not os.path.isfile(conf):
        raise ProjectRefused(f"{folder} has no lobster.conf: is it a lobster project?")
    try:
        settings = read_conf_file(conf)
    except UnicodeDecodeError:
        raise ProjectRefused(f"{conf} is not plain UTF-8 text: save it again as UTF-8")
    except OSError as why:
        raise ProjectRefused(f"{conf} cannot be read ({why.strerror}): check its permissions")
    return checked_project(name, found, {**(lacking or {}), **settings}, code_dir, home, bool(lacking))


def conductor_folder(name, code_dir):
    """The folder of the conductor called name: a project in the code folder whose lobster.conf says
    KIND=conductor. None if there is none, or its lobster.conf cannot be read."""
    if not name:
        return None
    try:
        found = locate(name, code_dir, tools_folders_in)
        return found[0] if found and read_conf_file(os.path.join(found[0], "lobster.conf")).get(
            "KIND") == "conductor" else None
    except (ProjectRefused, UnicodeDecodeError, OSError):
        return None


def checked_project(name, found, settings, code_dir, home=None, any_model=False):
    """The project that these settings of its lobster.conf describe, in the place find_folder found; refused
    if conduct start could not start it. set-conf checks a file as it would be with this, before writing it. any_model: the caller
    looks at MODEL and EFFORT itself."""
    folder, checkout, placed = found
    conf = os.path.join(folder, "lobster.conf")
    kind = settings.get("KIND", placed)
    if kind not in ("code", "non-code", "feeler", "conductor"):
        raise ProjectRefused(f"{conf} says KIND={kind}: it must be code, non-code, feeler or conductor")
    said = settings.get("SESSION", "")
    if said not in ("", "cowork", "code"):
        raise ProjectRefused(f"{conf} says SESSION={said}: it must be cowork or code (no SESSION line means cowork)")
    if said and kind not in ("non-code", "feeler"):
        raise ProjectRefused(f"{conf} says KIND={kind} and SESSION={said}: only a non-code project or a feeler says "
                             "which kind of session it runs in (a tools project and a conductor run in Claude "
                             "Code): take the line out")
    session = "cowork" if kind in ("non-code", "feeler") and said != "code" else "code"
    account = settings.get("ACCOUNT", "")
    if account and not claude_accounts.NAME.fullmatch(account):
        raise ProjectRefused(f"{conf} says ACCOUNT={account}: an account's name has only a-z, 0-9 and -")
    if account and (session == "cowork" or kind == "conductor"):
        raise ProjectRefused(f"{conf} says ACCOUNT={account}, but only a project that runs in Claude Code on the Mac, and is no conductor, can be on "
                             "another Claude account: take the line out")
    if kind == "conductor":       # outside the template: its folder is the whole of it, with no START-HERE.txt
        if placed != "code":
            raise ProjectRefused(f"{conf} says KIND=conductor, but {folder} is in the non-code folder: a "
                                 f"conductor lives in {code_dir}, in {name}-code/ or {name}/")
        checkout = folder
    elif not os.path.isfile(os.path.join(folder, "START-HERE.txt")):
        raise ProjectRefused(f"{folder} has no START-HERE.txt, which the session is told to follow: "
                             "bring the project into line with the lobster template first")
    for key, example in (("MODEL", "opus"), ("EFFORT", "high")):
        if not settings.get(key) and not any_model:
            raise ProjectRefused(f"{conf} has no {key}, which START-HERE.txt step 0 reads: "
                                 f"add a line such as {key}={example}")
    sister = settings.get("SISTER", "")
    claws = []  # (checkout, secrets folder or None), the home claw first
    claw_names = []
    if kind == "feeler":
        if sister:
            raise ProjectRefused(f"{conf} says KIND=feeler and SISTER={sister}: a feeler has no home claw; name "
                                 "the tools projects it uses in CLAWS")
        claw_names = settings.get("CLAWS", "").split()
        claws = [claw_folders(claw, code_dir, conf, "CLAWS") for claw in claw_names]
    if kind == "conductor":
        if not sister:
            raise ProjectRefused(f"{conf} has no SISTER, the claw a conductor works with: add a line such as "
                                 f"SISTER={name}-tools")
        if settings.get("CLAWS"):
            raise ProjectRefused(f"{conf} says KIND=conductor and CLAWS={settings['CLAWS']}: a conductor has one "
                                 "claw, the one SISTER names")
        claws = [claw_folders(sister, code_dir, conf, "SISTER")]
        claw_names = [sister]
    if kind == "non-code":
        if not sister:
            raise ProjectRefused(f"{conf} has no SISTER, the tools project a non-code session works with: "
                                 f"add a line such as SISTER={name}-tools")
        claws.append(claw_folders(sister, code_dir, conf, "SISTER"))
        for claw in settings.get("CLAWS", "").split():
            claws.append(claw_folders(claw, code_dir, conf, "CLAWS"))
        claw_names = [sister] + settings.get("CLAWS", "").split()
    connected = [folder] + [path for pair in claws for path in pair if path]
    folders = further_folders(settings, conf, kind, home, connected, session)
    return SimpleNamespace(name=name, kind=kind, folder=folder, checkout=checkout, sister=sister, claws=claws,
                           claw_names=claw_names, model=settings.get("MODEL", ""),
                           effort=settings.get("EFFORT", ""), folders=folders, session=session, account=account,
                           serves_conductor=conductor_folder(sister, code_dir) if kind == "code" else None)


def global_files_of(project, s, home, today, only=None):
    """The template's global files rendered for a project found by find_project; none if it names none.
    With only, those files of its half instead (the ones the template has)."""
    if project.kind == "feeler":
        return globalfiles.renders(s, "feeler", project.name, "", project.folder, project.checkout, None,
                                   project.claw_names, home, today.date(), session=project.session,
                                   claw_paths={name: pair[0] for name, pair in zip(project.claw_names, project.claws)},
                                   only=only)
    if project.kind == "non-code":
        other = project.claws[0][0]
    elif project.serves_conductor:
        other = project.serves_conductor
    else:
        try:
            other = locate(project.sister, s["NON_CODE_DIR"], non_code_folder_in) if project.sister else None
        except ProjectRefused:
            other = None
    return globalfiles.renders(s, project.kind, project.name, project.sister, project.folder, project.checkout,
                               other, project.claw_names[1:], home, today.date(),
                               conductor=bool(project.serves_conductor), session=project.session,
                               claw_paths={name: pair[0] for name, pair in zip(project.claw_names, project.claws)},
                               only=only)


def encode(params):
    return urllib.parse.urlencode(params, quote_via=urllib.parse.quote)


def link_for(project, mail_root, lobster_tools, name):
    """The documented desktop-app link that opens the project's session with its first line."""
    if project.session == "cowork":
        folders = [project.folder, mail_root]
        for checkout, secrets in project.claws:
            folders += [checkout] + ([secrets] if secrets else [])
        folders.append(lobster_tools)
        folders += project.folders
        q = (f"Session title: {name}. Read START-HERE.txt in the {project.name} folder (mounted at ~/mnt/{project.name}) and do "
             f"what it says, starting with its step 0 before anything else. If ~/mnt/{project.name} is not "
             f"there, say \"the app opened me without the {project.name} folder\" and stop.")
        return "claude://cowork/new?" + encode([("folder", f) for f in folders] + [("q", q)])
    return "claude://code/new?" + encode([("folder", project.folder),
                                          ("q", f"{succession.set_first(project.model, project.effort)} {code_line(project, name)}")])


def code_line(project, name):
    """The first line of a Claude Code session: what the link carries after the model and effort to set, and what `claude --bg` and start_session, which
    are given both, take as it is."""
    return (f"Session title: {name}. This session must work in {project.folder}. If your working folder is anything else, say "
            "\"the app opened me in the wrong folder\" and stop. Otherwise read START-HERE.txt there and do what it says, "
            "starting with its step 0 before anything else.")


def form_says(project):
    """The dry run's lines on how the form's text begins, and on a word of lobster.conf that the form does not offer."""
    lines = [f"The form will say: {succession.set_first(project.model, project.effort)}"]
    for key, word, known in (("MODEL", project.model, MODELS), ("EFFORT", project.effort, EFFORTS)):
        if word not in known:
            lines.append(f"{key}={word} in its lobster.conf is none of {one_of(known)}, the names the form offers: the form will name it as it stands.")
    return "".join(line + "\n" for line in lines)


NO_FORM_HELP = ("open no form: print what the session that runs this is to pass to the app's own start_session. Where the project's model, effort or "
                "usual permission mode is not known, or is above that session's own, the form is opened as ever and why is said.")


def parser():
    p = Parser(prog="conduct", description="Start a lobster project's session, or ask a running one to "
               "hand over and stop, by mail as bernstein.",
               epilog="conduct start <project> [--brief FILE] [--pace LEVEL] [--name TEXT] [--again] [--looked] [--beside [--keep-old WHY]] [--dry-run]\n"
                      "                [--no-form] [--background [--permission-mode MODE] [--isolation HOW]]\n"
                      "conduct stop <project> | --all [--wait SECONDS] [--keep] [--no-ring] [--dry-run]\n"
                      "conduct finish <feeler> [--dry-run]\n"
                      "conduct reset <project> [--handover FILE] [--dry-run]\n"
                      "conduct dormant <project> | --all [--no-ring] [--dry-run]\n"
                      "conduct wake <project> | --all [--no-ring] [--dry-run]\n"
                      "conduct dream <project> | --all [--minutes N] [--then dormant|stop] [--no-ring] [--dry-run]\n"
                      "conduct dream <project> | --all --until-work [--minutes N] [--no-ring] [--dry-run]\n"
                      "conduct status [--json]\n"
                      "conduct waiting [--json]\n"
                      "conduct watch PROJECT [PROJECT ...] [--card] [--problems] [--timeout SECONDS] [--json]\n"
                      "conduct restart <project> [--brief FILE] [--wait SECONDS] [--no-form] [--dry-run]\n"
                      "conduct restart <conductor> [--dry-run]     (only by the conductor's own session, after its handover)\n"
                      "conduct ask-restart <conductor> [--wait SECONDS] [--no-ring] [--dry-run]     (what podium's Restart runs)\n"
                      "conduct cancel <project> [--no-ring] [--dry-run]\n"
                      "conduct tokens PROJECT [PROJECT ...] | --all [--from TIME] [--to TIME] [--json]\n"
                      "conduct tokens ... --by-session      (each session and helper agent apart; --session ID: one session of one project)\n"
                      "conduct startup [PROJECT ...] [--json]\n"
                      "conduct growth [PROJECT ...] [--json]\n"
                      "conduct ring PROJECT [PROJECT ...] | --all [--dry-run] | --check\n"
                      "conduct check [--dry-run] [--json]\n"
                      "conduct check --in PROJECT | --out PROJECT [--dry-run]\n"
                      "conduct rods in | out [--dry-run]\n"
                      "conduct usage [--json]\n"
                      "conduct usage record --weekly PERCENT --resets TIME [--fable PERCENT] [--spent X] [--cap X] "
                      "[--credits X]\n"
                      "                     [--currency GBP] [--credits-switched on|off] [--source TEXT] [--dry-run]",
               formatter_class=argparse.RawDescriptionHelpFormatter)
    verbs = p.add_subparsers(dest="verb", parser_class=Parser)
    s = verbs.add_parser("start", help="send a Start message and open the project's session")
    s.add_argument("project")
    s.add_argument("--brief", metavar="FILE", help="a file whose text is sent as the session's brief")
    s.add_argument("--pace", choices=PACES, help="set the mailbox's mail pace first")
    s.add_argument("--name", metavar="TEXT", help="what the session is called in the app's list, one line "
                   f"of at most {NAME_LIMIT} characters (default: the project and the day)")
    s.add_argument("--again", action="store_true", help="send another Start although one sent in the last "
                   f"{START_WAIT.seconds // 60} minutes still waits unread in the project's mailbox")
    s.add_argument("--beside", action="store_true", help="where the old session has handed over, is idle and has nothing of its own "
                   "running, open the next one at once beside it, in place of waiting for it to go")
    s.add_argument("--keep-old", metavar="WHY", help="with --beside: the new session is told to leave the old one open, and why (one line), in "
                   "place of archiving it")
    s.add_argument("--looked", action="store_true", help="where the listing of live sessions cannot be read: open the form all the same, since "
                   "you have looked in the app and no session of the project is open there")
    s.add_argument("--no-form", action="store_true", help=NO_FORM_HELP)
    s.add_argument("--background", action="store_true", help="start the session with claude --bg, in place of opening "
                   "it in the app, so that nobody need be at the Mac")
    s.add_argument("--isolation", metavar="HOW", help="with --background: worktree, to leave Claude Code's guard on, or "
                   "none, to let this one session edit its folder directly (setting BACKGROUND_ISOLATION)")
    s.add_argument("--permission-mode", metavar="MODE", help="with --background: the mode for this one start (setting "
                   "BACKGROUND_MODE)")
    s.add_argument("--dry-run", action="store_true", help="show the message and the link; send and open nothing")
    s.add_argument("--facts-to", metavar="FILE", help="when global files are replaced: " + facts.HELP)
    t = verbs.add_parser("stop", help="ask a running session to hand over and stop")
    t.add_argument("project", nargs="?")
    t.add_argument("--all", action="store_true", help="every session on duty except bernstein's")
    t.add_argument("--wait", type=int, metavar="SECONDS", help="wait this long for the handover")
    t.add_argument("--dry-run", action="store_true", help="show the message; send nothing")
    t.add_argument("--keep", action="store_true", help="leave a background session open after its handover, as it is when "
                   "claude --bg started it")
    t.add_argument("--no-ring", action="store_true", help="never ring a session that is alive but not watching its "
                   "mail: send to the sessions on duty alone, as before the doorbell")
    f = verbs.add_parser("finish", help="ask a running feeler (a one-off project) to write up what it found, "
                         "propose what to do with its scripts, and hand over")
    f.add_argument("project")
    f.add_argument("--dry-run", action="store_true", help="show the message; send nothing")
    x = verbs.add_parser("reset", help="tidy the mailbox of a session that ended without handing over: close "
                         "bernstein's messages to it, give up its duty and leave a note for the next session")
    x.add_argument("project")
    x.add_argument("--handover", metavar="FILE", help="the lost session's own note, to pass on to the next session")
    x.add_argument("--dry-run", action="store_true", help="show what would be closed, given up and left; change nothing")
    d = verbs.add_parser("dormant", help="ask a running session to stop watching mail but keep running, "
                         "with no handover, until Squirrel is back")
    d.add_argument("project", nargs="?")
    d.add_argument("--all", action="store_true", help="every session on duty except bernstein's")
    d.add_argument("--dry-run", action="store_true", help="show the message; send and set nothing")
    d.add_argument("--no-ring", action="store_true", help="never ring a session that is alive but not watching its "
                   "mail: send to the sessions on duty alone, as before the doorbell")
    w = verbs.add_parser("wake", help="set a dormant session's pace back to normal and ask it to watch mail again")
    w.add_argument("project", nargs="?")
    w.add_argument("--all", action="store_true", help="every mailbox with a session on duty, fresh or stale, "
                   "except bernstein's")
    w.add_argument("--dry-run", action="store_true", help="show the message; send and set nothing")
    w.add_argument("--no-ring", action="store_true", help="never ring a session that is alive but not watching its "
                   "mail: send to the sessions on duty alone, as before the doorbell")
    r = verbs.add_parser("dream", help="ask a running session to spend a while writing proposals for Squirrel, "
                         "then go dormant (or hand over)")
    r.add_argument("project", nargs="?")
    r.add_argument("--all", action="store_true", help="every session on duty except bernstein's")
    r.add_argument("--minutes", type=int, default=60, metavar="N", help="how long to dream, 5 to 240 (default 60)")
    r.add_argument("--then", choices=("dormant", "stop"), default=None,
                   help="what the session does after: go dormant (default) or hand over and stop")
    r.add_argument("--until-work", action="store_true", help="a dream that breaks off as soon as real work arrives, is taken "
                   "up again when the session is idle, and ends in its ordinary work: it keeps its own mail watch")
    r.add_argument("--dry-run", action="store_true", help="show the message; send nothing")
    r.add_argument("--no-ring", action="store_true", help="never ring a session that is alive but not watching its "
                   "mail: send to the sessions on duty alone, as before the doorbell")
    u = verbs.add_parser("status", help="show every mailbox's session: what it is doing, its project, its mail, and "
                         "for a project on the Mac whether a session is alive in its folder")
    u.add_argument("--json", action="store_true", help="print the rows as JSON")
    u.add_argument("--server", action="store_true", help="with --json: also the rented server's state and its card's "
                   "queue, from server-tools' server-up, aws-server's state file and server-card status (no AWS key)")
    r = verbs.add_parser("ring", help="ring the session alive in each project, busy, idle or at a question, that has mail "
                         "from bernstein waiting unread, so that it reads it now: for after a message has been sent. Never "
                         "a Cowork one; it sends nothing")
    r.add_argument("projects", nargs="*", metavar="PROJECT", help="a project's name, which is its mailbox's")
    r.add_argument("--all", action="store_true", help="every project but bernstein's own and a conductor's")
    r.add_argument("--dry-run", action="store_true", help="say whom it would ring, and ring no one")
    r.add_argument("--check", action="store_true", help="say whether claude is signed in and when its login ends, from "
                   "claude auth status alone: no model is called, no one is rung (exit 6 when it is not signed in)")
    v = verbs.add_parser("check", help="look once at every project expected at work: is its session alive, awake and reading its mail; set a "
                         "relaxed pace to normal, ring a session asleep, and tell bernstein by one message what that does not mend (Request 137). "
                         "It starts and stops nothing")
    by_hand = v.add_mutually_exclusive_group()
    by_hand.add_argument("--in", dest="put_on", metavar="PROJECT", help="put a project on the list of who is expected at work; no look")
    by_hand.add_argument("--out", dest="take_off", metavar="PROJECT", help="take a project off the list, until its next session; no look")
    v.add_argument("--json", action="store_true", help="print the look as JSON")
    v.add_argument("--dry-run", action="store_true", help="say how everything is and what it would do; write, set, ring and send nothing")
    r = verbs.add_parser("rods", help="in: set every project expected at work to the relaxed mail pace, on purpose, so that conduct check leaves it "
                         "alone; out: set those back to normal. It sends no mail (question 192)")
    r.add_argument("way", choices=("in", "out"))
    r.add_argument("--dry-run", action="store_true", help="say what would be set; set and keep nothing")
    g = verbs.add_parser("waiting", help="show what is waiting in every project: commits not pushed, files "
                         "uncommitted, bernstein's mail not dealt with, and every PLAN.md and DIARY.md over its "
                         "limit; it reads only")
    g.add_argument("--json", action="store_true", help="print everything as JSON, the projects with nothing "
                   "waiting too")
    q = verbs.add_parser("restart", help="stop a project's session, wait for its handover, start the next to carry on from "
                         "it, and wait for Squirrel to open it; for a conductor, run by its own session after its "
                         "handover: open the form for its next session and wait to see it")
    q.add_argument("project")
    q.add_argument("--brief", metavar="FILE", help="a file whose text follows the restart's own lines in the Start "
                   "(a project's only)")
    q.add_argument("--wait", type=int, default=None, metavar="SECONDS", help="how long to wait for the handover "
                   f"(default {RESTART_WAIT}; a project's only)")
    q.add_argument("--no-form", action="store_true", help=NO_FORM_HELP + " It then waits for no session (a project's only)")
    q.add_argument("--dry-run", action="store_true", help="say what each step would do; send and open nothing")
    r = verbs.add_parser("ask-restart", help="ask a conductor's own session, by a message, to hand over and restart itself (Request 136): what "
                         "podium's Restart for a conductor runs")
    r.add_argument("project", metavar="CONDUCTOR")
    r.add_argument("--wait", type=int, default=None, metavar="SECONDS", help="wait this long for its handover, then RESTART_OPEN_WAIT seconds "
                   "for its next session, and say each; opens nothing")
    r.add_argument("--no-ring", action="store_true", help="send the message and ring no one")
    r.add_argument("--dry-run", action="store_true", help="show the message and who would be rung; send nothing")
    c = verbs.add_parser("cancel", help="end a conduct stop or conduct restart still running for a project, and tell its session "
                         "the Stop is withdrawn (Request 116): for a Stop sent by mistake")
    c.add_argument("project")
    c.add_argument("--no-ring", action="store_true", help="send the withdrawal and ring no one")
    c.add_argument("--dry-run", action="store_true", help="say what it would end, send and ring; do none of it")
    k = verbs.add_parser("tokens", help="add up the tokens of a project's sessions over a period, with their cost "
                         "estimated in dollars; reads only")
    k.add_argument("projects", nargs="*", metavar="PROJECT")
    k.add_argument("--all", action="store_true", help="every mailbox's project, a conductor too")
    k.add_argument("--from", dest="start", metavar="TIME", help="from this time on (YYYY-MM-DDTHH:MMZ or YYYY-MM-DD, "
                   "UTC; default: from the first reply)")
    k.add_argument("--to", dest="end", metavar="TIME", help="up to, not including, this time (default: now)")
    k.add_argument("--by-session", action="store_true", help="under each project, each session's figures and each of its "
                   "helper agents' apart, with what the helper was asked")
    k.add_argument("--session", metavar="ID", help="one session and its helper agents alone, as --by-session says them: its "
                   "id, or the first 8 characters of it or more")
    k.add_argument("--json", action="store_true", help="print the figures as JSON, per model too")
    t = verbs.add_parser("startup", help="how big each project's newest session was when it began and when its start-up was over, and what it "
                         "read on the way, largest first; reads only")
    t.add_argument("projects", nargs="*", metavar="PROJECT", help="default: every project with a session at work")
    t.add_argument("--json", action="store_true", help="print the figures as JSON, with all that was read")
    g = verbs.add_parser("growth", help="how fast each project's newest session has grown over its last GROWTH_STRETCH replies, fastest first, "
                         "and what it read in them; reads only")
    g.add_argument("projects", nargs="*", metavar="PROJECT", help="default: every project with a session at work")
    g.add_argument("--json", action="store_true", help="print the figures as JSON, with all that was read")
    u = verbs.add_parser("usage", help="the weekly allowance: the newest reading, the dollars an hour, the budget line, "
                         "an estimate of now and when the allowance would run out; reads only. With record: append a "
                         "reading the app's usage tool gave")
    u.add_argument("action", nargs="?", choices=("record",), help="record: append one reading to USAGE_READINGS")
    u.add_argument("--json", action="store_true", help="print the figures as JSON")
    u.add_argument("--weekly", metavar="PERCENT", help="record: the weekly allowance used, a whole number from 0 to 100")
    u.add_argument("--resets", metavar="TIME", help="record: when it resets (YYYY-MM-DDTHH:MMZ, UTC), after now")
    u.add_argument("--fable", metavar="PERCENT", help="record: the weekly percent for Fable, if the tool gives one")
    u.add_argument("--spent", metavar="AMOUNT", help="record: extra usage spent so far this month")
    u.add_argument("--cap", metavar="AMOUNT", help="record: the monthly limit of extra usage")
    u.add_argument("--credits", metavar="AMOUNT", help="record: credits bought, if known")
    u.add_argument("--currency", metavar="CODE", help="record: the currency of the amounts, three letters (GBP)")
    u.add_argument("--credits-switched", metavar="on|off", help="record: whether usage credits are switched on, as the app says")
    u.add_argument("--source", metavar="TEXT", help="record: who recorded it, one line of at most 80 characters")
    u.add_argument("--dry-run", action="store_true", help="record: say the line that would be appended; write nothing")
    h = verbs.add_parser("watch", help="return the moment a named project needs attention: its session waiting for "
                         "Squirrel or idle on a question, its mail to bernstein, its duty stale while it is alive, and with "
                         "--card a job of it waiting too long or the card stuck; it reads only")
    h.add_argument("projects", nargs="+", metavar="PROJECT", help="a project on the task's path")
    h.add_argument("--card", action="store_true", help="watch the card's queue too (server-tools' server-up and "
                   "server-card status, every WATCH_CARD_EVERY minutes)")
    h.add_argument("--timeout", type=int, default=WATCH_TIMEOUT, metavar="SECONDS", help="give up after this long with "
                   f"exit 5 (default {WATCH_TIMEOUT}; 0 for never)")
    h.add_argument("--json", action="store_true", help="print the events as JSON")
    h.add_argument("--problems", action="store_true", help="say only what is wrong: mail unread, a session not watching, "
                   "the card, a context window from PROBLEM_CONTEXT, a question waiting past QUESTION_WAIT minutes")
    return p


RUN_LIMIT = 60      # seconds for a program that is run for its answer, or to deliver a message: each does it at once


def run(argv, env, what, stdin=None, also_fine=(), cwd=None):
    """Run a program; its standard output, or (exit code, detail) for an exit code in also_fine. One that hangs is given up after RUN_LIMIT."""
    try:
        done = subprocess.run(argv, input=stdin, env=env, capture_output=True, text=True, check=False, cwd=cwd, timeout=RUN_LIMIT)
    except OSError as why:
        raise Stop(4, f"{what} could not be run ({why.strerror})")
    except subprocess.TimeoutExpired:
        silent = f"{what} gave no answer in {RUN_LIMIT} seconds"
        raise Stop(4, silent) if stdin is None else PerhapsArrived(4, f"{silent}: whether it arrived is not known")
    detail = (done.stderr or done.stdout).strip()
    if done.returncode in also_fine:
        return done.returncode, detail
    if done.returncode != 0:
        raise Stop(4, f"{what} failed (exit {done.returncode})" + ("\n  " + detail if detail else ""))
    return done.stdout


def read_listing(s, env):
    """({mailbox: its entry}, the folders lobster-mail skipped) from one duty listing."""
    text = run([s["LOBSTER_MAIL"], "duty", "status", "--all", "--json", "--root", s["MAIL_ROOT"]],
               env, "lobster-mail duty status --all")
    try:
        listed = json.loads(text)
        return {m["mailbox"]: m for m in listed["mailboxes"]}, list(listed.get("skipped") or [])
    except (ValueError, KeyError, TypeError, AttributeError):
        raise Stop(4, "lobster-mail duty status --all --json did not print the expected JSON")


class PerhapsArrived(Stop):
    """No answer came to a program that was given a message to deliver."""


class Changing(Stop):
    """The duty of these mailboxes was being taken or given up at every look."""

    def __init__(self, names):
        super().__init__(4, f"the duty of {', '.join(names)} kept changing while it was read; run conduct again")
        self.names = names


def settled_listing(s, env, sleep):
    """(the duty listing by mailbox, the folders lobster-mail skipped, the mailboxes whose duty was changing at the last look too), looking again
    while a duty is caught changing."""
    for tries in range(CHANGING_TRIES + 1):
        if tries:
            sleep(1)
        boxes, passed_over = read_listing(s, env)
        changing = [n for n, m in boxes.items() if m.get("duty_changing")]
        if not changing:
            break
    return boxes, passed_over, changing


def listing(s, env, sleep, skipped=None):
    """The duty listing by mailbox; Changing where a duty does not settle. The folders lobster-mail says it skipped are added to the list skipped,
    when one is given."""
    boxes, passed_over, changing = settled_listing(s, env, sleep)
    if changing:
        raise Changing(changing)
    if skipped is not None:
        skipped.extend(passed_over)
    return boxes


def listing_of_each(s, env, sleep):
    """(the duty listing by mailbox, {project: why it cannot be told who is on duty there}): one mailbox's trouble hides nobody else, and the one in
    trouble is left out of the listing, where it would pass for one with nobody on duty."""
    boxes, passed_over, changing = settled_listing(s, env, sleep)
    hidden = dict.fromkeys(changing, "its duty kept changing while it was read, so its session is starting or ending just now. Run this again, or look in "
                                     "the app")
    hidden.update({n: f"its mailbox cannot be read ({m['cannot_read']}). Look in the app" for n, m in boxes.items() if m.get("cannot_read")})
    projects = discovered(s) if passed_over else ()             # another folder in the mail root is nobody's mailbox
    hidden.update({n: "lobster-mail passed over its folder in the mail root, which is no whole mailbox. Look in the app"
                   for n in passed_over if n in projects})
    return {n: m for n, m in boxes.items() if n not in hidden}, hidden


def listing_about(names, s, env, sleep):
    """The duty listing for a command about these projects alone. Stop where it cannot be told who is on duty for one of them."""
    boxes, hidden = listing_of_each(s, env, sleep)
    for name in names:
        if name in hidden:
            raise Stop(4, f"whether a session is on duty for {name} is not known: {hidden[name]}")
    return boxes


def sent_at(message):
    """When a listed message was sent, or None when its date cannot be read."""
    try:
        return datetime.datetime.strptime(message["date"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
    except ValueError:
        return None


def waiting_start(s, env, project, now):
    """When the newest Start from bernstein still unread in a project's mailbox was sent, if that is less
    than START_WAIT ago; None when there is none so young."""
    return young_message(s, env, project, now, lambda m: m["from"] == "bernstein" and m["subject"] == f"Start: {project}")


def just_handed_over(s, env, project, now):
    """When the project's own newest handover still unread in its mailbox was sent, if that is less than START_WAIT
    ago; None when there is none so young (Settled 208)."""
    return young_message(s, env, project, now, lambda m: m["from"] == project and m["subject"].startswith("Handover"))


def young_message(s, env, project, now, wanted):
    """When the newest unread message in a project's mailbox that is wanted was sent, if less than START_WAIT ago."""
    text = run([s["LOBSTER_MAIL"], "check", "--as", project, "--json", "--root", s["MAIL_ROOT"]],
               env, f"lobster-mail check for {project}")
    try:
        listed = json.loads(text)
        if not isinstance(listed, list):
            raise TypeError
        sent = [sent_at(m) for m in listed if wanted(m)]
    except (ValueError, KeyError, TypeError, AttributeError):
        raise Stop(4, f"lobster-mail check --json did not print the expected JSON for {project}")
    young = [when for when in sent if when is not None and now - when < START_WAIT]
    return max(young) if young else None


def everyone(s, env):
    """(every session alive on the Mac by folder, the ids of those that the app's scheduled tasks started, None), or (None, no ids, why). Only for
    what wants them all: who is alive for a project is own_sessions' to say (Request 146)."""
    if s.get("UNSEEN"):
        return None, set(), s["UNSEEN"]
    account = claude_accounts.of_run(s)
    found, why = listing_of(s, env, account)
    if s["ACCOUNTS"] and found is not None and not found:         # an account that is signed out lists nobody either
        why = signed_out(s, env, account)
        found = None if why else found
    return found, set() if found is None else live.timed(s["APP_SESSIONS"]), why


def own_sessions(s, env):
    """The sessions alive by folder, without the runs that the app's scheduled tasks started, which are no project's session (Settled 258, 259): the
    one way to ask who is alive for a project. (None, why) where the listing cannot be read."""
    found, timed, why = everyone(s, env)
    return (None, why) if found is None else (live.without(found, timed), None)


def wait_to_go(s, env, folder, ids, limit, sleep):
    """Every WAIT_STEP seconds up to limit, read the live listing until none of the sessions alive in folder (only those
    whose ids are given, when ids is not None) is there. ("gone", seconds waited), ("alive", seconds waited) at the
    limit, or ("unread", why) when the listing could not be read at the last look: an earlier one that failed ends nothing."""
    waited = 0
    while waited < limit:
        step = min(WAIT_STEP, limit - waited)
        sleep(step)
        waited += step
        found, why = (own_sessions if waited < limit else read_live)(s, env)
        if found is not None and not [x for x in live.there(found, folder) if ids is None or x["id"] in ids]:
            return "gone", waited
    return ("unread", why) if found is None else ("alive", waited)


def conduct_mail(s, env, project, box):
    """[(id, subject)] of the messages bernstein's conduct sent a project that are still in one of its boxes."""
    text = run([s["LOBSTER_MAIL"], "list", "--as", project, f"--{box}", "--json", "--root", s["MAIL_ROOT"]],
               env, f"lobster-mail list --{box} for {project}")
    try:
        listed = json.loads(text)
        if not isinstance(listed, list):
            raise TypeError
        return [(m["id"] + "", m["subject"]) for m in listed
                if m["from"] == "bernstein" and m["subject"].startswith(CONDUCT_SUBJECTS)]
    except (ValueError, KeyError, TypeError, AttributeError):
        raise Stop(4, f"lobster-mail list --{box} --json did not print the expected JSON for {project}")


def fresh(entry):
    duty = entry.get("duty")
    return duty is not None and not duty.get("stale")


def state_of(entry):
    """What a session is doing, from its mailbox's line in the duty listing. First match wins."""
    duty = entry.get("duty")
    if duty is None:
        return "handed-over" if entry.get("handover_waiting") else "off"
    reported = entry.get("reported") or {}
    if str(reported.get("status", "")).strip().lower() == "dormant":
        return "dormant"
    if not duty.get("stale"):
        return "running"
    return "quiet" if entry.get("pace") == "relaxed" else "stale"


SESSION_ID = re.compile(r"local_[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


def one_line(text, limit):
    """The words on one line, white space made single, cut with an ellipsis when over limit characters."""
    said = " ".join(text.split())
    return said if len(said) <= limit else said[:limit - 1].rstrip() + "…"


def app_stamp(millis):
    """A time the app keeps in milliseconds as lobster-mail's UTC stamp, or None when it is not a whole number of them."""
    if isinstance(millis, bool) or not isinstance(millis, int):
        return None
    try:
        return f"{datetime.datetime.fromtimestamp(millis / 1000, datetime.timezone.utc):%Y-%m-%dT%H:%M:%SZ}"
    except (ValueError, OverflowError, OSError):
        return None


def app_summary(data):
    """The app's own short account of the turn that has just ended (Request 102), from a session's record, or None when it is not
    the shape expected: {category, detail, needs_action, asks_user, newest}. newest says whether it is about the newest reply
    (the app names the reply it is about). The app documents none of this and may change it: anything else is None, never an
    error, and only these few fields are taken, their words on one line and not long."""
    found = data.get("postTurnSummary")
    if not isinstance(found, dict):
        return None
    category, detail, needs = found.get("status_category"), found.get("status_detail"), found.get("needs_action")
    if not (isinstance(category, str) and category and isinstance(detail, str) and isinstance(needs, str)):
        return None
    about, newest = data.get("postTurnSummaryFor"), data.get("lastAssistantUuid")
    return {"category": category, "detail": one_line(detail, 200), "needs_action": one_line(needs, 300),
            "asks_user": found.get("asks_user") is True, "newest": isinstance(about, str) and about != "" and about == newest}


def app_sessions(store, store_of=None, names=None):
    """The newest Claude Code session that is not archived, for each folder one was opened in, from the
    desktop app's own store: {real folder: {id, link, app, last_activity, focused, summary, transcript}}; transcript is the id by which
    `claude agents` lists that session, or None. A run that a scheduled task started is
    never one (Request 151). With names, {real folder: the project's name}, the newest titled as conduct start titles the project's own is
    taken before any other in its folder, and `titled` says whether it is; `newer` is then the newest of the others where that was active later (one
    that has just begun has not its name yet), as {id, link, last_activity}, else None. The store is the app's, not ours:
    it is only read, anything in it that is not a session as expected is passed over, and a store that
    is missing or unreadable gives nothing rather than an error. With store_of, which gives the folder of transcripts for a session's id, a summary also says whether its
    newest reply answers a keep-warm prompt (`passed_over`) and which reply is the newest real one (`real`, a uuid or None), as
    `context.turn_of` tells; where the transcript cannot be read the summary is as it was (Request 107)."""
    newest, strangers = {}, {}
    for path in glob.glob(os.path.join(glob.escape(store), "*", "*", "local_*.json")):
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            sid, cwd, last = data["sessionId"], data["cwd"], data["lastActivityAt"]
            if (data["isArchived"] is not False or data.get("scheduledTaskId") or not isinstance(cwd, str) or not isinstance(sid, str)
                    or not SESSION_ID.fullmatch(sid) or os.path.basename(path) != sid + ".json"
                    or isinstance(last, bool) or not isinstance(last, int)):
                continue
            when = datetime.datetime.fromtimestamp(last / 1000, datetime.timezone.utc)
        except (OSError, ValueError, KeyError, TypeError, OverflowError):
            continue
        folder = os.path.realpath(cwd)
        name, title = (names or {}).get(folder), data.get("title")
        titled = name is not None and isinstance(title, str) and title.startswith(title_begins(name))
        if folder not in newest or (titled, last) > newest[folder][0]:
            newest[folder] = ((titled, last), {"id": sid, "link": "claude://claude.ai/epitaxy/" + sid, "app": "code",
                                     "last_activity": f"{when:%Y-%m-%dT%H:%M:%SZ}",
                                     "focused": app_stamp(data.get("lastFocusedAt")), "summary": app_summary(data),
                                     "transcript": data["cliSessionId"] if isinstance(data.get("cliSessionId"), str) and data["cliSessionId"] else None,
                                     **({} if name is None else {"titled": titled, "newer": None})},
                              data.get("cliSessionId"))
        if name is not None and not titled and last > strangers.get(folder, (0,))[0]:
            strangers[folder] = (last, {"id": sid, "link": "claude://claude.ai/epitaxy/" + sid, "last_activity": f"{when:%Y-%m-%dT%H:%M:%SZ}"})
    for folder, (last, stranger) in strangers.items():
        (titled, chosen), found, _cli = newest[folder]
        if titled and last > chosen:
            found["newer"] = stranger
    if store_of is not None:         # only the newest session of each folder: a transcript can be many megabytes
        for _, found, cli in newest.values():
            turn = turn_of(store_of(cli), cli) if found["summary"] is not None else None
            if turn is not None:
                found["summary"].update(turn)
    return {folder: found for folder, (_, found, _cli) in newest.items()}


def app_record_of(store, ident):
    """(model, effort or None) from the app's own record of the session whose id `claude agents --json` gives as ident, the newest record
    where there are more; None where there is none, or it names no model. The store is only read, as app_sessions reads it."""
    def changed(path):
        try:
            return os.path.getmtime(path)
        except OSError:
            return 0
    for path in sorted(glob.glob(os.path.join(glob.escape(store), "*", "*", "local_*.json")), key=changed, reverse=True):
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            continue
        if isinstance(data, dict) and data.get("cliSessionId") == ident:
            model, effort = data.get("model"), data.get("effort")
            return (model, effort if isinstance(effort, str) and effort else None) if isinstance(model, str) and model else None
    return None


COWORK_ID = re.compile(r"session_[A-Za-z0-9]{8,64}")


def cowork_sessions(store):
    """The newest Claude (cowork) session for each folder one was opened on, from the desktop app's own
    list: {real folder: {id, link, app, last_activity}}. The list is in the order the sessions were made
    and carries no times, so the last entry for a folder is taken as its newest and last_activity is None;
    it does not say whether a session is archived. A session belongs to the first folder connected to it.
    Only read; anything unexpected is passed over, and a missing list gives nothing rather than an error."""
    def changed(path):
        try:
            return os.path.getmtime(path)
        except OSError:
            return 0

    # with more than one list (more than one account), the one changed last is read last, so it wins
    lists = sorted(glob.glob(os.path.join(glob.escape(store), "*", "*", "remote-session-spaces.json")), key=changed)
    newest = {}
    for path in lists:
        try:
            with open(path, encoding="utf-8") as f:
                entries = json.load(f)["entries"]
            if not isinstance(entries, list):
                continue
        except (OSError, ValueError, KeyError, TypeError):
            continue
        for entry in entries:
            try:
                sid, first = entry["sessionId"], entry["folders"][0]
            except (KeyError, IndexError, TypeError):
                continue
            if isinstance(sid, str) and COWORK_ID.fullmatch(sid) and isinstance(first, str):
                newest[os.path.realpath(first)] = {"id": sid, "link": "claude://claude.ai/cowork/" + sid,
                                                   "app": "cowork", "last_activity": None}
    return newest


NO_REPLY = {"model": None, "effort": None, "last_reply": None, "asked": None, "tool": None}


def waiting_for(reported):
    """(whom a session reports it waits for, since when) from the status it reports (Request 94, Settled 220): the list
    lobster-mail gives as waiting_for, mailbox names or "user"; a status that has no such list and starts "waiting for
    user" waits for the user, as before the list was; otherwise nobody, and no time."""
    if not isinstance(reported, dict):
        return [], None
    names = reported.get("waiting_for")
    if names is None:
        names = ["user"] if str(reported.get("status", "")).strip().lower().startswith("waiting for user") else []
    elif not isinstance(names, list) or not all(isinstance(name, str) for name in names):
        names = []
    since = reported.get("set") if names and isinstance(reported.get("set"), str) else None
    return list(names), since


def status_rows(boxes, lookup, sessions=None, folder_of=None, cowork=None, context=None, alive=None,
                looked=None, reply=None, links=None, finished=None, seen=None, cannot=None, counts=None):
    """One row per mailbox in the duty listing, joined with what lookup(name) says of its project.
    lookup gives what find_project gives, or raises ProjectRefused as conduct start would; folder_of
    then gives the folder alone, if there is one. sessions is what app_sessions found, by folder, and
    cowork what cowork_sessions found: a non-code project gets its cowork session if it has one (its Claude
    Code session, if its lobster.conf says SESSION=code), any other row its Claude Code session, and each
    falls back to the other kind. context(session, live) says how full the context window of the session of the row is,
    or None when that cannot be told: session is the app's record of it (or None), live what is alive in the folder (or
    None). alive is what live.read found, the sessions alive on the Mac by folder
    (None: the listing was not read): a project that could be read and whose session is a Claude Code
    session on the Mac gets live and live_note from it, and its sessions are added to looked, by mailbox,
    when a dict is given. reply(id) gives the model, effort and time of a live session's newest reply.
    runs_in says which kind of session a project that could be read runs in: code (Claude Code on the Mac)
    or cowork. finished(name) gives why the feeler of that name is not to be restarted because of a Finish to it, or None; without it
    that is not known, and a feeler is offered no Restart. seen(folder, account) is otheraccounts.seen_in where further Claude accounts were looked at:
    alive then holds what was read of any of them, and a row of whose account that is not all has `live_unread`, why. cannot(account) gives why nothing
    can be done on a further account, or None: such a row has it as `account_unusable`; one with a session on another account has `astray`.
    counts(name, entry, there) is as_it_counts: what is offered and noted goes by it, and the row's own words of the mailbox stay the listing's."""
    rows = []
    for name, entry in boxes.items():
        if name == askrestart.SENDER and entry.get("send_only"):
            continue                    # podium's own outbox (Request 136): no project, and nobody reads it
        row = {"mailbox": name, "state": state_of(entry), "kind": None, "folder": None, "model": None,
               "effort": None, "sister": None, "claws": [], "serves": [], "refused": None,
               "duty": entry.get("duty"), "pace": entry.get("pace") or "normal",
               "new": entry.get("new", 0), "open": entry.get("open", 0),
               "handover_waiting": bool(entry.get("handover_waiting")), "reported": entry.get("reported"),
               "session": None, "context": None, "live": None, "live_note": None, "runs_in": None, "offers": None}
        row["waiting_for"], row["waiting_since"] = waiting_for(row["reported"])
        in_cowork, read = False, False
        try:
            p = lookup(name)
        except ProjectRefused as why:
            row["refused"] = str(why)
            row["folder"] = folder_of(name) if folder_of else None
        else:
            in_cowork = p.kind in ("non-code", "feeler") and getattr(p, "session", "cowork") == "cowork"
            read = True
            row["runs_in"] = "cowork" if in_cowork else "code"
            row.update(kind=p.kind, folder=p.folder, model=p.model, effort=p.effort, sister=p.sister,
                       claws=list(p.claw_names))
            if getattr(p, "account", ""):       # a project on the first account has no such key: its row is what it was
                row["account"] = p.account
        if row["folder"]:
            real = os.path.realpath(row["folder"])
            first, second = (cowork, sessions) if in_cowork else (sessions, cowork)
            row["session"] = (first or {}).get(real) or (second or {}).get(real)
        account = row.get("account", "")
        there, unread = [], alive is None
        if read and not in_cowork:
            if seen:
                there, unread = seen(row["folder"], account)
                if unread:
                    row["live_unread"] = unread
            elif not unread:
                there = live.there(alive, row["folder"])
            if counts:
                entry = counts(name, entry, there)
            # what a Stop and a Restart would do (Request 105)
            row["offers"] = offers_for(entry, name, row["kind"], None if unread else there, bool(unread), finished)
            why = cannot(account) if account and cannot else None
            if why:
                row["account_unusable"] = why
            if live.astray(there, account):
                row["astray"] = True
            if why or row.get("astray"):
                no = {"ok": False, "why": why or claude_accounts.ASTRAY}
                row["offers"] = {"stop": no, "restart": dict(no)}
            elif account:
                row["offers"]["restart"] = {"ok": False, "why": claude_accounts.no_restart(account)}
        if read and not in_cowork and (there or not unread):
            row["live"] = live.of(alive, row["folder"], links)
            if row["live"] is not None:
                row["live"].update(reply(row["live"]["id"]) if reply else NO_REPLY)
            row["live_note"] = "; ".join(filter(None, (live.note(row["state"], row["duty"], bool(entry.get("handover_waiting")), len(there)),
                                                       live.astray(there, account)))) or None
            if looked is not None:
                looked[name] = there
        if context and (row["session"] or row["live"]):
            row["context"] = context(row["session"], row["live"])
        rows.append(row)
    for row in rows:
        row["serves"] = [r["mailbox"] for r in rows
                         if r["kind"] in ("non-code", "conductor") and row["mailbox"] in r["claws"]]
    return rows


def overdue(until_text, now):
    """Whether a reported finish time is past. One that is not lobster-mail's UTC stamp is never judged."""
    try:
        when = datetime.datetime.strptime(until_text, "%Y-%m-%dT%H:%M:%SZ")
    except (TypeError, ValueError):
        return False
    return when.replace(tzinfo=datetime.timezone.utc) < now


def status_text(rows, now, looked=None):
    """The rows as text, one aligned line per mailbox, in the style of lobster-mail duty status --all. looked
    is what status_rows filled: the sessions alive in the folder of each project it looked at."""
    wide = max((len(r["mailbox"]) for r in rows), default=0)
    states = max((len(r["state"]) for r in rows), default=0)
    kinds = max([8] + [len(r["kind"] or "-") for r in rows])     # 8, as ever, unless a conductor is listed
    lines = []
    for r in rows:
        duty = r["duty"]
        who = "nobody on duty" if duty is None else (
            f"on duty {duty.get('holder')}, last beat {duty.get('last_beat')} ({duty.get('minutes')} minutes ago)")
        line = (f"{r['mailbox'].ljust(wide)}  {r['state'].ljust(states)}  {(r['kind'] or '-').ljust(kinds)}  {who}"
                f"  new {r['new']}  open {r['open']}  pace {r['pace']}")
        if r.get("account"):
            line += f"  on {claude_accounts.called(r['account'])}"
        if r.get("live_unread") and r["live"] is None:
            line += "  whether a session of its is alive is not known"
        if looked is not None and r["mailbox"] in looked:
            line += "  " + live.text(r["live"], r["live_note"], looked[r["mailbox"]])
        if live.app_record(r).get("titled") is False:
            line += f'  its session: the newest in its folder, since none there is titled "{title_begins(r["mailbox"])}..."'
        newer = live.app_record(r).get("newer")
        if newer:
            line += f"  a newer session in its folder has another title (last active {newer['last_activity']})"
        found = r.get("context")
        if found and "startup" in found:
            things = startups.largest((found.get("start") or {}).get("read"))
            line += ("  tokens: " + tokenbudget.facts(found) + (f"  read at its start, in bytes: {things}" if things else "")
                     + "".join("  " + mark for mark in tokenbudget.marks(found, found["budget"]) + growth.marks(found.get("growing"))))
        said = r["reported"]
        if said:
            line += "  reporting " + json.dumps(str(said.get("status", "")), ensure_ascii=False)
            if said.get("until"):
                line += f" until {said['until']}" + (" (overdue)" if overdue(said["until"], now) else "")
        if r["refused"]:
            line += f"  cannot start: {r['refused']}"
        lines.append(line + "\n")
    return "".join(lines)


def send(s, env, to, subject, body, err, urgent=True):
    """Send as bernstein, marked urgent, so that a mail watch that gathers mail hands it over at once (Settled 260). lobster-mail's exit 7 means delivered without bernstein's sent copy: it counts
    as sent, is said on standard error, and is never sent again."""
    done = run([s["LOBSTER_MAIL"], "send", "--as", "bernstein", "--to", to, "--subject", subject,
                *(["--urgent"] if urgent else []), "--root", s["MAIL_ROOT"], "-"], env, f"lobster-mail send to {to}", stdin=body, also_fine=(DELIVERED,))
    if isinstance(done, tuple):
        kind = subject.split(":")[0]
        err.write(f"conduct: the {kind} message reached {to}, but bernstein's own copy of it could not be kept "
                  f"(lobster-mail exit {DELIVERED}); it was not sent again\n  {done[1]}\n")


THERE = "Named in FOLDERS in its lobster.conf, and there on the Mac with nothing to connect"
UNSENT = "nothing was sent or opened"


def mail_hook(project, s, env, today):
    """What conduct start is to do about the lobster-mail start hook of a non-code project or a feeler whose
    session is a Claude Code one: (what it found, the text to write or None, where the file there now would
    be kept or None, the permissions.allow lines that go in beside the project's own). Found: "right" (left alone), "missing" (the template's is written), "without" (the template's hooks go in
    beside what the file holds) or "wrong" (no hook can be put in it: it is kept and the template's file written). Stops when the file is not a plain
    file, or the template cannot give the hook."""
    path = os.path.join(project.folder, hook.REL)
    unread = f"a Claude Code session there would not read its mail when it starts: {UNSENT}"
    try:
        found = hook.state(project.folder, s["MAIL_ROOT"])
    except hook.NotAFile as what:
        raise Stop(3, f"{path} is a {what}, not a file: it is left alone, and {unread}")
    except OSError as why:
        raise Stop(3, f"{path} cannot be read ({why.strerror}): check its permissions; {unread}")
    if found == "right":
        return found, None, None, []
    try:
        text = global_files_of(project, s, env["HOME"], today, only=[hook.REL]).get(hook.REL)
    except globalfiles.ProjectUnreadable as why:
        raise Stop(3, str(why))
    except (TemplateRefused, OSError) as why:
        raise Stop(4, f"the template cannot be read: {why}")
    lacks, half = None, project.kind      # non-code or feeler: the template's folder the hook comes from
    if text is None:
        lacks = f"the template has no {half}/{hook.REL} to put in {project.folder}"
    elif not hook.right(text, s["MAIL_ROOT"]):
        lacks = f"the template's {half}/{hook.REL} has no lobster-mail start hook for {s['MAIL_ROOT']}"
    if lacks:
        raise Stop(4, f"{lacks}, so a Claude Code session in {project.folder} would not read its mail when it "
                      f"starts: {UNSENT}")
    if found == "missing":
        return found, text, None, []
    kept = hook.kept_place(project.folder, f"{today:%Y-%m-%d-%H%M}")
    try:
        with open(path, encoding="utf-8") as f:
            own = f.read()
        put_in = hook.with_mail(own, text)
    except UnicodeDecodeError:
        put_in = None
    return (found, text, kept, []) if put_in is None else ("without", put_in, kept, hook.allow_added(own, put_in))


def template_settings(project, s, env, today):
    """The template's .claude/settings.json for this project's half, filled in, or None when it has none. Stops when
    the project's ticket settings or the template cannot be read."""
    try:
        return global_files_of(project, s, env["HOME"], today, only=[hook.REL]).get(hook.REL)
    except globalfiles.ProjectUnreadable as why:
        raise Stop(3, str(why))
    except (TemplateRefused, OSError) as why:
        raise Stop(4, f"the template cannot be read: {why}")


def script_guard(project, s, env, today, hook_found):
    """What conduct start is to do about lobster-tools' script guard in the .claude/settings.json of a tools
    project or a ganglion on the Mac (PLAN.md, "The script guard in every project on the Mac", Settled 178, 179):
    (what it found,
    the text to write or None, where the file there now would be kept or None). Found: "right" (left alone),
    "by-hook" (the mail hook's step brings the guard: the template's whole file, or all its hooks), "none" (the
    template has no guard), "absent" or "older" (the guard is put in, the old file kept), or "missing" (there is no
    file: the template's is written). Stops when the file is a folder, a link, or not one the guard can be put in."""
    if hook_found != "right":
        return "by-hook", None, None
    path = os.path.join(project.folder, hook.REL)
    template_text = template_settings(project, s, env, today)
    try:
        if template_text is None or hook.guard_of(template_text) is None:
            return "none", None, None
    except hook.NotSettings:
        return "none", None, None
    if os.path.islink(path) or (os.path.lexists(path) and not os.path.isfile(path)):
        what = "link" if os.path.islink(path) else "folder"
        raise Stop(3, f"{path} is a {what}, not a file: it is left alone, and the script guard cannot be put in it: "
                      f"{UNSENT}")
    if not os.path.lexists(path):
        return "missing", template_text, None
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError as why:
        raise Stop(3, f"{path} cannot be read ({why.strerror}): check its permissions; {UNSENT}")
    try:
        found = hook.guard_state(text, template_text)
    except hook.NotSettings as why:
        raise Stop(3, f"{path} is not a settings file the script guard can be put in ({why}): it is left alone; "
                      f"correct it or move it away, then start again: {UNSENT}")
    if found == "right":
        return found, None, None
    return found, hook.with_guard(text, template_text), hook.kept_place(project.folder, f"{today:%Y-%m-%d-%H%M}",
                                                                      "guard")


def compaction_hook(project, s, env, today, hook_found, guard_found, guard_text):
    """What conduct start is to do about lobster-tools' compaction hook in the .claude/settings.json of a project on
    the Mac (PLAN.md, "The compaction hook in every project on the Mac", Settled 188), after the mail hook and the
    guard, on the file as they leave it: (what it found, the text to write or None, where the file there then would
    be kept or None). Found: "right" (left alone), "by-hook" or "by-guard" (an earlier step writes the template's
    whole file, which brings it), "none" (the template has none), "absent" or "older" (it is put in, the file kept),
    or "missing" (there is no file: the template's is written). Stops when the file is a folder, a link, or not one
    the hook can be put in."""
    if hook_found != "right":
        return "by-hook", None, None
    if guard_found == "missing":
        return "by-guard", None, None
    path = os.path.join(project.folder, hook.REL)
    template_text = template_settings(project, s, env, today)
    try:
        if template_text is None or hook.compact_of(template_text) is None:
            return "none", None, None
    except hook.NotSettings:
        return "none", None, None
    if os.path.islink(path) or (os.path.lexists(path) and not os.path.isfile(path)):
        what = "link" if os.path.islink(path) else "folder"
        raise Stop(3, f"{path} is a {what}, not a file: it is left alone, and the compaction hook cannot be put in "
                      f"it: {UNSENT}")
    text = guard_text
    if text is None:
        if not os.path.lexists(path):
            return "missing", template_text, None
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                text = f.read()
        except OSError as why:
            raise Stop(3, f"{path} cannot be read ({why.strerror}): check its permissions; {UNSENT}")
    try:
        found = hook.compact_state(text, template_text)
    except hook.NotSettings as why:
        raise Stop(3, f"{path} is not a settings file the compaction hook can be put in ({why}): it is left alone; "
                      f"correct it or move it away, then start again: {UNSENT}")
    if found == "right":
        return found, None, None
    return found, hook.with_compact(text, template_text), hook.kept_place(project.folder, f"{today:%Y-%m-%d-%H%M}",
                                                                          "compact")


def folder_free(project, s, env, undone, allowed=(), out=None):
    """Stop if a session is alive in this project's folder, on duty or not, on whatever Claude account; undone is what was not done ("opened" or
    "started"). allowed: the ids of sessions that may be (conduct restart's own, which have handed over). out: where each timed run passed over is said,
    and an account that could not be looked at. Returns why the listing of the project's own account could not be read in LISTING_TRIES looks, or None:
    then it is known that none other is."""
    for _ in range(LISTING_TRIES):
        sight = Sight(s, env, claude_accounts.folders(s, env["HOME"]))
        every, why = sight.of(project.folder, claude_accounts.of_run(s))
        if why is None:
            break
    refuse_elsewhere(project.name, project.folder, s, env, f"nothing was sent or {undone}", out, sight)
    there = [session for session in every if session["id"] not in allowed]
    if there:
        one = len(there) == 1
        raise Stop(3, f"{sessions_alive(there)}: {'a second one' if one else 'another'} is never started there. Speak to "
                      f"{'that session, or stop it' if one else 'them, or stop them'}, first; nothing was sent or {undone}")
    for session in live.there(sight.found, project.folder) if out else ():
        if session["id"] in sight.timed:
            out.write(f"Passed over in its folder: {live.shown(session)}: a run that one of the app's scheduled tasks started, not a session of "
                      f"{project.name}'s.\n")
    return why


class OnAnotherAccount(Stop):
    """A session of the project is, or may be, alive on another Claude account than its own. why: that alone, without how things are left."""

    def __init__(self, code, why, undone):
        super().__init__(code, f"{why}; {undone}")
        self.why = why


def refuse_elsewhere(name, folder, s, env, undone, out=None, sight=None):
    """Stop where a session of a project is alive on another Claude account than its own, which conduct could neither see nor end afterwards; and where
    that cannot be told of an account on which it may have worked before, since one may be at work there: it is looked at LISTING_TRIES times before that
    is said. Of any other account that cannot be looked at it is only said, on out: one account's trouble holds back no project that never was there.
    undone: how things are left. Returns what was seen."""
    for _ in range(LISTING_TRIES):
        other = otheraccounts.Elsewhere(name, folder, s, env, sight)
        sight = None
        doubt = [(account, why, other.worked_on(account)) for account, why in other.unread]
        if other.alive or not any(rests for _account, _why, rests in doubt):
            break
    if other.alive:
        raise OnAnotherAccount(3, f"{other.said()}. conduct works on the project's own account alone, so end {other.it()} first, then run this again "
                                  f"(conduct stop {name} asks {other.it()} by mail to hand over; once that is done, {other.ending()})", undone)
    for account, why, rests in doubt:
        if rests:
            way_out = ", or take the account out of ACCOUNTS if nobody is to work there any more" if account else ""
            raise OnAnotherAccount(4, f"whether a session of {claude_accounts.called(account)} is alive in the folder of {name} is not known ({why}), and "
                                      f"{name} may have worked on that account before ({rests}): put that right first{way_out}", undone)
        if out:
            out.write(not_looked_at(account, why, rests))
    return other


def not_looked_at(account, why, rests=""):
    """What is said of an account that could not be looked at; rests: what Elsewhere.worked_on says of it."""
    return (f"Not looked at: whether a session of {claude_accounts.called(account)} is alive in its folder ({why})."
            + (" Whether the project ever worked there is not known either." if rests is None else "") + "\n")


def gone_since_handover(a, project, s, env, today, out, sleep):
    """conduct start, nobody on duty (Settled 208): where a session is still alive in the folder and the project's own
    handover is under START_WAIT old, wait up to RESTART_GONE_WAIT for it to go; folder_free then refuses as ever if it has
    not. The dry run only says so, and gives the ids folder_free is to let by so that it goes on."""
    just = just_handed_over(s, env, a.project, today)
    if just is None:
        return set()
    found, _ = own_sessions(s, env)
    there = live.there(found, project.folder) if found is not None else []
    if not there:
        return set()
    limit = int(s["RESTART_GONE_WAIT"])
    said = f"A session is alive in its folder and {a.project} handed over at {just:%H:%M}Z: "
    if a.dry_run:
        out.write(said + f"would wait up to {limit} seconds for it to go, and refuse if it had not.\n")
        return {x["id"] for x in there}
    out.write(said + f"waiting up to {limit} seconds for it to go.\n")
    how, waited = wait_to_go(s, env, project.folder, None, limit, sleep)
    if how == "gone":
        out.write(f"It has gone, after {waited} seconds.\n")
    return set()


def background_ready(project, s, env, out):
    """Stop unless a session can be started in the background in this project's folder: the listing read, nobody alive
    there (with a duty or without), and claude signed in. It only reads."""
    why = folder_free(project, s, env, "started", out=out)
    if why:
        raise Stop(4, f"the listing of live sessions could not be read ({why}), so whether a session is alive in its "
                      "folder is not known: nothing was sent or started")
    why = background.not_signed_in(s["CLAUDE"], env)
    if why:
        raise Stop(4, f"{why}; nothing was sent or started")


UNISOLATED = ("This background session {} its folder directly (worktree isolation off): do not open another session there "
              "while it runs, for nothing then keeps the two from editing the same files.\n")
NOT_STARTED = 6     # the Start message was sent, and claude --bg then failed
NOT_ENDED = 7       # a background session was to be ended, and was not
END_WAIT = 120      # seconds stop waits for the handover of a background session when it is given no --wait
NOT_RUNG = 6        # the message was sent (or could not be), and its session was not rung as it should have been
ANOTHER_MODEL = 10   # a background session was started, and runs on another model than was asked for


def model_asked(project, s):
    """(the model to ask for by a flag: the full id that MODEL_IDS has for the word of the project's lobster.conf, or what stands there, as it is; what is
    said of that, after "Asked" or "Would ask")."""
    word = project.model
    ident = model_ids(s["MODEL_IDS"]).get(word)
    if ident:
        return ident, f" for the model {ident} ({word} in MODEL_IDS).\n"
    return word, "" if word not in MODELS else (f" for the model by the word {word}: MODEL_IDS in the settings has no id for it, and claude may take it "
                                                "for an older one than the app does.\n")


def say_model(project, s, env, asked, session, ident, looks, sleep, out):
    """The last line of a background start: which model the session's transcript shows, looked for up to `looks` times more; Stop where it is not the one
    that was asked for."""
    later = "conduct status --json says it, as model in live, once it has replied.\n"
    if session is None:
        out.write(f"Which model it runs on is not known: the listing does not show it. {later}")
        return
    model = background.looked_for(lambda: reply_of(s["APP_TRANSCRIPTS"], session["id"])["model"], sleep, looks)
    if model is None:
        out.write(f"Which model it runs on is not known yet: it has not replied. {later}")
        return
    up = f"the background session of {project.name} is up, but"
    if model == NO_MODEL:
        shows = claude_accounts.typed(env, [s["CLAUDE"], "logs", ident or session["short"] or session["id"]])
        raise Stop(ANOTHER_MODEL, f"{up} claude answered its first line with an error of its own and no model did: it may not know {asked}, which was "
                                  f"asked for. What it shows: {shows}")
    how = difference(model, asked)
    if how:
        raise Stop(ANOTHER_MODEL, f"{up} it runs on {model}, {how} {asked}, which was asked for. It has its Start message and is at work: to end it, "
                                  f"conduct stop {project.name}")
    out.write(f"It runs on {model}{'' if asked in MODELS else ', as asked'}.\n")


def trusted_there(why, folder, s, env):
    """What follows claude's own "Workspace not trusted. Run `claude` in FOLDER once": on another account than the first, the line that does it there."""
    lead = claude_accounts.lead(env)
    if not lead or "not trusted" not in why:
        return ""
    account = claude_accounts.of_run(s)
    return (f"\n  Typed as it stands, that trusts the folder on the first Claude account. For {claude_accounts.called(account) if account else 'the account of this start'}, "
            f"from Terminal:\n    cd {shlex.quote(folder)} && {lead}{s['CLAUDE']}")


def start_in_background(project, s, env, bg, model, mode, out, pause, now):
    """Start the session with `claude --bg` in its folder, once its Start message is sent, and say what can be seen of it:
    its id, whether the listing shows it there, its link, and the two commands that go with the id. Gives what says which model it runs on, for the
    last line; all of it is waited for no longer than the looks at the listing and for the link take at most."""
    asked, of_the_model = model
    looks = [background.LISTED_LOOKS + background.LINK_LOOKS]

    def sleep(seconds):
        pause(seconds)
        looks[0] -= 1
    said, why, surely = background.begin(bg, project.folder, env)
    if said is None:
        why = f"{why}{trusted_there(why, project.folder, s, env)}\n  It was asked for the model {asked}." if surely else why
        known = "no session was started" if surely else "whether a session was started is not known"
        first = "Put that right, then" if surely else "Look with conduct status, and if there is none"
        raise Stop(NOT_STARTED, f"the Start message was sent to {project.name} and waits in its mailbox, but {known}: "
                                f"{why}\nWhat was brought up to date above stays so. {first}: conduct start "
                                f"{project.name} --background --again")
    ident = background.started_id(said)
    if ident is None:
        shown = json.dumps(background.plain(said).strip()[:200], ensure_ascii=False)
        out.write(f"Started a background session for {project.name}, but no id was in what claude printed ({shown}): "
                  f"{claude_accounts.lead(env)}claude agents lists it.\n")
    else:
        account = claude_accounts.of_run(s)
        out.write(f"Started a background session for {project.name}, {ident}, in {project.folder}"
                  f"{f', on {claude_accounts.called(account)}' if account else ''}: {asked} at {project.effort}, permission mode {mode}.\n")
    out.write(of_the_model and f"Asked{of_the_model}")

    def listed():
        return live.there(own_sessions(s, env)[0] or {}, project.folder)

    there = background.looked_for(listed, sleep, background.LISTED_LOOKS)
    if there:
        out.write("The listing shows it alive in its folder ({}).\n".format("; ".join(live.shown(one) for one in there)))
    else:
        out.write("The listing did not show a session alive in its folder within "
                  f"{background.WAIT * background.LISTED_LOOKS} seconds: look with conduct status.\n")

    def which_model():
        say_model(project, s, env, asked, there[-1] if there else None, ident, looks[0], sleep, out)
    if ident is None:
        return which_model
    link = background.looked_for(lambda: background.link(s["CLAUDE"], ident, env), sleep, background.LINK_LOOKS)
    if link:
        out.write(f"Open it on any device: {link}\n")
        why = background.keep(s["BACKGROUND_LINKS"], ident, link, project.name, now)
        out.write(f"Its link is kept for conduct status in {s['BACKGROUND_LINKS']}.\n" if why is None
                  else f"Its link could not be kept for conduct status: {why}\n")
    else:
        out.write("Its claude.ai/code link was not in claude logs after "
                  f"{background.WAIT * background.LINK_LOOKS} seconds: look again with the line below, or find the "
                  f"session by its name {claude_accounts.where(account, [{'kind': 'background'}]) if account else 'in the Claude app'}.\n")
    out.write(f"To see what it shows:\n  {claude_accounts.typed(env, [s['CLAUDE'], 'logs', ident])}\n"
              f"To end it:\n  {claude_accounts.typed(env, [s['CLAUDE'], 'stop', ident])}\n")
    return which_model


def own_work(session, name, s, env):
    """What a live session runs of its own, for beside.refusal: {"jobs", "watching", "helpers"}, or None where it cannot be told, as where the process
    listing does not show the session itself, or nothing explains why claude lists it as busy. A helper agent counts until its transcript has come to its
    end: one that is only silent wakes the session all the same."""
    processes, _why = serverwaits.read(s["PS"], env)
    if processes is None or session["pid"] not in serverwaits.table(processes):
        return None
    helpers = working.helpers_unfinished(s["APP_TRANSCRIPTS"], session["id"])
    if unexplained(session, processes, helpers):
        return None
    return {"jobs": ownjobs.of(processes, session["pid"])["count"], "watching": watches.own(processes, name, [session["pid"]]), "helpers": helpers}


def unexplained(session, processes, helpers):
    """Whether claude lists a session as busy whose turn is over, and neither a helper agent nor any command of its own is found that would explain it: it
    then runs something that we do not see."""
    return session.get("listed") == "busy" and not helpers and not ownjobs.any_shell(processes, session["pid"])


def card_of(session, s):
    """The tool the card a session waits at asks for, or None where it waits at none or that is not known."""
    return stuck.asked_of(stuck.reply_end(s["APP_TRANSCRIPTS"], session["id"]))["tool"] if session["status"] == "waiting" else None


class LeftUnopened(Stop):
    """The end of a restart that says itself how the project is left."""


def left_unopened(name, why, once, lines, code=5, after=""):
    """The end of a restart that opens nothing though the project has handed over. why: what is known of its old session; once: what is to be
    waited for first, or None where that session cannot be seen; lines: the restart to run then, and the plain start for where it cannot tell
    either; after: what a stop that failed said."""
    otherwise = "" if once else f"; where that cannot tell either, look in the app, and start it with {lines[1]}, which does not tell its session to carry on"
    return LeftUnopened(code, f"{after}it has handed over and nothing was opened: {why}. No Start was sent, and nobody is on duty for {name} until the next "
                              f"one is opened: {f'{once}, ' if once else ''}run {lines[0]}{otherwise}")


def refused_after_handover(stopped, project, old, lines, s, env, sleep):
    """The end of a restart whose start was refused once the project had handed over. Another session may have been opened there meanwhile, which may be why:
    then nobody is said to be missing, and no line is given that would stop that one. old: the ids of the sessions that have handed over."""
    name = project.name
    found, unread = read_live(s, env) if project.session == "code" else ({}, None)
    entry = duty_now(name, s, env, sleep)
    if entry is not None and fresh(entry) or [x for x in live.there(found or {}, project.folder) if x["id"] not in old]:
        return Stop(stopped.code, f"{stopped.message}\nconduct: {name} has handed over, and another session has been opened there meanwhile: nothing was started, "
                                  "and that one goes on")
    if unread or entry is None:
        return Stop(stopped.code, f"{stopped.message}\nconduct: {name} has handed over and nothing was started; whether another session has been opened there "
                                  "meanwhile is not known: look with conduct status first")
    return left_unopened(name, stopped.message, "once that is put right", lines, stopped.code)


def left_to_tool(s, name, sent, now):
    """Whether the newest Start that waits for a project, sent at this time, was left to the app's start_session (--no-form) so lately that its
    session may still be beginning: nobody is then given its form (Request 149)."""
    return sent is not None and now - sent < START_WAIT and noform.left(s["STARTS"], name, sent)


def after_handover(name, s, env, now):
    """(when the newest handover waiting in a project's mailbox was sent, in words; when the newest Start from bernstein waiting there was, as the
    message says it, or None where that one is older than the handover). A Start whose place cannot be told counts."""
    text = run([s["LOBSTER_MAIL"], "check", "--as", name, "--json", "--root", s["MAIL_ROOT"]], env, f"lobster-mail check for {name}")
    try:
        listed = json.loads(text)
        handed, _ = succession.handover(listed, name, None)
        since = succession.when(handed["date"]) if handed else None
        starts = [m["date"] for m in listed if m["from"] == "bernstein" and m["subject"] == f"Start: {name}"]
        later = [at for at in starts if since is None or succession.when(at) is None or succession.when(at) >= since]
        return (succession.said(handed["date"], now) if handed else "a time that is not known",
                later[-1] if later else None)
    except (ValueError, KeyError, TypeError, AttributeError):
        raise Stop(4, f"lobster-mail check --json did not print the expected JSON for {name}: {beside.UNDONE}")


def as_it_began(session, s):
    """A listed session, with the time its transcript began where that is before the start of its process: the app starts a session it has put to sleep
    again when it is opened, so that an old one may have a new process."""
    seen = stat_of(s["APP_TRANSCRIPTS"], session["id"])
    began, listed = succession.when(seen and startups.began(seen["path"])), succession.started_at(session)
    return {**session, "started": f"{began:{succession.STAMP}}"} if began and listed and began < listed else session


def judged_by_mail(name, s, env, judge):
    """What judge(the project's new mail) gives; Stop where that mail cannot be read."""
    text = run([s["LOBSTER_MAIL"], "check", "--as", name, "--json", "--root", s["MAIL_ROOT"]], env, f"lobster-mail check for {name}")
    try:
        return judge(json.loads(text))
    except (ValueError, KeyError, TypeError, AttributeError):
        raise Stop(4, f"lobster-mail check --json did not print the expected JSON for {name}")


def as_it_counts(name, entry, there, s, env, unread=None):
    """The entry of a project in the duty listing, as it counts for the sessions alive in its folder (`there`; None where they are not known). The listing
    says only that nobody is on duty and that a handover waits, not whose it is: where a session there is known to have been opened since, that one has
    handed nothing over, and the entry is given as that of a project whose handover does not wait, with the id of that one as `earlier`. Where that cannot
    be told, the entry stands, with `unsure`: why. unread: why the listing of live sessions could not be read, or None."""
    if handed_over(entry) and there is None and unread:
        return {**entry, "unsure": unread}
    if not there or not handed_over(entry):
        return entry

    def earlier(mail):
        since = any(beside.opened_since(as_it_began(session, s), mail, name) for session in there)
        return succession.handover(mail, name, None)[0]["id"] if since else None
    try:
        found = judged_by_mail(name, s, env, earlier)
    except Stop as stopped:
        return {**entry, "unsure": first_line(stopped)}
    return {**entry, "handover_waiting": False, "earlier": found} if found else entry


def handed_over_since(name, entry, earlier, s, env):
    """Whether a project has handed over by a newer handover than the one with the id `earlier`, which is no answer; Stop where its mail cannot be read.
    Who is alive is not asked: a session that is gone may have left none."""
    if not handed_over(entry):
        return False
    newest = judged_by_mail(name, s, env, lambda mail: succession.handover(mail, name, None)[0])
    return newest is not None and newest["id"] != earlier


def quiet_beside(project, there, waited, lines, s, env, now):
    """What the Start says of the old sessions of a restart that are still there when its wait has run out (Settled 264). Stops where one of them is
    still at work, or may be: nothing is opened beside it. lines: as left_unopened takes them."""
    name = project.name
    for old in there:
        began = as_it_began(old, s)
        why = judged_by_mail(name, s, env, lambda mail, began=began: beside.not_over(began, mail, name))
        if why:
            raise left_unopened(name, f"the session in its folder, {beside.named(old)}, is not known to be the one that did so ({why})",
                                "once that one has handed over too", lines)
        why = beside.at_work(old, own_work(old, name, s, env), card_of(old, s))
        if why:
            raise left_unopened(name, f"its old session, {beside.named(old)}, is still at work after {waited} seconds ({why})",
                           "once the old one has finished", lines)
    at, _ = after_handover(name, s, env, now)
    return "".join(beside.message(old, at) for old in there)


def old_beside(project, entry, s, env, now):
    """conduct start --beside (Request 139): (the old session beside which the next may be opened, when it handed over, in words), or
    (None, None) where none is alive. Stops, with nothing sent or opened, where it is not safe."""
    name = project.name
    if project.session != "code":
        raise Stop(3, f"{name} runs in Claude Cowork, whose sessions cannot be seen from the Mac: --beside is not for it; {beside.UNDONE}")
    found, why = read_live(s, env)
    if found is None:
        raise Stop(3, f"the listing of live sessions could not be read ({why}), so what is alive in {name}'s folder is not known; "
                      f"{beside.UNDONE}")
    there = live.there(found, project.folder)
    if not there:
        return None, None
    if len(there) > 1:
        raise Stop(3, f"{sessions_alive(there)}: --beside is for one old session alone; {beside.UNDONE}")
    (old,) = there
    if entry.get("duty") is not None:
        raise Stop(3, f"{sessions_alive(there)}, and its duty is still held (last beat {entry['duty'].get('last_beat')}): it has not "
                      f"handed over; {beside.UNDONE}")

    def judge(mail):
        why = beside.refusal(old, mail, name, own_work(old, name, s, env), card_of(old, s))
        return why, None if why else beside.handed_over_at(old, mail, name, now)
    why, at = judged_by_mail(name, s, env, judge)
    if why is None:
        return old, at
    raise Stop(3, f"{sessions_alive(there)}, and the next one is not opened beside it: {why}; {beside.UNDONE}")


@contextlib.contextmanager
def one_start(a, s):
    """Hold the lock of the project conduct start or restart is about, from its first look until its form is opened or its session listed: between
    the look at who is alive and the opening there may be minutes, and two runs that both looked would both open one. A second run is refused at
    once. A dry run writes nothing, so it takes no lock. The system lets a lock go when its process ends, so conduct cancel needs none."""
    if a.dry_run:
        yield
        return
    with start_lock(a.project, s, UNSENT):
        yield


@contextlib.contextmanager
def start_lock(name, s, undone):
    """Hold that lock, for whatever else must not run beside a start (rename-lobster and promote-lobster move the project); undone says what was not done."""
    if not PROJECT_NAME.fullmatch(name or ""):          # any other name is refused by what follows, and never makes a file
        yield
        return
    with contextlib.ExitStack() as held:
        try:
            got = held.enter_context(keeping.locked(os.path.join(s["STARTS"], name), wait=0))
        except OSError as why:
            raise Stop(4, f"whether another conduct is starting {name} cannot be told ({s['STARTS']}: {why.strerror}): {undone}")
        if not got:
            raise Stop(3, f"another conduct is starting or restarting {name} at this moment, or another command is moving it: {undone}. Run this again once "
                          "that one has ended (conduct status shows what is alive)")
        yield


def start(a, s, env, today, out, err, sleep):
    """conduct start. True where the opening is left to the app's start_session (--no-form): no form was opened."""
    if a.no_form and a.background:
        raise Stop(2, "--no-form is not for --background, which opens no form")
    looked = getattr(a, "looked", False)        # conduct restart gives it where it goes on without a listing of its own (ONLY_LATER)
    for flag, given in (("--background", a.background), ("--beside", getattr(a, "beside", False))):
        if getattr(a, "looked", False) and given:
            raise Stop(2, f"--looked is not for {flag}, which starts nothing where it cannot see who is there")
    if a.facts_to and facts.refusal(a.facts_to):
        raise Stop(2, facts.refusal(a.facts_to))
    if a.name is not None and name_refusal(a.name):
        raise Stop(2, f"{name_refusal(a.name)}: give --name one line of at most {NAME_LIMIT} characters")
    if a.permission_mode is not None:
        if not a.background:
            raise Stop(2, "--permission-mode is only for --background: a session opened in the app has the app's mode")
        try:
            check_mode(a.permission_mode, "--permission-mode")
        except SettingsRefused as why:
            raise Stop(2, str(why))
    if a.isolation is not None:
        if not a.background:
            raise Stop(2, "--isolation is only for --background: it says nothing of a session opened in the app")
        try:
            check_isolation(a.isolation, "--isolation")
        except SettingsRefused as why:
            raise Stop(2, str(why))
    keep = getattr(a, "keep_old", None)
    if keep is not None:
        if not a.beside:
            raise Stop(2, "--keep-old is only with --beside: without it, no session is opened while an old one is there")
        if beside.why_refusal(keep):
            raise Stop(2, beside.why_refusal(keep))
        keep = keep.strip()
    restarting = getattr(a, "restarting", None)      # conduct restart's: the ids of the sessions that have handed over
    brief = getattr(a, "brief_text", None)
    if a.brief is not None:
        try:
            with open(a.brief, encoding="utf-8") as f:
                brief = f.read()
        except OSError:
            raise Stop(2, f"the brief {a.brief} cannot be read")
    try:
        project = find_project(a.project, s["NON_CODE_DIR"], s["CODE_DIR"], env["HOME"])
    except ProjectRefused as why:
        raise Stop(3, str(why))
    boxes = listing(s, env, sleep)
    if a.project not in boxes:
        raise Stop(3, f"there is no mailbox {a.project} in {s['MAIL_ROOT']}")
    if fresh(boxes[a.project]) and not (restarting is not None and a.dry_run):
        d = boxes[a.project]["duty"]
        raise Stop(3, f"a session is already running for {a.project}: {d['holder']} has been on duty since "
                      f"{d['since']}, last beat {d['last_beat']}")
    earlier = None if a.again else waiting_start(s, env, a.project, today)
    if left_to_tool(s, a.project, earlier, today):
        raise Stop(3, f"a Start sent to {a.project} at {earlier:%H:%M}Z was left to start_session (--no-form) and still waits unread in its "
                      "mailbox, so its session may be beginning now: open no form beside it. If no session came of it, run conduct start "
                      f"again after {earlier + START_WAIT:%H:%M}Z, or now with --again")
    if earlier is not None:
        raise Stop(3, f"a Start sent to {a.project} at {earlier:%H:%M}Z is still waiting unread in its mailbox, "
                      "so its session may be opening now: confirm its folder and send its first line. If no "
                      f"session opened, run conduct start again after {earlier + START_WAIT:%H:%M}Z, or now "
                      "with --again")
    if getattr(a, "beside", False) and a.background:
        raise Stop(3, f"--beside is not for a session started in the background; {beside.UNDONE}")
    old, old_at = old_beside(project, boxes[a.project], s, env, today) if getattr(a, "beside", False) else (None, None)
    if a.background and project.session == "cowork":
        raise Stop(3, f"{a.project} runs as a Claude Cowork session, which cannot be started in the background: start it "
                      "without --background")
    name = session_name(a.project, today, a.name)
    try:
        rendered = global_files_of(project, s, env["HOME"], today)
        states = globalfiles.state(rendered, project.folder)
    except globalfiles.ProjectUnreadable as why:
        raise Stop(3, str(why))
    except (TemplateRefused, OSError) as why:
        raise Stop(4, f"the template cannot be read: {why}")
    add = [rel for rel, how in states if how == "missing"]
    behind = [rel for rel, how in states if how == "behind"]
    left = [(rel, LEFT_WHY[how]) for rel, how in states if how in LEFT_WHY]
    link = link_for(project, s["MAIL_ROOT"], os.path.dirname(s["LOBSTER_MAIL"]), name)
    passed, why_form = (noform.to_pass(project, s["APP_SESSIONS"], env.get("CLAUDE_CODE_SESSION_ID"), title_begins(a.project),
                                       tuple(restarting or ()) + ((old["id"],) if old else ())) if a.no_form else (None, None))
    passed = passed and dict(passed, model=model_asked(project, s)[0])
    on_the_mac = project.kind in ("non-code", "feeler") and project.session == "code"
    hook_found, hook_text, hook_kept, allow = mail_hook(project, s, env, today) if on_the_mac else ("right", None, None, [])
    hook_path = os.path.join(project.folder, hook.REL)
    allow_said = f"to permissions.allow in {hook_path}, so that {'it runs' if len(allow) == 1 else 'they run'} unasked: {', '.join(allow)}\n"
    hooks_off = hook.turned_off(project.folder) if project.session == "code" else None
    if hooks_off:
        out.write(f'BEWARE: "disableAllHooks" is true in {os.path.join(project.folder, hooks_off)}, so no hook runs in this project: its session does not '
                  "read its mail as it starts, and nothing guards its commands. That line is left as it is: Squirrel decides whether it goes.\n")
    guarded = project.kind == "code" or (project.kind == "non-code" and on_the_mac)      # never a feeler (Settled 179)
    guard_found, guard_text, guard_kept = (script_guard(project, s, env, today, hook_found) if guarded
                                           else ("right", None, None))
    compacted = project.kind == "code" or on_the_mac          # feelers on the Mac too (Settled 188)
    compact_found, compact_text, compact_kept = (
        compaction_hook(project, s, env, today, hook_found, guard_found, guard_text) if compacted
        else ("right", None, None))
    half = project.kind
    if a.background:
        background_ready(project, s, env, out)
        mode = a.permission_mode or s["BACKGROUND_MODE"]
        isolation = a.isolation or s["BACKGROUND_ISOLATION"]
        model = model_asked(project, s)
        bg = background.command(s["CLAUDE"], name, model[0], project.effort, mode, code_line(project, name), isolation)
    elif project.session == "code":
        allowed = set(restarting or ())
        entry = boxes[a.project]
        if old:
            allowed.add(old["id"])
        elif restarting is None and entry.get("duty") is None and entry.get("handover_waiting"):
            allowed |= gone_since_handover(a, project, s, env, today, out, sleep)
        why = folder_free(project, s, env, "opened", allowed, out)
        if why and not looked:
            raise Stop(4, f"the listing of live sessions could not be read ({why}), so whether a session is alive in its folder is not known: nothing was sent or "
                          f"opened. Run this again; if it says the same, let Squirrel look in the app, and where no session of {a.project} is open there, run conduct start "
                          f"{a.project} with --looked")
        if why:
            out.write(f"The listing of live sessions could not be read ({why}): whether a session is alive in its folder "
                      f"is not known{'; going on, as you have looked (--looked)' if restarting is None else ''}.\n")
    if old:
        out.write(beside.out_line(old, old_at, keep))
    elif keep:
        out.write("No old session is alive in its folder, so the Start message names none.\n")
    old_said = beside.message(old, old_at, keep) if old else beside.message_of_none_alive(keep) if keep else getattr(a, "old_said", "")
    if a.dry_run:
        body = start_message(brief, today, name, can_rename=project.session == "code", old=old_said)
        out.write(f"Would send to {a.project}, as bernstein, subject \"Start: {a.project}\":\n\n{body}\n")
        if add:
            out.write(f"Would add in {project.folder}: {', '.join(add)}\n")
        if behind:
            out.write(f"Would bring up to date in {project.folder}: {', '.join(behind)}\n")
        if (add or behind) and a.facts_to:
            out.write(f"Would write the facts for a notice to {a.facts_to}.\n")
        for rel, why in left:
            out.write(f"Would leave as it is in {project.folder}: {rel} ({why})\n")
        if hook_found == "missing":
            out.write(f"Would put the lobster-mail start hook in {hook_path}, which is not there.\n")
        elif hook_found == "without":
            out.write(f"Would put the template's hooks in {hook_path}, which has no lobster-mail start hook for {s['MAIL_ROOT']}, beside what it holds, "
                      f"keeping the file as it is in {hook_kept}\n" + (f"Would add {allow_said}" if allow else ""))
        elif hook_found == "wrong":
            out.write(f"Would replace {hook_path}, which has no lobster-mail start hook for {s['MAIL_ROOT']}, with "
                      f"the template's, keeping the file as it is in {hook_kept}\n")
        elif on_the_mac:
            out.write(f"{hook_path} has the lobster-mail start hook: it would be left as it is.\n")
        if guard_found == "absent":
            out.write(f"Would add the script guard to {hook_path}, keeping the file as it is in {guard_kept}\n")
        elif guard_found == "older":
            out.write(f"Would bring the script guard in {hook_path} up to date, keeping the file as it is in "
                      f"{guard_kept}\n")
        elif guard_found == "missing":
            out.write(f"Would put the template's .claude/settings.json, with the script guard, in {hook_path}, "
                      "which is not there.\n")
        elif guard_found == "none":
            out.write(f"The template's {half}/{hook.REL} has no script guard: none would be added.\n")
        if compact_found == "absent":
            out.write(f"Would add the compaction hook to {hook_path}, keeping the file as it is in {compact_kept}\n")
        elif compact_found == "older":
            out.write(f"Would bring the compaction hook in {hook_path} up to date, keeping the file as it is in "
                      f"{compact_kept}\n")
        elif compact_found == "missing":
            out.write(f"Would put the template's .claude/settings.json, with the compaction hook, in {hook_path}, "
                      "which is not there.\n")
        elif compact_found == "none":
            out.write(f"The template's {half}/{hook.REL} has no compaction hook: none would be added.\n")
        if a.background:
            out.write(f"Would run, in {project.folder}:\n  {claude_accounts.typed(env, bg)}\n" + (model[1] and f"Would ask{model[1]}"))
            out.write(f"Would keep its link, when it is found, in {s['BACKGROUND_LINKS']}.\n")
            if isolation == "none":
                out.write(UNISOLATED.format("would be able to edit"))
        elif passed:
            out.write("Would open no form (--no-form), and print:\n"
                      + noform.lines(project, name, code_line(project, name), passed, link))
        else:
            if why_form:
                out.write(f"--no-form: the form would be opened all the same: {why_form}.\n")
            out.write(f"Would open:\n  {link}\n" + (form_says(project) if project.session == "code" else ""))
        if on_the_mac and not a.background and not passed:
            out.write("A Claude Code session on the Mac would open, as SESSION=code in its lobster.conf says.\n")
        if project.folders:
            out.write(f"{THERE if on_the_mac else 'Would also connect, from FOLDERS in its lobster.conf'}: "
                      f"{', '.join(project.folders)}\n")
        out.write(f"Would name the session: {name}\n")
        out.write(f"Dry run: nothing was sent or {'started' if a.background else 'opened'}.\n")
        return bool(passed)
    prints.last_look(err)
    updated, kept, added = [], None, []
    if add:
        try:
            added = globalfiles.add_missing(rendered, project.folder)
        except (OSError, replacing.NotReplaced) as why:
            raise Stop(4, f"a global file in {project.folder} could not be written {replacing.words(why)}: "
                          "nothing was sent or opened")
        out.write(f"Added in {project.folder}: {', '.join(added)}\n")
    if behind:
        try:
            updated, kept = globalfiles.bring_up_to_date(rendered, project.folder, f"{today:%Y-%m-%d-%H%M}")
        except (OSError, replacing.NotReplaced) as why:
            raise Stop(4, f"a global file in {project.folder} could not be replaced {replacing.words(why)}: "
                          "nothing was sent or opened")
        out.write(f"Brought up to date in {project.folder}: {', '.join(updated)} (the old copies are in {kept})\n")
    for rel, why in left:
        out.write(f"Left as it is in {project.folder}: {rel} ({why})\n")
    if (added or updated) and a.facts_to:
        block = {"KEPT": kept or "", "FILES": ", ".join(added + updated), "WHEN": facts.when(today)}
        if added:
            block["ADDED"] = ", ".join(added)
        why = facts.unwritten(a.facts_to, a.project, block)
        if why:
            raise Stop(4, f"{why}; nothing was sent or opened")
        out.write(f"The facts for a notice are in {a.facts_to}.\n")
    if hook_found != "right":
        try:
            hook.put(project.folder, hook_text, hook_kept)
        except replacing.NotReplaced as why:
            raise Stop(4, f"the lobster-mail start hook could not be put in {hook_path} {why}: "
                          f"{UNSENT}")
        if hook_found == "without":
            out.write(f"Put the template's hooks in {hook_path}, which had no lobster-mail start hook for {s['MAIL_ROOT']}, beside what it held (the file as "
                      f"it was is in {hook_kept}).\n" + (f"Added {allow_said}" if allow else ""))
        elif hook_kept:
            out.write(f"Replaced {hook_path}, which had no lobster-mail start hook for {s['MAIL_ROOT']}, with the "
                      f"template's (the file as it was is in {hook_kept}).\n")
        else:
            out.write(f"Put the lobster-mail start hook in {hook_path} (there was no such file).\n")
    if guard_text is not None:
        try:
            hook.put(project.folder, guard_text, guard_kept)
        except replacing.NotReplaced as why:
            raise Stop(4, f"the script guard could not be put in {hook_path} {why}: {UNSENT}")
        if guard_found == "absent":
            out.write(f"Added the script guard to {hook_path} (the file as it was is in {guard_kept}).\n")
        elif guard_found == "older":
            out.write(f"Brought the script guard in {hook_path} up to date (the file as it was is in "
                      f"{guard_kept}).\n")
        else:
            out.write(f"Put the template's .claude/settings.json, with the script guard, in {hook_path} (there was "
                      "no such file).\n")
    elif guard_found == "none":
        out.write(f"The template's {half}/{hook.REL} has no script guard: none was added.\n")
    if compact_text is not None:
        try:
            hook.put(project.folder, compact_text, compact_kept)
        except replacing.NotReplaced as why:
            raise Stop(4, f"the compaction hook could not be put in {hook_path} {why}: {UNSENT}")
        if compact_found == "absent":
            out.write(f"Added the compaction hook to {hook_path} (the file as it was is in {compact_kept}).\n")
        elif compact_found == "older":
            out.write(f"Brought the compaction hook in {hook_path} up to date (the file as it was is in "
                      f"{compact_kept}).\n")
        else:
            out.write(f"Put the template's .claude/settings.json, with the compaction hook, in {hook_path} (there was "
                      "no such file).\n")
    elif compact_found == "none":
        out.write(f"The template's {half}/{hook.REL} has no compaction hook: none was added.\n")

    def said_of(found, text, kept_at):
        if text is None:
            return None
        if kept_at is None:
            return "put", None
        return ("added" if found == "absent" else "updated"), os.path.relpath(kept_at, project.folder)

    said = False if hook_found == "right" else hook_kept and os.path.relpath(hook_kept, project.folder)
    body = start_message(brief, today, name, updated, kept, can_rename=project.session == "code", hook_kept=said, hooks_in=hook_found == "without",
                         added=added, left=left, old=old_said, allowed=allow, hooks_off=hooks_off,
                         guard=said_of(guard_found, guard_text, guard_kept),
                         compact=said_of(compact_found, compact_text, compact_kept))
    try:
        if passed:
            noform.note(s["STARTS"], a.project, today)
        else:
            noform.forget(s["STARTS"], a.project)
    except OSError as why:
        raise Stop(4, f"that this Start {'is left to start_session' if passed else 'has a form of its own'} could not be noted in {s['STARTS']} "
                      f"({why.strerror}): {UNSENT}")
    if a.pace:
        pace(s, env, a.project, a.pace)
    a.start_sent = None                 # until lobster-mail has said so, whether it arrived is not known: conduct restart asks
    send(s, env, a.project, f"Start: {a.project}", body, err, urgent=False)       # a new session reads its mail first
    a.start_sent = True
    out.write(f"Sent the Start message to {a.project}.\n")
    if why_form:
        out.write(f"--no-form: the form is opened all the same: {why_form}.\n")
    if not a.background and not passed:
        run(["open", link], env, "open")
    if project.folders:
        out.write(f"{THERE if on_the_mac else 'Also connected, from FOLDERS in its lobster.conf'}: "
                  f"{', '.join(project.folders)}\n")
    out.write(f"The session is to be named: {name}\n")
    if a.background:
        which_model = start_in_background(project, s, env, bg, model, mode, out, sleep, today)
        if isolation == "none":
            out.write(UNISOLATED.format("may edit"))
        which_model()
    elif passed:
        out.write("No form was opened (--no-form).\n" + noform.lines(project, name, code_line(project, name), passed, link))
        if restarting is None:
            out.write(noform.NOT_STARTED)
    elif project.session == "cowork":
        out.write(f"Opened a Claude session for {a.project}: confirm its folders, then send its first line.\n")
    else:
        out.write(f"Opened a Claude Code session for {a.project}: confirm its folder, then send its first line.\n")
        out.write(f"Ask a bernstein session in the desktop app to set its model and effort to "
                  f"{project.model}, {project.effort}.\n")
    return bool(passed)


def own(mailbox, s):
    """Whether a mailbox is one that --all passes over: bernstein's, or any conductor's. A conductor is the
    session that runs conduct, so no message to every session is meant for it. And, but for a verb that works on every Claude
    account in one run, that of a project on another account than this run works on, whose session it cannot see (Request 155),
    or whose account is not known."""
    if mailbox == "bernstein" or conductor_folder(mailbox, s["CODE_DIR"]) is not None or perhaps_a_conductor(mailbox, s):
        return True
    return not s.get("EVERY_ACCOUNT") and account_of(mailbox, s) != (claude_accounts.of_run(s), None)


def perhaps_a_conductor(name, s):
    """Whether a folder of this name in the code folder may be a conductor's: its lobster.conf cannot be read, and it has no START-HERE.txt, which every
    other project has."""
    try:
        found = locate(name, s["CODE_DIR"], tools_folders_in)
        if found:
            read_conf_file(os.path.join(found[0], "lobster.conf"))
    except (ProjectRefused, FileNotFoundError):
        return False
    except (UnicodeDecodeError, OSError):
        return not os.path.isfile(os.path.join(found[0], "START-HERE.txt"))
    return False


def is_project(name, s):
    """Whether there is a project of this name; one in two places is there too."""
    try:
        return find_folder(name, s["NON_CODE_DIR"], s["CODE_DIR"]) is not None
    except ProjectRefused:
        return True


def account_of(name, s):
    """(the Claude account a project's lobster.conf names, or "" for the first, None), or (None, why that is not known). A mailbox with no project is
    on the first; so is every project where the settings name no further account, whatever its file is like."""
    conf = None
    try:
        found = find_folder(name, s["NON_CODE_DIR"], s["CODE_DIR"])
        if not found:
            return "", None
        conf = os.path.join(found[0], "lobster.conf")
        return read_conf_file(conf).get("ACCOUNT", ""), None
    except FileNotFoundError:
        return "", None
    except ProjectRefused as why:
        unread = str(why)
    except UnicodeDecodeError:
        unread = f"{conf} is not plain UTF-8 text"
    except OSError as why:
        unread = f"{conf} cannot be read ({why.strerror})"
    return (None, unread) if s["ACCOUNTS"] else ("", None)


ON_ITS_ACCOUNT = ("start", "stop", "restart", "finish", "reset", "dormant", "wake", "dream", "cancel", "ring")     # each acts on a project's session
REFUSE_ELSEWHERE = ("start", "restart", "reset")            # those that look at every account themselves, and refuse
FOR_ALL = ("stop", "dormant", "wake", "dream", "ring")      # those that take --all, and then work on every account in one run, as conduct rods does


class Accounts:
    """The settings and the environment that a run works on each project with: those of the project's own Claude account for a verb that works on every
    account (EVERY_ACCOUNT in the settings), else the run's own. Where a project's account is not known or not set up its settings have UNSEEN, the
    reason, and nobody is then asked who is alive there."""

    def __init__(self, s, env):
        self.s, self.env, self.made = s, env, {"": (s, env)}
        self.settled = s.get("SETTLED", {})             # each project's account, read once a run: a line changed meanwhile moves no session

    def of(self, name):
        if not self.s.get("EVERY_ACCOUNT"):
            return self.s, self.env
        if name not in self.settled:
            self.settled[name] = account_of(name, self.s)
        account, unread = self.settled[name]
        if unread:
            return {**self.s, "UNSEEN": claude_accounts.not_known("it", unread)}, self.env
        if account not in self.made:
            why = unusable(account, self.s, self.env)[0]
            self.made[account] = (({**self.s, "ACCOUNT": account, "UNSEEN": why}, self.env) if why
                                  else claude_accounts.working_on(self.s, self.env, account))
        return self.made[account]

    def where(self, name, there=()):
        """Where the session of a project is found, by its account (claude_accounts.where)."""
        s = self.of(name)[0]
        account = claude_accounts.of_run(s)
        return claude_accounts.where(None if s.get("UNSEEN") and not account else account, there)


def unusable(account, s, env):
    """(why nothing can be asked of a further account: the settings do not name it, or its folder is not set up; else None, whether that is known for
    certain)."""
    why = claude_accounts.unknown(account, s, env["HOME"], conf_path(env))
    return (why, True) if why else not_set_up(claude_accounts.folders(s, env["HOME"])[account])


def accounts_in_use(names, s, home):
    """The further Claude accounts that the projects of these names are on, by their lobster.conf, and every other that ACCOUNTS names and somebody has
    signed in to: a session may have been started there by hand, for a project that has no line."""
    set_up = {name for name, folder in claude_accounts.folders(s, home).items() if not not_set_up(folder)[1]}
    return set_up | {account for account, _unread in (account_of(name, s) for name in names) if account}


def say_unseen(verb, sight, err):
    """What a look could not see of a further account, a line for each."""
    for name, why in sight.unseen():
        err.write(f"conduct {verb}: the listing of live sessions on {claude_accounts.called(name)} could not be read ({why}): nothing is said of which "
                  "of its sessions are alive.\n")


def on_its_account(a, s, env, out):
    """(the settings, the environment) that a verb goes on with. For one that acts on the session of a project named they are those of the project's own
    Claude account, so that every claude, transcript and session-check of the run is that account's and no verb asks which it is on: this is the one place
    that decides it. Stop where that account is not known or cannot be worked on; a verb that sends a message goes on where it only cannot be looked at,
    since mail needs no claude. a.beyond is set to {project: True where a session of its is known to be alive on another account, False where that is not known,
    None where besides nobody of its is seen anywhere}, for each whose session this run may not see."""
    names = [name for name in (getattr(a, "project", None), *getattr(a, "projects", ())) if name] if a.verb in ON_ITS_ACCOUNT else []
    a.beyond, on = {}, {}
    for name in names:
        account, unread = account_of(name, s)
        if unread:
            raise Stop(3, f"{claude_accounts.not_known(name, unread)}: nothing was done. Put that right first")
        on.setdefault(account, []).append(name)
    if len(on) > 1:
        verb = "is" if len(next(iter(on.values()))) == 1 else "are"
        where = " and ".join(f"{', '.join(those)} on {claude_accounts.called(account)}" for account, those in on.items())
        raise Stop(3, f"{where.replace(' on ', f' {verb} on ', 1)}: conduct {a.verb} rings those of one account at a time, so run it once for each "
                      "account; nothing was done")
    for account in filter(None, on):
        s, env = working_on(account, names, a, s, env, out)
    everybody = a.verb in FOR_ALL and a.all and not names
    if everybody or a.verb == "rods":
        s = {**s, "EVERY_ACCOUNT": True, "SETTLED": {}}
        for name in sorted(discovered(s)):
            if perhaps_a_conductor(name, s):
                out.write(f"Passed over: {name}: its lobster.conf cannot be read and it has no START-HERE.txt, so it may be a conductor.\n")
    if a.verb in ON_ITS_ACCOUNT and a.verb not in REFUSE_ELSEWHERE and s["ACCOUNTS"]:
        a.beyond.update(say_elsewhere([name for name in sorted(discovered(s)) if not own(name, s)] if everybody else names, a.verb, s, env, out,
                                      only_alive=everybody))
    return s, env


def working_on(account, names, a, s, env, out):
    """The settings and the environment of a run on a further account, for these projects; Stop where nothing can be done there, and for a start and a
    reset also where it cannot be looked at now."""
    name = names[0]
    said = f"{claude_accounts.said_of(name, account)}, and"
    why, surely = unusable(account, s, env)
    if why and surely:
        folder = claude_accounts.folders(s, env["HOME"]).get(account)
        sign_in = claude_accounts.lead({claude_accounts.VARIABLE: folder}) + f"{s['CLAUDE']} auth login"
        raise Stop(3, f"{said} {why}: nothing was done" + (f". To sign it in, from Terminal: {sign_in}" if folder else ""))
    brief = f" --brief {shlex.quote(a.brief)}" if getattr(a, "brief", None) is not None else ""
    if a.verb == "restart":
        raise Stop(3, f"{said} conduct restart opens its next session in the app, which is on the first: nothing was done. Run these, the second only "
                      f"when the first ends well:\n  conduct stop {name} --wait {RESTART_WAIT}\n  conduct start {name} --background{brief}")
    if a.verb == "start" and not a.background:
        raise Stop(3, f"{said} a session opened in the app is on the first: nothing was done. Start it with:\n"
                      f"  conduct start {name} --background{brief}")
    s, env = claude_accounts.working_on(s, env, account)
    ends = ":" if why else ";"
    why = why or background.not_signed_in(s["CLAUDE"], env, limit=live.LIMIT)
    if why and a.verb in REFUSE_ELSEWHERE:
        raise Stop(4, f"{said} {why}{ends} nothing was done")
    if why:
        a.beyond = dict.fromkeys(names, False)
        out.write(f"Beware: {said} {why}. Mail reaches its session all the same, but it may be neither rung nor ended until that is put right. "
                  f"{claude_accounts.lead(env)}claude agents lists the sessions there.\n")
    return s, env


def folder_on_the_mac(name, s):
    """The folder of a project whose session is a Claude Code one on the Mac, or None for any other mailbox. Only a lobster.conf that says so makes it a
    Cowork one: whatever else is wrong with the project, a session may be alive in its folder."""
    try:
        found = find_folder(name, s["NON_CODE_DIR"], s["CODE_DIR"])
    except ProjectRefused:                          # in two places: account_of gives that as why its account is not known
        return None
    if not found:
        return None
    try:
        conf = read_conf_file(os.path.join(found[0], "lobster.conf"))
    except (OSError, UnicodeDecodeError):
        return found[0]
    in_cowork = conf.get("KIND", found[2]) in ("non-code", "feeler") and conf.get("SESSION") != "code"
    return None if in_cowork else found[0]


IN_COWORK = "it runs in Claude Cowork, which cannot be seen from the Mac"


def out_of_view(name, s):
    """Why a mailbox has no folder on the Mac in which a session could be looked for, where folder_on_the_mac gives none."""
    try:
        found = find_folder(name, s["NON_CODE_DIR"], s["CODE_DIR"])
    except ProjectRefused as why:
        return f"its project cannot be read: {why}"
    return IN_COWORK if found else "no project of that name was found"


def say_elsewhere(names, verb, s, env, out, only_alive=False):
    """Before a verb that sends these projects a message, which reaches any session: that one on another account is neither rung nor ended by it, or that
    this is not known where the project may have worked before. {project: whether a session is known to be there} of those. only_alive: leave out what is
    not known, so that no message for every project waits for a session that may be long gone."""
    folders = {name: folder for name in names for folder in [folder_on_the_mac(name, s)] if folder}
    seen, found = Sight(s, env, claude_accounts.folders(s, env["HOME"])) if folders else None, {}
    accounts = Accounts(s, env)
    for name, folder in folders.items():
        if account_of(name, s)[1]:              # its own account is not known, so nothing can be said to be another
            continue
        other = otheraccounts.Elsewhere(name, folder, *accounts.of(name), seen)
        if other.alive:
            found[name] = True
            then = f" Once it has handed over, {other.ending()}." if verb == "stop" else ""
            out.write(f"Beware: {other.said()}. Mail reaches {other.it()}, but conduct {verb} can neither ring nor end {other.it()}.{then}\n")
        doubt = [(account, why) for account, why in other.unread if other.worked_on(account)]
        out.write("".join(not_looked_at(account, why) for account, why in doubt))
        if doubt and not only_alive:
            found.setdefault(name, False if other.every else None)
    return found


TELL_EVERYBODY = {"stop": "Stop", "dormant": "Dormant", "wake": "Wake", "dream": "Dream"}        # the verbs that send every project a message, and which


NO_ACCOUNT = "on a Claude account that is not known, not set up or could not be listed"


def last_words(a, s, env, out):
    """The last words of a verb that tells everybody: the projects on duty whose session could not be looked for, each with whether it was sent the message;
    and for a Stop those whose session is on another account than their own. A SCRAM is over only when they are stopped too, and the lines at the top are
    far above by then. Gives whether anybody may be at work still whom the message did not reach, or of whom that is not known."""
    if a.beyond and a.verb == "stop":
        out.write(f"{'WOULD NOT BE ENDED' if a.dry_run else 'NOT ENDED'}, a session on another Claude account than its project's: {', '.join(a.beyond)}: see "
                  "Beware above.\n")
    accounts, boxes = Accounts(s, env), getattr(a, "boxes", None)

    def out_of_sight(name):
        if accounts.of(name)[0].get("UNSEEN"):
            return True
        return bool(s["ACCOUNTS"] and hasattr(a, "alive") and a.alive.unread_so_far(name) and folder_on_the_mac(name, s))
    names = discovered(s) if boxes is None else [name for name, entry in boxes.items() if entry.get("duty") is not None]
    unseen = [name for name in sorted(names) if not own(name, s) and out_of_sight(name)]
    if unseen:
        would = "would be " if a.dry_run else ""
        said = ", ".join(f"{name} ({would}sent {f'a {TELL_EVERYBODY[a.verb]}' if name in a.told else 'none'})" for name in unseen)
        out.write(f"{'WOULD NOT BE SEEN' if a.dry_run else 'NOT SEEN'}, {NO_ACCOUNT}: {said}: look at {'it' if len(unseen) == 1 else 'them'} by hand.\n")
    gone = [name for name, entry in sorted((boxes or {}).items()) if a.verb == "stop" and handed_over(entry) and not own(name, s) and out_of_sight(name)]
    if gone:
        out.write(f"HANDED OVER, {NO_ACCOUNT}: {', '.join(gone)}: a session opened there since would not be seen.\n")
    return bool(unseen or a.beyond or a.untold)


def not_watching(name, entry, where):
    """What stop says of a session that reports itself dormant and whose duty is stale: a Cowork session, one
    made dormant on the old words, or one whose quiet watch has ended. A Stop left waiting for it would be
    carried out whenever Squirrel next typed to it, so none is sent. where: Accounts.where of it."""
    return (f"{name} reports itself dormant and its duty is stale (last beat {entry['duty'].get('last_beat')}): it "
            "is not watching mail, so a Stop would wait until Squirrel next types to it, and none was sent. Speak "
            f"to that session {where} first, then stop it.\n")


class Alive:
    """The sessions alive on the Mac, for the verbs that only speak of them: the listing of each project's account (Accounts, `on`) is
    read once, and only when a project is asked about whose session it could show."""

    def __init__(self, s, env):
        self.s, self.env, self.on, self.reads, self.unread = s, env, Accounts(s, env), {}, None

    def read(self, name):
        """What everyone gives of the account of this project."""
        s, env = self.on.of(name)
        key = claude_accounts.of_run(s), s.get("UNSEEN")
        if key not in self.reads:
            self.reads[key] = everyone(s, env)
        return self.reads[key]

    def why(self, name):
        """Why the listing of this project's account could not be read, or None."""
        return self.read(name)[2]

    def there(self, name):
        """The sessions alive in a project's folder; None when that cannot be said: the project cannot be
        read, its session is not a Claude Code session on the Mac, or the listing could not be read (self.unread
        then says why)."""
        self.unread = None
        folder = folder_on_the_mac(name, self.s)
        if folder is None:
            return None
        found, timed, self.unread = self.read(name)
        return None if found is None else live.there(live.without(found, timed), folder)

    def unread_so_far(self, name):
        """why(name), but None where that listing has not been asked for."""
        s = self.on.of(name)[0]
        return self.reads.get((claude_accounts.of_run(s), s.get("UNSEEN")), (None, None, None))[2]

    def every(self, name):
        """Every session listed on the account of this project, in whatever folder: those among which a ring finds it by its name."""
        return [session for there in (self.read(name)[0] or {}).values() for session in there]


def stale(entry):
    return entry.get("duty") is not None and not fresh(entry)


def stale_words(name, entry, there, message, then, where):
    """What stop and dormant say of a stale duty once the sessions alive in the project's folder are known:
    nothing is sent, and the words say why and what to do. message is the message's name, then what to do
    after speaking to the session, where: Accounts.where of those alive."""
    lead = (f"{name} reports itself dormant and its duty is stale" if state_of(entry) == "dormant"
            else f"{name}'s duty is stale") + f" (last beat {entry['duty'].get('last_beat')})"
    if not there:
        return (f"{lead} and no session is alive in its folder: it ended without a handover, and no {message} was "
                f"sent. conduct reset {name} clears it.\n")
    speak = f"Speak to that session {where} first, then {then}." if len(there) == 1 else f"Speak to them {where} first."
    return (f"{lead} and {sessions_alive(there)}: it is not watching mail, so a {message} would wait until "
            f"Squirrel next types to it, and none was sent. {speak}\n")


def not_known_words(name, entry, unread, message):
    """What stop and dormant say of a stale duty where nobody is to be rung and the listing could not be read."""
    return (f"{name}'s duty is stale (last beat {entry['duty'].get('last_beat')}) and whether a session is alive in its folder is not known ({unread}): no "
            f"{message} was sent.\n")


RING, SEVERAL, UNREAD, PLAIN, LATER = "ring", "several", "unread", "plain", "later"
LATER_LOOKS = 6         # how often, WAIT_STEP seconds apart, a session that was in a turn when its message was sent is looked at again
IN_A_TURN = "it is in a turn"
NOT_KNOWN_HANDED = "whether it has handed over is not known (the duty listing or its mail could not be read)"


def idle(session):
    return session["status"] == "idle"


def look_for(entry, mine, off, get, waits=None, at_rest=idle):
    """(what is to be done, the sessions alive there) for a mailbox: the doorbell's rule, of the entry and of what is alive alone, so that the
    verbs that ring (Bells) and what `conduct status --json` offers (stop_offer) are one rule. mine: bernstein's or a conductor's; off: --no-ring;
    get() gives (the sessions alive in its folder, or None, why the listing could not be read) and is called only when it is needed.
    waits, where given (Request 116, part 3), is called only for a fresh duty on the Mac at the normal pace and says the mail watches running
    for the mailbox, or None when the processes could not be listed: an idle session alone in its folder with none running is rung, as a
    relaxed one is (its watch has ended, and a fresh duty does not say so); one with a watch running, a busy one, one of several, a
    dormant one and a Cowork one are not. at_rest(session) says whether its turn is over. LATER: a relaxed one in a turn, which looks at its mail when
    that ends, but may have looked already; or none alive, where a relaxed one should be."""
    resting = fresh(entry) and entry.get("pace") == "relaxed" and holder_of(entry) == ON_THE_MAC and (
        state_of(entry) != "dormant")
    handed = entry.get("duty") is None and entry.get("handover_waiting")
    unwatched = (waits is not None and fresh(entry) and not resting and holder_of(entry) == ON_THE_MAC
                 and state_of(entry) != "dormant")
    if off or mine or handed or (fresh(entry) and not resting and not unwatched):
        return PLAIN, []
    if unwatched:
        there, _unread = get()
        if not there or len(there) != 1 or not at_rest(there[0]) or waits():
            return PLAIN, []
        return RING, there
    there, unread = get()
    if there is None:
        return (UNREAD if unread else PLAIN), []
    if len(there) > 1:
        return SEVERAL, there
    if not there:
        return (LATER if resting else PLAIN), there
    return (LATER if resting and not at_rest(there[0]) else RING), there


NEVER = "bernstein's own session and a conductor's are never stopped or restarted"
NOTHING_TO_STOP = "nobody is watching its mail and no session is alive in its folder: there is nothing to stop"
ALIVE_UNKNOWN = "whether a session is alive is not known (the listing of live sessions could not be read)"


def stop_offer(entry, mine, there, unread):
    """What a Stop would do for a row (Request 105), by the rule `conduct stop` itself follows: {"ok": True, "why": None} where it would be sent
    (the duty is fresh, or the one session alive is to be rung) or would end the one background session that has handed over; else
    {"ok": False, "why": words}. there: the sessions alive in the folder, or None when the listing could not be read, and then unread says why."""
    if mine:
        return {"ok": False, "why": NEVER}
    what = look_for(entry, False, False, lambda: (there, unread))[0]
    if what == RING or fresh(entry):
        return {"ok": True, "why": None}
    if handed_over(entry):
        ends = there is not None and len(there) == 1 and there[0]["kind"] == "background" and background.usable(there[0].get("short"))
        return {"ok": True, "why": None} if ends else {"ok": False, "why": "its session has handed over already: there is nothing to stop"}
    if what == SEVERAL:
        return {"ok": False, "why": f"{len(there)} sessions are alive in its folder: which to ring is not clear"}
    if what == UNREAD:
        return {"ok": False, "why": ALIVE_UNKNOWN}
    return {"ok": False, "why": NOTHING_TO_STOP}


FINISH_UNKNOWN = "whether it was asked to finish is not known"


def restart_offer(entry, mine, kind, there, stop, unread=None, finished=None):
    """What a Restart would do for a row (Request 105): conduct restart's own refusals, then its Stop's rule (stop is stop_offer's answer). unread:
    why the listing of live sessions could not be read, or None. A project that has handed over and gone is not offered one, though conduct restart
    would open its next: many stand like that on purpose. finished() gives why a feeler is not restarted because of a Finish to it, or None (Request
    153); it reads the feeler's mail, so it is called only where a Restart would be offered otherwise."""
    if mine:
        return {"ok": False, "why": NEVER}
    if state_of(entry) == "dormant":
        return {"ok": False, "why": "it is dormant: speak to its session in the app first"}
    if entry.get("duty") is None and not there:
        return {"ok": False, "why": ALIVE_UNKNOWN if there is None and unread else
                "nobody is on duty and no session is alive in its folder: there is nothing to restart"}
    if kind == "feeler" and stop["ok"]:
        why = finished() if finished else FINISH_UNKNOWN
        if why:
            return {"ok": False, "why": why}
    return stop


def offers_for(entry, name, kind, there, unread, finished=None):
    """The `offers` of a row of `conduct status --json`: what a Stop and a Restart would do (Request 105), and for a conductor what asking it
    to restart itself would (`ask_restart`, Request 136). finished(name): as status_rows takes it."""
    mine = name == "bernstein" or kind == "conductor"
    stop = stop_offer(entry, mine, there, unread)
    return {"stop": stop, "restart": restart_offer(entry, mine, kind, there, stop, unread, finished and (lambda: finished(name))),
            **({"ask_restart": askrestart.offer(entry, there)} if kind == "conductor" else {})}


def login_state(asked, s, env, out):
    """Why claude cannot ring on the account of these settings ("" when it can), asked once an account for the whole run and kept in `asked`
    (open question 138, Request 89); when it can, and its login ends within LOGIN_WARN days, say so once, with the fix."""
    account = claude_accounts.of_run(s)
    if account not in asked:
        why, ends = background.auth_status(s["CLAUDE"], env)
        asked[account] = why or ""
        note = None if why else background.login_note(ends, datetime.datetime.now(datetime.timezone.utc), int(s["LOGIN_WARN"]), env)
        if note:
            out.write(note + "\n")
    return asked[account]


def login_check(s, env, out):
    """conduct ring --check: whether claude is signed in and when its login ends, from `claude auth status` alone: no model is
    called and no one is rung."""
    why, ends = background.auth_status(s["CLAUDE"], env)
    if why:
        raise Stop(NOT_RUNG, why)
    if ends is None:
        out.write("claude is signed in; it does not say when its login ends.\n")
        return
    left = (ends - datetime.datetime.now(datetime.timezone.utc)).total_seconds() / 3600
    out.write(f"claude is signed in; its login ends {minute(ends)} (" + (f"in {span(left)}" if left > 0 else "already past")
              + ").\n")


class Bells:
    """The doorbell for one run of stop, dormant, wake or dream (PLAN.md, "The doorbell"): which session of a mailbox
    is to be rung, the ringing once its message is sent, and the failures, said at the end. again: whether the run looks again (settle) at one that was in a
    turn; else that one is not rung, as it reads its mail when the turn ends."""

    def __init__(self, s, env, kind, off, conductor=False, beyond=(), again=False):
        self.s, self.env, self.kind, self.off, self.again = s, env, kind, off, again
        self.later = {}                     # those to look at again: {project: why it was not rung at the last look}
        self.rang = False                   # whether a ring was made, which takes up to a minute and a half: what was read before it may have changed
        self.undone = []                    # what could not be sent or set in a run for everybody, a text for each
        self.beyond = beyond                # the projects whose session may be one that this run does not see (on_its_account)
        self.conductor = conductor          # the one verb that rings a conductor's session: ask-restart
        self.alive, self.looked, self.failed, self.signed_out = Alive(s, env), {}, [], {}
        self.processes, self.unlisted = None, set()     # the processes on the Mac, as last read; the mailboxes whose watch could not be looked for
        self.unseen = []                    # those with nobody on duty, of whom it is not known whether a session is there

    @property
    def failures(self):
        """What went wrong, one text for each; for all those with nobody on duty of whom it is not known whether a session is there, one together for
        each reason; and last those whose message lies unread, the ones in a turn together with their number."""
        reasons = {}
        for name in self.unseen:
            reasons.setdefault(self.alive.why(name), []).append(name)
        in_a_turn = [name for name, why in self.later.items() if why == IN_A_TURN]
        return [*self.failed, *(self.nobody_known(names, why) for why, names in reasons.items()),
                *(f"the {self.kind} message was sent to {name} and was not seen to be read: {why}, so nothing was rung"
                  for name, why in self.later.items() if why != IN_A_TURN), *([self.in_a_turn(in_a_turn)] if in_a_turn else [])]

    def in_a_turn(self, names):
        return (f"the {self.kind} message lies unread in the mailbox of {len(names)} project{'' if len(names) == 1 else 's'} whose session is still in a turn: "
                f"{', '.join(names)}. It is read when that turn ends, if the session looks at its mail then. For one that does not, once its turn is over and it "
                f"is still on duty (conduct status): conduct ring {' '.join(names)}")

    def nobody_known(self, names, why):
        whom = names[0] if len(names) == 1 else f"{len(names)} projects ({', '.join(names)})"
        return (f"nobody is on duty for {whom}, and whether a session is alive there is not known (the listing of live sessions could not "
                f"be read: {why}), so no {self.kind} was sent and nothing was rung")

    def waits(self, name):
        """The mail watches running for a mailbox (watches.found), or None when the processes could not be listed (Request 116, part 3)."""
        if self.processes is None:
            self.processes = watches.read(self.s["PS"], self.env)
        text, _why = self.processes
        if text is None:
            self.unlisted.add(name)
            return None
        return watches.found(text, name)

    def look(self, name, entry):
        """(what is to be done, the sessions alive there) for a mailbox. RING: one session, and it is not watching its
        mail (a stale duty; none, with no handover waiting; a fresh one at the relaxed pace, while it is idle).
        SEVERAL: more than one, where one would be rung. UNREAD: the listing could not be read. PLAIN: no ring."""
        if name not in self.looked:
            self.looked[name] = self._look(name, entry)
        return self.looked[name]

    def counts(self, name, entry, alive=None):
        """as_it_counts, of the sessions that `alive` (this run's own look, unless given) shows in the project's folder. An account that this run cannot
        look at at all is no look that failed: what waits there counts as it is listed, as before."""
        alive = alive or self.alive
        if not handed_over(entry):
            return entry
        there, (s, env) = alive.there(name), alive.on.of(name)
        return as_it_counts(name, entry, there, s, env, None if s.get("UNSEEN") else alive.unread)

    def _look(self, name, entry, alive=None):
        alive, mine = alive or self.alive, own(name, self.s) and not self.conductor
        entry = entry if mine or self.off else self.counts(name, entry, alive)
        what, there = look_for(entry, mine, self.off, lambda: (alive.there(name), alive.unread),
                               lambda: self.waits(name), lambda session: self.at_rest(name, session))
        return (PLAIN if what == LATER and not self.again else what), there

    def at_rest(self, name, session):
        """Whether it is known that a session's turn is over."""
        return self.turn_over(name, session) is True

    def turn_over(self, name, session):
        """Whether a session's turn is over, or None where that is not known: of one in the background that is listed busy (sight.listing_of) its transcript
        says whether it is in a turn, or cannot say."""
        if session["kind"] == "background" and session["status"] == "busy":
            return turn_over(self.alive.on.of(name)[0]["APP_TRANSCRIPTS"], session["id"])
        return {"idle": True, "busy": False, "waiting": False}.get(session["status"])

    def kept(self, name, there, unread):
        """Why the session of a project whose message lies unread is not to be rung now, or None where it is to be: one alone there whose turn is over.
        there, unread: what Alive.there gave of its folder, and why it gave none."""
        if there is None:
            return f"whether its session is alive is not known (the listing of live sessions could not be read: {unread})"
        if len(there) != 1:
            return f"{sessions_alive(there)}: which to ring is not clear" if there else "no session is alive in its folder"
        if there[0]["status"] == "waiting":
            return "its session waits for an answer, and reads nothing before it has one"
        over = self.turn_over(name, there[0])
        return None if over else "whether its session's turn is over is not known" if over is None else IN_A_TURN

    def wants(self, name, entry, otherwise):
        """Whether the message is sent to a mailbox: to one that is rung; not to several sessions, nor where the listing
        is unread, unless it is fresh; and otherwise as the verb did before. A Wake goes to a stale duty unread too. One whose session may be one that
        this run does not see is sent it, unless it has handed over, and so is one of a further account whose listing is unread."""
        what = self.look(name, entry)[0]
        if what == RING:
            return True
        if what == SEVERAL and not fresh(entry):
            return False
        unseen = name in self.beyond or (what == UNREAD and claude_accounts.of_run(self.s))
        return otherwise or bool(unseen and not handed_over(entry))

    def refused(self, name, entry, then):
        """What is said of a mailbox the message is not sent to because of what is alive there, or None."""
        what, there = self.look(name, entry)
        if what == UNREAD and not fresh(entry):
            if entry.get("duty") is None:
                self.unseen.append(name)
                return None
            self.failed.append(f"whether a session is alive for {name} is not known (the listing of live sessions could "
                                 f"not be read: {self.alive.why(name)}), so no {self.kind} was sent and nothing was rung")
            return None
        if what != SEVERAL or fresh(entry):
            return None
        where = self.alive.on.where(name, there)
        if stale(entry):
            return stale_words(name, entry, there, self.kind, then, where)
        return (f"Nobody is on duty for {name} and {sessions_alive(there)}: which to ring is not clear, and no "
                f"{self.kind} was sent. Speak to them {where} first.\n")

    def refused_of_all(self, a, boxes, found, then):
        """The same, of every mailbox that is not sent to."""
        return "".join(self.refused(n, m, then) or "" for n, m in boxes.items()
                       if a.all and not own(n, self.s) and n not in found)

    def would(self, name, entry, out):
        """The dry run's line."""
        what, there = self.look(name, entry)
        if what == RING:
            if name in self.unlisted:
                out.write(f"The processes on this Mac could not be listed, so whether {name} is watching its mail is not known: it would "
                          "be rung all the same.\n")
            out.write(f"Would ring {name}'s session ({live.shown(there[0])}) with this line: {bell.LINE}\n")
        elif what == LATER and there:
            out.write(f"Would ring {name}'s session ({live.shown(there[0])}) once its turn is over, if the message is still unread then.\n")
        elif what == LATER:
            out.write(f"No session is alive in the folder of {name}: the message would lie unread.\n")

    def ring(self, name, entry, out):
        """Ring the session of a mailbox whose message has been sent, if it is to be rung."""
        what, there = self.look(name, entry)
        sent = f"the {self.kind} message was sent to {name}, but"
        if what == UNREAD:
            self.failed.append(f"{sent} whether its session should be rung is not known (the listing of live sessions "
                                 f"could not be read: {self.alive.why(name)}), so nothing was rung. Speak to that session "
                                 f"{self.alive.on.where(name)}.")
        elif what == SEVERAL:
            out.write(f"{name}'s pace is relaxed and {sessions_alive(there)}: which to ring is not clear, so none was "
                      "rung.\n")
        if what == LATER or what == SEVERAL and self.again:
            self.later[name] = self.kept(name, there, None)
        elif what == RING:
            self.ring_one(name, there, self.alive, out)

    def ring_among(self, everybody, name, entry, sleep, out):
        """Ring the session of a mailbox whose message has been sent, in a run for everybody or for this one alone."""
        if everybody:
            self.ring_after_others(name, entry, sleep, out)
        else:
            self.ring(name, entry, out)

    def ring_after_others(self, name, entry, sleep, out):
        """ring, where others may have been rung since the listings were read: its duty is read again, and once one was rung the sessions and the processes
        are too. One that has handed over since then is not rung, nor is one that needs no ring any more, whose mail watch runs again, say; one in a turn,
        or of which it is not known whether it has handed over, is looked at again."""
        what, there = self.look(name, entry)
        if what != RING:
            self.ring(name, entry, out)
            return
        now, alive = duty_now(name, self.s, self.env, sleep), self.alive
        if now is None:
            self.later[name] = NOT_KNOWN_HANDED
            return
        if self.rang:
            alive, self.processes = Alive(self.s, self.env), None
        now = self.counts(name, now, alive)
        if now.get("unsure"):
            self.later[name] = NOT_KNOWN_HANDED
            return
        if handed_over(now):
            out.write(f"{name} has handed over by now: it was not rung.\n")
            return
        if self.rang:
            what, there = self._look(name, now, alive)
        if what == RING:
            self.ring_one(name, there, alive, out)
        elif what != PLAIN:
            self.later[name] = self.kept(name, None if what == UNREAD else there, alive.unread) or IN_A_TURN

    def ring_one(self, name, there, alive, out):
        """Ring the one session there, which `alive` has seen."""
        self.rang = True
        sent, session = f"the {self.kind} message was sent to {name}, but", there[0]
        signed_out, rests = login_state(self.signed_out, *self.alive.on.of(name), out), self.at_rest(name, session)
        done, why = ("not", signed_out) if signed_out else bell.ring(
            self.s["CLAUDE"], session, alive.every(name), self.alive.on.of(name)[1])
        shown = live.shown(session)
        if done == "rung":
            heard = "delivered" if rests else "queued behind its turn" if session["status"] == "busy" else "accepted"
            out.write(f"Rang {name}'s session ({shown}): the line {'was' if heard != 'queued behind its turn' else 'is'} "
                      f"{heard}.\n")
        elif done == "wrongly":
            self.failed.append(f"{sent} its session ({shown}) was rung wrongly: {why}. Look at that session {self.alive.on.where(name, there)}.")
        else:
            self.failed.append(f"{sent} its session ({shown}) was not rung: {why}. Speak to that session {self.alive.on.where(name, there)}.")

    def unread(self, name):
        """Whether the message still lies unread in the project's mailbox, or None where that cannot be told."""
        try:
            return any(subject.startswith(f"{self.kind}:") for _ident, subject in conduct_mail(self.s, self.env, name, "new"))
        except Stop:
            return None

    def look_again(self, sleep, out):
        """One more look at each session whose message may lie unread: it is rung once its turn is over and the message still unread. Never one that has
        handed over, or of which that is not known: it would check in, and so take its duty back. A ring takes up to a minute and a half, so all of it is
        read for each just before."""
        alive = Alive(self.s, self.env)
        for name in list(self.later):
            unread = self.unread(name)
            if unread is False:
                del self.later[name]
                continue
            there = alive.there(name)
            why = self.kept(name, there, alive.unread) if unread else "whether it was read is not known (its mailbox could not be listed)"
            handed = handed_over_now(name, self.s, self.env, sleep, there)
            if handed:
                out.write(f"{name} has handed over by now: it was not rung.\n")
                del self.later[name]
            elif why or handed is None:
                self.later[name] = why or NOT_KNOWN_HANDED
            else:
                self.ring_one(name, there, alive, out)
                del self.later[name]
                alive = Alive(self.s, self.env)

    def settle(self, sleep, out):
        """Look again at those whose message may lie unread, for as long as there are any: LATER_LOOKS times at most."""
        for _look in range(LATER_LOOKS):
            if not self.later:
                return
            sleep(WAIT_STEP)
            self.look_again(sleep, out)

    def attempt(self, everybody, words, does):
        """Do what sends or sets one thing; False where that failed in a run for everybody: one mailbox's trouble keeps nothing from the others, and `words`,
        with why, are said at the end."""
        try:
            does()
        except Stop as stopped:
            if not everybody:
                raise
            self.undone.append(f"{words}: {stopped.message}")
            return False
        return True

    def passed_over(self, a, name, entry, then):
        """What is said of a mailbox with a stale duty that the message is not sent to, or "": with what is alive there, where that is known."""
        said = self.refused(name, entry, then)
        if said or not stale(entry):
            return said or ""
        there, unread = self.alive.there(name), self.alive.unread
        if there is not None:
            return stale_words(name, entry, there, self.kind, then, self.alive.on.where(name, there))
        if not a.all or unread and not a.no_ring or not unread and self.alive.on.of(name)[0].get("UNSEEN"):       # last_words, or a failure, says it
            return ""
        return not_known_words(name, entry, unread or out_of_view(name, self.s), self.kind)

    def passed_over_of_all(self, a, boxes, found, then):
        """The same, of every mailbox that is not sent to."""
        return "".join(self.passed_over(a, name, entry, then) for name, entry in boxes.items() if not own(name, self.s) and name not in found)

    def finish(self):
        """Stop with the failures, if there were any: the messages were sent all the same, but where `undone` says otherwise."""
        said = [*self.undone, *self.failures]
        if said:
            raise Stop(4 if self.undone else NOT_RUNG, "\nconduct: ".join(said))


class Ringer:
    """The doorbell after any message (PLAN.md, "`conduct ring` and `notice --ring`", Settled 195, 196): every session alive
    in a project's folder, busy, idle or waiting for an answer, at any pace, is rung once, unless it is a Cowork one or one
    of several. With waiting, only a project with something from bernstein unread in its mailbox."""

    def __init__(self, s, env, sleep, waiting=True, err=None, beyond=()):
        self.s, self.env, self.sleep, self.waiting, self.err, self.beyond = s, env, sleep, waiting, err, beyond
        self.alive, self.failures, self.signed_out = Alive(s, env), [], {}

    def judge(self, name):
        """(the session to ring, None), (None, why it is passed over), or (None, None) for a failure, said at the end."""
        if own(name, self.s):
            return None, ("bernstein's own mailbox is never rung" if name == "bernstein"
                          else "a conductor's mailbox is never rung")
        if self.waiting and not any(sender == "bernstein" and message["state"] == "unread"
                                    for sender, message in listed_mail(self.s, self.env, name)):
            return None, "nothing from bernstein waits unread for it"
        try:
            project = find_project(name, self.s["NON_CODE_DIR"], self.s["CODE_DIR"], self.env["HOME"])
        except ProjectRefused as why:
            return None, f"its project cannot be read ({why}), so it cannot be rung"
        if project.session == "cowork":
            return None, "it runs as a Claude Cowork session, which cannot be rung"
        there = self.alive.there(name)
        if there is None:
            self.failures.append(f"whether a session is alive for {name} is not known (the listing of live sessions "
                                 f"could not be read: {self.alive.unread}), so nothing was rung")
            return None, None
        if not there and name in self.beyond:
            return None, "its session is, or may be, on another Claude account, as said above: it reads the mail when it next takes a turn"
        if not there:
            return None, "no session is alive in its folder: the mail waits for its next session"
        if len(there) > 1:
            return None, f"{sessions_alive(there)}: which to ring is not clear"
        handed = handed_over_now(name, self.s, self.env, self.sleep, there)            # the line would make it check in, and so take its duty back
        if handed is None:
            self.failures.append(f"whether {name} has handed over is not known (the duty listing or its mail could not be read), so nothing was rung")
            return None, None
        return (None, "it has handed over: the mail waits for its next session") if handed else (there[0], None)

    def ring(self, name, session, out):
        """Ring one session with the doorbell's line, and say how it went; a failure is kept for the end."""
        signed_out = login_state(self.signed_out, *self.alive.on.of(name), out)
        if signed_out:
            done, why = "not", signed_out
        else:
            prints.last_look(self.err)
            done, why = bell.ring(self.s["CLAUDE"], session, self.alive.every(name), self.alive.on.of(name)[1])
        shown, where = live.shown(session), self.alive.on.where(name, [session])
        if done == "rung":
            heard = {"idle": "was delivered", "busy": "is queued behind its turn",
                     "waiting": "waits until its question is answered"}.get(session["status"], "was accepted")
            out.write(f"Rang {name}'s session ({shown}): the line {heard}.\n")
        elif done == "wrongly":
            self.failures.append(f"{name}'s session ({shown}) was rung wrongly: {why}. Look at that session {where}.")
        else:
            self.failures.append(f"{name}'s session ({shown}) was not rung: {why}. Speak to that session {where}.")

    def go(self, names, dry_run, out):
        """Judge and ring (or, in a dry run, say whom it would ring) each project in turn."""
        for name in names:
            session, why = self.judge(name)
            if why:
                out.write(f"Passed over: {name}: {why}.\n")
            elif session and dry_run:
                out.write(f"Would ring {name}'s session ({live.shown(session)}) with this line: {bell.LINE}\n")
            elif session:
                self.ring(name, session, out)

    def finish(self, said="conduct"):
        """Stop with the failures, if there were any; said names the command whose words they are, on every line."""
        if self.failures:
            raise Stop(NOT_RUNG, f"\n{said}: ".join(self.failures))


def ring_verb(a, s, env, today, out, err, sleep):
    """conduct ring: ring the named projects' sessions, or every project's with --all, after a message has been sent."""
    if a.check:
        if a.projects or a.all:
            raise Stop(2, "--check takes no project and no --all")
        return login_check(s, env, out)
    if not a.projects and not a.all:
        raise Stop(2, "name the projects to ring, or --all")
    if a.projects and a.all:
        raise Stop(2, "name the projects to ring, or --all, not both")
    for name in a.projects:
        if a.projects.count(name) > 1:
            raise Stop(2, f"{name} is named twice")
    boxes, hidden = listing_of_each(s, env, sleep)
    names = a.projects or [name for name in [*boxes, *hidden] if not own(name, s)]
    for name in names:
        if name not in boxes and name not in hidden:
            raise Stop(3, f"there is no mailbox {name} in {s['MAIL_ROOT']}: nothing was rung")
    ringer = Ringer(s, env, sleep, err=err, beyond=a.beyond)
    ringer.failures += [f"{name} {'would not be' if a.dry_run else 'was not'} rung: {hidden[name]}" for name in names if name in hidden]
    ringer.go([name for name in names if name not in hidden], a.dry_run, out)
    if a.dry_run:
        out.write("Dry run: nothing was rung.\n")
    ringer.finish()


def handed_over(entry):
    """Whether a mailbox's session has handed over: nobody on duty, and its handover waiting."""
    return entry is not None and entry.get("duty") is None and bool(entry.get("handover_waiting"))


NOT_HANDED = "it has not handed over"
LIES = "a message or a notice lies there that claude has not taken up"
WAITS = "it is waiting for an answer"       # Squirrel, 29 November 2026: a session waiting for an answer is not idle


def why_not_idle(session, entry):
    """Why a listed session, or the mailbox it belongs to, is not idle; None when it is. A session at a question or at a
    permission prompt is listed as waiting; a mailbox may still report a status that says it waits for the user."""
    reported = (entry or {}).get("reported") or {}
    if session["status"] == "waiting" or str(reported.get("status", "")).strip().lower().startswith("waiting for user"):
        return WAITS
    if session["status"] == "idle":
        return None
    if session.get("unsure"):
        return factorycheck.CANNOT_TELL
    return "it is busy" if session["status"] == "busy" else "it is not idle"


def jobs_said(session, processes, store):
    """[{"seconds", "what"}] for each command that a session runs of its own, but its keep-warm, since that always runs, and its mail watch. processes: what
    serverwaits.read printed; store: where its transcript is."""
    return [{"seconds": job["seconds"], "what": working.description_of(store, session["id"], job["command"])}
            for job in ownjobs.jobs_of(processes, session["pid"]) if not ownjobs.keep_warm(job)]


def work_of(there, processes, s, now, store_of):
    """What these sessions run of their own, as factorycheck has it: {"jobs": [{"seconds", "what"}], "helpers"}. store_of: where a session's transcript is,
    by its id, since that may be the folder of a further Claude account."""
    return {"jobs": [job for session in there for job in jobs_said(session, processes, store_of(session["id"]))],
            "helpers": sum(working.helpers_writing(store_of(session["id"]), session["id"], now, int(s["HELPER_MINUTES"])) for session in there)}


def still_runs(session, s, env):
    """What a session still runs of its own, which ending it may end too, in words; that it is not known; or None where it runs nothing."""
    processes, why = serverwaits.read(s["PS"], env)
    if processes is not None and session["pid"] is None:
        why = "the listing gives no process number for it"
    elif processes is not None and session["pid"] not in serverwaits.table(processes):
        why = "the process listing does not show its process"
    if why:
        return f"whether it has commands of its own running is not known ({why})"
    helpers = working.helpers_unfinished(s["APP_TRANSCRIPTS"], session["id"])
    if unexplained(session, processes, helpers):
        return "what it still runs is not known (claude lists it as busy, and no command or helper agent of its own was found)"
    said = factorycheck.work_words(jobs_said(session, processes, s["APP_TRANSCRIPTS"]), helpers)
    return f"it has {said}" if said else None


class Endings:
    """The background sessions one run of stop is to end (PLAN.md, "`conduct stop` ends a background session"): which, and
    the ending of each, once its project has handed over. Only exactly one session in a folder, of kind background and
    idle, with nothing of its own still running, is ever ended, and the duty and then the listing are read again just before."""

    def __init__(self, s, env, sleep, keep):
        self.s, self.env, self.sleep, self.keep = s, env, sleep, keep
        self.on = Accounts(s, env)
        self.at_work = set()                                 # those left open for what they run of their own
        self.watched = {}                                    # {project: (its transcript as it was, since when it has been seen to be so)}
        self.not_idle = {}                                   # {project: its session as last read, where that was not idle}
        self.open, self.why, self.failures = {}, {}, []      # open: {project: its session's short id}

    def there(self, name):
        """(the sessions alive in a project's folder, or None, why the listing could not be read), read now."""
        alive = Alive(self.s, self.env)
        there = alive.there(name)
        return there, alive.unread

    def choose(self, name, out):
        """Take a project's session as one to end, if it is one; say what is left alone, and why."""
        if self.keep or own(name, self.s):
            return
        there, unread = self.there(name)
        if unread:
            out.write(f"The listing of live sessions could not be read ({unread}): if {name}'s session is a background one, "
                      "it was left open.\n")
        elif there and any(session["kind"] == "background" for session in there):
            if len(there) > 1:
                out.write(f"{name}'s background session was left open: {sessions_alive(there)}. Look at them {self.on.where(name, there)}.\n")
            elif not background.usable(there[0]["short"]):
                out.write(f"{name}'s background session ({live.shown(there[0])}) was left open: the listing gives no id for "
                          f"it. {claude_accounts.lead(self.on.of(name)[1])}claude agents shows it.\n")
            else:
                self.open[name] = there[0]["short"]
                self.why[name] = NOT_HANDED

    def alone(self, name):
        """The words for a session alive after its handover that is not a background one, or ""."""
        there = None if self.keep or own(name, self.s) else self.there(name)[0]
        if not there or any(session["kind"] == "background" for session in there):
            return ""
        return f" {sessions_alive(there)[0].upper()}{sessions_alive(there)[1:]}, which is not a background one: it was left alone."

    def would(self, name, entry, out):
        """The dry run's line for a project whose session would be ended."""
        ident, there = self.open[name], self.there(name)[0] or []
        work = still_runs(there[0], *self.on.of(name)) if len(there) == 1 else None
        why = why_not_idle(there[0], entry) if len(there) == 1 else None
        if not handed_over(entry):
            when = " once it has handed over"
        elif why == factorycheck.CANNOT_TELL:
            when = f" once its turn is seen to be over ({why})"
        elif why or len(there) != 1:
            when = " once it is idle"
        elif there[0].get("silent") and not work:
            when = f" once it has been seen for {NEVER_TAKEN_UP} seconds to write nothing: {LIES}"
        else:
            when = ""
        if work:
            when += f"{', and' if when else ''} only once this is over: {work}"
        out.write(f"Would end {name}'s background session {ident}{when}.\n")

    def look(self, boxes, out):
        """End each session whose project has handed over and which can be ended now."""
        for name in list(self.open):
            if handed_over(boxes.get(name)):
                self._end(name, boxes[name], out)

    def idle_one(self, name, entry, out):
        """The session to end, read now, where it is the only one in its folder, the one chosen, and idle; else None, with why kept, or said where it is
        no longer to be ended at all."""
        there, unread = self.there(name)
        if unread or there is None:
            self.why[name] = f"the listing could not be read ({unread})"
        elif not there:
            out.write(f"{name}'s background session is no longer alive: there was nothing to end.\n")
            del self.open[name]
        elif len(there) > 1 or there[0]["kind"] != "background" or there[0]["short"] != self.open[name]:
            out.write(f"{name}'s background session was left open: {sessions_alive(there)}. Look at them {self.on.where(name, there)}.\n")
            del self.open[name]
        else:
            self.why[name] = why_not_idle(there[0], entry)
            self.at_work.discard(name)
            self.not_idle.pop(name, None)
            if self.why[name] is None:
                return there[0]
            self.not_idle[name] = there[0]
        return None

    def not_its_own(self, name, session):
        """Why the handover that waits is not known to be this session's, or None."""
        s, env = self.on.of(name)
        session = as_it_began(session, s)
        try:
            since, why = judged_by_mail(name, s, env, lambda mail: (beside.opened_since(session, mail, name), beside.not_over(session, mail, name)))
        except Stop as stopped:
            since, why = False, first_line(stopped)
        return NOT_HANDED if since else why and f"whether the handover that waits is its own is not known ({why})"

    def _end(self, name, entry, out):
        """End it, if it is idle and runs nothing. What it runs is read first and whether it is in a turn last: the end of a job of its own begins a turn,
        so one that ends between the two is seen by its turn. A turn that began and ended between them may have started another job: the transcript has
        grown then, and it is looked at again."""
        ident, session = self.open[name], self.idle_one(name, entry, out)
        if session is None:
            return
        self.why[name] = self.not_its_own(name, session)
        if self.why[name]:
            return
        store = self.on.of(name)[0]["APP_TRANSCRIPTS"]
        before = stat_of(store, session["id"])
        seen_for = self.silence(name, before)
        self.why[name] = still_runs(session, *self.on.of(name))
        if self.why[name]:
            self.at_work.add(name)
            return
        again = duty_now(name, self.s, self.env, self.sleep)
        if not handed_over(again):            # taken up again since it was read
            self.why[name] = NOT_KNOWN_HANDED if again is None else NOT_HANDED
            return
        session = self.idle_one(name, again, out)
        if session is None:
            return
        if stat_of(store, session["id"]) != before:
            self.why[name] = "its transcript grew while it was looked at"
            return
        if session.get("silent") and seen_for < NEVER_TAKEN_UP:
            self.why[name] = f"{LIES}, and it has not yet been seen for {NEVER_TAKEN_UP} seconds to write nothing"
            return
        del self.open[name]
        why = background.end(self.s["CLAUDE"], ident, self.on.of(name)[1])
        if why:
            self.failures.append(f"{name}'s background session {ident} was not ended: {why}\nTo end it:\n  {self.by_hand(name, ident)}")
            return

        def gone():
            left, unread = self.there(name)
            return not unread and all(session["short"] != ident for session in left or [])

        if background.looked_for(gone, self.sleep, background.LISTED_LOOKS):
            out.write(f"Ended {name}'s background session {ident}: the conversation is kept.\n")
            if session.get("waits"):
                out.write(f"{factorycheck.plural(session['waits'], 'message')} still lay in its queue, which claude had not taken up: read it in {before['path']}\n")
        else:
            self.failures.append(f"{name}'s background session {ident} was still listed, or the listing could not be read, "
                                 f"{background.WAIT * background.LISTED_LOOKS} seconds after claude stop: look with conduct status")

    def silence(self, name, transcript):
        """For how many seconds this run has itself seen a session's transcript to be as it is now, by a clock that stands still while the Mac sleeps: that
        nothing was written for a long time by the Mac's own clock does not say that claude had the time to act."""
        seen, since = self.watched.get(name, (None, None))
        if seen != transcript or since is None:
            since = monotonic()
            self.watched[name] = transcript, since
        return monotonic() - since

    def by_hand(self, name, ident):
        return claude_accounts.typed(self.on.of(name)[1], [self.s["CLAUDE"], "stop", ident])

    def still_open(self, seconds):
        """One line for each session that could not be ended in the time. What one that was not idle still runs is read here, and named above the line that
        would end it."""
        for name, ident in self.open.items():
            why = self.why[name]
            work = still_runs(self.not_idle[name], *self.on.of(name)) if name in self.not_idle and why != WAITS else None
            if work:
                why = f"{why}; {work}"
                self.at_work.add(name)
            how = (f"To end it once it has: conduct stop {name}" if why in (NOT_HANDED, NOT_KNOWN_HANDED) else
                   f"Answer it, then: conduct stop {name}" if why == WAITS else
                   f"To end it once that is over: conduct stop {name}; to end it now, with whatever it runs:\n"
                   f"  {self.by_hand(name, ident)}" if name in self.at_work else f"To end it:\n  {self.by_hand(name, ident)}")
            yield f"after {seconds} seconds, {name}'s background session {ident} is still open: {why}. {how}"


def run_words(seconds):
    """How long a job has run, in capitals: 3 H 6 MIN, or 2 MIN."""
    if seconds is None:
        return "FOR AN UNKNOWN TIME"
    hours, minutes = divmod(seconds // 60, 60)
    return "RUNNING " + (f"{hours} H {minutes} MIN" if hours else f"{minutes} MIN")


def until_words(until, now):
    """The end a session declared, in capitals: UNTIL 11:00 UTC, with the day when it is not today's (UNTIL 07:30 UTC ON 19 OCT)."""
    ends = datetime.datetime.strptime(until, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
    return f"UNTIL {ends:%H:%M} UTC" + ("" if ends.date() == now.date() else f" ON {ends:%d %b}".upper())


def declared_words(name, said, now):
    """What a session declared with `lobster-mail status "running: WHAT" --until TIME`, in capitals and on one line (cut at 80 characters)."""
    what = " ".join(said["what"].split()).upper()
    what = (what[:80] + "…") if len(what) > 80 else what
    return f"{name.upper()} HAS DECLARED IT IS RUNNING " + (f'"{what}" ' if what else "") + until_words(said["until"], now) + ". "


def jobs_note(names, bells, s, env, now, what, boxes=None):
    """In capitals, for each of the mailboxes a message is about to go to, what is being done under its live session (Request 100): the jobs
    moving, and those not yet known to be still (in doubt a job is working); helper agents writing inside it; an end it declared that is still
    in time. "" when there is none. Only said: nothing is refused. what says what the message asks of the session; boxes is the duty listing,
    where the declared ends are."""
    found, why = serverwaits.read(s["PS"], env)
    said = "" if found is not None else (
        f"THE PROCESS LIST COULD NOT BE READ ({why.upper()}), SO WHETHER JOBS ARE MOVING UNDER THESE SESSIONS IS NOT KNOWN. NOTHING IS REFUSED.\n")
    jobbed = found is not None and any(ownjobs.job_shell(command) for _parent, _secs, command in serverwaits.table(found).values())
    helpers_at = {}
    for store in sorted({bells.alive.on.of(name)[0]["APP_TRANSCRIPTS"] for name in names}):
        helpers_at.update(working.sessions_with_helpers(store, now, int(s["HELPER_MINUTES"]), apart=True))
    ends = {name: working.declared(((boxes or {}).get(name) or {}).get("reported"), now) for name in names}
    ends = {name: end for name, end in ends.items() if end is not None and not end["passed"]}
    if not jobbed and not helpers_at and not ends:
        return said                     # nothing anywhere: claude is not asked which sessions are alive for this
    per, helpers, flows = {}, {}, {}
    for name in names:
        there = bells.alive.there(name) or [] if jobbed or helpers_at else []
        jobs = [one for session in there if session.get("pid") for one in ownjobs.jobs_of(found, session["pid"])] if jobbed else []
        if jobs:
            per[name] = jobs
        helpers[name] = sum(helpers_at.get(session.get("id"), (0, 0))[0] for session in there)
        flows[name] = sum(helpers_at.get(session.get("id"), (0, 0))[1] for session in there)       # Request 125: a workflow's
    verdicts = moving.look(s, env, [one for jobs in per.values() for one in jobs], now)[0]
    mine_of, at = {}, 0
    for name, jobs in per.items():
        mine_of[name], at = verdicts[at:at + len(jobs)], at + len(jobs)
    for name in names:
        sentences = ""
        jobs, mine = per.get(name, []), mine_of.get(name, [])
        busy = [(one, "MOVING") for one, v in zip(jobs, mine) if v["moving"] is True]
        doubt = [(one, "NOT YET KNOWN") for one, v in zip(jobs, mine) if v["moving"] is None]
        if busy or doubt:
            count = " AND ".join(f"{len(group)} JOB{'' if len(group) == 1 else 'S'} {label}"
                                 for group, label in ((busy, "MOVING"), (doubt, "NOT YET KNOWN TO BE STILL")) if group)
            listed = "; ".join(f"JOB {one['pid']}, {run_words(one['seconds'])}, {label}" for one, label in busy + doubt)
            sentences += f"{name.upper()} HAS {count} UNDER ITS SESSION ({listed}). "
        if helpers[name]:
            apart = "" if not flows[name] else ", IN A WORKFLOW" if helpers[name] == 1 else f", {flows[name]} OF THEM IN A WORKFLOW"
            sentences += (f"{name.upper()} HAS {helpers[name]} HELPER AGENT{'' if helpers[name] == 1 else 'S'} WRITING INSIDE ITS SESSION"
                          f"{apart}. ")
        if name in ends:
            sentences += declared_words(name, ends[name], now)
        if sentences:
            said += f"{sentences}{what} NOTHING IS REFUSED: IT IS SQUIRREL'S CHOICE.\n"
    return said


def stop(a, s, env, today, out, err, sleep):
    if a.all == (a.project is not None):
        raise Stop(2, "name one project, or give --all")
    a.sent = []                 # whom a Stop is sent, or would be: conduct restart asks
    a.told, a.untold = [], []   # who was sent one, or would be; those with a duty of whom nothing else says why they were sent none
    try:
        boxes, hidden = listing_of_each(s, env, sleep)
    except Stop as stopped:
        if not a.all:
            raise
        raise Stop(stopped.code, f"{stopped.message}\nconduct: no Stop was sent to anybody. Run this again; if it fails again, stop each session in the app")
    if a.project in hidden:
        raise Stop(4, f"{a.project} was sent no Stop: {hidden[a.project]}")
    refused = {n: why for n, why in hidden.items() if a.all and not own(n, s)}          # {project: why it is sent no Stop}
    bells = Bells(s, env, "Stop", a.no_ring, beyond=getattr(a, "beyond", ()), again=True)         # conduct restart gives none: it has refused by then
    ends = Endings(s, env, sleep, a.keep)

    def finish(late=()):
        """Stop with whatever went wrong: a wait that ran out, an ending that failed, a ring that failed, or nothing."""
        if not late:
            bells.settle(sleep, out)
        would = "would be" if a.dry_run else "was"
        said = [*(f"{name} {would} sent no Stop: {why}" for name, why in refused.items()), *late, *ends.failures, *bells.failures]
        if said:
            raise Stop(4 if refused else 5 if late else NOT_ENDED if ends.failures else NOT_RUNG, "\nconduct: ".join(said))

    def asleep(entry):
        return stale(entry) and state_of(entry) == "dormant"

    def passed_over(name, entry):
        """What is said of a mailbox no Stop is sent to: with what is alive there, where that is known."""
        if name in since and a.no_ring:
            return (f"{name}: {sessions_alive(bells.alive.there(name))}, opened since the handover that waits, which is an earlier session's. It has handed "
                    "nothing over; with --no-ring it was sent no Stop.\n")
        said = bells.refused(name, entry, "stop it")
        if said and name in since:                  # one that is known to be at work is left: the run does not end well
            bells.failed.append(said.rstrip("\n"))
            return ""
        if said or not stale(entry):
            return said
        there, unread, on = bells.alive.there(name), bells.alive.unread, bells.alive.on
        if there is not None:
            return stale_words(name, entry, there, "Stop", "stop it", on.where(name, there))
        if a.all and a.no_ring and unread:
            a.untold.append(name)
            return not_known_words(name, entry, unread, "Stop")
        if asleep(entry):
            return not_watching(name, entry, on.where(name))
        if not a.all or unread or on.of(name)[0].get("UNSEEN"):         # a failure of the bells, or last_words, says it
            return None
        why = out_of_view(name, s)
        a.untold += [name] if why == IN_COWORK else []
        return not_known_words(name, entry, why, "Stop")

    listed = boxes
    boxes = {n: bells.counts(n, m) if (a.all or n == a.project) and not own(n, s) else m for n, m in listed.items()}
    earlier = {n: m["earlier"] for n, m in boxes.items() if m.get("earlier")}
    since = list(earlier)           # a session there was opened since the handover that waits: that one is no answer
    unsure = {}                     # {why it cannot be told whose the handover that waits is: of whom}
    for n, m in boxes.items():
        if m.get("unsure"):
            unsure.setdefault(m["unsure"], []).append(n)
    bells.failed += [f"a handover waits for {names[0] if len(names) == 1 else f'''{len(names)} projects ({', '.join(names)})'''}, and whether a session opened "
                     f"since is at work there is not known ({why}): no Stop was sent. Run this again, or look in the app" for why, names in unsure.items()]
    over = []
    a.boxes, a.alive = boxes, bells.alive
    if a.all:
        targets = [n for n, m in boxes.items() if not own(n, s) and bells.wants(n, m, fresh(m))]
        passed = "".join(passed_over(n, m) or "" for n, m in boxes.items() if not own(n, s) and n not in targets)
        over = [n for n, m in boxes.items() if not own(n, s) and handed_over(m) and n not in targets]
        if a.dry_run or not targets:            # else after the Stops are sent: a listing is asked for each, and nobody's Stop waits for that
            for name in over:
                ends.choose(name, out)
        if not targets and not ends.open:
            out.write(passed + ("" if bells.unseen or a.untold or since or unsure or refused else
                                "Nobody is on duty anywhere but bernstein: nothing to stop.\n"))
            finish()
            return
    else:
        if a.project not in boxes:
            raise Stop(3, f"there is no mailbox {a.project} in {s['MAIL_ROOT']}")
        if not bells.wants(a.project, boxes[a.project], fresh(boxes[a.project])):
            if handed_over(boxes[a.project]):
                ends.choose(a.project, out)
            if not ends.open:
                said = passed_over(a.project, boxes[a.project])
                if said or not bells.failures:
                    alone = ends.alone(a.project) if handed_over(boxes[a.project]) else ""
                    out.write(said or f"Nobody is on duty for {a.project}: nothing to stop.{alone}\n")
                finish()
                return
            targets, passed, over = [], "", [a.project]
        else:
            targets, passed = [a.project], ""
    a.sent = list(targets)
    bodies = {name: stop_message(today, asked_to_shorten(name, s)) for name in targets}
    note = jobs_note(targets, bells, s, env, today, "A STOP ASKS ITS SESSION TO HAND OVER AND END, AND THAT MAY END THESE JOBS.", boxes) if targets else ""
    out.write(note)                    # before anything is sent, and in the dry run too (Request 100)
    if a.dry_run:
        a.told = targets
        for body in dict.fromkeys(bodies.values()):
            out.write(f"Would send to {', '.join(name for name in targets if bodies[name] == body)}, as bernstein, subject \"Stop: hand over\":\n\n{body}\n")
        for name in targets:
            bells.would(name, boxes[name], out)
            ends.choose(name, out)
        for name in over:
            if name in ends.open:
                out.write(f"{name} has handed over already: no Stop would be sent.\n")
        for name in ends.open:
            ends.would(name, boxes[name], out)
        out.write(f"Dry run: nothing was sent{'' if targets else ' or ended'}.\n" + passed)
        finish()
        return
    prints.last_look(err)
    for name in targets:
        try:
            send(s, env, name, "Stop: hand over", bodies[name], err)
        except Stop as stopped:
            if not a.all:
                raise
            refused[name] = stopped.message         # one mailbox's trouble keeps no Stop from the others
            continue
        a.told.append(name)
        if getattr(a, "restarting", False):
            list_change(s, name, "its restart was asked for", today, err, on=True, opening=True)
        else:
            list_change(s, name, "its Stop was sent", today, err)
        out.write(f"Sent the Stop message to {name}.\n")
    for name in a.told:                # a ring takes up to a minute and a half: nobody's Stop waits for another's
        bells.ring_among(a.all, name, boxes[name], sleep, out)
        if getattr(a, "beyond", {}).get(name, False) is None:
            out.write("Whether anybody is there to read it is not known, as said above: if nobody is, it waits for the next session, and conduct cancel "
                      f"{name} takes it back within the hour.\n")
        ends.choose(name, out)
    if a.all and targets:
        for name in over:
            ends.choose(name, out)
    for name in over:
        if name in ends.open:
            out.write(f"{name} has handed over already: no Stop was sent.\n")
    out.write(passed)
    if a.wait is None and not ends.open:
        finish()
        return
    waiting, waited = END_WAIT if a.wait is None else a.wait, 0
    watched = a.told if a.wait is not None else []
    while True:
        try:
            (boxes, hidden), unread = listing_of_each(s, env, sleep), None
        except Stop as stopped:             # a look that failed ends no wait: the next one may not
            hidden, unread = {}, stopped.message
        not_known = []                      # of those opened since: whose mail did not say whether the handover that waits is a new one
        for n in [n for n in since if n not in hidden] if unread is None else ():
            try:
                answered = handed_over_since(n, boxes.get(n), earlier[n], *bells.alive.on.of(n))
            except Stop as stopped:
                answered = False
                not_known.append(f"whether {n} has handed over by now is not known ({first_line(stopped)})")
            if n in boxes and not answered:
                boxes[n] = {**boxes[n], "handover_waiting": False}
        left = [n for n in watched if not handed_over(boxes.get(n))]
        if bells.later:
            bells.look_again(sleep, out)
        if unread is None:
            ends.look(boxes, out)
        if not left and not ends.open:
            for name in watched:
                out.write(f"{name} has handed over.\n")
            finish()
            return
        if waited >= waiting:
            on_duty = [n for n in left if n not in hidden]
            late = [f"after {waiting} seconds, still on duty: {', '.join(on_duty)}"
                    + (f", when the duties were last read: they cannot be read now ({unread})" if unread else "")] if on_duty else []
            late += [f"after {waiting} seconds, whether {n} has handed over is not known: {hidden[n]}" for n in left if n in hidden]
            finish([*late, *not_known, *ends.still_open(waiting)])
        sleep(WAIT_STEP)
        waited += WAIT_STEP


def handed_over_now(name, s, env, sleep, there=()):
    """Whether a mailbox's session has handed over, read now, as it counts for the sessions alive there; None where that is not known."""
    entry = duty_now(name, s, env, sleep)
    counted = None if entry is None else as_it_counts(name, entry, there, s, env)
    return None if counted is None or counted.get("unsure") else handed_over(counted)


def duty_now(name, s, env, sleep):
    """The entry of a mailbox in the duty listing, read again; None where that cannot be read now."""
    try:
        return listing_of_each(s, env, sleep)[0].get(name)
    except Stop:
        return None


def not_known_withdrawn(name, stopped):
    """The end of a cancel that ended a process and can then not read what that one had sent."""
    return Stop(stopped.code, f"{stopped.message}\nconduct: whether a Stop had reached {name} by then is not known, and no withdrawal was sent: run conduct "
                              f"cancel {name} again")


def end_running(name, found, entry, bells, s, env, out, sleep):
    """End the conduct processes that conduct cancel found, and give the project's entry as it is after that. Stops where one does not end, and where the
    session has handed over meanwhile."""
    for pid, verb in found:
        why_not = cancelling.end(pid, sleep)
        if why_not:
            raise Stop(5, f"conduct {verb} {name} (process {pid}) {why_not}: nothing was sent; look at it, and cancel again")
        out.write(f"Ended conduct {verb} {name} (process {pid}).\n")
    if not found:
        return entry
    sleep(1)                # a lobster-mail it had begun goes on without it, and is given time to deliver
    try:
        boxes = listing_about([name], s, env, sleep)
    except Stop as stopped:
        raise not_known_withdrawn(name, stopped)
    entry = bells.counts(name, boxes.get(name) or entry)
    if entry.get("unsure"):
        raise not_known_withdrawn(name, Stop(4, f"whose the handover is that waits for {name} is not known ({entry['unsure']})"))
    if handed_over(entry):
        raise Stop(3, f"{name}'s session has handed over meanwhile: a Stop cannot be taken back, and nothing was sent. Nobody is on duty for {name}: a Start "
                      "is the way on")
    return entry


def cancel(a, s, env, today, out, err, sleep):
    """conduct cancel (PLAN.md, Settled 238; Request 116, part 1): end the `conduct stop` or `conduct restart` still running for a project,
    and send its session the notice that the Stop is withdrawn, and ring it as a Stop does. Refused where the session has handed over
    (a Stop cannot be taken back then), and where nothing was sent in the last hour and nothing runs. The processes are ended first and the duties and
    the mail read after that: until then a Stop may still go out."""
    name = a.project
    try:
        boxes = listing_about([name], s, env, sleep)
    except Stop as stopped:
        raise Stop(stopped.code, f"{stopped.message}; nothing was ended or sent")
    if own(name, s):
        raise Stop(3, f"{NEVER}: there is nothing to cancel")
    if name not in boxes:
        raise Stop(3, f"there is no mailbox {name} in {s['MAIL_ROOT']}: nothing was ended or sent")
    bells = Bells(s, env, "withdrawal", a.no_ring)
    entry = bells.counts(name, boxes[name])
    if entry.get("unsure"):
        raise Stop(4, f"a handover waits for {name}, and whether it is that of its session now is not known ({entry['unsure']}): nothing was ended or sent. "
                      "Run this again, or look with conduct status")
    if handed_over(entry):
        raise Stop(3, f"{name}'s session has handed over already: a Stop cannot be taken back, and nothing was ended or sent. "
                      "A Start is the way on")
    text, why = watches.read(s["PS"], env)
    found = cancelling.running(text, name) if text is not None else []
    for pid in cancelling.running_for_all(text or ""):
        out.write(f"A conduct stop --all is running (process {pid}) and is not ended by this: it goes on, and may ring {name} again. End it yourself if "
                  "nobody is to stop.\n")
    if not a.dry_run:
        entry = end_running(name, found, entry, bells, s, env, out, sleep)
    try:
        mail = listed_mail(s, env, name, closed=True)
    except Stop as stopped:
        raise stopped if a.dry_run or not found else not_known_withdrawn(name, stopped)
    # what went while it was being ended has a time after `today`, by a second or two
    stop = cancelling.newest_stop(mail, today + datetime.timedelta(minutes=1) if found and not a.dry_run else today, name)
    if stop is None and not found:
        lead = f"nothing was sent to {name} by a Stop or a Restart in the last hour"
        if text is None:
            raise Stop(4, f"{lead}, but the processes on this Mac could not be listed ({why}): whether a conduct stop or restart for {name} is running is not "
                          "known: look, and end it yourself")
        raise Stop(3, f"{lead}: there is nothing to cancel")
    body = cancelling.withdrawal(stop) if stop else None
    already = cancelling.withdrawn(mail, stop) if stop else None            # a second cancel does not withdraw the Stop twice
    said_already = f"The Stop of {stop.at:%H:%M}Z ({stop.id}) was withdrawn already ({already}): no second withdrawal " if already else ""
    if a.dry_run:
        if text is None:
            out.write(f"The processes on this Mac could not be listed ({why}): whether a conduct stop or restart for {name} is running is not known, "
                      "and none would be ended.\n")
        for pid, verb in found:
            out.write(f"Would end conduct {verb} {name} (process {pid}).\n")
        if already:
            out.write(said_already + "would be sent.\n")
        elif body:
            out.write(f"Would send to {name}, as bernstein, subject \"{cancelling.SUBJECT}\":\n\n{body}\n")
            bells.would(name, entry, out)
        out.write("Dry run: nothing was ended, sent or rung.\n")
        return
    if text is not None and not found:
        out.write(f"No conduct stop or restart for {name} is running.\n")
    if stop is None:
        out.write(f"Nothing was sent to {name} by a Stop or a Restart in the last hour, so no withdrawal was sent.\n")
        return
    if already:
        out.write(said_already + "was sent.\n")
    else:
        send(s, env, name, cancelling.SUBJECT, body, err)
        list_change(s, name, "its Stop was withdrawn", today, err, on=True)
        closed = ", which its session had closed already," if stop.closed else ""
        out.write(f"Sent the withdrawal of the Stop of {stop.at:%H:%M}Z ({stop.id}){closed} to {name}.\n")
        bells.ring(name, entry, out)
    if text is None:            # said first, and with its own code: a ring that failed as well is the smaller matter
        bells.undone.insert(0, f"the processes on this Mac could not be listed ({why}), so nothing was ended: if a conduct stop or restart for "
                               f"{name} is still running, end it yourself")
    bells.finish()


def not_gone(name, duty, s, env):
    """Why a fresh duty cannot be taken for a session that is gone (PLAN.md, "`conduct reset` for a fresh duty whose
    session is gone", Settled 189), or None when it can: held by the Mac, the project's session a Claude Code one,
    no session alive in its folder and no mail watch running for it, each known for certain."""
    if duty.get("holder") != ON_THE_MAC:
        return f"its duty is held by a Claude Cowork session ({duty.get('holder')}), which nothing on this Mac can see"
    try:
        project = find_project(name, s["NON_CODE_DIR"], s["CODE_DIR"], env["HOME"])
    except ProjectRefused as why:
        return f"its project cannot be read ({why}), so whether its session is alive is not known"
    if project.session == "cowork":
        return "it runs as a Claude Cowork session, which nothing on this Mac can see"
    found, why = own_sessions(s, env)
    if found is None:
        return f"the listing of live sessions could not be read ({why}), so whether its session is alive is not known"
    there = live.there(found, project.folder)
    if there:
        return sessions_alive(there)
    text, why = watches.read(s["PS"], env)
    if text is None:
        return f"the processes on this Mac could not be listed ({why}), so whether a mail watch is running is not known"
    running = watches.found(text, name)
    if running:
        return ("a mail watch is running" if len(running) == 1 else f"{len(running)} mail watches are running") + (
            " for it on this Mac ({})".format("; ".join(f"process {pid}: {command}" for pid, command in running)))
    return None


NOT_GIVEN_UP = re.compile(r"^Nothing released: (.*)$", re.MULTILINE)
GIVEN_UP = re.compile(r"^Duty for \S+ released by ", re.MULTILINE)


def given_up(said, name, s, env, err, sleep):
    """What became of the duty once lobster-mail's handover had delivered its note: (True, None) given up; (False, None) it had ended by then;
    (False, why) somebody holds it, or may. said: what run gave: its words, or (DELIVERED, detail) where the note's own copy could not be kept, which
    says nothing of the duty. Where that is so, or the words are none that are known here, the duty is read again."""
    if isinstance(said, tuple):
        err.write(f"conduct: the note reached {name}, but the copy in its sent/ could not be kept (lobster-mail exit {DELIVERED}); it was not left again\n"
                  f"  {said[1]}\n")
    else:
        kept = NOT_GIVEN_UP.search(said)
        if kept:
            return False, None if kept[1].startswith("nobody is on duty") else kept[1]
        if GIVEN_UP.search(said):
            return True, None
    entry = duty_now(name, s, env, sleep)
    if entry is None:
        raise Stop(4, f"whether {name} is reset is not known: the note is left, and the duties could not be read again. Look with conduct status")
    held = entry.get("duty")
    return held is None, f"{held['holder']} is on duty" if held else None


def reset(a, s, env, today, out, err, sleep):
    note = None
    if a.handover is not None:
        try:
            with open(a.handover, encoding="utf-8") as f:
                note = f.read()
        except UnicodeDecodeError:
            raise Stop(2, f"the handover note {a.handover} is not plain UTF-8 text")
        except OSError:
            raise Stop(2, f"the handover note {a.handover} cannot be read")
        if not note.strip():
            raise Stop(2, f"the handover note {a.handover} is empty")
    boxes = listing(s, env, sleep)
    if a.project not in boxes:
        raise Stop(3, f"there is no mailbox {a.project} in {s['MAIL_ROOT']}")
    folder = folder_on_the_mac(a.project, s) if s["ACCOUNTS"] else None
    if folder:
        left = "nothing was closed, given up or sent"
        why = refuse_elsewhere(a.project, folder, s, env, left, out).own_unread
        if why:
            raise Stop(4, f"whether a session is alive in the folder of {a.project} is not known ({why}): one may be at work there, and its duty is not "
                          f"cleared from under it; {left}")
    duty = boxes[a.project].get("duty")
    on_duty = fresh(boxes[a.project])
    if on_duty:
        why = not_gone(a.project, duty, s, env)
        if why:
            raise Stop(3, f"a session is on duty for {a.project} ({duty['holder']}, last beat {duty['last_beat']}): "
                          f"reset is for a session that is gone, and {why}. Use conduct stop; or, if that session has "
                          "just died, run reset again once its duty has gone stale")
    closing = [m for box in ("new", "open") for m in conduct_mail(s, env, a.project, box)]
    there = None                        # the sessions alive in its folder, where that was looked at and is known
    if duty is None:
        out.write(f"{a.project}: nobody is on duty.\n")
    elif on_duty:
        out.write(f"{a.project}: {duty['holder']} is on duty, fresh (last beat {duty['last_beat']}), but no session is "
                  "alive in its folder and no mail watch is running for it on this Mac: its session is gone, which is "
                  "what reset is for.\n")
    else:
        out.write(f"{a.project}: {duty['holder']} is on duty but stale (last beat {duty['last_beat']}).")
        state = state_of(boxes[a.project])
        alive = Alive(s, env)
        there = alive.there(a.project)
        if alive.unread:
            out.write(f" Whether a session is alive in its folder is not known ({alive.unread}): one may be at work there. Look in the app, or run this "
                      "again, before you reset it.")
        if there:
            one, words = len(there) == 1, sessions_alive(there)
            where = claude_accounts.where(claude_accounts.of_run(s), there)
            there_too = f", or stop {'it' if one else 'them'} there," if where == "in the app" else ""
            out.write(f" {words[0].upper()}{words[1:]}, not "
                      "watching mail. Reset is for a session that is gone: speak to "
                      f"{'that session' if one else 'them'} {where}{there_too} before you reset it.")
        elif there is not None:
            out.write(" No session is alive in its folder: it ended without a handover, which is what reset is "
                      "for.")
        elif state == "dormant" and duty.get("holder") == ON_THE_MAC:
            out.write(" It reported itself dormant. A dormant session on the Mac keeps a quiet watch that keeps "
                      "its duty fresh, so a stale duty means that watch has ended: the session is gone, the Mac "
                      "slept, or it was made dormant before 16 November 2026. Look at it in the app, and reset it "
                      "only if that session is gone.")
        elif state == "dormant":
            out.write(" It reported itself dormant: a dormant session is still open in the app, so reset it only "
                      "if that session is gone.")
        elif state == "quiet":
            out.write(" Its mail pace is relaxed, at which a live session's duty is stale between turns, so reset "
                      "it only if that session is gone.")
        out.write("\n")
    if duty is None and not closing and note is None:
        out.write(f"Nothing to reset for {a.project}: no message from conduct waits in its mailbox, and no note "
                  "was given to pass on.\n")
        return
    holder = duty["holder"] if duty else "conduct-reset"
    if a.dry_run:
        if closing:
            out.write(f"Would close in {a.project}'s mailbox, as {a.project}:\n")
            out.write("".join(f"  {ident} (\"{subject}\")\n" for ident, subject in closing))
        else:
            out.write(f"Would close nothing: no message from conduct waits in {a.project}'s mailbox.\n")
        if duty:
            out.write(f"Would give up the duty of {holder} and leave this note for {a.project}'s next session, as "
                      "its handover:\n\n")
        else:
            out.write(f"Would leave this note for {a.project}'s next session, as its handover (nobody is on duty, "
                      "so no duty is given up):\n\n")
        out.write(f"{reset_note(today, closing, duty, note)}\n")
        out.write("Dry run: nothing was closed, given up or sent.\n")
        return
    closed = []
    prints.last_look(err)
    try:
        for ident, subject in closing:
            run([s["LOBSTER_MAIL"], "done", "--as", a.project, ident, "--root", s["MAIL_ROOT"]], env,
                f"lobster-mail done {ident} for {a.project}")
            closed.append((ident, subject))
            out.write(f"Closed in {a.project}'s mailbox: {ident} (\"{subject}\")\n")
        said = run([s["LOBSTER_MAIL"], "handover", "--as", a.project, "--session", holder, "--root", s["MAIL_ROOT"], "-"],
                   env, f"lobster-mail handover for {a.project}", stdin=reset_note(today, closed, duty, note), also_fine=(DELIVERED,))
    except Stop as stopped:
        count = f"{len(closed) or 'No'} message{' was' if len(closed) == 1 else 's were'} closed"
        if isinstance(stopped, PerhapsArrived):
            raise Stop(stopped.code, f"{stopped.message}\n  {count}. Look in {os.path.join(s['MAIL_ROOT'], a.project, 'new')} before you run conduct reset "
                                     f"{a.project} again: where a handover of now lies there the note was left, and a second reset would leave a second one"
                                     + (f"; conduct status says whether the duty of {holder} was given up" if duty else ""))
        were = "Nothing was closed and" if not closed else f"{count}, but"
        stands = f"; the duty of {holder} stands" if duty else ""
        raise Stop(stopped.code, f"{stopped.message}\n  {were} no note was left{stands}. Run conduct reset "
                                 f"{a.project} again when the cause is mended")
    gave, why = given_up(said, a.project, s, env, err, sleep)
    left = f"Left a note for {a.project}'s next session"
    if note is not None:
        left += f", with the note from {a.handover}"
    if duty and gave:
        left += f"{',' if note is not None else ''} and gave up the duty of {holder} (last beat {duty['last_beat']})"
    elif duty and not why:
        left += f"; the duty of {holder} had ended by then"
    out.write(left + ".\n")
    if why:
        raise Stop(3, f"{a.project} is not reset: its duty was not given up ({why}). Somebody may have come meanwhile: look with conduct status. The note "
                      "waits in its mailbox; a second reset would leave a second one")
    if there:
        still, it = ("that session is", "it") if len(there) == 1 else ("those sessions are", "them")
        where = claude_accounts.where(claude_accounts.of_run(s), there)
        ends = len(there) == 1 and otheraccounts.in_the_background(there[0])         # what conduct stop can end
        first = (f"stop {it} in the app first" if where == "in the app" else f"end it first, with conduct stop {a.project}" if ends else
                 f"close {it} {where} first")
        out.write(f"{a.project} is reset. conduct start {a.project} is refused while {still} alive: {first}.\n")
    else:
        out.write(f"{a.project} is reset: conduct start {a.project} will start it afresh.\n")


def finish(a, s, env, today, out, err, sleep):
    boxes = listing(s, env, sleep)
    if a.project not in boxes:
        raise Stop(3, f"there is no mailbox {a.project} in {s['MAIL_ROOT']}")
    try:
        project = find_project(a.project, s["NON_CODE_DIR"], s["CODE_DIR"], env["HOME"])
    except ProjectRefused as why:
        raise Stop(3, str(why))
    if project.kind != "feeler":
        raise Stop(3, f"{a.project} is not a feeler: finish is for a one-off project; use stop")
    if not fresh(boxes[a.project]) and (a.project not in a.beyond or handed_over(boxes[a.project])):
        out.write(f"Nobody is on duty for {a.project}: nothing to finish.\n")
        return
    body = finish_message(today)
    out.write(jobs_note([a.project], Bells(s, env, "Finish", True), s, env, today,
                        "A FINISH ASKS ITS SESSION TO WRITE UP AND HAND OVER, AND THAT MAY END THESE JOBS.", boxes))     # Request 100
    if a.dry_run:
        out.write(f"Would send to {a.project}, as bernstein, subject \"Finish: write up and hand over\":\n\n{body}\n")
        out.write("Dry run: nothing was sent.\n")
        return
    prints.last_look(err)
    send(s, env, a.project, "Finish: write up and hand over", body, err)
    list_change(s, a.project, "its Finish was sent", today, err)
    out.write(f"Sent the Finish message to {a.project}.\n")


def asked_to_finish(name, s, env, now):
    """"asked to finish at TIME: ..." where bernstein's Finish to a feeler still stands (succession.finish_stands), what is to be done instead of a
    restart with it; None where none does. Its closed mail is read too, since a feeler closes the Finish as it ends. Stop where it cannot be read."""
    at = succession.finish_stands(listed_mail(s, env, name, closed=True))
    if at is None:
        return None
    return (f"asked to finish {'at ' if succession.when(at) else ''}{succession.said(at, now)}: start it with conduct start if there is more "
            "to do")


def refuse_finished(name, s, env, now, left):
    """Stops the restart of a feeler that was asked to finish, or of which that cannot be told. left: how things are left, for the end of the message."""
    try:
        asked = asked_to_finish(name, s, env, now)
    except Stop as stopped:
        raise Stop(stopped.code, f"{stopped.message}\nconduct: whether {name} was asked to finish is not known: {left}")
    if asked:
        raise Stop(3, f"{name} was {asked}: {left}")


def targets_for(a, s, env, sleep, what, bells, stale_too=False):
    """(the mailboxes a stop-like verb acts on, None, the duty listing), or (None, the words that say there
    is nothing to do, the listing). Those whose session is to be rung are among them."""
    if a.all == (a.project is not None):
        raise Stop(2, "name one project, or give --all")
    try:
        boxes, hidden = listing_of_each(s, env, sleep)
    except Stop as stopped:
        if not a.all:
            raise
        raise Stop(stopped.code, f"{stopped.message}\nconduct: no {bells.kind} was sent to anybody. Run this again")
    if a.project in hidden:
        raise Stop(4, f"{a.project} was sent no {bells.kind}: {hidden[a.project]}")
    doubted = [f"{n} {'would be' if a.dry_run else 'was'} sent no {bells.kind}: {why}" for n, why in hidden.items() if a.all and not own(n, s)]
    bells.undone += doubted
    a.boxes, a.alive, a.told, a.untold = boxes, bells.alive, [], []         # for last_words; told: who was sent the message, or would be

    def on_duty(entry):
        return entry.get("duty") is not None if stale_too else fresh(entry)

    if a.all:
        found = [n for n, m in boxes.items() if not own(n, s) and bells.wants(n, m, on_duty(m))]
        if not found:
            nobody = "Nobody else is known to be on duty" if doubted else "Nobody is on duty"
            return None, f"{nobody} anywhere but bernstein: nothing to {what}.\n", boxes
        return found, None, boxes
    if a.project not in boxes:
        raise Stop(3, f"there is no mailbox {a.project} in {s['MAIL_ROOT']}")
    if not bells.wants(a.project, boxes[a.project], on_duty(boxes[a.project])):
        return None, f"Nobody is on duty for {a.project}: nothing to {what}.\n", boxes
    return [a.project], None, boxes


def holder_of(entry):
    """Who holds a mailbox's duty, as the duty listing names the session: mac, device, or anything else."""
    return (entry.get("duty") or {}).get("holder")


def watch_of(name, entry, s, bells):
    """The quiet watch for a mailbox whose session is on the Mac (one that is rung is), or None for any other."""
    on_the_mac = holder_of(entry) == ON_THE_MAC or bells.look(name, entry)[0] == RING
    return quiet_watch(name, s["LOBSTER_MAIL"], s["MAIL_ROOT"]) if on_the_mac else None


def other_session(entry, would=False):
    """What is said of a session that is neither on the Mac nor a Cowork one: it gets the words that work anywhere."""
    holder = holder_of(entry)
    if holder in (ON_THE_MAC, "device"):
        return ""
    return (f" Its session is named {json.dumps(str(holder), ensure_ascii=False)}, which is neither mac nor device, "
            f"so it {'would be' if would else 'was'} sent the words for a session that cannot keep a watch.")


WAKE_WAITS = (" It is not watching mail (a Claude Cowork session, or one whose watch has stopped), so it reads the "
              "Wake when Squirrel next types to it.")


def pace(s, env, name, level):
    run([s["LOBSTER_MAIL"], "pace", "--as", name, level, "--root", s["MAIL_ROOT"]], env, f"lobster-mail pace {level}")


def dormant(a, s, env, today, out, err, sleep):
    """Send each session on duty the Dormant message. A session on the Mac is told to keep a quiet watch for
    bernstein's mail, and its pace is left alone (a pace that changes ends a running watch); any other
    session is told to stop watching, and its pace is set to relaxed."""
    bells = Bells(s, env, "Dormant", a.no_ring, beyond=a.beyond, again=True)
    found, nothing, boxes = targets_for(a, s, env, sleep, "make dormant", bells)

    if a.all:
        passed = bells.passed_over_of_all(a, boxes, found or (), "make it dormant")
    else:
        passed, nothing = "", (bells.passed_over(a, a.project, boxes[a.project], "make it dormant")
                               or (nothing if not bells.failures else "")) if nothing else None
    if nothing is not None:
        out.write(passed + ("" if bells.unseen else nothing))
        bells.finish()
        return
    out.write(jobs_note(found, bells, s, env, today, "A DORMANT MESSAGE ASKS ITS SESSION TO STOP WATCHING MAIL, WHICH MAY NOT END THESE JOBS BUT "
                                                      "MEANS IT WILL NOT NOTICE WHEN THEY DO.", boxes))
    if a.dry_run:
        a.told = found
        for name in found:
            watch = watch_of(name, boxes[name], s, bells)
            out.write(f"Would send to {name}, as bernstein, subject \"Dormant: stop watching mail until Squirrel is "
                      f"back\":\n\n{dormant_message(name, today, watch=watch)}\n")
            if watch:
                out.write(f"Would leave the pace of {name} as it is: a session on the Mac keeps a quiet watch.\n")
            else:
                out.write(f"Would set the pace of {name} to relaxed.{other_session(boxes[name], would=True)}\n")
            bells.would(name, boxes[name], out)
        out.write("Dry run: nothing was sent or set.\n" + passed)
        bells.finish()
        return
    prints.last_look(err)
    for name in found:
        watch = watch_of(name, boxes[name], s, bells)
        if not bells.attempt(a.all, f"{name} was sent no Dormant", functools.partial(
                send, s, env, name, "Dormant: stop watching mail until Squirrel is back", dormant_message(name, today, watch=watch), err)):
            continue
        a.told.append(name)
        list_change(s, name, "its Dormant was sent", today, err)
        if watch:
            out.write(f"Sent the Dormant message to {name}, a session on the Mac: it keeps a quiet watch for "
                      "bernstein's mail, and its pace is left as it is.\n")
        elif bells.attempt(a.all, f"{name} was sent the Dormant message, but its pace was not set to relaxed", functools.partial(pace, s, env, name, "relaxed")):
            out.write(f"Sent the Dormant message to {name} and set its pace to relaxed.{other_session(boxes[name])}\n")
        bells.ring_among(a.all, name, boxes[name], sleep, out)
    out.write(passed)
    bells.settle(sleep, out)
    bells.finish()


def wake(a, s, env, today, out, err, sleep):
    """Send each session the Wake message, its pace set back to normal first. A dormant session's duty may be
    stale, so stale duties count too. The pace of a session on the Mac is set only if it is relaxed (it was
    made dormant on the old words): otherwise it keeps a quiet watch, which a pace that changed would end
    before the Wake is read. A session that is not on the Mac, or whose duty is stale, is not watching:
    the command says its Wake waits."""
    bells = Bells(s, env, "Wake", a.no_ring, beyond=a.beyond, again=True)
    found, nothing, boxes = targets_for(a, s, env, sleep, "wake", bells, stale_too=True)
    if nothing:
        said = bells.refused_of_all(a, boxes, (), "wake it") if a.all else bells.refused(a.project, boxes[a.project], "wake it")
        out.write((said or "") + ("" if bells.unseen or said and not a.all else nothing))
        bells.finish()
        return

    def plan(name):
        """(the pace as it is, whether to set it to normal, the words if the Wake will wait)."""
        entry = boxes[name]
        now = entry.get("pace") or "normal"
        rung = bells.look(name, entry)[0] == RING
        on_the_mac = rung or holder_of(entry) == ON_THE_MAC
        return now, not on_the_mac or now == "relaxed", "" if rung or on_the_mac and fresh(entry) else WAKE_WAITS

    if a.dry_run:
        a.told = found
        for name in found:
            now, set_it, waits = plan(name)
            if set_it:
                out.write(f"Would set the pace of {name} to normal, then send to it, as bernstein, subject \"Wake: "
                          f"watch mail again\":\n\n{wake_message(name, today)}\n")
            else:
                out.write(f"Would send to {name}, as bernstein, subject \"Wake: watch mail again\", leaving its pace "
                          f"at {now}:\n\n{wake_message(name, today)}\n")
            if waits:
                out.write(waits.strip() + "\n")
            bells.would(name, boxes[name], out)
        out.write("Dry run: nothing was sent or set.\n" + bells.refused_of_all(a, boxes, found, "wake it"))
        if bells.undone:
            bells.finish()
        return
    for name in found:
        now, set_it, waits = plan(name)
        if set_it and not bells.attempt(a.all, f"{name} was sent no Wake, and its pace was not set to normal", functools.partial(pace, s, env, name, "normal")):
            continue
        if not bells.attempt(a.all, f"{name} was sent no Wake", functools.partial(send, s, env, name, "Wake: watch mail again", wake_message(name, today), err)):
            continue
        a.told.append(name)
        list_change(s, name, "its Wake was sent", today, err, on=True)
        if set_it:
            out.write(f"Set the pace of {name} to normal and sent the Wake message.{waits}\n")
        else:
            out.write(f"Sent the Wake message to {name}; its pace was left at {now}.{waits}\n")
        bells.ring_among(a.all, name, boxes[name], sleep, out)
    out.write(bells.refused_of_all(a, boxes, found, "wake it"))
    bells.settle(sleep, out)
    bells.finish()


def dream(a, s, env, now, out, err, sleep):
    """Send each session on duty the Dream message. It sets no pace: the session goes dormant itself at the end."""
    if not 5 <= a.minutes <= 240:
        raise Stop(2, f"--minutes must be from 5 to 240, not {a.minutes}")
    if a.until_work and a.then:
        raise Stop(2, "--until-work goes back to its ordinary work at the end: it takes no --then")
    a.then = "work" if a.until_work else a.then or "dormant"
    bells = Bells(s, env, "Dream", a.no_ring, beyond=a.beyond, again=True)
    found, nothing, boxes = targets_for(a, s, env, sleep, "dream", bells)

    def passed_over(found):
        """Who is not sent to, in a run for everybody; with --no-ring as before the doorbell, so that claude is not run for it."""
        if a.no_ring:
            return bells.refused_of_all(a, boxes, found, "dream")
        return bells.passed_over_of_all(a, boxes, found, "send it the Dream") if a.all else ""
    if nothing:
        said = passed_over(()) if a.all else bells.refused(a.project, boxes[a.project], "dream")
        if said or not bells.failures:
            out.write((said or "") + (nothing if a.all or not said else ""))
        bells.finish()
        return
    subject = dream_subject(now, a.minutes)
    ends = Endings(s, env, sleep, a.then != "stop")

    def body_for(name):
        return dream_message(name, now, a.minutes, a.then, watch=watch_of(name, boxes[name], s, bells), shorten=asked_to_shorten(name, s))

    def later(name):
        """dream --then stop hands over long after this command has gone: the line that then ends a background session."""
        there = None if ends.keep else ends.there(name)[0]
        if there and any(session["kind"] == "background" for session in there):
            out.write(f"When {name} has handed over, end its background session with: conduct stop {name}\n")

    if a.dry_run:
        a.told = found
        for name in found:
            out.write(f"Would send to {name}, as bernstein, subject \"{subject}\":\n\n"
                      f"{body_for(name)}\n")
            bells.would(name, boxes[name], out)
            later(name)
        out.write("Dry run: nothing was sent.\n" + passed_over(found))
        bells.finish()
        return
    after = {"dormant": "then dormant", "stop": "then hand over and stop",
             "work": "breaking off for real work, then back to its ordinary work"}[a.then]
    for name in found:
        body = body_for(name)
        if not bells.attempt(a.all, f"{name} was sent no Dream", functools.partial(send, s, env, name, subject, body, err)):
            continue
        a.told.append(name)
        if a.then != "work":
            list_change(s, name, "its Dream was sent", now, err)
        out.write(f"Sent the Dream message to {name}: until {until(now, a.minutes)}, {after}.\n")
        bells.ring_among(a.all, name, boxes[name], sleep, out)
        later(name)
    out.write(passed_over(found))
    bells.settle(sleep, out)
    bells.finish()


def working_of(row, jobs, said, s, now, store, processes):
    """`live.working` of a row with a live session (Request 100, slice 2): what `working.verdict` says of its jobs (with how they move: said,
    one for each of jobs), the helper agents writing, a declared end, and its waits on the server. The session's transcript, in store, is read only for a
    job that counts, for that job's description. Beside it `runs`: every command and helper agent that ending the session may end too, whether seen to
    move or not, as conduct stop counts them; None where that is not known. processes: what serverwaits.read printed, or None."""
    ident = row["live"].get("id")
    seen = [dict(one, seconds=job["seconds"]) for job, one in zip(jobs, said)]
    whats = {one["pid"]: working.description_of(store, ident, job["command"])
             for job, one in zip(jobs, seen) if one["moving"] is not False or one["still_minutes"] is not None}
    helpers, flows = working.helpers_writing(store, ident, now, int(s["HELPER_MINUTES"]), apart=True)
    found = working.verdict(seen, whats, helpers, working.declared(row["reported"], now), row["server_waits"] or [],
                            row.get("card_places") or [], workflow_helpers=flows)
    known = processes is not None and row["live"].get("pid") in serverwaits.table(processes)
    return {**found, "runs": {"jobs": [{"seconds": job["seconds"], "what": whats.get(job["pid"])} for job in jobs if not ownjobs.keep_warm(job)],
                              "helpers": working.helpers_unfinished(store, ident)} if known else None}


def unopened(row, s, env, now, err):
    """`start_waiting` of a row (Request 140): {"sent", "link"} of the newest Start from bernstein still unread in the mailbox of a project whose
    session runs in Claude Code and has none alive, so that its form still waits for Squirrel; or None, as while that Start may be start_session's. A mailbox that cannot be read is said."""
    name = row["mailbox"]
    if row["runs_in"] != "code" or row["live"] is not None or row.get("live_unread") or not row["new"] or row.get("account"):
        return None             # a form opens on the app's own account, which is the first's
    try:
        mail = json.loads(run([s["LOBSTER_MAIL"], "check", "--as", name, "--json", "--root", s["MAIL_ROOT"]], env, f"lobster-mail check for {name}"))
        sent = [m["date"] for m in mail if m["from"] == "bernstein" and m["subject"] == f"Start: {name}" and succession.when(m["date"])]
        project = find_project(name, s["NON_CODE_DIR"], s["CODE_DIR"], env["HOME"])
    except (Stop, ValueError, KeyError, TypeError) as why:
        err.write(f"conduct status: whether a Start waits unopened for {name} is not known (its mailbox could not be read: {why})\n")
        return None
    last = max(sent, key=succession.when, default=None)
    if last is None or left_to_tool(s, name, succession.when(last), now):
        return None
    return {"sent": last,
            "link": link_for(project, s["MAIL_ROOT"], os.path.dirname(s["LOBSTER_MAIL"]), session_name(name, now))}


def growing_now(fast, ident, alive):
    """What is said of a row's session that grows fast, or None; alive: its live row, or None. One that has gone grows no more."""
    return fast.get(ident) if alive else None


def fast_now(s):
    """{a session's id: {"since", "rate"}} of those that the last look of conduct check found growing fast (Request 150); {} where it keeps nothing, or
    no budget is set."""
    if not int(s["GROWTH_BUDGET"]):
        return {}
    try:
        with open(s["CHECK_STATE"], encoding="utf-8") as f:
            return growth.growing(f.read())
    except (OSError, ValueError):
        return {}


def standing(s, starts, figure, ident, name, folder):
    """A session's figure with its true start-up (Request 148) and, as `budget`, where it stands against the three budgets; as it is where it has no
    measures. starts (startups.Starts) reads the beginning of its transcript."""
    if not figure or "startup" not in figure:
        return figure
    figure = tokenbudget.with_start_up(figure, starts.of(ident, name, folder))
    return dict(figure, budget=tokenbudget.verdict(figure, int(s["STARTUP_BUDGET"]), int(s["REQUEST_BUDGET"]), int(s["FIXED_LOAD_BUDGET"])))


def status(a, s, env, now, out, err, sleep):
    """Print what every mailbox's session is doing, joined with its project. It reads only: one duty listing
    from lobster-mail, each project's lobster.conf, the desktop app's own files for each session and how
    full its context window is, the listing of the sessions alive on the Mac that `claude agents --json`
    prints, and with --json the lists of a feeler's mail where a Restart hangs on them. Nothing is sent, set or opened, and nothing written but what it keeps for its next look (LOOKS and FIGURES)."""
    if getattr(a, "server", False) and not a.json:
        raise Stop(2, "--server goes with --json (conduct status --json --server)")
    skipped = []
    boxes = listing(s, env, sleep, skipped)
    sight = Sight(s, env, accounts_in_use(boxes, s, env["HOME"]))
    why, alive = sight.whys[""], sight.own if sight.any_read() else None
    looked = {}

    def folder_of(name):
        """The folder of a mailbox whose project start would refuse, if it has one."""
        try:
            found = find_folder(name, s["NON_CODE_DIR"], s["CODE_DIR"])
        except ProjectRefused:
            return None
        return found[0] if found else None

    figures = Figures(s["SESSION_CHECK"], env, int(s["CONTEXT_WINDOW"]), int(s["CONTEXT_WARN"]))      # Settled 210
    kept = KeptFigures(figures, sight.place, s["FIGURES"])                       # asked only for a transcript that has changed (Request 144)

    def ident_of(session, live_row):
        """The id of the transcript of a row's session: that of the session alive in its folder (a desktop one or a background
        one), else the one the app's record of a Claude Code session names (a Cowork session's id is not the kind that record has, so it has none)."""
        ident = (live_row or {}).get("id")
        if not (isinstance(ident, str) and TRANSCRIPT_ID.fullmatch(ident)):
            ident = cli_id_of(s["APP_SESSIONS"], session.get("id") if isinstance(session, dict) else None)
        return ident

    def context_of(session, live_row):
        """The figure of a row's session. Where some account was not seen, one that is not listed may be alive: its process number is then not known."""
        return kept.of(ident_of(session, live_row), (live_row or {}).get("pid") if live_row or sight.whole() else UNKNOWN)

    def finished_of(name):
        """Why a feeler is offered no Restart because of a Finish to it, or None."""
        try:
            asked = asked_to_finish(name, s, env, now)
        except Stop:
            return f"{FINISH_UNKNOWN} (its mailbox could not be read)"
        return asked and f"it was {asked}"
    names = {os.path.realpath(folder): name for name in boxes for folder in [folder_of(name)] if folder}
    rows = status_rows(boxes, lambda name: find_project(name, s["NON_CODE_DIR"], s["CODE_DIR"], env["HOME"]),
                       sessions=app_sessions(s["APP_SESSIONS"], sight.store_of, names), folder_of=folder_of,
                       seen=(lambda folder, account: otheraccounts.seen_in(sight, folder, account)) if sight.accounts else None,
                       cannot=lambda account: next((why for why, surely in [unusable(account, s, env)] if surely), None),
                       counts=lambda name, entry, there: as_it_counts(
                           name, entry, there, {**s, "APP_TRANSCRIPTS": sight.store_of(there[0]["id"])} if there else s, env),
                       cowork=cowork_sessions(s["APP_COWORK_SESSIONS"]),
                       context=context_of,
                       alive=alive, looked=looked, links=background.known(s["BACKGROUND_LINKS"]),
                       finished=finished_of if a.json else None,            # the text shows no offers, so no mail is read for it
                       reply=lambda ident: dict(
                           reply_of(sight.store_of(ident), ident),
                           **stuck.asked_of(stuck.reply_end(sight.store_of(ident), ident))))
    starts = startups.Starts(sight.store_of, env["HOME"])
    fast = fast_now(s)
    for row in rows:
        if row["context"]:
            ident = ident_of(row["session"], row["live"])
            row["context"] = standing(s, starts, row["context"], ident, row["mailbox"], row["folder"])
            if "start" in row["context"]:           # a figure of its own, not the one that is kept
                row["context"]["growing"] = growing_now(fast, ident, row["live"])
    unkept = kept.keep(all_asked=sight.whole())
    if unkept:
        err.write(f"conduct status: {unkept}\n")
    if figures.why:
        err.write(f"conduct status: the context figures are not known ({figures.why})\n")
    if why is not None:
        err.write(f"conduct status: the listing of live sessions could not be read ({why}): nothing is said of "
                  "which sessions are alive.\n")
    say_unseen("status", sight, err)
    if a.json:
        processes, unread = serverwaits.read(s["PS"], env)          # Settled 191: --json only
        waits = {} if processes is None else serverwaits.find(
            processes, {name: {session["pid"] for session in there if session["pid"]} for name, there in looked.items()},
            set(boxes), now)
        jobs_of, said_of = {}, {}
        problem = accounts.settle(s["LOOKS"], [row["session"] for row in rows])      # Request 107: a keep-warm turn's account is passed over
        if problem is not None:
            err.write(f"conduct status: {problem}\n")
        for row in rows:
            row["server_waits"] = None if processes is None else waits.get(row["mailbox"], [])
            if row["live"] is not None:
                row["live"]["own_jobs"] = None if processes is None else ownjobs.of(processes, row["live"].get("pid"))
                if processes is not None:
                    jobs_of[row["mailbox"]] = ownjobs.jobs_of(processes, row["live"].get("pid"))
        if jobs_of:           # Request 100: whether the jobs are moving, by two looks (the last one kept in LOOKS)
            every = [one for found in jobs_of.values() for one in found]
            verdicts, net_why, problem = moving.look(s, env, every, now)
            if problem is not None:
                err.write(f"conduct status: {problem}\n")
            limits, at = moving.limits_of(s), 0
            for row in rows:
                if row["mailbox"] not in jobs_of:
                    continue
                mine = [moving.said(v, limits) for v in verdicts[at:at + len(jobs_of[row["mailbox"]])]]
                said_of[row["mailbox"]] = mine
                at += len(jobs_of[row["mailbox"]])
                row["live"]["background"] = {
                    "jobs": mine, "moving": any(j["moving"] is True for j in mine), "unknown": any(j["moving"] is None for j in mine),
                    "network": net_why is None, "network_why": net_why}
        for row in rows:
            if row["live"] is not None:
                row["live"].setdefault("background", None)
        for row in rows:
            row["start_waiting"] = None if alive is None else unopened(row, s, env, now, err)
        top = {"root": s["MAIL_ROOT"], "mailboxes": rows, "skipped": skipped,
               "live_listing": {"read": why is None, "why": why},
               "live_elsewhere": None if alive is None else live.elsewhere(
                   alive, [r["folder"] for r in rows if r["folder"]]),
               "timed_runs": None if alive is None else live.elsewhere(live.only(sight.found, sight.timed), []),
               "server_waits_listing": {"read": processes is not None, "why": unread}}
        if sight.accounts:
            unseen = dict(sight.unseen())
            top["accounts"] = [{"account": name, "read": sight.whys[name] is None, "why": unseen.get(name)} for name in sight.accounts]
        if getattr(a, "server", False):                                   # Settled 194
            top["server"] = server.look(s, env, now)
            places = server.places(top["server"]["queue"], [r["mailbox"] for r in rows])
            for row in rows:
                row["card_places"] = places[row["mailbox"]]
        for row in rows:        # Request 100, slice 2: whether a session that uses no tokens is working in the background
            if row["live"] is not None:
                store = sight.store_of(row["live"].get("id"))
                row["live"]["working"] = working_of(row, jobs_of.get(row["mailbox"], []), said_of.get(row["mailbox"], []), s, now, store,
                                                    processes)
                # Request 111: what a session at work is working on, for one that is busy (the transcript is read from its end, one turn)
                row["live"]["doing"] = (doing.of(store, row["live"].get("id"), row.get("reported"), now)
                                        if row["live"].get("status") == "busy" else None)
        out.write(json.dumps(top, indent=1) + "\n")
    elif not rows:
        out.write(f"No mailboxes in {s['MAIL_ROOT']}.\n")
    else:
        out.write(status_text(rows, now, looked))


def git_facts(folder, env):
    """What git says of one folder, as waiting.repository gives it. Three commands that only read; with
    --no-optional-locks, git status does not write even its index."""
    if not is_repository(folder):
        return waiting.repository(folder, False)
    remote = run(["git", "remote"], env, f"git remote in {folder}", cwd=folder)
    ahead = None
    if remote.strip():
        ahead = run(["git", "rev-list", "--count", "@{u}..HEAD"], env, f"git rev-list in {folder}", cwd=folder,
                    also_fine=(128,))       # 128: no upstream branch, a detached HEAD, or no commit yet
        if isinstance(ahead, tuple):
            ahead = None
    status = run(["git", "--no-optional-locks", "status", "--porcelain"], env, f"git status in {folder}", cwd=folder)
    try:
        return waiting.repository(folder, True, remote, ahead, status)
    except ValueError:
        raise Stop(4, f"git rev-list --count in {folder} did not print a number")


def listed_mail(s, env, mailbox, closed=False):
    """[(sender, message)] for what is in a mailbox's new/ and then its open/; with closed, its done/ too."""
    found = []
    for box, state in (("new", "unread"), ("open", "claimed"), *([("done", "closed")] if closed else [])):
        text = run([s["LOBSTER_MAIL"], "list", "--as", mailbox, f"--{box}", "--json", "--root", s["MAIL_ROOT"]],
                   env, f"lobster-mail list --{box} for {mailbox}")
        try:
            found += waiting.messages(json.loads(text), state)
        except ValueError:
            raise Stop(4, f"lobster-mail list --{box} --json did not print the expected JSON for {mailbox}")
    return found


def sessions_over_budget(s, env, found, err):
    """The sessions alive in the projects' folders that are over a token budget (Request 90, D; 148), by
    project name, each with its marks: [{project, session, fixed_load, startup, latest, marks}]. A listing that cannot be read, or a
    session whose figures are not known, is said (once) and leaves nobody listed."""
    sight = Sight(s, env, accounts_in_use(found, s, env["HOME"]))
    if sight.whys[""]:
        err.write(f"conduct waiting: the listing of live sessions could not be read ({sight.whys['']}): which sessions are over "
                  "their token budgets is not known\n")
    say_unseen("waiting", sight, err)
    figures = Figures(s["SESSION_CHECK"], env, int(s["CONTEXT_WINDOW"]), int(s["CONTEXT_WARN"]))
    over, starts = [], startups.Starts(sight.store_of, env["HOME"])
    for name in sorted(found):
        for folder, _placed in found[name]:
            for session in live.there(sight.own, folder):
                figure = standing(s, starts, figures.of(session.get("id"), sight.place(session.get("id")).env), session.get("id"), name, folder)
                said = tokenbudget.marks(figure, (figure or {}).get("budget"))
                if said:
                    over.append({"project": name, "session": session.get("name"), "fixed_load": figure["fixed_load"], "startup": figure["startup"],
                                 "latest": figure["latest"], "marks": said})
    if figures.why:
        err.write(f"conduct waiting: the context figures are not known ({figures.why})\n")
    return over


def not_looked_into(s):
    """The folders where discovered() would look for a project but which cannot be opened, so that it passed them
    over: directly in the non-code or the code folder, or one folder down."""
    closed = []
    for base in (s["NON_CODE_DIR"], s["CODE_DIR"]):
        for top in subfolders(base):
            inside = [] if os.path.isfile(os.path.join(top, "lobster.conf")) else subfolders(top)
            closed += [folder for folder in [top, *inside] if not os.access(folder, os.R_OK | os.X_OK)]
    return closed


def papers_over(s, found, limit, err):
    """The projects whose PLAN.md or DIARY.md is over its limit (Settled 218), largest first. A folder that cannot be
    looked into is said, never counted as having neither."""
    for folder in not_looked_into(s):
        err.write(f"conduct waiting: {folder} cannot be read: whether it is a project, and how big its PLAN.md and "
                  "DIARY.md are, is not known\n")
    return papers.largest_first({"project": name, "folder": folder, "files": papers.over(folder, limit)}
                                for name in found for folder, _placed in found[name])


def waiting_report(a, s, env, now, out, err, sleep):
    """Print what is waiting across the projects: commits not pushed, files uncommitted, bernstein's mail not
    dealt with. It reads only: git remote, rev-list and status, and lobster-mail's duty listing and lists.
    Nothing is fetched, pushed, claimed, closed or written."""
    try:
        limit = papers.read_limits(s["LOBSTER_TOOLS_CONF"])
    except papers.LimitRefused as why:
        raise Stop(2, f"{s['LOBSTER_TOOLS_CONF']}: {why}")
    boxes, _skipped = read_listing(s, env)
    found = discovered(s)
    going = {}
    if "bernstein" in boxes:
        for sender, message in listed_mail(s, env, "bernstein"):
            if sender != "bernstein":
                going.setdefault(sender, []).append(message)
    projects = []
    for name in sorted(set(found) | set(boxes) | set(going)):
        folders = [folder for folder, _placed in found.get(name, [])]
        inside = [checkout_inside(folder) for folder, placed in found.get(name, []) if placed == "code"]
        coming = []
        if name in boxes and name != "bernstein":
            coming = [message for sender, message in listed_mail(s, env, name) if sender == "bernstein"]
        projects.append(waiting.project(
            name, folders, name in boxes,
            [git_facts(f, env) for f in folders + [f for f in inside if f and os.path.isdir(f)]],
            coming, going.get(name, [])))
    data = waiting.report(s["MAIL_ROOT"], projects, [git_facts(f, env) for f in other_repositories(s)],
                          sessions_over_budget(s, env, found, err), papers_over(s, found, limit, err))
    out.write(json.dumps(data, indent=1) + "\n" if a.json else waiting.text(data))


SOURCES = {"duty": "the duty listing", "live": "the listing of live sessions", "mail": "bernstein's new mail",
           "card": "the card"}
NOT_JSON_MAIL = "lobster-mail check --json did not print the expected JSON"


def first_line(stopped):
    return stopped.message.split("\n", 1)[0]


def bernstein_mail(s, env):
    """(bernstein's new mail as `lobster-mail check --json` lists it, None), or (None, why). check only reads."""
    try:
        text = run([s["LOBSTER_MAIL"], "check", "--as", "bernstein", "--json", "--root", s["MAIL_ROOT"]], env,
                   "lobster-mail check --as bernstein")
    except Stop as stopped:
        return None, first_line(stopped)
    try:
        return json.loads(text), None
    except ValueError:
        return None, NOT_JSON_MAIL


def card_queue(s, env):
    """(the card's queue, None); (None, None) when the server is not up, so there is no queue; (None, why) when it cannot
    be read. server-up first, and server-card status only while it says up, as conduct status --server asks them."""
    tools, settings = s["SERVER_TOOLS"], s["SERVER_SETTINGS"]
    up, why = server.ask_up(tools, settings, env)
    if why is not None:
        return None, why
    if up["state"] != "up":
        return None, None
    printed, why = server.ask(tools, "server-card", ["status", "--json"], settings, env, subprocess.run,
                              server.QUEUE_SECONDS, (0,))
    if why is not None:
        return None, why
    try:
        return stuck.read_queue(printed), None
    except ValueError:
        return None, "server-card status --json did not print the expected JSON"


def new_mail_of(s, env, mailbox):
    """(a mailbox's new mail as `lobster-mail check --json` lists it, None), or (None, why). check only reads."""
    try:
        text = run([s["LOBSTER_MAIL"], "check", "--as", mailbox, "--json", "--root", s["MAIL_ROOT"]], env,
                   f"lobster-mail check --as {mailbox}")
    except Stop as stopped:
        return None, first_line(stopped)
    try:
        return json.loads(text), None
    except ValueError:
        return None, NOT_JSON_MAIL


def source_name(key):
    """What a source of conduct watch is called: one of SOURCES, the listing of a further Claude account, or a watched project's own new mail."""
    kind, _, name = key.partition(":")
    return SOURCES.get(key) or (f"{SOURCES['live']} on {claude_accounts.called(name)}" if kind == "live" else f"{name}'s new mail")


def card_short_line(env):
    """(the settings file, the number of its line that sets CARD_SHORT), or (the file, None) when none does."""
    path = conf_path(env)
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except (OSError, UnicodeDecodeError):  # pragma: no cover (--card needs this file's settings: only if it vanishes mid-run)
        return path, None
    found = [n for n, line in enumerate(lines, 1) if line.strip().startswith("CARD_SHORT=")]
    return path, found[0] if found else None


def say_card_short(queue, s, env, short, said, err):
    """Say once in a watch what CARD_SHORT is to the card just read (Settled 204): used, for a card that gives no short;
    ignored, when the card gives it and the settings file still sets it. Returns whether it has been said."""
    if said:
        return True
    if queue["short_seconds"] is None:
        err.write(f"conduct watch: the card gives no short (an older card): CARD_SHORT, {short} minutes, is used\n")
        return True
    path, number = card_short_line(env)
    if number is not None:
        err.write(f"conduct watch: CARD_SHORT on line {number} of {path} is ignored: the card says which jobs are short; "
                  "take the line out\n")
    return True


def not_marked(events):
    """What conduct watch says of events that it could not print, or "" where there is none."""
    is_, it = ("is", "it") if len(events) == 1 else ("are", "them")
    return (f"conduct watch: {factorycheck.plural(len(events), 'event')} could not be printed and {is_} not marked as said: the next watch says {it}\n"
            if events else "")


def watch(a, s, env, today, out, err, sleep, clock=None):
    """conduct watch (PLAN.md, "`conduct watch`", Settled 200): look every WATCH_EVERY seconds at the named projects'
    sessions, bernstein's new mail, the duties and, with --card, the card, and return the moment something there needs
    attention that was not said before; 0 then, 5 at --timeout. It reads only, and writes nothing but WATCH_STATE. clock
    gives the time now; without one, it is today and the seconds slept since."""
    if a.timeout < 0:
        raise Stop(2, "--timeout is a number of seconds, 0 for none (conduct --help shows the form)")
    if a.card and not (s["SERVER_TOOLS"] and s["SERVER_SETTINGS"]):
        raise Stop(2, "--card needs SERVER_TOOLS and SERVER_SETTINGS in the settings, as conduct status --server does")
    names = list(dict.fromkeys(a.projects))
    projects = {}
    for name in names:
        try:
            projects[name] = find_project(name, s["NON_CODE_DIR"], s["CODE_DIR"], env["HOME"])
        except ProjectRefused as why:
            raise Stop(3, f"{why}: nothing was watched")
    for name, project in projects.items():
        if project.session == "cowork" and not a.problems:
            err.write(f"conduct watch: {name} runs in Claude Cowork: its session cannot be seen from the Mac, so only its "
                      + ("mail and the card are" if a.card else "mail is") + " watched\n")
    path = s["WATCH_STATE"]
    said, why = stuck.load(path)
    if why:
        err.write(f"conduct watch: {why}: it is taken as empty, so what an earlier watch said may be said again\n")
    slept = [0]
    now_of = clock or (lambda: today + datetime.timedelta(seconds=slept[0]))
    started = now_of()
    every, wait, short = int(s["WATCH_EVERY"]), int(s["CARD_WAIT"]), int(s["CARD_SHORT"])
    window, warn, mail_warn = int(s["CONTEXT_WINDOW"]), int(s["CONTEXT_WARN"]), int(s["MAIL_UNREAD_WARN"])
    if a.problems:                                                  # Settled 207
        warn = int(s["PROBLEM_CONTEXT"])
    question_wait = int(s["QUESTION_WAIT"])
    figures, figures_said = Figures(s["SESSION_CHECK"], env, window, warn), False      # Settled 210

    accounts = {project.account for project in projects.values() if project.account}
    sight = None                        # who is alive, read afresh at each look
    starts = startups.Starts(lambda sid: sight.store_of(sid), env["HOME"])
    looks = {}                          # one run of session-check for a session in one look, whoever asks

    def measures_of(sid):
        if sid not in looks:
            looks[sid] = figures.of(sid, sight.place(sid).env)
        return looks[sid]

    def end_of(sid):
        return stuck.reply_end(sight.store_of(sid), sid)

    def figure_of(sid):
        figure = measures_of(sid)
        return None if figure is None else {"percent": figure["percent"], "when": figure["as_of"]}
    card_every = datetime.timedelta(minutes=int(s["WATCH_CARD_EVERY"]))
    named = names + (["card"] if a.card else [])
    unread_before, missing_said, card_looked, unwritable, card_short_said = {}, set(), None, False, False
    while True:
        now = now_of()
        looks.clear()
        events, unread, carried = [], {}, set()
        try:
            boxes = listing(s, env, sleep)
        except Stop as stopped:
            boxes, unread["duty"] = {}, first_line(stopped)
        sight = Sight(s, env, accounts)
        if sight.whys[""]:
            unread["live"] = sight.whys[""]
        messages, why = bernstein_mail(s, env)
        if why is None:
            try:
                events += [] if a.problems else stuck.mail_events(names, messages)
            except ValueError:
                why = NOT_JSON_MAIL
        if why is not None:
            unread["mail"] = why
        for name in projects:                                       # Settled 205: their own mail, unread
            messages, why = new_mail_of(s, env, name)
            if why is None and "duty" not in unread:
                try:
                    events += stuck.unread_events(name, messages, (boxes.get(name) or {}).get("pace"), mail_warn, now)
                except ValueError:
                    why = NOT_JSON_MAIL
            if why is not None:
                unread[f"mailbox:{name}"] = why
        for name, project in projects.items():
            if project.session == "cowork":
                continue
            there, why = sight.of(project.folder, project.account)
            source = f"live:{project.account}" if project.account else "live"
            if why:
                unread[source] = why
            found, missing = stuck.session_events(name, there, end_of, now)
            if a.problems:
                found = stuck.question_events(name, there, end_of, now, question_wait)
            found += stuck.context_events(name, there, figure_of, warn) + stuck.budget_events(
                name, there, lambda sid, name=name, folder=project.folder: standing(s, starts, measures_of(sid), sid, name, folder),
                int(s["STARTUP_BUDGET"]), int(s["REQUEST_BUDGET"]), int(s["FIXED_LOAD_BUDGET"]))
            if figures.why and not figures_said:
                figures_said = True
                err.write(f"conduct watch: the context figures are not known ({figures.why})\n")
            for session in missing:
                if (name, session.get("id")) not in missing_said:
                    missing_said.add((name, session.get("id")))
                    err.write(f"conduct watch: {name}: the transcript of {stuck.called(session)} cannot be found: whether "
                              "it asked a question is not known\n")
            entry = boxes.get(name)
            if entry is not None and there and state_of(entry) == "stale":
                found.append(stuck.stale_event(name, entry["duty"].get("last_beat")))
            # what it says of a session stands while the listing of its project's own account cannot be read
            events += [{**one, "needs": [source if need == "live" else need for need in one["needs"]]} for one in found]
        if a.card and (card_looked is None or now - card_looked >= card_every):
            card_looked = now
            queue, why = card_queue(s, env)
            if why is not None:
                unread["card"] = why
            elif queue is not None:
                events += stuck.card_events(names, queue, now, wait, short, over_limit=a.problems)
                card_short_said = say_card_short(queue, s, env, short, card_short_said, err)
        elif a.card:
            carried.add("card")         # not asked at this look: what it said stands, and so does its being unread
            if "card" in unread_before:
                unread["card"] = unread_before["card"]
        for source, why in unread.items():
            if source not in unread_before:
                err.write(f"conduct watch: {source_name(source)} cannot be read ({why}): going on with the rest\n")
        unread_before = unread
        new, after = stuck.merge(said, events, named, set(unread) | carried)
        elapsed = (now - started).total_seconds()
        timed_out = not new and a.timeout and elapsed >= a.timeout
        if new or timed_out:
            try:
                if a.json:
                    out.write(json.dumps({"events": [{k: e[k] for k in ("project", "kind", "what", "since", "percent") if k in e}
                                                     for e in new],
                                          "unread": [{"source": source_name(k), "why": v} for k, v in unread.items()],
                                          "timed_out": bool(timed_out)}, indent=1, ensure_ascii=False) + "\n")
                else:
                    out.write("".join(stuck.line(e) + "\n" for e in new))
                    if timed_out:
                        err.write(f"conduct watch: nothing needed attention in {a.timeout} seconds ({', '.join(names)})\n")
            except prints.Unprinted:
                err.write(not_marked(new))
                raise
            try:
                stuck.save(path, after)
            except OSError as why:
                if not unwritable:
                    err.write(f"conduct watch: {path} cannot be written ({why.strerror}): what was said may be said "
                              "again\n")
                unwritable = True
            said = after
        if new or timed_out:
            return 5 if timed_out else 0
        step = every if not a.timeout else max(0, min(every, a.timeout - elapsed))
        sleep(step)
        slept[0] += step


NOT_OPENED = 8          # conduct restart: the Start was sent, and no new session was opened in time
LISTING_TRIES = 3       # how many times a listing of live sessions that cannot be read is asked for where what comes next hangs on it
CARRY_ON = ("Written by bernstein's conduct restart at Squirrel's word.\nThis session follows a restart. Carry on from your "
            "handover: do its next step without waiting to be told, unless it needs Squirrel's word, and ask him if it "
            "does.\n")


def read_live(s, env):
    """own_sessions, asked for again at once where it gives no answer, LISTING_TRIES times in all: what was alive before a form is opened
    decides which session is the new one (Request 138)."""
    for _ in range(LISTING_TRIES):
        found, unread = own_sessions(s, env)
        if found is not None:
            break
    return found, unread


def old_session(there, unread, old):
    """(whether a restart's old session is known to be gone, else what is known of it in words), once it has handed over. there: the sessions
    alive in the folder now, or None and unread why that is not known; old: the ids alive there before, or None where that was not known."""
    if there is None:
        return False, f"whether its old session is still open is not known ({unread})"
    if any(old is None or session["id"] in old for session in there):
        return False, "its old session is still open"
    return True, ""


def restart(a, s, env, today, out, err, sleep, clock=None):
    """conduct restart (PLAN.md, "`conduct restart`", Settled 203): stop a project's session and wait for its handover, as
    conduct stop --wait; start the next, as conduct start, with a brief to carry on; then wait for a new session to be
    opened in its folder. 0 once one is; 5 when the handover does not come, or when it has and the old session is still at
    work or cannot be seen (nothing started); 8 when no new session is opened in RESTART_OPEN_WAIT seconds. With --no-form, where no
    form had to be opened, it ends with 0 once what start_session needs is printed: no session can begin before the caller has called it."""
    briefed = (" --no-form" if a.no_form else "") + (f" --brief {shlex.quote(a.brief)}" if a.brief is not None else "")
    lines = (f"conduct restart {a.project}" + (f" --wait {a.wait}" if a.wait is not None else "") + briefed, f"conduct start {a.project}{briefed}")
    if a.wait is None:
        a.wait = RESTART_WAIT
    if a.wait < 1:
        raise Stop(2, "--wait is a number of seconds, at least 1 (conduct --help shows the form)")
    extra = ""
    if a.brief is not None:
        try:
            with open(a.brief, encoding="utf-8") as f:
                extra = f.read()
        except OSError:
            raise Stop(2, f"the brief {a.brief} cannot be read")
    try:
        project = find_project(a.project, s["NON_CODE_DIR"], s["CODE_DIR"], env["HOME"])
    except ProjectRefused as why:
        raise Stop(3, str(why))
    slept = [0]

    def napping(seconds):
        sleep(seconds)
        slept[0] += seconds
    now_of = clock or (lambda: today + datetime.timedelta(seconds=slept[0]))

    def say(line):
        out.write(f"{now_of():%H:%M}Z {line}\n")
    boxes = listing(s, env, napping)
    if a.project not in boxes:
        raise Stop(3, f"there is no mailbox {a.project} in {s['MAIL_ROOT']}: nothing was sent")
    entry = boxes[a.project]
    on_the_mac = project.session == "code"
    if on_the_mac:          # before the Stop: the start would be refused after it, and the project left with no session
        refuse_elsewhere(a.project, project.folder, s, env, "nothing was sent")
    found, unread = read_live(s, env) if on_the_mac else (None, None)
    old, old_known = {x["id"] for x in live.there(found, project.folder)} if found is not None else set(), found is not None
    if state_of(entry) == "dormant":
        raise Stop(3, f"{a.project} is dormant: speak to its session in the app first: nothing was sent")
    has_gone = entry.get("duty") is None and on_the_mac and old_known and not old and handed_over(entry)       # the next is opened from its handover
    if entry.get("duty") is None and not old and not has_gone:
        if on_the_mac and not old_known:
            raise Stop(4, f"nobody is on duty for {a.project}, and whether a session is alive in its folder is not known ({unread}): nothing was "
                          "sent. Run this again, or look in the app and start it with conduct start")
        raise Stop(3, f"nobody is on duty for {a.project} and no session is alive in its folder: there is nothing to "
                      "restart; start it with conduct start: nothing was sent")
    if project.kind == "feeler":            # one whose job is ended is not taken up again (Request 153)
        refuse_finished(a.project, s, env, now_of(), "nothing was sent")
    brief = CARRY_ON + ("\n" + extra if extra else "")
    opening = int(s["RESTART_OPEN_WAIT"])
    gone = int(s["RESTART_GONE_WAIT"])
    reopen = int(s["RESTART_REOPEN_WAIT"])
    stopping = SimpleNamespace(project=a.project, all=False, wait=a.wait, dry_run=a.dry_run, keep=False, no_ring=False, restarting=True)
    starting = SimpleNamespace(project=a.project, brief=None, brief_text=brief, pace=None, name=None, again=True,
                               background=False, isolation=None, permission_mode=None, dry_run=a.dry_run, facts_to=None,
                               restarting=old, no_form=a.no_form)
    the_opening = "starting the next" if a.no_form else "opening the link"
    link = link_for(project, s["MAIL_ROOT"], os.path.dirname(s["LOBSTER_MAIL"]), session_name(a.project, today, None))
    if handed_over(entry):              # no Stop will be sent, so a restart before this one may have left its Start unread, however long ago
        handed_at, start_at = after_handover(a.project, s, env, now_of())
        started = succession.when(start_at)
        if left_to_tool(s, a.project, started, now_of()):
            raise Stop(3, f"a Start sent to {a.project} at {succession.said(start_at, now_of())}, after its handover, was left to start_session "
                          "(--no-form) and still waits unread in its mailbox, so its session may be beginning now: nothing was sent or opened, and "
                          "no form is to be opened beside it. If no session came of it, run this again after "
                          f"{started + START_WAIT:%H:%M}Z, which then gives the form's link")
        if start_at:
            raise Stop(3, f"a Start sent to {a.project} at {succession.said(start_at, now_of())}, after its handover, still waits unread in its mailbox: its form may be open, or "
                          "its session has not read it yet. Nothing was sent or opened. Send the first line in that form, or open it again with "
                          f"this link:\n  {link}\nWhere you know that there is neither, run {lines[1]} --again, which does not tell its session to "
                          "carry on")
    counted = as_it_counts(a.project, entry, live.there(found or {}, project.folder), s, env)
    earlier, entry = counted.get("earlier"), counted

    def has_handed_over():
        """Whether the project has handed over by now. Where its session was opened since an earlier handover, that one does not count."""
        now = listing(s, env, napping).get(a.project)
        return handed_over_since(a.project, now, earlier, s, env) if earlier else handed_over(now)

    def after_the_stop(code=None, said=""):
        """has_handed_over, or the end where that cannot be read now; code and said: those of a Stop that failed."""
        try:
            return has_handed_over()
        except Stop as unread:
            sent = "the Stop was sent, and whether" if stopping.sent else "whether"
            raise Stop(code or unread.code, f"{said}{unread.message}\nconduct: {sent} {a.project} has handed over is not known, so nothing was started. If it has, "
                                            f"nobody is on duty for it: look with conduct status, then run {lines[0]}")
    if a.dry_run:
        if on_the_mac and not old_known:          # looked for again, as the run does after the handover
            found, _ = read_live(s, env)
            old = starting.restarting = {x["id"] for x in live.there(found or {}, project.folder)}
        if has_gone:
            out.write(f"Its old session has gone: no Stop would be sent, and the next would be opened from its handover of {handed_at}.\n")
        else:
            stop(stopping, s, env, today, out, err, napping)
            if not stopping.sent and not handed_over(entry):
                raise Stop(5, f"{a.project}: no Stop would be sent and it has not handed over: nothing would be started")
            out.write(f"Would wait up to {a.wait} seconds for its handover, then start the next session.\n")
        if old or (on_the_mac and found is None):
            out.write(f"Would wait up to {gone} seconds for its old session to leave its folder before {the_opening}, and open nothing if it is "
                      "still at work then, or if whether it is there cannot be read.\n")
        starting.looked = found is None
        unopened = start(starting, s, env, today, out, err, napping)
        out.write("Would end there: start_session's session would not be waited for.\n" if unopened
                  else f"Would wait up to {opening} seconds for Squirrel to open it.\n")
        if on_the_mac and not unopened:
            out.write(f"Would open the same link once more if no new session is alive {reopen} seconds after it was "
                      "opened (never a second Start).\n")
        out.write("Dry run: nothing was sent or opened.\n")
        return 0
    if has_gone:
        say(f"Restart of {a.project}: its old session has gone; opening the next from its handover of {handed_at}.")
    else:
        say(f"Restart of {a.project}, step 1 of 3: stop its session and wait up to {a.wait} seconds for its handover.")
        try:
            stop(stopping, s, env, today, out, err, napping)
        except Stop as stopped:
            if not after_the_stop(stopped.code, f"{stopped.message}\nconduct: "):
                raise Stop(stopped.code, f"{stopped.message}\nconduct: the Stop was sent and the handover has not come: nothing was started")
            found, unread = read_live(s, env) if on_the_mac else (None, IN_COWORK)
            left, known = old_session(None if found is None else live.there(found, project.folder), unread, old if old_known else None)
            if not left and stopped.code != NOT_RUNG:         # a ring only brings the handover sooner: once that is here, a failed one holds nothing back
                raise left_unopened(a.project, known, None if found is None else "once the old one has ended", lines, stopped.code, f"{stopped.message}\nconduct: ")
            err.write(f"conduct: {stopped.message}\n")
            say("It has handed over all the same: going on.")
        if not after_the_stop():         # stop returns too where it sent nothing (Request 146)
            raise Stop(5, f"{a.project}: " + ("the Stop was sent, and no handover of its is waiting" if stopping.sent
                                              else "no Stop was sent and it has not handed over") + ": nothing was started")
    say("Step 2 of 3: start the next session.")
    if old or (on_the_mac and not old_known):
        ids = old if old_known else None           # None: nothing is opened yet, so whatever is alive in the folder now is an old session
        found, unread = read_live(s, env)
        how = said = None
        if found is None or [x for x in live.there(found, project.folder) if ids is None or x["id"] in ids]:
            say(f"Waiting up to {gone} seconds for its old session to leave its folder before {the_opening}.")
            how, said = wait_to_go(s, env, project.folder, ids, gone, napping)
        if how == "alive":
            found, unread = read_live(s, env)                       # read again, for what each is doing now
            there = [x for x in live.there(found or {}, project.folder) if ids is None or x["id"] in ids]
            how, said = ("unread", unread) if found is None else ("alive" if there else "gone", said)
        if how == "unread":
            raise left_unopened(a.project, old_session(None, said, None)[1], None, lines)
        if how == "gone":
            say(f"Its old session has left its folder, after {said} seconds.")
        elif how == "alive":
            old = starting.restarting = old | {x["id"] for x in there}
            try:
                starting.old_said = quiet_beside(project, there, said, lines, s, env, now_of())
            except LeftUnopened:
                raise
            except Stop as stopped:
                raise left_unopened(a.project, stopped.message, "once that is put right", lines, stopped.code)
            say(f"Its old session is still alive after {said} seconds, and does nothing any more: {the_opening} beside it.")
    found, unread = read_live(s, env) if on_the_mac else (None, None)
    before = old | {x["id"] for there in (found or {}).values() for x in there}
    since = now_of() if found is None else None
    starting.looked = found is None
    if project.kind == "feeler":            # once more: a Finish that came during the waits would be undone by this Start
        refuse_finished(a.project, s, env, now_of(), "its session has handed over, and nothing was started")
    try:
        left_to_the_tool = start(starting, s, env, today, out, err, napping)
    except OnAnotherAccount as stopped:         # its words are of a start alone; here the project has handed over
        raise left_unopened(a.project, stopped.why, "once that is put right", lines)
    except Stop as stopped:
        sent = getattr(starting, "start_sent", False)
        if sent is False:
            raise refused_after_handover(stopped, project, old, lines, s, env, napping)
        raise Stop(stopped.code, f"{stopped.message}\nconduct: {a.project} has handed over and nobody is on duty for it; its Start {'was' if sent else 'may have been'} "
                                 f"sent: open its form with this link, or tell Squirrel:\n  {link}")
    if left_to_the_tool:
        say("Step 3 of 3 is start_session's: its session is not waited for here. Once it is called, conduct status shows whether it is alive.")
        out.write(noform.NOT_STARTED)
        return 0
    if not on_the_mac:
        say(f"{a.project} runs in Claude Cowork: whether its new session was opened cannot be seen from the Mac.")
        return 0
    say(f"Step 3 of 3: wait up to {opening} seconds for Squirrel to open it.")
    if since:
        say(ONLY_LATER.format(unread))
    came, unseen = new_session(s, env, project, before, link, opening, reopen, say, napping, " (no second Start)", since)
    if came:
        return 0
    raise Stop(NOT_OPENED, f"no new session was opened in {project.folder} in {opening} seconds{unseen}: the Start waits in "
                           f"its mailbox; open it with this link, or tell Squirrel:\n  {link}")


ONLY_LATER = ("The listing of live sessions could not be read before the form was opened ({}): only a session that started after that is "
              "taken for the new one.")


def new_session(s, env, project, before, link, opening, reopen, say, napping, again="", since=None):
    """Every WAIT_STEP seconds up to `opening`, look for a session that was not alive before (its id not in `before`): in
    the project's folder, say so and return (it, ""); in another folder, say so once and go on. Where none is alive
    anywhere `reopen` seconds after the link was opened, open the same link once more, only once, and never where the
    listing cannot be read (Settled 208). None by the end: (None, the words for a listing that could not be read, or "").
    since: when the link was opened, where what was alive before it could not be read (Request 138): `before` is then not the whole of it,
    and only a session that started from then on is new. One in the folder whose start is not known cannot be told from an old one: it is
    not said to be new, the link is not opened again, and the words at the end say so.
    A timed run is passed over. A new session that the app has no record of yet may be one that is just beginning (Request 142): it is looked at
    once more before anything is said of it, and the link is not opened again meanwhile."""
    folder, told, waited, reopened, untold = os.path.realpath(project.folder), set(), 0, False, None
    looked = set()          # those with no record at an earlier look
    while True:
        found, unread = own_sessions(s, env)
        beginning = False
        for there_folder, there in (found or {}).items():
            for x in there:
                if x["id"] in before or x["id"] in told:
                    continue
                if x["id"] not in looked and waited < opening and live.unrecorded(s["APP_SESSIONS"], x["id"]):
                    looked.add(x["id"])
                    beginning = True
                    continue
                named = json.dumps(x["name"], ensure_ascii=False) if x["name"] is not None else "a session with no name"
                if since is not None:
                    began = succession.started_at(x)
                    if began is None and there_folder == folder:
                        untold = named
                    if began is None or began < since.replace(microsecond=0):          # a listed start is in whole seconds
                        continue
                if there_folder == folder:
                    say(f"Started, in the right folder: {named}.")
                    return x, ""
                told.add(x["id"])
                say(f"A new session, {named}, is alive in {there_folder}, not in {project.name}'s folder "
                    f"({project.folder}): if it is the restarted one, it was opened in the wrong folder.")
        if reopen <= waited < opening and not reopened and not told and not untold and not beginning and found is not None:
            reopened = True
            try:
                run(["open", link], env, "open")       # the same link once more; never a second Start (Settled 208)
                say(f"No new session is alive {reopen} seconds after the link was opened: opened the same link once more"
                    f"{again}.")
            except Stop as stopped:
                say(f"The form could not be opened a second time ({first_line(stopped)}): still waiting for the first.")
        if waited >= opening:
            break
        napping(WAIT_STEP)
        waited += WAIT_STEP
    if untold:
        return None, (f" that can be told from an old one: {untold} is alive there, and whether it is the new one cannot be told (when it "
                      "started is not known, and the listing of live sessions could not be read before the form was opened); look at it in "
                      "the app before anything else")
    return None, f" (the listing of live sessions could not be read: {unread})" if found is None else ""


BY_ITS_OWN = ("{} is a conductor: conduct restart opens its next session only when its own session runs it, as the last step "
              "after its handover, and ")
UNOPENED = "nothing was opened"
RECORD_WAIT = 60        # a conductor's restart: how long the app's record of the new session's model is looked for
USUAL = {"MODEL": "opus", "EFFORT": "high"}      # what a conductor with no such line asks for, as its first step takes it


def one_of(words):
    return ", ".join(words[:-1]) + " or " + words[-1]


def restart_conductor(a, s, env, today, out, err, sleep, clock=None):
    """conduct restart for a conductor (PLAN.md, "`conduct restart` for a conductor", Settled 246; Request 131): run by the
    conductor's own session as its last step after its handover, it opens the app's form for the next session and waits to
    see that session alive in the conductor's folder. The form names the model and effort the conductor's lobster.conf asks for, which the
    link cannot carry, and what the new session came up on is said from the app's record of it (Request 135). It sends nothing and writes
    nothing. 0 once the new session is there; 8 when none is in RESTART_OPEN_WAIT seconds; 3 when it is not that session's to run, another session is alive
    in the folder, or no handover of this session waits; 2 for a project's flag."""
    name = a.project
    for flag, given in (("--brief", a.brief), ("--wait", a.wait), ("--no-form", a.no_form or None)):
        if given is not None:
            raise Stop(2, f"{flag} is for a project's restart: {name} is a conductor, whose next session reads its "
                          "handover and is opened at once (conduct --help shows the form)")
    mine = env.get("CLAUDE_CODE_SESSION_ID")
    if not mine:
        raise Stop(3, BY_ITS_OWN.format(name) + "this run is in no Claude Code session (it has no "
                      f"CLAUDE_CODE_SESSION_ID); {UNOPENED}")
    try:
        project = find_project(name, s["NON_CODE_DIR"], s["CODE_DIR"], env["HOME"], lacking=USUAL)
    except ProjectRefused as why:
        raise Stop(3, str(why))
    for key, value, known in (("MODEL", project.model, MODELS), ("EFFORT", project.effort, EFFORTS)):
        if value not in known:
            raise Stop(3, f"{os.path.join(project.folder, 'lobster.conf')} says {key}={value}: it must be {one_of(known)}; {UNOPENED}")
    model, effort = shown(project.model), shown(project.effort)
    notes, me, before = [], None, {mine}
    found, unread = read_live(s, env)
    if found is None:
        notes.append(f"The listing of live sessions could not be read ({unread}): whether this is {name}'s own session, "
                     "and whether another is alive in its folder, is not known; going on.")
    else:
        there = live.there(found, project.folder)
        me = next((x for x in there if x["id"] == mine), None)
        if me is None:
            raise Stop(3, BY_ITS_OWN.format(name) + f"the session that runs this is not alive in its folder "
                          f"({project.folder}): a project never restarts its conductor; {UNOPENED}")
        others = [x for x in there if x is not me]
        if others:
            raise Stop(3, f"{sessions_alive(others)} besides the one that runs this: {name}'s next session is already "
                          f"up, and another is never opened beside it; {UNOPENED}")
        before = {x["id"] for sessions in found.values() for x in sessions}
    started = succession.started_at(me)
    text = run([s["LOBSTER_MAIL"], "check", "--as", name, "--json", "--root", s["MAIL_ROOT"]], env,
               f"lobster-mail check for {name}")
    try:
        listed = json.loads(text)
        if not isinstance(listed, list):
            raise TypeError
        handover, older = succession.handover(listed, name, started)
        chosen = handover or older
        sent, ident = (succession.said(chosen["date"], today), chosen["id"] + "") if chosen else (None, None)
    except (ValueError, KeyError, TypeError, AttributeError):
        raise Stop(4, f"lobster-mail check --json did not print the expected JSON for {name}")
    if handover is None and older is None:
        raise Stop(3, f"{name} has no handover of its own waiting in its mailbox: hand over first (lobster-mail handover), "
                      f"then run this again; {UNOPENED}")
    if handover is None:
        raise Stop(3, f"the handover waiting in {name}'s mailbox ({ident}) was sent {sent}, before this session "
                      f"started ({succession.said(me['started'], today)}): it is an earlier session's. Hand over first "
                      f"(lobster-mail handover), then run this again; {UNOPENED}")
    which = f"{ident}, sent {sent}" + (
        f", after this session started at {succession.said(me['started'], today)}" if started is not None
        else "; when this session started is not known, so it is taken as this session's")
    title = session_name(name, today)
    titled = json.dumps(title, ensure_ascii=False)
    link = "claude://code/new?" + encode([("folder", project.folder),
                                          ("q", succession.first_line(project.folder, title, name, project.model,
                                                                      project.effort))])
    opening, reopen = int(s["RESTART_OPEN_WAIT"]), int(s["RESTART_REOPEN_WAIT"])
    out.write("".join(note + "\n" for note in notes))
    if a.dry_run:
        out.write(f"Would restart {name}, as its own session's last step after its handover.\n"
                  f"Its handover is waiting: {which}.\n"
                  f"Would open the form for its next session, {titled}, in {project.folder}, for Squirrel to confirm its "
                  f"folder and press send:\n  {link}\n"
                  f"Would ask for {model} at {effort} effort (MODEL and EFFORT in its lobster.conf; opus and high where a line is "
                  "missing): the form's first line names them, and cannot set them: Squirrel must choose them before pressing send.\n"
                  f"Would wait up to {opening} seconds for the new session to be alive in its folder, and open the same "
                  f"link once more if none is alive anywhere after {reopen} seconds.\n"
                  "Dry run: nothing was opened.\n")
        return 0
    slept = [0]

    def napping(seconds):
        sleep(seconds)
        slept[0] += seconds
    now_of = clock or (lambda: today + datetime.timedelta(seconds=slept[0]))

    def say(line):
        out.write(f"{now_of():%H:%M}Z {line}\n")
    say(f"Restart of {name} by its own session, step 1 of 3: its handover is waiting ({which}).")
    say(f"Step 2 of 3: open the form for its next session, {titled}, in {project.folder}, to run on {model} at {effort} effort.")
    since = now_of() if found is None else None
    prints.last_look(err)
    run(["open", link], env, "open")
    list_change(s, name, "its restart was asked for", today, err, on=True, opening=True)
    out.write(f"Opened the form for {name}'s next session: Squirrel must set the model to {model} and the effort to {effort} in it "
              "(the form cannot), confirm its folder and press send.\n")
    say(f"Step 3 of 3: wait up to {opening} seconds for the new session to be alive in its folder.")
    if since:
        say(ONLY_LATER.format(unread))
    came, unseen = new_session(s, env, project, before, link, opening, reopen, say, napping, since=since)
    if came:
        waited, known = 0, app_record_of(s["APP_SESSIONS"], came["id"])
        while known is None and waited < RECORD_WAIT:
            napping(WAIT_STEP)
            waited += WAIT_STEP
            known = app_record_of(s["APP_SESSIONS"], came["id"])
        words, less = succession.came_up_on(known, project.model, project.effort, RECORD_WAIT)
        say(words)
        out.write(f"Its next session is up, lower than asked: tell Squirrel to set {model} at {effort} effort in it, then archive this one.\n"
                  if less else "Its next session is up: archive this one now.\n")
        return 0
    raise Stop(NOT_OPENED, f"no new session was opened in {project.folder} in {opening} seconds{unseen}: {name}'s handover "
                           f"still waits in its mailbox; open the next session with this link, or tell Squirrel (the model to set is "
                           f"{model}, the effort {effort}):\n  {link}")


UNASKED = "nothing was sent"


def ask_restart(a, s, env, today, out, err, sleep, clock=None):
    """conduct ask-restart (PLAN.md, "A Restart for the conductor in podium", Settled 251; Request 136): asks a conductor's own session, by one
    message from the mailbox podium, to hand over and restart itself, and rings it as a Stop does a project's. With --wait it then waits for the
    handover and for the next session, only looking. It opens nothing and sends no Stop or Start. 3 when there is no one to ask or a restart is
    asked for or under way; 4 when that cannot be told; 5 when no handover came in the wait; 6 when it was not rung; 8 when no session followed."""
    name = a.project
    folder = conductor_folder(name, s["CODE_DIR"])
    if folder is None:
        raise Stop(3, f"{name} is not a conductor: conduct restart {name} restarts a project; {UNASKED}")
    if not os.path.isdir(os.path.join(s["MAIL_ROOT"], askrestart.SENDER)):
        raise Stop(3, f"{no_sender(s)}; {UNASKED}")
    boxes = listing(s, env, sleep)
    if name not in boxes:
        raise Stop(3, f"there is no mailbox {name} in {s['MAIL_ROOT']}; {UNASKED}")
    entry = boxes[name]
    found, timed, unread = everyone(s, env)
    if found is None:
        raise Stop(4, f"the listing of live sessions could not be read ({unread}), so whether a session of {name}'s is alive is not known; {UNASKED}")
    there = live.there(live.without(found, timed), folder)
    if not there:
        raise Stop(3, f"no session of {name}'s is alive: there is nothing to ask, and its next session is Squirrel's to open in the app; {UNASKED}")
    if len(there) > 1:
        raise Stop(3, f"{sessions_alive(there)}: a restart is under way, or an old session is not archived yet, and conduct restart would "
                      f"refuse; {UNASKED}")
    if entry.get("handover_waiting"):
        raise Stop(3, f"a handover of {name}'s waits in its mailbox: a restart is under way already; {UNASKED}")
    already = askrestart.asked_already(listed_mail(s, env, name))
    if already:
        raise Stop(3, f"{askrestart.already_words(name, already, today)}; {UNASKED}")
    bells = Bells(s, env, "Restart", a.no_ring, conductor=True)
    bells.alive.reads["", None] = found, timed, None            # what was read above, so that it is asked no second time
    text = askrestart.body(name, today, s["PODIUM_LOG"])
    note = "Its session waits at a question to Squirrel: it reads this only once that is answered.\n" if there[0]["status"] == "waiting" else ""
    opening = int(s["RESTART_OPEN_WAIT"])
    if a.dry_run:
        out.write(f"Would send to {name}, as {askrestart.SENDER}, subject \"{askrestart.SUBJECT}\":\n\n{text}\n")
        bells.would(name, entry, out)
        out.write(note + (f"Would wait up to {a.wait} seconds for its handover, and then up to {opening} for its next session, opening nothing.\n"
                          if a.wait else "") + "Dry run: nothing was sent or rung.\n")
        return 0
    done = run([s["LOBSTER_MAIL"], "send", "--as", askrestart.SENDER, "--to", name, "--subject", askrestart.SUBJECT, "--json", "--root",
                s["MAIL_ROOT"], "-"], env, f"lobster-mail send to {name}", stdin=text, also_fine=(DELIVERED,))
    ident = None
    if isinstance(done, tuple):
        err.write(f"conduct: the Restart message reached {name}, but {askrestart.SENDER}'s own copy of it could not be kept (lobster-mail exit "
                  f"{DELIVERED}); it was not sent again\n  {done[1]}\n")
        ident = (askrestart.asked_already(listed_mail(s, env, name)) or {}).get("id")
    else:
        try:
            ident = json.loads(done)["id"]
        except (ValueError, KeyError, TypeError):
            pass
    out.write(f"Sent the Restart message to {name}: {ident or 'its id is not known'}\n")
    bells.ring(name, entry, out)
    out.write(note)
    if a.wait:
        wait_for_restart(a.wait, opening, name, folder, {x["id"] for each in found.values() for x in each}, s, env, today, out, sleep, clock)
    bells.finish()
    return 0


def wait_for_restart(seconds, opening, name, folder, before, s, env, today, out, sleep, clock):
    """Look, every WAIT_STEP seconds, for a conductor's handover and then for its next session, and say each; a next session that is up already
    counts for both. Stops with 5 or 8 when the one or the other did not come. Nothing is opened."""
    slept = [0]

    def napping(length):
        sleep(length)
        slept[0] += length
    now_of = clock or (lambda: today + datetime.timedelta(seconds=slept[0]))

    def followed():
        alive, _why = own_sessions(s, env)
        return any(x["id"] not in before for x in live.there(alive or {}, folder))
    waited = 0
    while not ((listing(s, env, napping).get(name) or {}).get("handover_waiting") or followed()):
        if waited >= seconds:
            raise Stop(5, f"{name} has not handed over after {seconds} seconds: the message was sent, and it may still act on it")
        napping(WAIT_STEP)
        waited += WAIT_STEP
    out.write(f"{name} has handed over.\n")
    # opened again after `opening` seconds, which is never: the form is the conductor's own to open
    came, unseen = new_session(s, env, SimpleNamespace(name=name, folder=folder), before, None, opening, opening,
                               lambda line: out.write(f"{now_of():%H:%M}Z {line}\n"), napping)
    if not came:
        raise Stop(NOT_OPENED, f"{name} has handed over, and no new session of its is alive after {opening} seconds{unseen}: its form may wait for "
                               "Squirrel to press send in the app")
    out.write("Its next session is up.\n")


TIME_FORM = "give YYYY-MM-DDTHH:MMZ or YYYY-MM-DD (UTC)"


def minute(when):
    """A time as the command says it: to the minute, or to the second when it has seconds."""
    return f"{when:%Y-%m-%dT%H:%MZ}" if when.second == 0 else f"{when:%Y-%m-%dT%H:%M:%SZ}"


def iso(when):
    return None if when is None else f"{when:%Y-%m-%dT%H:%M:%SZ}"


def plural(n, one, many):
    return f"{n:,} {one if n == 1 else many}"


def tokens_place(name, s, env, listed):
    """(folder, "code" or "cowork") for a project or a conductor; (None, None) for a listed mailbox with neither."""
    try:
        project = find_project(name, s["NON_CODE_DIR"], s["CODE_DIR"], env["HOME"])
    except ProjectRefused as why:
        folder = conductor_folder(name, s["CODE_DIR"])
        if folder:
            return folder, "code"
        if listed:
            return None, None
        raise Stop(3, str(why))
    return project.folder, "cowork" if project.session == "cowork" else "code"


def no_workflows():
    """The part of a project's figures (or of the total) that is its workflows' helpers, before any is counted."""
    return {"runs": 0, "helpers": 0, "replies": 0, "tokens": tokens.nothing(), "dollars": None, "unpriced": []}


def account_or_first(verb, name, s, err):
    """The Claude account a project is on, for a verb that only reads: "" for the first, and, said, for one that is not known."""
    account, unread = account_of(name, s)
    if unread:
        err.write(f"conduct {verb}: which Claude account {name} is on is not known ({unread}): it is taken for one of the first\n")
    return account or ""


def look_at_store(store):
    """(whether the folder of an account's transcripts is there, why it cannot be read, or None). Only "not found" says that it is not there, as that of an
    account that is new."""
    try:
        os.listdir(store)
    except (FileNotFoundError, NotADirectoryError):
        return False, None
    except OSError as why:
        return True, f"the transcripts in {store} cannot be read ({why.strerror or why})"
    return True, None


def tokens_accounts(name, folder, runs_in, own, s, env, only, unread):
    """The Claude accounts in whose folders a project's replies are, its own first, then each other one that the settings name and that holds
    transcripts of its folder: a project that is moved to another account leaves behind what it did on the last. only: a session's id, or its beginning;
    then those that hold it, or its own where none does. unread: {further account: why its folder cannot be read}, added to; None: that ends the run."""
    further = claude_accounts.folders(s, env["HOME"])
    if folder is None or runs_in == "cowork" or not (own or further):
        return [own]

    def sessions_on(account):
        store = claude_accounts.store(s, env["HOME"], account)
        there, why = look_at_store(store)
        if why and (not account or unread is None):
            raise Stop(4, why)
        if why:
            unread[account] = why
        sessions = tokens.transcripts_of(store, folder)[0] if there and not why else []
        return sessions if only is None else tokens.sessions_named(only, sessions)
    held = {account: sessions_on(account) for account in ["", *further] if only is not None or account != own}
    if only is None:
        return [own, *(account for account, sessions in held.items() if sessions)]
    named = {ident for sessions in held.values() for ident in sessions}
    if len(named) > 1:
        raise Stop(3, f"{len(named)} sessions of {name} have an id that begins {only}: give more of it; nothing was counted")
    return [account for account, sessions in held.items() if sessions] or [own]


def tokens_rows(place, own, s, env, start, end, prices, by_session, only, unread):
    """A row for each account that a project's replies are on, with `account` where that is a further one; `place` is its name and what tokens_place
    gives, own the account it is on, unread as tokens_accounts has it."""
    rows = []
    for account in tokens_accounts(*place, own, s, env, only, unread):
        if not account:
            rows.append(tokens_row(*place, s["APP_TRANSCRIPTS"], start, end, prices, by_session, only))
            continue
        unnamed = claude_accounts.unknown(account, s, env["HOME"], conf_path(env))
        store = None if unnamed else claude_accounts.store(s, env["HOME"], account)
        there, why = (False, None) if unnamed else look_at_store(store)
        if not there:
            row = tokens_blank(*place[:2], f"{unnamed}: not counted." if unnamed else f"no transcripts for its folder in {store}.")
        elif why and unread is not None:
            unread[account] = why
            row = tokens_blank(*place[:2], f"NOT COUNTED: {why}.")
        else:
            row = tokens_row(*place, store, start, end, prices, by_session, only)
        rows.append(dict(row, account=account))
    return rows


def tokens_blank(name, folder, note=None):
    """A project's row before anything is counted, or with the note that says why nothing is."""
    return {"project": name, "folder": folder, "counted": False, "note": note, "replies": 0, "sessions": 0, "helpers": 0,
            "tokens": tokens.nothing(), "dollars": None, "unpriced": [], "by_model": {}, "earliest": None,
            "unread_lines": 0, "odd_replies": 0, "workflows": dict(no_workflows(), by_model={}), "unread_transcripts": []}


def tokens_row(name, folder, runs_in, store, start, end, prices, by_session=False, only=None):
    """One project's figures, as --json gives them; with by_session its sessions' and helper agents' apart too, and with
    only (a session's id, or its beginning) that session's and its helpers' alone."""
    row = tokens_blank(name, folder)
    if folder is None:
        row["note"] = "no project folder for this mailbox: not counted."
        return row
    if runs_in == "cowork":
        row["note"] = "runs in Claude Cowork, whose files hold no token figures: not counted."
        return row
    try:
        sessions, helpers = tokens.transcripts_of(store, folder)
        row["unread_transcripts"] = tokens.shut_out(store, folder, start)
    except OSError as why:
        raise Stop(4, f"the transcripts in {store} cannot be read ({why.strerror or why})")
    if not sessions:
        row["note"] = not_read(row) if row["unread_transcripts"] else f"no transcripts for its folder in {store}."
        return row
    found = tokens.gather(sessions, helpers)
    if only is not None:
        named = tokens.sessions_named(only, sessions)
        if not named:
            raise Stop(3, f"no session of {name} has the id {only}, or one that begins so (conduct tokens {name} --by-session "
                          "lists them): nothing was counted")
        if len(named) > 1:
            raise Stop(3, f"{len(named)} sessions of {name} have an id that begins {only}: give more of it; nothing was counted")
        row["session"] = named[0]
        row["unread_transcripts"] = [path for path in row["unread_transcripts"] if named[0] in path]
        found = tokens.only(found, named[0])
    if by_session:
        row["by_session"] = [dict({"session": one.ident}, **tokens_apart(one, prices), helpers=len(one.helpers), by_helper=[
            dict({"helper": h.ident, "asked": tokens.asked_of(h.path), "workflow": h.workflow}, **tokens_apart(h, prices))
            for h in one.helpers]) for one in tokens.by_session(found, start, end)]
    c = tokens.add_up(found, start, end)
    row.update(counted=True, replies=c.replies, sessions=c.sessions, helpers=c.helpers, tokens=c.tokens,
               earliest=iso(c.earliest), unread_lines=c.unread_lines, odd_replies=c.odd_replies)
    w = c.workflows
    apart = row["workflows"]
    apart.update(runs=w.runs, helpers=w.helpers, replies=w.replies, tokens=w.tokens)
    tokens_priced(row, c.by_model, prices)
    tokens_priced(apart, w.by_model, prices)
    return row


def tokens_priced(into, by_model, prices):
    """Each model's replies, tokens and dollars put into into["by_model"], and the dollars of them all."""
    for model, mine in by_model.items():
        price = prices.models.get(model) if prices else None
        into["by_model"][model] = {"replies": mine["replies"], "tokens": mine["tokens"],
                                   "dollars": None if price is None else tokens.priced(mine["tokens"], price)}
    if prices:
        into["dollars"], into["unpriced"] = tokens.dollars(by_model, prices)


def tokens_apart(one, prices):
    """The figures of one session, its helpers' left out, or of one helper agent, as --json gives them (Settled 247)."""
    said = {"replies": one.replies, "tokens": one.tokens, "dollars": None, "unpriced": [], "by_model": {}, "first": iso(one.first),
            "last": iso(one.last), "began_before": one.began_before, "went_on_after": one.went_on_after}
    tokens_priced(said, one.by_model, prices)
    return said


def tokens_apart_line(who, one):
    """One session's line, or one helper agent's, after who it is: its replies, when, by which models, tokens and dollars."""
    cut = ("; began before the period and went on after it" if one["began_before"] and one["went_on_after"] else
           "; began before the period" if one["began_before"] else "; went on after the period" if one["went_on_after"] else "")
    if not one["replies"]:
        return f"{who}: no replies of its own in the period{cut}"
    first, last = (minute(tokens.transcript_time(one[key])) for key in ("first", "last"))
    when = f"at {first}" if first == last else f"from {first} to {last}"
    return (f"{who}: {plural(one['replies'], 'reply', 'replies')} {when} by {', '.join(sorted(one['by_model']))}"
            f"{tokens_kinds(one)}{cut}")


def tokens_by_session(row):
    """The lines --by-session adds under a project's: each session, and under it each helper agent with what it was asked."""
    lines = []
    for one in row.get("by_session", []):
        lines.append(tokens_apart_line(f"  session {one['session']}", one))
        for h in one["by_helper"]:
            run = f" of workflow {h['workflow']}" if h["workflow"] else ""
            asked = "no description recorded" if h["asked"] is None else json.dumps(h["asked"], ensure_ascii=False)
            lines.append(tokens_apart_line(f"    helper {h['helper']}{run}, {asked}", h))
    return lines


def tokens_kinds(row):
    """The tokens by kind and the dollars, as both a project's line and its workflows' line say them."""
    t = row["tokens"]
    return (f"; input {t['input']:,}, cache read {t['cache_read']:,}, cache write 5m {t['cache_write_5m']:,}, 1h "
            f"{t['cache_write_1h']:,}, output {t['output']:,}"
            + ("" if row["dollars"] is None else f"; about ${row['dollars']:,.2f}"
               + (f", not counting {', '.join(row['unpriced'])}, which "
                  f"{'has' if len(row['unpriced']) == 1 else 'have'} no price" if row["unpriced"] else "")))


def tokens_figures(row):
    return (f"{plural(row['replies'], 'reply', 'replies')} in {plural(row['sessions'], 'session', 'sessions')}"
            + (f" and {plural(row['helpers'], 'helper agent', 'helper agents')}" if row["helpers"] else "")
            + tokens_kinds(row))


def tokens_workflows(name, row):
    """The line that says a project's (or the total's) workflow helpers apart; none where it ran no workflow."""
    w = row["workflows"]
    if not w["helpers"]:
        return []
    said = (f"{name}: of which workflows: {plural(w['helpers'], 'helper agent', 'helper agents')} in "
            f"{plural(w['runs'], 'workflow', 'workflows')}, {plural(w['replies'], 'reply', 'replies')}{tokens_kinds(w)}")
    return [said]


def tokens_lines(row, moved=False):
    """What the command says of one project: its line, and a second for what it could not count. moved: whether it is, or has been, on a further Claude
    account, so that each of its rows says which it is of, the first too."""
    name = row["project"] + (f", on {claude_accounts.called(row.get('account', ''))}" if moved else "")
    if not row["counted"]:
        return [f"{name}: {row['note']}"]
    if "session" in row:
        name = f"{name}, session {row['session']} alone"
    earliest = f"; earliest reply {minute(tokens.transcript_time(row['earliest']))}" if row["earliest"] else ""
    lines = [f"{name}: no replies in the period{earliest}" if not row["replies"] else
             f"{name}: {tokens_figures(row)}{earliest}"] + tokens_workflows(name, row)
    apart = ([plural(row["unread_lines"], "line", "lines") + " could not be read"] if row["unread_lines"] else []) + (
        [f"{plural(row['odd_replies'], 'reply was', 'replies were')} not the shape expected"] if row["odd_replies"] else [])
    if apart:
        lines.append(f"{name}: {' and '.join(apart)}: not counted.")
    if row["unread_transcripts"]:
        lines.append(f"{name}: {not_read(row)}")
    return lines + tokens_by_session(row)


def not_read(row):
    """What is said of the transcripts that may be a project's and may not be read."""
    paths = row["unread_transcripts"]
    return (f"{plural(len(paths), 'transcript', 'transcripts')} that cannot be read {'was' if len(paths) == 1 else 'were'} not counted, so its figures may be "
            f"too low: {tokens.and_more(paths)}.")


def load_prices(s):
    """The prices TOKEN_PRICES names, or None when there is no such file; Stop(2) for one that cannot be read or is wrong."""
    file = s["TOKEN_PRICES"]
    try:
        with open(file, encoding="utf-8") as f:
            text = f.read()
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError) as why:
        raise Stop(2, f"the prices file {file} cannot be read ({getattr(why, 'strerror', None) or why})")
    try:
        return tokens.read_prices(text)
    except tokens.PricesRefused as why:
        raise Stop(2, f"the prices file {file}: {why}")


def tokens_report(a, s, env, now, out, err, sleep):
    """conduct tokens (PLAN.md, "`conduct tokens`", Settled 209): what the replies of each project's sessions, and their
    helper agents, add up to over a period, by kind of token, with an estimate in dollars at the prices TOKEN_PRICES
    names. It reads only: the transcripts, the prices file, and (for --all) the duty listing."""
    if a.projects and a.all:
        raise Stop(2, "name projects or give --all, not both")
    if not a.projects and not a.all:
        raise Stop(2, "name a project, or give --all")
    if a.session is not None and (a.all or len(a.projects) > 1):
        raise Stop(2, "--session is for one project: name it, and no other")
    if a.session is not None and len(a.session) < 8:
        raise Stop(2, "--session must be a session's id, or its first 8 characters or more, not "
                      + json.dumps(a.session, ensure_ascii=False))
    bounds = []
    for flag, text in (("--from", a.start), ("--to", a.end)):
        try:
            bounds.append(None if text is None else tokens.parse_time(text))
        except ValueError:
            raise Stop(2, f"{flag} {text} is not a time: {TIME_FORM}")
    start, end = bounds
    if start is not None and end is not None and start >= end:
        raise Stop(2, "--from must be before --to")
    file, prices = s["TOKEN_PRICES"], load_prices(s)
    names = list(listing(s, env, sleep)) if a.all else a.projects
    places = [(name,) + tokens_place(name, s, env, a.all) for name in names]
    own = {name: account_or_first("tokens", name, s, err) for name in names}
    unread = {} if a.all else None              # one further account's trouble does not hide what every other project spent
    rows = [row for place in places
            for row in tokens_rows(place, own[place[0]], s, env, start, end, prices, a.by_session or a.session is not None, a.session, unread)]
    counted = [row for row in rows if row["counted"]]
    if a.session is not None and not counted:
        raise Stop(3, f"{rows[0]['project']}: {rows[0]['note']}")
    total = tokens_total(rows, prices)
    accounts_counted = list(dict.fromkeys(["", *(row.get("account", "") for row in rows), *(unread or ())]))
    by_account = [(account, tokens_total([row for row in rows if row.get("account", "") == account], prices)) for account in accounts_counted]
    if len(by_account) > 1:
        total["whole"] = not unread
        for account, one in by_account:
            one["whole"] = account not in (unread or ())
    not_all = f"not all was counted: {'; '.join(unread.values())}" if unread else None
    if a.json:
        apart = {"by_account": [dict(account=account or None, **one) for account, one in by_account]} if len(by_account) > 1 else {}
        out.write(json.dumps({"from": iso(start), "to": iso(end), "now": iso(now),
                              "prices": {"file": file, "date": prices.date if prices else None},
                              "projects": rows, "total": total, **apart}, indent=1, ensure_ascii=False) + "\n")
        if not_all:
            raise Stop(4, not_all)
        return
    period = (("from the first reply" if start is None else f"from {minute(start)}") + " "
              + (f"up to now ({minute(now)})" if end is None else f"up to {minute(end)}"))
    priced = (f"dollars estimated at the prices of {prices.date} in {file}:" if prices
              else f"no dollars: there is no prices file {file} (TOKEN_PRICES).")
    out.write(f"Tokens {period}; {priced}\n")
    moved = {row["project"] for row in rows if row.get("account") or own[row["project"]]}
    for row in rows:
        out.write("".join(line + "\n" for line in tokens_lines(row, row["project"] in moved)))
    if len(counted) > 1 or not_all:
        for account, one in by_account if len(by_account) > 1 else ():
            who = f"all on {claude_accounts.called(account)}"
            if not one["whole"]:
                out.write(f"{who}: NOT COUNTED\n")
            elif one["sessions"]:
                out.write("".join(line + "\n" for line in [f"{who}: {tokens_figures(one)}"] + tokens_workflows(who, one)))
        who = "all, but for what was not counted" if not_all else "all"
        out.write("".join(line + "\n" for line in [f"{who}: {tokens_figures(total)}"] + tokens_workflows(who, total)))
    if not_all:
        raise Stop(4, not_all)


def tokens_total(rows, prices):
    """What the rows that were counted add up to, as --json gives it, with the transcripts that could not be read of them all."""
    counted = [row for row in rows if row["counted"]]
    total = {"replies": sum(r["replies"] for r in counted), "sessions": sum(r["sessions"] for r in counted),
             "helpers": sum(r["helpers"] for r in counted), "tokens": tokens.nothing(),
             "dollars": None if prices is None else sum(r["dollars"] for r in counted),
             "unpriced": sorted({m for r in counted for m in r["unpriced"]}), "workflows": no_workflows(),
             "unread_transcripts": sorted({path for r in rows for path in r["unread_transcripts"]})}
    apart = total["workflows"]
    apart.update(dollars=None if prices is None else sum(r["workflows"]["dollars"] for r in counted),
                 unpriced=sorted({m for r in counted for m in r["workflows"]["unpriced"]}))
    for row in counted:
        for key in ("runs", "helpers", "replies"):
            apart[key] += row["workflows"][key]
        for kind in tokens.KINDS:
            total["tokens"][kind] += row["tokens"][kind]
            apart["tokens"][kind] += row["workflows"]["tokens"][kind]
    return total


def newest_transcript(store, folder, timed):
    """The transcript of the session in a project's folder that began last, the timed runs passed over; None where there is none."""
    try:
        sessions, _helpers = tokens.transcripts_of(store, folder)
    except OSError as why:
        raise Stop(4, f"the transcripts in {store} cannot be read ({why.strerror or why})")
    began = {path: startups.began(path) for path in sessions if tokens.session_of(path) not in timed}
    return max((path for path, when in began.items() if when is not None), key=lambda path: (began[path], path), default=None)


def transcript_row(name, folder, runs_in, account, sight, timed, figure):
    """(a row {project, folder, session, alive, note}, the transcript) of the session that a look by hand at a project takes: the newest alive in its
    folder, on whatever Claude account, else the one that began last on its own. The transcript is None where note says why there is no `figure`. A row
    of a session on a further account has `account`."""
    row = {"project": name, "folder": folder, "session": None, "alive": None, "note": None}
    if runs_in == "cowork":
        return dict(row, note=f"runs in Claude Cowork, whose files hold no token figures: no {figure} figure."), None
    there, unread = sight.of(folder, account)
    here = live.of(sight.own, folder) if there else None
    account = here.get("account", "") if here else account
    if account:
        row["account"] = account
        if account not in sight.folders:
            return dict(row, note=f"NOT SEEN: {unread}."), None
    store = sight.store(account)
    row["alive"] = None if unread and here is None else here is not None
    if here is not None:
        row["session"] = here["id"]
        if here["id"] is None:
            return dict(row, note="NOT SEEN: the listing of live sessions does not give its session's id."), None
        found = glob.glob(os.path.join(glob.escape(store), "*", glob.escape(here["id"]) + ".jsonl"))
        if not found:
            return dict(row, note=f"NOT SEEN: the transcript of its session {here['id'][:8]} was not found."), None
        if len(found) > 1:
            return dict(row, note=f"NOT SEEN: its session {here['id'][:8]} has {len(found)} transcripts in {store}, and which is its own is not known."), None
        return row, found[0]
    there, why = look_at_store(store) if account else (True, None)          # the first's is read as ever
    if why:
        return dict(row, note=f"NOT SEEN: {why}."), None
    path = newest_transcript(store, folder, timed) if there else None
    if path is None:
        return dict(row, note=f"no transcripts for its folder in {store}."), None
    return dict(row, session=tokens.session_of(path)), path


def rows_by_hand(a, s, env, err, sleep, figure, read):
    """A row for each project named, or for each with a session at work: transcript_row's, with what read(path, name, folder) gives of its transcript."""
    if a.projects:
        places = [(name, *tokens_place(name, s, env, False)) for name in a.projects]
    else:
        places = [place for place in ((name, *tokens_place(name, s, env, True)) for name in listing(s, env, sleep)) if place[1] is not None]
    own = {place[0]: account_or_first(a.verb, place[0], s, err) for place in places}
    sight = Sight(s, env, set(own.values()) - {""})
    why = sight.whys[""]
    if why and not a.projects:
        raise Stop(4, f"the listing of live sessions could not be read ({why}): who is at work is not known; name a project to see its newest session")
    if why:
        err.write(f"conduct {a.verb}: the listing of live sessions could not be read ({why}): the session is the one that began last\n")
    if not a.projects:
        places = [place for place in places if sight.of(place[1], own[place[0]])[0]]
    timed, rows = live.timed(s["APP_SESSIONS"]), []
    for name, folder, runs_in in places:
        row, path = transcript_row(name, folder, runs_in, own[name], sight, timed, figure)
        try:
            rows.append(row if path is None else dict(row, **read(path, name, folder)))
        except OSError as unread:
            rows.append(dict(row, note=f"NOT SEEN: the transcript of its session {row['session'][:8]} cannot be read ({unread.strerror or unread})."))
    say_unseen(a.verb, sight, err)
    return rows


def startup_report(a, s, env, now, out, err, sleep):
    """conduct startup (PLAN.md, "Request 148"): the fixed load, the start-up and the reading list of the newest session of each project named, or of
    each with a session at work. It reads only: the listing of live sessions, the transcripts and, with no name, the duty listing."""
    rows = rows_by_hand(a, s, env, err, sleep, "start-up", lambda path, name, folder: startups.read(path, name, folder, env["HOME"]))
    if a.json:
        out.write(json.dumps({"now": iso(now), "projects": rows}, indent=1, ensure_ascii=False) + "\n")
    elif not rows:
        out.write("No project has a session at work.\n")
    else:
        out.write(f"Start-ups, in tokens, of each project's newest session (at {minute(now)}):\n"
                  + "".join(line + "\n" for row in rows for line in startups.lines(row)))


def growth_report(a, s, env, now, out, err, sleep):
    """conduct growth (PLAN.md, "Request 150"): how fast the newest session of each project named, or of each with a session at work, has grown over
    its last GROWTH_STRETCH replies, and what it read in them. It reads only, as conduct startup does."""
    stretch, budget = int(s["GROWTH_STRETCH"]), int(s["GROWTH_BUDGET"])

    def read(path, name, folder):
        found = growth.read(path, name, folder, env["HOME"], stretch)
        return dict(found, over=growth.over(found, budget))
    rows = growth.in_order(rows_by_hand(a, s, env, err, sleep, "growth", read))
    if a.json:
        out.write(json.dumps({"now": iso(now), "stretch": stretch, "budget": budget, "projects": rows}, indent=1, ensure_ascii=False) + "\n")
    elif not rows:
        out.write("No project has a session at work.\n")
    else:
        out.write(f"Growth over the last {stretch} replies of each project's newest session, in tokens a reply, fastest first (at {minute(now)}):\n"
                  + "".join(line + "\n" for row in rows for line in growth.lines(row, budget)))


RECORD_FLAGS = ("weekly", "resets", "fable", "spent", "cap", "credits", "currency", "source", "credits_switched")


def usage_record(a, s, now, out):
    """conduct usage record (PLAN.md, "`conduct usage`", Settled 214): one reading appended to the readings file, the
    time from the clock. The file is only ever appended to, never rewritten, and the line is refused if the file's last
    one has no line break (appending would join two readings)."""
    try:
        reading = usage.new_reading(now, a.weekly, a.resets, a.fable, a.spent, a.cap, a.credits, a.currency, a.source,
                                    a.credits_switched)
    except usage.ReadingRefused as why:
        raise Stop(2, str(why))
    path, line = s["USAGE_READINGS"], usage.line_of(reading)
    try:
        with open(path, "rb") as f:
            f.seek(0, os.SEEK_END)
            if f.tell() and (f.seek(-1, os.SEEK_END), f.read(1))[1] != b"\n":
                raise Stop(4, f"{path}: its last line has no line break, so appending would join it to the new reading; "
                              "nothing was written")
    except FileNotFoundError:
        pass
    except OSError as why:
        raise Stop(4, f"the readings file {path} cannot be read ({why.strerror or why})")
    if a.dry_run:
        out.write(f"Dry run: would append to {path}:\n{line}\n")
        return
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError as why:
        raise Stop(4, f"the readings file {path} cannot be written ({why.strerror or why})")
    out.write(f"Recorded a reading: weekly {reading['weekly']}% (resets "
              f"{usage.minute(tokens.parse_time(reading['resets']))}), in {path}.\n")


def usage_timeline(s, env, since, prices, sleep):
    """(the dollars of every reply since a time as [(time, family, dollars)], whether any project had transcripts, the
    models that have no price, the transcripts that may not be read): every mailbox's project, a conductor too, as conduct tokens --all counts them."""
    timeline, counted, unpriced, shut = [], False, set(), set()
    for name in list(listing(s, env, sleep)):
        folder, runs_in = tokens_place(name, s, env, True)
        if folder is None or runs_in == "cowork":
            continue
        try:
            sessions, helpers = tokens.transcripts_of(s["APP_TRANSCRIPTS"], folder)
            shut.update(tokens.shut_out(s["APP_TRANSCRIPTS"], folder, since))
        except OSError as why:
            raise Stop(4, f"the transcripts in {s['APP_TRANSCRIPTS']} cannot be read ({why.strerror or why})")
        counted = counted or bool(sessions)
        for when, model, figures in tokens.timeline(sessions, helpers, since):
            price = prices.models.get(model) if prices else None
            if price is None:
                unpriced.add(model)
            else:
                timeline.append((when, usage.family(model), tokens.priced(figures, price)))
    return timeline, counted, sorted(unpriced), sorted(shut)


def usage_report(a, s, env, now, out, sleep):
    """conduct usage (PLAN.md, "`conduct usage`", Settled 214): the newest reading, the dollars an hour, dollars per
    allowance point, the budget line, an estimate of now and what the rates do to what is left. It reads only."""
    path = s["USAGE_READINGS"]
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
    except FileNotFoundError:
        text = ""
    except OSError as why:
        raise Stop(4, f"the readings file {path} cannot be read ({why.strerror or why})")
    readings, bad = usage.read_readings(text)
    since = now - datetime.timedelta(hours=24)
    if readings[-usage.NEWEST:]:
        since = min(since, tokens.parse_time(readings[-usage.NEWEST:][0]["time"]))
    prices = load_prices(s)
    timeline, counted, unpriced, shut = usage_timeline(s, env, since, prices, sleep)
    rep = usage.report(readings, bad, timeline, now, stale_hours=int(s["USAGE_STALE"]),
                       usd_per_gbp=float(s["USD_PER_GBP"]), figures=prices is not None and counted,
                       rate_changed=time_of(s["RATE_CHANGED"]))
    if a.json:
        rep.update(file=path, prices={"file": s["TOKEN_PRICES"], "date": prices.date if prices else None},
                   unpriced=unpriced, unread_transcripts=shut)
        out.write(json.dumps(rep, indent=1, ensure_ascii=False) + "\n")
        return
    out.write("".join(line + "\n" for line in usage.lines(rep)))
    if unpriced:
        out.write(f"Not counted, no price in {s['TOKEN_PRICES']}: {', '.join(unpriced)}.\n")
    if shut:
        out.write(f"Not counted, {plural(len(shut), 'transcript', 'transcripts')} that cannot be read, so every figure in dollars may be too low: "
                  f"{tokens.and_more(shut)}.\n")


def usage_verb(a, s, env, now, out, err, sleep):
    if a.action == "record":
        if a.json:
            raise Stop(2, "--json is for conduct usage")
        if a.weekly is None or a.resets is None:
            raise Stop(2, "conduct usage record needs --weekly and --resets")
        return usage_record(a, s, now, out)
    for flag in RECORD_FLAGS + ("dry_run",):
        if getattr(a, flag):
            raise Stop(2, f"--{flag.replace('_', '-')} is for conduct usage record")
    return usage_report(a, s, env, now, out, sleep)


# --- conduct check: the standing check (Request 137) ---

def list_change(s, name, why, now, err, on=False, opening=False):
    """Put a project on the list of who is expected at work, or take it off, as a verb sends the message that says so. A list that cannot be
    changed never stops the verb: it is said, with what puts it right."""
    try:
        atwork.keep(s["AT_WORK"], lambda records: atwork.put_on(records, name, why, now, opening) if on
                    else atwork.taken_off(records, name, why, now))
    except atwork.ListRefused as refused:
        err.write(f"conduct: {refused}: {name} could not be {'put on' if on else 'taken off'} it (conduct check {'--in' if on else '--out'} "
                  f"{name} does it)\n")


def no_sender(s):
    """What is said where there is no mailbox podium to send from."""
    return (f"there is no mailbox {askrestart.SENDER} to send it from; make it once with: {shlex.quote(s['LOBSTER_MAIL'])} init "
            f"{askrestart.SENDER} --send-only --root {shlex.quote(s['MAIL_ROOT'])}")


def expected_project(name, s, env):
    """A project, or a conductor whose lobster.conf may lack its MODEL and EFFORT. ProjectRefused when it cannot be read."""
    return find_project(name, s["NON_CODE_DIR"], s["CODE_DIR"], env["HOME"], lacking=USUAL)


def unplaced(name, entry, s, env):
    """Why a project on duty cannot be read; None where it can, nobody is on duty (or a stale duty is all there is), or no folder has its name: a mailbox
    with no project is nobody's session."""
    if not entry.get("duty") or entry["duty"].get("stale"):
        return None
    try:
        if find_folder(name, s["NON_CODE_DIR"], s["CODE_DIR"]):
            expected_project(name, s, env)
    except ProjectRefused as why:
        return str(why)
    return None


def check(a, s, env, today, out, err, sleep, clock=None):
    """conduct check (PLAN.md, "The standing check", Settled 253; Request 137): one look at every project expected at work, mending what it can and
    telling bernstein the rest; or, with --in or --out, a change to the list by hand. A second look while one is under way is refused."""
    if a.put_on or a.take_off:
        if a.json:
            raise Stop(2, "--json is for a look, not for --in or --out (conduct --help shows the form)")
        return check_list(a, s, env, today, out, sleep)
    look = FactoryLook(s, env, sleep, clock or (lambda: today), a.dry_run, err)
    try:
        if a.dry_run:
            look.go()
        else:
            with keeping.locked(s["CHECK_STATE"], wait=0) as held:
                if not held:
                    raise Stop(3, "another conduct check is looking now: nothing was done")
                look.go()
    except OSError as why:
        raise Stop(4, f"{s['CHECK_STATE']} cannot be written ({why.strerror})")
    if look.letter_why:
        look.failed(4, look.letter_why)
    out.write(json.dumps(look.result(), indent=1, ensure_ascii=False) + "\n" if a.json else look.text())
    return look.code


def check_list(a, s, env, now, out, sleep):
    """conduct check --in NAME, --out NAME."""
    name = a.put_on or a.take_off
    boxes = listing(s, env, sleep)
    records, why = atwork.load(s["AT_WORK"])
    if why:
        raise Stop(4, why)
    if name not in boxes and not (a.take_off and name in records):
        raise Stop(3, f"there is no mailbox {name} in {s['MAIL_ROOT']}: the list was not changed")
    if a.put_on:
        try:
            project = expected_project(name, s, env)
        except ProjectRefused as refused:
            raise Stop(3, f"{refused}: the list was not changed")
        if project.session == "cowork":
            raise Stop(3, f"{name} runs in Claude Cowork, which cannot be seen from the Mac: the list was not changed")
        if state_of(boxes[name]) == "dormant":
            raise Stop(3, f"{name} is dormant: wake it with conduct wake {name}, which puts it on the list: the list was not changed")
    said = f"{name} {'would be' if a.dry_run else 'is'} {'expected at work now' if a.put_on else 'no longer expected at work'}.\n"
    if a.dry_run:
        out.write(said + "Dry run: nothing was written.\n")
        return 0
    try:
        atwork.keep(s["AT_WORK"], lambda records: atwork.put_on(records, name, "put on by hand", now) if a.put_on
                    else atwork.taken_off(records, name, "taken off by hand", now))
    except atwork.ListRefused as refused:
        raise Stop(4, str(refused))
    out.write(said)
    return 0


def rods_verb(a, s, env, now, out, err, sleep):
    """conduct rods in and conduct rods out (PLAN.md, Settled 265): set every project expected at work to the relaxed pace and keep that it was
    done on purpose, or set those back to normal. It sends no mail and rings nobody."""
    kept, why = rods.load(s["RODS"])
    if why:
        raise Stop(4, f"{why}: nothing was set. Move the file away and the rods count as out")
    if a.way == "in":
        rods_in(a, kept, s, env, now, out, err, sleep)
    elif kept["in"]:
        rods_out(a, kept, s, env, now, out, err, sleep)
    else:
        out.write("The rods are not in: nothing was set.\n")


def rods_in(a, kept, s, env, now, out, err, sleep):
    records, why = atwork.load(s["AT_WORK"])
    if why:
        raise Stop(4, f"{why}: nothing was set")
    boxes, hidden = listing_of_each(s, env, sleep)
    names = [name for name, record in sorted(records.items()) if record["on"] and not own(name, s)]
    doubted = {name: hidden[name] for name in names if name in hidden}
    unread = {name: unplaced(name, entry, s, env) for name, entry in sorted(boxes.items())
              if name not in names and not own(name, s) and entry.get("pace") != "relaxed"}
    unread = {name: why for name, why in unread.items() if why}
    if not names:
        out.write("Nobody is on the list of who is expected at work: nobody's pace was set.\n")
    names = [name for name in names if name not in doubted and to_be_set(name, boxes.get(name), a.way, kept, out)]
    if a.dry_run:
        out.write("".join(f"Would not set the pace of {name}, which is on duty, since it cannot be read ({why}).\n" for name, why in unread.items()))
        would_set(names, "relaxed", "in, so that conduct check leaves the relaxed pace alone", out, doubted)
        return
    prints.last_look(err)
    try:                                # kept before the first pace is set, or a check that looks meanwhile would set it back
        after = rods.keep(s["RODS"], lambda held: rods.went_in(held, names, now))
    except rods.NotKept as refused:
        raise Stop(4, f"{refused}: nothing was set")
    failed = {**set_paces(names, "relaxed", s, env, out), **doubted}
    out.write(f"The rods are in since {succession.said(after['since'], now)}. conduct check leaves the relaxed pace alone until: conduct rods out\n")
    wrong = [not_set(failed, "relaxed")] if failed else []
    if unread:
        each = "It goes on at its own pace" if len(unread) == 1 else "Each goes on at its own pace"
        wrong.append(f"the pace of {factorycheck.plural(len(unread), 'project')} on duty was not set, since {'it' if len(unread) == 1 else 'they'} cannot be "
                     f"read: {'; '.join(f'{name} ({why})' for name, why in unread.items())}. {each}: put that right, then run conduct rods in again")
    if wrong:
        raise Stop(4, "\nconduct: ".join(wrong))


def rods_out(a, kept, s, env, now, out, err, sleep):
    boxes, hidden = listing_of_each(s, env, sleep)
    doubted = {name: hidden[name] for name in kept["set"] if name in hidden}
    names = [name for name in kept["set"] if name not in doubted and to_be_set(name, boxes.get(name), a.way, kept, out)]
    if a.dry_run:
        would_set(names, "normal", "in still, for the one in doubt" if len(doubted) == 1 else "in still, for those in doubt" if doubted else "out", out, doubted)
        return
    prints.last_look(err)
    failed = {**set_paces(names, "normal", s, env, out), **doubted}
    wrong = [not_set(failed, "normal")] if failed else []
    try:                                # those that failed stay set, so that a second run takes them up and the check leaves them alone till then
        rods.keep(s["RODS"], lambda held: {**held, "set": sorted(failed)} if failed else rods.went_out(now))
    except rods.NotKept as refused:
        wrong.append(str(refused))
    if wrong:
        raise Stop(4, f"{'; '.join(wrong)}; so the rods still count as in for conduct check: run conduct rods out again")
    out.write(f"The rods are out (they were in since {succession.said(kept['since'], now)}).\n")


def would_set(names, level, kept_as, out, doubted):
    """The dry run's words for the paces and for what would be kept. Stops with those of whom it cannot be told who is on duty there: {name: why}."""
    out.write("".join(f"Would set the pace of {name} to {level}.\n" for name in names)
              + f"Would keep that the rods are {kept_as}.\nDry run: nothing was set or kept.\n")
    if doubted:
        raise Stop(4, not_set(doubted, level, "would not"))


def set_paces(names, level, s, env, out):
    """Set the pace of each and say so; {name: why} of those whose pace could not be set."""
    failed = {}
    for name in names:
        try:
            pace(s, env, name, level)
        except Stop as stopped:
            failed[name] = first_line(stopped)
        else:
            out.write(f"Set the pace of {name} to {level}.\n")
    return failed


def not_set(failed, level, how="could not"):
    return (f"the pace of {factorycheck.plural(len(failed), 'project')} {how} be set to {level}: "
            + "; ".join(f"{name} ({why})" for name, why in failed.items()))


def to_be_set(name, entry, way, kept, out):
    """Whether conduct rods sets the pace of a project, whose mailbox's entry this is (None: it has none). Why not is said, but of one that an
    earlier `rods in` has set already."""
    if entry is None:
        why = "has no mailbox: passed over"
    elif way == "in":
        if entry.get("pace") == "eager":
            out.write(f"{name} is at the eager pace: rods out will set it to normal.\n")
        if entry.get("pace") != "relaxed" or name in kept["set"]:
            return entry.get("pace") != "relaxed"
        why = "is at the relaxed pace already: it is left so, and rods out will not change it"
    elif entry.get("pace") != "relaxed":
        why = f"is at the {entry.get('pace') or 'normal'} pace: left so"
    elif state_of(entry) == "dormant":
        why = "is dormant: its pace is left relaxed, and conduct wake sets it to normal"
    else:
        return True
    out.write(f"{name} {why}.\n")
    return False


RINGS_FOR = datetime.timedelta(minutes=5)        # how old a look may be and still ring


class FactoryLook:
    """One look of conduct check: `see` reads everything, factorycheck says what is wrong and what is to be done, `act` does it, and `text` and
    `result` say it. A dry run does all of it but `act` and the writing."""

    def __init__(self, s, env, sleep, clock, dry, err):
        self.s, self.env, self.sleep, self.clock, self.dry, self.err = s, env, sleep, clock, dry, err
        self.now = clock()
        self.code, self.signed_out = 0, {}
        self.blind, self.records, self.folders = [], None, {}
        self.rods = rods.OUT                      # whether the rods are in, as conduct rods keeps it; None where that cannot be read
        self.sight, self.there, self.accounts = None, {}, {}         # who is alive, on every account; and by project: its sessions, and its account
        self.on = Accounts({**s, "EVERY_ACCOUNT": True}, env)        # what each project's session is rung with
        self.facts, self.refused = {}, {}         # by project expected: what was seen of it, or why it could not be seen
        self.strays = {}                          # {project: how many things in its new mail cannot be read}
        self.off_list = set()                     # those on duty that cannot be read, and so were never put on the list
        self.done, self.steps, self.spells, self.last = [], [], {}, None
        self.alive = set()                        # the ids of every session alive
        self.over, self.unseen, self.judged = [], [], {}         # the sessions that started over budget, what of whom cannot be seen, and the judged
        self.fast, self.growth = [], {}           # the sessions that have begun to grow fast, and what is kept of each one's growth
        self.boxes = {}                           # the duty listing
        self.processes = None                     # the process list as printed, or None where it cannot be read
        self.full, self.filling, self.windows = {}, [], {}       # by project: how full each session's window is; those to be told of; what is kept
        self.letter = []                          # what is kept for the day's letter
        self.letter_at, self.letter_why = dayletter.time_of(s["CHECK_LETTER"])       # when that goes, or None: at once; and what is wrong with the setting

    # --- reading ---

    def source(self, name, read):
        """What read() gives, (it, None) or (None, why); a source that cannot be read is kept among the blind, and gives None."""
        try:
            got, why = read()
        except Stop as stopped:
            got, why = None, first_line(stopped)
        if got is None:
            self.blind.append(f"{name} cannot be read ({why})")
        return got

    def see(self):
        """Read the duties, the live sessions, the processes and each project's own mail, and bring the list up to date with them."""
        boxes = self.source("the duty listing", lambda: (listing(self.s, self.env, self.sleep), None))
        self.sight = Sight(self.s, self.env, accounts_in_use(boxes or (), self.s, self.env["HOME"]))
        self.source("the listing of live sessions", lambda: (None if self.sight.whys[""] else self.sight, self.sight.whys[""]))
        self.processes = self.source("the process list", lambda: serverwaits.read(self.s["PS"], self.env))
        self.rods, why = rods.load(self.s["RODS"])
        if why:
            self.blind.append(why)
        self.records, why = atwork.load(self.s["AT_WORK"])
        if why:
            self.blind.append(why)
        self.alive = {session["id"] for there in self.sight.own.values() for session in there}
        if boxes is None or not self.sight.any_read() or self.records is None:
            self.refused = dict.fromkeys(self.expected(), None)
            return
        self.boxes, seen = boxes, {}
        for name, entry in boxes.items():
            if not (name == askrestart.SENDER and entry.get("send_only")):
                seen.update(self.look_at(name, entry))
        try:
            self.records = atwork.settle(self.records, seen, self.now) if self.dry else atwork.keep(
                self.s["AT_WORK"], lambda records: atwork.settle(records, seen, self.now))
        except atwork.ListRefused as refused:
            self.blind.append(str(refused))
        for name in self.expected():
            if name not in boxes:
                self.refused[name] = "there is no mailbox of its name"
            if name not in self.refused:
                self.facts[name] = self.facts_of(name, boxes[name], self.processes)
        self.facts = {name: one for name, one in self.facts.items() if one is not None}

    def expected(self):
        """Who is expected at work: those on the list, and those on duty that could not be put on it."""
        return sorted({name for name, record in (self.records or {}).items() if record["on"]} | self.off_list)

    def look_at(self, name, entry):
        """{name: what atwork.settle asks of a project}; {} for a mailbox that is no project, or one that cannot be read."""
        on = self.records.get(name, {}).get("on", False)
        try:
            project = expected_project(name, self.s, self.env)
        except ProjectRefused as refused:
            if not on and unplaced(name, entry, self.s, self.env):
                self.off_list.add(name)
            if on or name in self.off_list:
                self.refused[name] = f"its project cannot be read ({refused})"
            return {}
        there, why = otheraccounts.seen_in(self.sight, project.folder, project.account)
        if why:
            if on:              # that the first account's listing cannot be read is said once, for the look itself
                said_once = not project.account and self.sight.whys[""]
                self.refused[name] = None if said_once else f"whether a session of its is alive is not known ({why})"
            return {}
        self.folders[name], self.there[name], self.accounts[name] = project.folder, there, project.account
        handover = None
        if on and handed_over(entry):
            handover, why = self.handover_of(name)
            if why:
                self.refused[name] = f"its handover cannot be read ({why})"
                return {}
        duty = entry.get("duty") or {}
        try:
            since = atwork.when_of(duty["since"]) if duty else None
        except (KeyError, TypeError, ValueError):
            since = None
        starts = [began for began in map(succession.started_at, there) if began is not None]
        return {name: {"alive": len(there), "since": since, "started": max(starts, default=None), "dormant": state_of(entry) == "dormant",
                       "cowork": project.session == "cowork", "handover": handover}}

    def handover_of(self, name):
        """({"when", "says"} of the handover that waits in a project's mailbox, None), or (None, why). Of its words only "Carry on now" is
        looked for."""
        messages, why = self.mail_of(name)
        if why:
            return None, why
        own_notes = [m for m in messages if m["from"] == name]
        if not own_notes:
            return None, "it is not in its new mail"
        newest = max(own_notes, key=lambda m: m["sent"])
        try:
            text = run([self.s["LOBSTER_MAIL"], "read", "--as", name, "--root", self.s["MAIL_ROOT"], newest["id"]], self.env,
                       f"lobster-mail read for {name}")
        except Stop as stopped:
            return None, first_line(stopped)
        return {"when": newest["sent"], "says": atwork.carry_on(text)}, None

    def mail_of(self, name):
        """([{"id", "from", "subject", "sent", "urgent"}] of a project's unread mail, None), or (None, why). What cannot be read is left out, as
        lobster-mail's own watch leaves it out: no session could claim it, and each look would ring for it again."""
        messages, why = new_mail_of(self.s, self.env, name)
        if why:
            return None, why
        try:
            listed = maillist.read(messages)
        except ValueError:
            return None, NOT_JSON_MAIL
        found = [{"id": m["id"], "from": m["from"], "subject": m["subject"], "sent": sent_at(m), "urgent": m["urgent"]} for m in listed if not m["unreadable"]]
        self.strays[name] = len(listed) - len(found)
        return (None, "a message's date cannot be read") if any(m["sent"] is None for m in found) else (found, None)

    def facts_of(self, name, entry, processes):
        """The facts factorycheck judges a project by, or None when its mail cannot be read."""
        there = self.there[name]
        waiting_mail, why = self.mail_of(name) if entry.get("new") or entry.get("handover_waiting") else ([], None)
        if why:
            self.refused[name] = f"its new mail cannot be read ({why})"
            return None
        starts = [m["sent"] for m in waiting_mail if m["from"] == "bernstein" and m["subject"] == f"Start: {name}"]
        handover = self.handover_of(name)[0] if handed_over(entry) else None
        try:
            gathering = atwork.when_of((entry.get("duty") or {}).get("gathering_until"))
        except (TypeError, ValueError):         # none, or no time
            gathering = None
        return {"sessions": there, "gathering": gathering, "pace": entry.get("pace") or "normal", "handover": handover, "start": max(starts) if starts else None,
                "unread": [m for m in waiting_mail if m["from"] != name],
                "watching": None if processes is None else watches.own(processes, name, [x["pid"] for x in there]),
                "asks": any(why_not_idle(x, entry) == WAITS for x in there),
                "astray": live.astray(there, self.accounts[name]) is not None,
                "work": None if processes is None else work_of(there, processes, self.s, self.now, self.sight.store_of)}

    # --- the look ---

    def go(self):
        self.see()
        state = self.load_state()
        self.last = state["looked"]
        gap = factorycheck.is_gap(self.last, self.now)
        counted = self.now if gap else atwork.when_of(state["counted_from"])
        for one in self.facts.values():         # not known whether they are in: a pace that may be relaxed on purpose is left alone
            one["damped"] = one["pace"] == "relaxed" and (factorycheck.NOT_KNOWN if self.rods is None else self.rods["in"])
        faults = {name: factorycheck.judge(one, self.now, counted) for name, one in self.facts.items()}
        unsure = {name: {"asleep"} for name, one in self.facts.items() if one["watching"] is None}
        for name, why in self.refused.items():
            unsure[name] = set(factorycheck.KINDS)
            if why:
                faults[name] = {"blind": why}
        if self.records is None:                # who is expected is not known: every spell stands
            unsure.update({name: set(factorycheck.KINDS) for name in state["spells"] if name})
        unknown = factorycheck.all_unknown(self.facts.values())
        if unknown:
            self.blind.append(unknown)
        if self.blind:
            faults[""] = {"blind": "; ".join(self.blind)}
        if self.blind or any(self.refused.values()):
            self.code = 4
        self.spells = factorycheck.advance(state["spells"], faults, unsure, self.now, gap)
        self.rings, self.paces = ({name: factorycheck.recent(times, self.now) for name, times in state[key].items()} for key in ("rings", "paces"))
        for name in sorted(self.spells):
            now_seen = {kind: spell for kind, spell in self.spells[name].items() if kind in faults.get(name, {})}
            self.steps += factorycheck.plan(name, now_seen, self.facts.get(name), self.rings.get(name, []), self.paces.get(name, []),
                                            self.now)
        self.judged, self.growth, self.windows, self.counted = state["starts"], state["growth"], state["windows"], counted
        self.letter = state["letter"]
        if self.dry:
            self.see_windows(state["windows"], gap)
            self.see_starts(state["starts"])
            self.see_growth(state["growth"])
            self.would()
            return
        try:
            self.act()              # before any transcript is read: what goes wrong there must keep nobody from being rung, and no letter back
            self.tell_letter()
            self.see_windows(state["windows"], gap)
            self.tell_windows()
            self.see_starts(state["starts"])
            self.tell_starts()
            self.see_growth(state["growth"])
            self.tell_growth()
        finally:
            self.remember()

    def remember(self):
        """Keep what this look has seen and done so far. After each ring and pace, not at the end alone: podium ends a look that takes too long with a
        signal that nothing outlives, and one that forgot its rings would make them again at the next look."""
        keeping.write_whole(self.s["CHECK_STATE"], json.dumps(
            {"looked": atwork.stamp(self.clock()), "counted_from": atwork.stamp(self.counted), "spells": self.spells, "rings": self.rings,
             "paces": self.paces, "starts": self.judged, "growth": self.growth, "windows": self.windows, "letter": self.letter, "look": self.result()},
            indent=1, ensure_ascii=False) + "\n")

    def see_windows(self, kept, gap):
        """How full the context window of each session of a project expected is (Request 158). session-check is asked only of a transcript that has changed
        since conduct status or an earlier look asked."""
        kept = {ident: kept[ident] for ident in self.still_kept({ident: one["seen"] for ident, one in kept.items()})}
        self.windows, warn = dict(kept), int(self.s["CONTEXT_WARN"])
        figures = Figures(self.s["SESSION_CHECK"], self.env, int(self.s["CONTEXT_WINDOW"]), warn)
        projects = [name for name in self.expected() if name in self.there]
        asked = KeptFigures(figures, self.sight.place, self.s["FIGURES"]) if projects else None
        for name in projects:
            self.full[name] = []
            for session in self.those_at_hand(name, self.boxes[name]):
                figures.why = None                      # the reason of this session's own figure
                figure = asked.of(session["id"], session["pid"])
                percent, key = figure and figure["percent"], session["id"] or f"process {session['pid']}"
                self.full[name].append({"session": session["id"], "percent": percent})
                entry = self.windows[key] = filling.seen(kept.get(key), percent, self.now, gap)
                if filling.due(entry, percent, warn, self.now, busy=self.does(session) == "busy"):
                    self.filling.append({"project": name, "session": live.label(session), "key": key, "percent": percent, **self.window_words(
                        name, session, figure, entry, figures.why or "session-check context cannot tell")})
        if asked and not self.dry:
            why = asked.keep(all_asked=False)           # conduct status asks of more sessions than a look does
            if why:
                self.failed(4, why)

    def those_at_hand(self, name, entry):
        """The sessions of a project expected whose windows are looked at, also where its mail cannot be read: none once it has handed over."""
        there = [] if handed_over(entry) else self.there[name]
        if len(there) < 2:
            return there
        began = []
        for session in there:           # not by its process alone, which the app starts again whenever it opens
            seen = stat_of(self.sight.store_of(session["id"]), session["id"])
            watching = None if self.processes is None or session["pid"] is None else watches.own(self.processes, name, [session["pid"]])
            began.append((session, succession.when(seen and startups.began(seen["path"])) or succession.started_at(session), watching))
        return filling.counted(began, succession.when((entry.get("duty") or {}).get("since")))

    @staticmethod
    def does(session):
        """What one session is doing, as factorycheck has it."""
        return factorycheck.doing({"sessions": [session], "handover": None})

    def window_words(self, name, session, figure, entry, why):
        """{"what", "words"}: what bernstein is told of a session's window, short and in full."""
        if figure is None:
            return {"what": "is of a context window that is not known", "words": filling.lost_words(entry["lost"]["since"], why, self.now)}
        store = self.sight.store_of(session["id"])
        there, grown, since = stat_of(store, session["id"]), None, None
        with contextlib.suppress(OSError):
            grown = there and growth.read(there["path"], name, self.folders[name], self.env["HOME"], int(self.s["GROWTH_STRETCH"]))
        does = self.does(session)
        if does == "busy":
            since = there and doing.turn_began(there["path"])
        elif does not in (factorycheck.UNKNOWN, factorycheck.CANNOT_TELL):
            since = reply_of(store, session["id"])["last_reply"]
        return {"what": f"is at {figure['percent']}% of its context window", "words": filling.reached_words(figure, grown, does, since, self.now)}

    def tell_windows(self):
        """Tell bernstein of the windows that are filling, and in a mail of its own of those not known; one it could not be told of is due again at the next
        look. Its own session is among them: a session at work reads its mail."""
        for ones, words, urgent in self.window_mails():
            for one in self.told_of(ones, None, words, to_itself=True, urgent=urgent):
                self.windows[one["key"]] = filling.told(self.windows[one["key"]], one["percent"], self.now)

    def window_mails(self):
        """[(the sessions, the words of the mail, whether it is urgent)], for each mail that there is something for."""
        full = sorted((one for one in self.filling if one["percent"] is not None), key=lambda one: -one["percent"])
        lost = [one for one in self.filling if one["percent"] is None]
        return ([(full, filling.mail_words(full, int(self.s["CONTEXT_WARN"])), full[0]["percent"] >= filling.URGENT)] if full else []) + (
            [(lost, filling.LOST_MAIL, False)] if lost else [])

    def see_starts(self, judged):
        """Judge each session of a project expected whose start-up is over and that no look has judged (Request 148). With neither budget set, or with
        the live sessions not known, no transcript is read."""
        self.judged = dict(judged)
        budgets = int(self.s["FIXED_LOAD_BUDGET"]), int(self.s["STARTUP_BUDGET"])
        if not any(budgets) or not self.facts:
            return
        starts = startups.Starts(self.sight.store_of, self.env["HOME"])
        self.judged = self.still_kept(judged)
        for name, one in sorted(self.facts.items()):
            for session in factorycheck.present(one):
                if session["id"] in self.judged:
                    continue
                row = starts.of(session["id"], name, self.folders[name])
                over = None if row is None else overstarts.judge(row, *budgets)
                if row is None:
                    self.unseen.append(f"{name}: its start-up")
                elif over:
                    self.over.append({"project": name, "session": live.label(session), "id": session["id"], "words": overstarts.words(row, *budgets)})
                elif over is False:
                    self.judged[session["id"]] = atwork.stamp(self.now)

    def still_kept(self, judged):
        """overstarts.still_kept; all of it while an account was not seen, since who is alive there is not known."""
        return overstarts.still_kept(judged, self.alive, self.now) if self.sight.whole() else dict(judged)

    def see_growth(self, kept):
        """Whether each session of a project expected grows faster than GROWTH_BUDGET over its last GROWTH_STRETCH replies (Request 150). One whose
        transcript is as large as when it was last read is not read again; with no budget set, or the live sessions not known, none is."""
        self.growth, budget = dict(kept), int(self.s["GROWTH_BUDGET"])
        if not budget or not self.facts:
            return
        seen = self.still_kept({ident: one["seen"] for ident, one in kept.items()})
        self.growth = {ident: kept[ident] for ident in seen}
        for name, one in sorted(self.facts.items()):
            for session in factorycheck.present(one):
                before = self.growth.get(session["id"]) or {"size": None, "fast": None}
                there = stat_of(self.sight.store_of(session["id"]), session["id"])
                if there is None:
                    self.unseen.append(f"{name}: its growth")
                elif there["size"] != before["size"]:
                    self.judge_growth(name, session, before["fast"], there, budget)

    def judge_growth(self, name, session, fast, there, budget):
        """Read one session's growth and keep it; one that has begun to grow fast is kept once bernstein has been told."""
        try:
            found = growth.read(there["path"], name, self.folders[name], self.env["HOME"], int(self.s["GROWTH_STRETCH"]))
        except OSError:
            self.unseen.append(f"{name}: its growth")
            return
        now = atwork.stamp(self.now)
        over = growth.over(found, budget)
        if over and fast is None:
            self.fast.append({"project": name, "session": live.label(session), "id": session["id"], "words": growth.words(found, budget),
                              "keep": {"size": there["size"], "seen": now, "fast": {"since": now, "rate": found["rate"]}}})
            return
        if over:
            fast = dict(fast, rate=found["rate"])
        elif found["rate"] is not None:         # with no figure, as after a compaction, a spell neither begins nor ends
            fast = None
        self.growth[session["id"]] = {"size": there["size"], "seen": now, "fast": fast}

    def load_state(self):
        """What the last look kept, or that of no look yet."""
        path = self.s["CHECK_STATE"]
        try:
            with open(path, encoding="utf-8") as f:
                return factorycheck.state_of(f.read())
        except FileNotFoundError:
            pass
        except (OSError, ValueError):
            self.err.write(f"conduct check: {path} cannot be read: what earlier looks saw is forgotten\n")
        return factorycheck.state_of(None)

    # --- doing ---

    def failed(self, code, words):
        self.code = self.code or code
        self.err.write(f"conduct check: {words}\n")

    def did(self, step, words, note):
        """Say what was done, and add it to the log."""
        self.done.append({"project": step["project"], "do": step["do"], "words": words})
        path = self.s["CHECK_LOG"]
        try:
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            with open(path, "a", encoding="utf-8") as f:
                f.write(f"{self.clock():%Y-%m-%dT%H:%MZ} {step['project'] or 'the check'}: {step['words']}: {note}\n")
        except OSError as why:
            self.failed(4, f"{path} cannot be written ({why.strerror})")

    def act(self):
        tells = []
        for step in self.steps:
            if step["do"] == "pace":
                self.set_pace(step)
            elif step["do"] == "ring":
                tells += self.ring(step)
            elif step["do"] == "tell":
                tells.append(step)
        self.tell(tells)

    def mark(self, step, key):
        self.spells[step["project"]][step["kind"]][key] = atwork.stamp(self.clock())

    def set_pace(self, step):
        name = step["project"]
        try:
            pace(self.s, self.env, name, "normal")
        except Stop as stopped:
            self.failed(4, f"{name}: {stopped.message}")
            return
        self.mark(step, "acted")
        self.paces.setdefault(name, []).append(atwork.stamp(self.clock()))
        self.did(step, f"Set the pace of {name} to normal.", "set to normal")
        self.remember()

    def line_for(self, name):
        """The line, and the prompt that asks for it, that a session asleep is rung with."""
        return bell.RELAXED if factorycheck.damped(self.facts[name]) else bell.WATCH


    def ring(self, step):
        """Ring a session asleep, if a fresh look says it still may be; [a step that tells bernstein] when the ring failed."""
        name = step["project"]
        if self.clock() - self.now >= RINGS_FOR:            # a ring may take a minute and a half, and podium gives the whole look fifteen
            self.did(step, f"Did not ring {name}: this look is over five minutes old already, so it is left for the next one.", "not rung, left for the next look")
            return []
        s, env = self.on.of(name)
        found, timed, unread = everyone(s, env)
        records, unlisted = atwork.load(self.s["AT_WORK"])
        why = f"the listing of live sessions cannot be read ({unread})" if found is None else unlisted
        if why:
            self.failed(4, f"{name} was not rung: {why}")
            self.did(step, f"Did not ring {name}: {why}.", f"not rung, {why}")
            return []
        there = live.there(live.without(found, timed), self.folders[name])
        if len(there) != 1 or there[0]["status"] != "idle":
            self.did(step, f"Did not ring {name}: its session is no longer idle, or no longer alone in its folder.", "not rung, no longer idle")
            return []
        if not records.get(name, {}).get("on"):
            self.did(step, f"Did not ring {name}: it is no longer expected at work.", "not rung, no longer expected")
            return []
        handed = handed_over_now(name, s, env, self.sleep, there)            # the line would make it check in, and so take its duty back
        if handed:
            self.did(step, f"Did not ring {name}: it has handed over.", "not rung, it has handed over")
            return []
        if handed is None:
            self.failed(4, f"{name} was not rung: {NOT_KNOWN_HANDED}")
            self.did(step, f"Did not ring {name}: {NOT_KNOWN_HANDED}.", f"not rung, {NOT_KNOWN_HANDED}")
            return []
        notes = io.StringIO()
        cannot = login_state(self.signed_out, s, env, notes)
        done, why = ("not", cannot) if cannot else bell.ring(
            s["CLAUDE"], there[0], [x for each in found.values() for x in each], env, saying=self.line_for(name))
        self.mark(step, "acted")
        self.rings.setdefault(name, []).append(atwork.stamp(self.clock()))
        if done == "rung":
            self.did(step, f"Rang {name}'s session ({live.shown(there[0])}).", "rung")
        self.remember()
        if done == "rung":
            return []
        how = "rung wrongly" if done == "wrongly" else "not rung"
        self.failed(NOT_RUNG, f"{name}'s session was {how}: {why}")
        return [{**step, "do": "tell", "words": f"{step['words']}; its session was {how}: {why}"}]

    def tell(self, tells):
        """Send bernstein the one message of this look. Of bernstein itself nothing is mailed: podium shows it."""
        for step in [t for t in tells if t["project"] == "bernstein"]:
            self.mark(step, "told")
            self.did(step, f"bernstein is {factorycheck.IS[step['kind']]}: it is not mailed about itself.", "said here only")
        tells = [t for t in tells if t["project"] != "bernstein"]
        if not tells:
            return
        if self.mailed(*factorycheck.message(tells, self.now)):
            for step in tells:
                self.mark(step, "told")
                self.did(step, f"Told bernstein that {factorycheck.is_wrong(step)}.", "told bernstein")

    def mailed(self, subject, body, urgent=False):
        """Send bernstein a message as podium; whether it went."""
        if not os.path.isdir(os.path.join(self.s["MAIL_ROOT"], askrestart.SENDER)):
            self.failed(4, f"bernstein was not told: {no_sender(self.s)}")
            return False
        try:
            run([self.s["LOBSTER_MAIL"], "send", "--as", askrestart.SENDER, "--to", "bernstein", "--subject", subject, *(["--urgent"] if urgent else []),
                 "--root", self.s["MAIL_ROOT"], "-"], self.env, "lobster-mail send to bernstein", stdin=body, also_fine=(DELIVERED,))
        except Stop as stopped:
            self.failed(4, f"bernstein was not told: {stopped.message}")
            return False
        return True

    def tell_starts(self):
        """Tell bernstein of the sessions that started over budget; one it could not be told of is judged again at the next look."""
        for one in self.kept_or_told(self.over, "started over budget", overstarts.STARTED):
            self.judged[one["id"]] = atwork.stamp(self.now)

    def tell_growth(self):
        """Tell bernstein of the sessions that have begun to grow fast; one it could not be told of is looked at again at the next look."""
        for one in self.kept_or_told(self.fast, "is growing fast", growth.TOLD):
            self.growth[one["id"]] = one["keep"]

    def kept_or_told(self, ones, what, words):
        """Keep these sessions for the day's letter, or tell bernstein of them in one mail now where no time is set for it. [those kept, told or said]."""
        if self.letter_at is None:
            one, several, last = words
            return self.told_of(ones, what, (one, several, dayletter.with_why(last, self.letter_why)))
        others = [one for one in ones if one["project"] != "bernstein"]
        for one in others:
            self.letter.append(dayletter.entry(one, what, self.now))
            self.did({"project": one["project"], "do": "keep", "words": what.replace("is ", "", 1)},
                     f"Kept for the day's letter that {one['project']} {what}.", "kept for the day's letter")
        return others + self.told_of([one for one in ones if one["project"] == "bernstein"], what, words)

    def tell_letter(self):
        """Send the day's letter once its time has come, and keep at once that it went; one that did not go is tried at the next look."""
        if dayletter.due(self.letter, self.letter_at, self.now) and self.mailed(*dayletter.message(self.letter, self.now, self.letter_why)):
            said, self.letter = dayletter.counted(self.letter), []
            self.did({"project": "", "do": "tell", "words": f"the day's letter, {said}"}, f"Sent bernstein the day's letter: {said}.", "told bernstein")
            self.remember()

    def told_of(self, ones, what, words, to_itself=False, urgent=False):
        """Tell bernstein in one mail what is so of these sessions (each its own "what", else that given); of its own it is only said here, unless
        to_itself. [those told or said]."""
        others = [one for one in ones if to_itself or one["project"] != "bernstein"]
        went = bool(others) and self.mailed(*overstarts.message(others, self.now, words), urgent=urgent)
        done = [one for one in ones if went or one not in others]
        for one in done:
            own_one, what = one not in others, one.get("what", what)
            self.did({"project": one["project"], "do": "tell", "words": what.replace("is ", "", 1)},
                     f"bernstein {what}: it is not mailed about itself." if own_one else f"Told bernstein that {one['project']} {what}.",
                     "said here only" if own_one else "told bernstein")
        return done

    def would(self):
        """The dry run's words for each step."""
        tells = [step for step in self.steps if step["do"] == "tell" and step["project"] != "bernstein"]
        for step in self.steps:
            name, words = step["project"], None
            if step["do"] == "wait":
                words = self.would_later(step)
            elif step["do"] == "pace":
                words = f"Would set the pace of {name} to normal."
            elif step["do"] == "ring":
                words = f"Would ring {name}'s session ({live.shown(self.facts[name]['sessions'][0])}) with this line: {self.line_for(name)[0]}"
            elif name == "bernstein":
                words = f"Would say here only that bernstein is {factorycheck.IS[step['kind']]}: it is not mailed about itself."
            if words:
                self.done.append({"project": name, "do": step["do"], "words": words})
        if tells:
            self.would_send(*factorycheck.message(tells, self.now))
        if dayletter.due(self.letter, self.letter_at, self.now):
            self.would_send(*dayletter.message(self.letter, self.now, self.letter_why))
        else:
            for one in self.letter:
                self.done.append({"project": one["project"], "do": "keep", "words": "Kept for the day's letter, which goes at the first look from "
                                  f"{dayletter.goes(self.letter, self.letter_at):%Y-%m-%dT%H:%MZ} on: {dayletter.line(one)}"})
        for ones, _words, urgent in self.window_mails():
            for one in ones:
                self.done.append({"project": one["project"], "do": "tell",
                                  "words": f"Would tell bernstein{', marked urgent,' if urgent else ''} of {one['project']}: {one['words']}"})
        for ones, what in ((self.over, "started over budget"), (self.fast, "is growing fast")):
            for one in ones:
                do, lead = ("tell", "Would say here only that") if one["project"] == "bernstein" else (
                    ("keep", "Would keep for the day's letter that") if self.letter_at is not None else ("tell", "Would tell bernstein that"))
                self.done.append({"project": one["project"], "do": do, "words": f"{lead} {one['project']} {what}: {one['words']}"})

    def would_send(self, subject, body):
        self.done.append({"project": "bernstein", "do": "tell", "words": f"Would send to bernstein, as {askrestart.SENDER}, subject \"{subject}\":\n\n{body}"})

    def would_later(self, step):
        name, when = step["project"], f"{step['when']:%H:%M}Z"
        if step["kind"] == "pace":
            return f"Would set the pace of {name} to normal, if it is still so at {when}."
        if step["kind"] == "asleep" and not factorycheck.unringable(self.facts[name]):
            return f"Would ring {name}'s session, if it still is asleep at {when}."
        return f"Would tell bernstein that {factorycheck.is_wrong(step)}, if it still is at {when}."

    # --- saying ---

    def rows(self):
        """One row for each project expected, those not awake first."""
        rows = []
        for name in self.expected():
            spells, one = self.spells.get(name, {}), self.facts.get(name)
            faults = [{"kind": kind, "what": spells[kind]["what"], "since": spells[kind]["since"], "lasting":
                       self.now >= factorycheck.acts_at(kind, spells[kind]), "acted": spells[kind]["acted"], "told": spells[kind]["told"]}
                      for kind in factorycheck.KINDS if kind in spells]
            lasting = next((fault for fault in faults if fault["lasting"]), None)
            known = one is not None
            rows.append({"project": name, "awake": factorycheck.awake(one, lasting is not None) if known else None,
                         "says": lasting["what"] if lasting else factorycheck.well(one, self.now) if known else "not known at this look",
                         "since": lasting["since"] if lasting else None, "on_since": None if name in self.off_list else self.records[name]["since"],
                         "faults": faults, "windows": self.full.get(name, []), **({"unreadable": self.strays[name]} if self.strays.get(name) else {})})
        return sorted(rows, key=lambda row: row["awake"] is True)

    def result(self):
        """The look as --json prints it, and as it is kept for podium."""
        rows = self.rows()
        return {"looked": atwork.stamp(self.now), "last_look": self.last, "expected": len(rows), "awake": sum(row["awake"] is True for row in rows),
                "projects": rows, "not_expected": [{"project": name, "since": record["since"], "why": record["why"]}
                                                   for name, record in sorted((self.records or {}).items()) if not record["on"]],
                "blind": self.blind, "done": self.done, "dry_run": self.dry, "rods_in": self.rods["since"] if self.rods and self.rods["in"] else None,
                "relaxed": sum(bool(one["damped"]) for one in self.facts.values())}

    def text(self):
        found = self.result()
        lead = f"{self.now:%Y-%m-%dT%H:%MZ}: "
        if self.records is None:
            lead += "who is expected at work is not known.\n"
        elif not found["expected"]:
            lead += "nobody is expected at work.\n"
        elif not self.facts and not any(self.refused.values()):
            lead += f"{found['expected']} expected at work, and how they are is not known.\n"
        else:
            lead += f"{found['expected']} expected at work, {found['awake']} awake.\n"
        lines = [self.last_words()] if self.dry else []
        lines += [f"NOT SEEN: {why}\n" for why in self.blind]
        if found["rods_in"]:
            lines.append(f"The rods are in since {succession.said(found['rods_in'], self.now)}: a relaxed pace is left alone ({factorycheck.plural(found['relaxed'], 'project')}).\n")
        for row in found["projects"]:
            lines += self.row_lines(row)
        if found["not_expected"]:
            lines.append("Not expected: " + "; ".join(f"{one['project']} ({one['why']}, {one['since'][:16]}Z)" for one in found["not_expected"])
                         + ".\n")
        lines += [f"{what} is NOT SEEN: its transcript cannot be read\n" for what in self.unseen]
        lines += [step["words"].rstrip("\n") + "\n" for step in self.done]
        return lead + "".join(lines) + ("Dry run: nothing was written, set, rung or sent.\n" if self.dry else "")

    def last_words(self):
        """When the last look was kept: how a person sees whether anything makes them."""
        if self.last is None:
            return "No look has been kept yet: nothing checks who is awake.\n"
        when = atwork.when_of(self.last)
        age = factorycheck.plural(int((self.now - when).total_seconds() // 60), "minute")
        return f"The last look was kept at {when:%Y-%m-%dT%H:%MZ}, {age} ago.\n"

    def row_lines(self, row):
        """A project's lines, the first of which ends with how full its sessions' windows are."""
        first, *more = self.state_lines(row)
        name, strays = row["project"], row.get("unreadable")
        if strays:
            more.append(f"{name}: {factorycheck.plural(strays, 'thing')} in its mailbox cannot be read, so nobody is told of it: look in "
                        f"{os.path.join(self.s['MAIL_ROOT'], name, 'new')}\n")
        return [first.rstrip("\n") + filling.line_words(row["windows"]) + "\n", *more]

    def state_lines(self, row):
        name = row["project"]
        if not row["faults"]:
            return [f"{name}: awake ({row['says']})\n" if row["awake"] else f"{name}: {row['says']}\n"]
        lines = []
        for fault in row["faults"]:
            since = atwork.when_of(fault["since"])
            if fault["lasting"]:
                lines.append(f"{name}: {factorycheck.HEADS[fault['kind']]} since {since:%H:%M}Z: {fault['what']}\n")
            else:
                age = factorycheck.plural(int((self.now - since).total_seconds() // 60), "minute")
                lines.append(f"{name}: {factorycheck.IS[fault['kind']]} for {age}, looked at again: {fault['what']}\n")
        return lines


NOT_FOR_A_CONDUCTOR = ("start", "finish", "dormant", "wake", "dream")     # restart: restart_conductor, its own session's


ONLY_READ = ("status", "waiting", "watch", "tokens", "startup", "growth", "usage", "-h", "--help")       # but usage record; watch marks what it said last
LOOKS = ("start", "stop", "dormant", "finish", "restart", "reset", "rods", "ring")  # the verbs with a last_look, before the first thing they send or change


def main(argv, env, today, out, err, sleep, clock=None):
    """Run conduct; return its exit code. today is a datetime in UTC (a dream needs the time of day); clock, when given,
    gives the time now, for conduct watch. A line that cannot be printed ends a run only where it has sent or changed nothing (prints)."""
    acts = "--dry-run" not in argv and argv[:1] != [] and (argv[0] not in ONLY_READ or argv[:2] == ["usage", "record"])
    said = prints.Prints(out, err, acts, looks=argv[:1] != [] and argv[0] in LOOKS)
    try:
        code = carry_out(argv, env, today, said.out, said.err, sleep, clock)
    except prints.Unprinted as why:
        said.err.write(f"conduct: what it prints cannot be written ({why}): it stopped{' before anything was sent or changed' if acts else ''}\n")
        return 4
    except BaseException:           # Ctrl-C, above all: what was done is printed first
        said.at_the_end()
        raise
    return code if said.at_the_end() or code else prints.NOT_ALL_PRINTED


def carry_out(argv, env, today, out, err, sleep, clock):
    """Run the verb that argv names, once its settings and arguments are read; its exit code."""
    if argv[:1] in (["-h"], ["--help"]) or (len(argv) == 2 and argv[1] in ("-h", "--help")):
        out.write(parser().format_help())
        return 0
    try:
        try:
            s = settings_of(env)
        except SettingsRefused as why:
            raise Stop(2, str(why))
        try:
            a = parser().parse_args(argv)
        except SettingsRefused as why:
            raise Stop(2, f"{why} (conduct --help shows the form)")
        env = claude_accounts.environment(s, env)           # every claude it runs is the first account's, but where a Sight looks at another
        if a.verb is None:
            raise Stop(2, "say start, stop, finish, reset, dormant, wake, dream, status or waiting (conduct --help shows "
                          "the form)")
        if a.verb == "ask-restart":
            if a.wait is not None and a.wait < 1:
                raise Stop(2, "--wait must be 1 second or more (conduct --help shows the form)")
            return ask_restart(a, s, env, today, out, err, sleep, clock)
        verbs = {"stop": stop, "finish": finish, "reset": reset, "dormant": dormant, "wake": wake,
                 "dream": dream, "status": status, "waiting": waiting_report, "ring": ring_verb,
                 "tokens": tokens_report, "startup": startup_report, "growth": growth_report, "usage": usage_verb, "cancel": cancel, "rods": rods_verb}
        if a.verb in NOT_FOR_A_CONDUCTOR and a.project and conductor_folder(a.project, s["CODE_DIR"]):
            raise Stop(3, f"{a.project} is a conductor, the session that runs conduct: conduct {a.verb} has nothing "
                          "to do to it; Squirrel starts and stops it himself")
        s, env = on_its_account(a, s, env, out)
        if a.verb == "check":
            return check(a, s, env, today, out, err, sleep, clock)
        if a.verb == "watch":
            return watch(a, s, env, today, out, err, sleep, clock)
        if a.verb in ("start", "restart"):
            with one_start(a, s):
                if a.verb == "start":
                    start(a, s, env, today, out, err, sleep)
                    return 0
                if conductor_folder(a.project, s["CODE_DIR"]):
                    return restart_conductor(a, s, env, today, out, err, sleep, clock)
                return restart(a, s, env, today, out, err, sleep, clock)
        everybody = a.verb in TELL_EVERYBODY and a.all and not a.project
        a.told, a.untold, unsure = [], [], False
        try:
            verbs[a.verb](a, s, env, today, out, err, sleep)
        finally:
            if everybody:
                unsure = last_words(a, s, env, out)
        if unsure and a.verb == "stop" and not a.dry_run:
            return NOT_RUNG
    except Stop as stopped:
        err.write(f"conduct: {stopped.message}\n")
        return stopped.code
    return 0
