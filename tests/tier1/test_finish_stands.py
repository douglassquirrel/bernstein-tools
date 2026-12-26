"""succession.finish_stands: whether bernstein has asked a feeler to finish and not started it again since (Request 153). The mail is invented, as
conduct's listed_mail gives it."""

import pytest

from bernstein import succession

WAITING = pytest.mark.xfail(strict=True, reason="waiting for the code")
FINISH = "Finish: write up and hand over"


def mail(*messages, sender="bernstein"):
    """[(sender, message)] for (subject, "HH:MM" of 18 October, or what stands in the place of a stamp)."""
    return [(sender, {"id": "m", "subject": subject, "sent": f"2026-10-18T{at}:00Z" if len(at) == 5 else at, "state": "closed"})
            for subject, at in messages]


@WAITING
@pytest.mark.parametrize("what, messages, stands", [
    ("no mail", mail(), None),
    ("a Start alone", mail(("Start: agents", "08:00")), None),
    ("a Finish alone", mail((FINISH, "08:00")), "2026-10-18T08:00:00Z"),
    ("a Finish after its Start", mail(("Start: agents", "07:00"), (FINISH, "08:00")), "2026-10-18T08:00:00Z"),
    ("a Finish listed before the older Start", mail((FINISH, "08:00"), ("Start: agents", "07:00")), "2026-10-18T08:00:00Z"),
    ("started again since", mail((FINISH, "08:00"), ("Start: agents", "08:30")), None),
    ("finished, started and finished again", mail((FINISH, "08:00"), ("Start: agents", "08:30"), (FINISH, "09:00")), "2026-10-18T09:00:00Z"),
    ("a Stop, a Wake and a Notice start nothing", mail((FINISH, "08:00"), ("Stop: hand over", "08:10"), ("Wake: agents", "08:20"),
                                                       ("Notice: a rule", "08:30")), "2026-10-18T08:00:00Z"),
    ("a Start in the same second is not after it", mail((FINISH, "08:00"), ("Start: agents", "08:00")), "2026-10-18T08:00:00Z"),
    ("a Finish whose time cannot be read stands", mail((FINISH, "yesterday"), ("Start: agents", "08:00")), "yesterday"),
    ("a Start whose time cannot be read undoes none", mail((FINISH, "08:00"), ("Start: agents", "yesterday")), "2026-10-18T08:00:00Z"),
    ("somebody else's Finish", mail((FINISH, "08:00"), sender="recipes"), None),
    ("an answer about one", mail(("Re: " + FINISH, "08:00")), None),
])
def test_a_finish_stands_until_bernstein_starts_the_feeler_again(what, messages, stands):
    assert succession.finish_stands(messages) == stands
