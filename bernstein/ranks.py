"""Models and efforts in their order, lowest first, and whether a session runs on less than its project asks for: one rule for podium's
"lower than asked" and for `conduct restart` of a conductor (PLAN.md, "`conduct restart` for a conductor names the model and effort")."""

import re

from bernstein.settings import EFFORTS

MODELS = ("haiku", "sonnet", "opus", "fable")       # lowest first, by the word in the model's id


def rank(text, order):
    """Where a model's id or an effort stands in its order, lowest first; None when it names none of them."""
    found = [at for at, word in enumerate(order) if word in text.lower()] if order is MODELS else [
        at for at, word in enumerate(order) if word == text.lower()]
    return found[0] if found else None


def lower(model, effort, asked_model, asked_effort):
    """Whether the model or the effort in use is lower than the one asked for. One that is None, or is none of the known words, never is."""
    ranks = [(rank(used, order), rank(asked, order))
             for used, asked, order in ((model, asked_model, MODELS), (effort, asked_effort, EFFORTS)) if used]
    return any(None not in pair and pair[0] < pair[1] for pair in ranks)


def same(used, asked):
    """Whether the model a session runs on is the one that was asked for: an id's date and its window ([1m]) are no difference."""
    def plain(ident):
        return re.sub(r"(-\d{8})?(\[.*\])?$", "", ident)
    return plain(used) == plain(asked)


def difference(used, asked):
    """How the model in use differs from the id that was asked for, in words before the id; None where it does not. A word (opus) asks for its family
    alone, so that only a lower one differs."""
    if lower(used, None, asked, None):
        return "lower than"
    if same(used, asked) or asked in MODELS:
        return None
    return "another version than" if rank(used, MODELS) == rank(asked, MODELS) else "another model than"


def shown(word):
    """A model or an effort as the app's message box shows it; a word that it does not offer, as it stands."""
    if word not in (*MODELS, *EFFORTS):
        return word
    return "Extra High" if word == "xhigh" else word.capitalize()
