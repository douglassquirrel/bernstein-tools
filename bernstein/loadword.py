"""The load word on podium's strip (PLAN.md, Request 145): one of four words that says whether to send the factory more work, kept by hand or by another
project in a small file of KEY=value lines (the setting LOAD_WORD). The file is read, never run and never written; anything but one of the four words is
"no load word", never an old or a guessed one."""

import datetime
import json
from html import escape

MEANS = {"RAISE LOAD": "start more work", "HOLD LOAD": "start a new job only when one ends", "REDUCE LOAD": "start nothing new",
         "SHED LOAD": "pause the least important work"}
FORMS = ("%Y-%m-%dT%H:%MZ", "%Y-%m-%dT%H:%M:%SZ")
NONE = "no load word"


def parsed(text):
    """{"word", "since", "note"} from the file's text; ValueError, whose words say why, where it has no word of the four."""
    pairs = [line.partition("=")[::2] for line in map(str.strip, text.splitlines()) if "=" in line and not line.startswith("#")]
    words = [value.strip() for key, value in pairs if key.strip() == "WORD"]
    if len(words) > 1:
        raise ValueError("its file has two WORD lines")
    if not words or not words[0]:
        raise ValueError("its file has no WORD")
    if words[0] not in MEANS:
        raise ValueError(f"{json.dumps(words[0], ensure_ascii=False)} is not one of the four")
    kept = {key.strip(): value.strip() for key, value in pairs}
    return {"word": words[0], "since": when_of(kept.get("SINCE", "")), "note": kept.get("NOTE", "")}


def when_of(text):
    for form in FORMS:
        try:
            return datetime.datetime.strptime(text, form).replace(tzinfo=datetime.timezone.utc)
        except ValueError:
            continue
    return None


def read(path):
    """What the file says, as `parsed` gives it, or {"why": why there is no word}."""
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except (OSError, ValueError) as why:
        return {"why": f"the load word's file could not be read ({getattr(why, 'strerror', None) or 'it is not text'})"}
    try:
        return parsed(text)
    except ValueError as why:
        return {"why": str(why)}


def html(found):
    """The word as markup, with the rest in its hover and its name for a screen reader; "" where no file is set (found is None)."""
    if found is None:
        return ""
    if "why" in found:
        word, full, kind = NONE, f"{NONE}: {found['why']}.", "none"
    else:
        since, note = found["since"], found["note"]
        word, kind = found["word"], found["word"].split()[0].lower()
        full = f"{word}: {MEANS[word]}. " + (f"Since {since:%H:%M}Z on {since.day} {since:%B %Y}." if since else "Since when is not known.")
        full += f" {note}" + ("" if note.endswith((".", "!", "?")) else ".") if note else ""
    return f'<p class="load load-{kind}" role="img" aria-label="{escape(full)}" title="{escape(full)}">{escape(word)}</p>'
