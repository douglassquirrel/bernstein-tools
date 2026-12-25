"""An invented transcript of a session, line by line, in the shape Claude Code keeps one (PLAN.md, "Things to be checked", Request 148)."""

import json
import os


class Talk:
    """The lines of one session's transcript. Every time in it is `began`, unless a line says another."""

    def __init__(self, cwd="/w/soups", began="2026-10-18T09:00:00.000Z"):
        self.cwd, self.began, self.rows = cwd, began, []

    def row(self, kind, **more):
        self.rows.append({"type": kind, "timestamp": self.began, "cwd": self.cwd, "isSidechain": False, **more})
        return self

    def attached(self, kind, **more):
        return self.row("attachment", attachment={"type": kind, **more})

    def hook(self, given, whole=None, event="SessionStart"):
        """What a hook put in: `given` is what the session was given, `whole` all it printed."""
        return self.attached("hook_success", hookEvent=event, content=given, stdout=(given if whole is None else whole) + "\n")

    def said(self, text):
        return self.row("user", message={"role": "user", "content": text})

    def asked(self, ident, size, *calls, ends=False, **more):
        """One line of a request's reply: `size` tokens went in, and it makes these calls, each (id, tool, input)."""
        content = [{"type": "tool_use", "id": call, "name": tool, "input": given} for call, tool, given in calls]
        usage = {"input_tokens": 1, "cache_creation_input_tokens": 9, "cache_read_input_tokens": size - 10, "output_tokens": 7}
        return self.row("assistant", message={"id": ident, "model": "claude-opus-5-6", "content": content, "usage": usage,
                                              "stop_reason": "end_turn" if ends else "tool_use"}, **more)

    def got(self, call, content, file=None):
        """The result of a call: text, or a list of parts; `file` is what the app keeps of a file that was read."""
        more = {} if file is None else {"toolUseResult": {"type": "text", "file": file}}
        return self.row("user", message={"role": "user", "content": [{"type": "tool_result", "tool_use_id": call, "content": content}]}, **more)

    def write(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write("".join(json.dumps(row) + "\n" for row in self.rows))
        return path


def listing(name="soups-tools", minute="2026-10-18-0859"):
    """The line in which lobster-mail's start lists the Start that waits for a project."""
    return f"{minute}-bernstein-start-{name}  bernstein  2026-10-18T08:59:30Z  Start: {name}"


def answer(name="soups-tools", minute="2026-10-18-0901"):
    """What lobster-mail's reply prints when the Start has been answered."""
    return f"Replied {minute}-{name}-re-start-{name} to bernstein\n  /m/bernstein/new/{minute}-{name}-re-start-{name}.md\n"


def closed(name="soups-tools", minute="2026-10-18-0859"):
    """What lobster-mail's done prints when the Start has been closed."""
    return f"Done {minute}-bernstein-start-{name}: open/ -> done/\n  /m/{name}/done/{minute}-bernstein-start-{name}.md\n"
