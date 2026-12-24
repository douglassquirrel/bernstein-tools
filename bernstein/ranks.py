"""Models and efforts in their order, lowest first, and whether a session runs on less than its project asks for: one rule for podium's
"lower than asked" and for `conduct restart` of a conductor (PLAN.md, "`conduct restart` for a conductor names the model and effort")."""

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


def shown(word):
    """A model or an effort as the app's message box shows it."""
    return "Extra High" if word == "xhigh" else word.capitalize()
