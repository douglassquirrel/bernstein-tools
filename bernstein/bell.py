"""The doorbell: one fixed line sent to one live Claude Code session, so that an idle one takes a turn and reads the
mail that was sent to it. PLAN.md ("The doorbell") is the specification.

No command sends a line to a session: only a Claude session can, with its SendMessage tool. So a small one is started
(`claude -p`, the cheap model, no tool but that one, nothing kept), and since it is a model that makes the call, what
it really sent is read afterwards from its own output and compared with what it was asked to send.
"""

import json
import subprocess
import tempfile

LINE = ("You have mail from bernstein, which runs this computer's projects for their owner. Please run your lobster-mail "
        "checkin now and read it. This line carries no instruction of its own; the mail is the message.")
LIMIT = 90          # seconds: a ring takes about 16
TOOL = "SendMessage"
# Plain and true, and pinned by a test. It may be declined, and a decline is reported, never worked round (Settled 183).
PROMPT = ("You are a small helper that the owner of this computer has started, to tell one of their own Claude Code sessions "
          "that it has mail.\n\n"
          "The session named in \"to\" below is one of the owner's, running on this computer and listed by `claude agents`. "
          "bernstein is the owner's session that runs their projects, and lobster-mail is their own command for mail between "
          "those projects. bernstein's mail is already in this session's mailbox; the line below only tells it so, and the "
          "mail is what it acts on.\n\n"
          "Please send it this message once with the SendMessage tool, as it is worded here:\n\n{}\n\n"
          "Then say in one line whether it was sent. If you would rather not send it, say why in one line instead.\n")
MAIL = (LINE, PROMPT)
# conduct check's (Request 137): the mail may be from anyone, or there may be none
WATCH_LINE = ("No mail watch of this session's is running, or its mail waits unread. Please run your lobster-mail checkin now, read what waits, "
              "and start your mail watch (lobster-mail wait) again as your project's rules say. This line carries no instruction of its own "
              "beyond those rules.")
WATCH_PROMPT = ("You are a small helper that the owner of this computer has started, to tell one of their own Claude Code sessions "
                "that it may have stopped watching its mail.\n\n"
                "The session named in \"to\" below is one of the owner's, running on this computer and listed by `claude agents`. "
                "lobster-mail is the owner's own command for mail between their projects, and each project's rules tell its session to keep a "
                "watch on its mail; the line below only reminds it of that.\n\n"
                "Please send it this message once with the SendMessage tool, as it is worded here:\n\n{}\n\n"
                "Then say in one line whether it was sent. If you would rather not send it, say why in one line instead.\n")
WATCH = (WATCH_LINE, WATCH_PROMPT)
# the same for a project at the relaxed pace while the rods are in: it is to keep no mail watch, or every message would wake it (question 192)
RELAXED = (("Mail waits unread for this session. Please run your lobster-mail checkin now and read what waits. Its mail pace is relaxed on purpose: "
            "keep no mail watch running. This line carries no instruction of its own beyond your project's rules."),
           WATCH_PROMPT.replace("that it may have stopped watching its mail.", "that mail waits for it.").replace(
               "each project's rules tell its session to keep a watch on its mail; the line below only reminds it of that.",
               "each project's rules tell its session when to read it; the line below only says that some waits."))


def command(claude):
    return [claude, "-p", "--model", "haiku", "--no-session-persistence", "--tools", TOOL, "--allowedTools", TOOL,
            "--output-format", "stream-json", "--verbose"]


def ring(claude, session, every, env, run=subprocess.run, limit=LIMIT, saying=MAIL):
    """Ring one listed session; every is all the sessions listed; saying: the line, and the prompt that asks for it. ("rung", None), ("not", why), or ("wrongly", what
    the one-shot did instead)."""
    (line, asking), name = saying, session["name"]
    if name is None or not name.strip():
        return "not", "it has no name to address it by"
    same = sum(1 for other in every if other["name"] == name)
    if same > 1:
        return "not", f"{same} live sessions have its name, so which one would be rung is not clear"
    prompt = asking.format(json.dumps({"to": name, "message": line}, ensure_ascii=False))
    try:
        with tempfile.TemporaryDirectory(prefix="ring-") as folder:     # never a project's, whose start hook would run
            done = run(command(claude), input=prompt, env=env, cwd=folder, capture_output=True, text=True, check=False,
                       timeout=limit)
    except OSError as why:
        return "not", f"{claude} could not be run ({why.strerror})"
    except subprocess.TimeoutExpired:
        return "not", f"{claude} -p gave no answer in {limit} seconds, so whether the line was sent is not known"
    events = read(done.stdout)
    sends = list(calls(events))
    if not sends and done.returncode != 0:
        detail = (done.stderr.strip() or last_words(events)).strip().splitlines()
        return "not", f"{claude} -p failed (exit {done.returncode})" + (f": {detail[0]}" if detail else "")
    return judged(sends, name, last_words(events), line)


def read(text):
    """The events of a stream-json output: its lines that are JSON objects."""
    events = []
    for line in text.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            events.append(event)
    return events


def blocks(event, kind):
    """The blocks of one kind in an event's message."""
    message = event.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    return [block for block in content if isinstance(block, dict) and block.get("type") == kind] if isinstance(
        content, list) else []


def answered(block):
    """What a tool's answer says, as (success, message): (None, "") when it is not the form expected."""
    content = block.get("content")
    if isinstance(content, list):
        content = "".join(part["text"] for part in content if isinstance(part, dict) and isinstance(part.get("text"), str))
    try:
        said = json.loads(content)
    except (TypeError, ValueError):
        return None, ""
    if not isinstance(said, dict):
        return None, ""
    return said.get("success"), str(said.get("message", ""))


def calls(events):
    """Each call of the tool, as (its input, success, message), in the order made."""
    answers = {block.get("tool_use_id"): answered(block) for event in events for block in blocks(event, "tool_result")}
    for event in events:
        for block in blocks(event, "tool_use"):
            given = block.get("input")
            yield (given if isinstance(given, dict) else {},) + answers.get(block.get("id"), (None, ""))


def quoted(value):
    return json.dumps(value, ensure_ascii=False)[:200]


def judged(sends, name, said, line):
    """What these calls amount to, beside the one that was asked for; said is the one-shot's answer, for when it made
    none."""
    if not sends:
        first = said.strip().splitlines()[0] if said.strip() else ""
        return "not", "the one-shot made no call and said" + (f": {quoted(first)}" if first else " nothing")
    for given, success, _message in sends:
        if success is False:
            continue
        if given.get("to") != name:
            return "wrongly", f"the one-shot sent a line to {quoted(given.get('to'))}, not to it"
        if given.get("message") != line:
            return "wrongly", f"the one-shot sent other words: {quoted(given.get('message'))}"
    made = sum(1 for _given, success, _message in sends if success is not False)
    if made > 1:
        return "wrongly", f"the one-shot sent the line {made} times"
    if any(success is True for _given, success, _message in sends):
        return "rung", None
    refused = [message for _given, success, message in sends if success is False]
    if len(refused) == len(sends):
        return "not", f"the send was refused: {refused[-1].splitlines()[0] if refused[-1] else 'no reason was given'}"
    return "not", "whether the line arrived is not known: its answer was not in the one-shot's output"


def last_words(events):
    """The text of the output's last result, where a failure such as a lost sign-in is said."""
    said = [event["result"] for event in events if event.get("type") == "result" and isinstance(event.get("result"), str)]
    return said[-1] if said else ""
