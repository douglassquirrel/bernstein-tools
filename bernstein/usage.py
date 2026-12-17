"""conduct usage (PLAN.md, "`conduct usage`", Settled 214): a reading of the weekly allowance, the burn rate worked out from
dollars between readings, and what is said of them. The names only, until the tests that come first have been committed."""

import datetime

UTC = datetime.timezone.utc
FAMILIES = ("haiku", "sonnet", "opus", "fable")


class ReadingRefused(ValueError):
    """A reading that must not be recorded; the message says which flag and why."""


def family(model):
    raise NotImplementedError


def span(hours):
    raise NotImplementedError


def new_reading(now, weekly, resets, fable=None, spent=None, cap=None, credits=None, currency=None, source=None):
    raise NotImplementedError


def line_of(reading):
    raise NotImplementedError


def read_readings(text):
    raise NotImplementedError


def dollars_between(timeline, start, end, fam=None):
    raise NotImplementedError


def per_point(readings, timeline):
    raise NotImplementedError


def report(readings, bad, timeline, now, stale_hours=6, usd_per_gbp=1.33, figures=True):
    raise NotImplementedError


def lines(rep):
    raise NotImplementedError
