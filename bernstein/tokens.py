"""conduct tokens (PLAN.md, "`conduct tokens`", Settled 209): a project's token use and its estimated cost over a period,
from its transcripts. Only the names so far: waiting for the code."""


class PricesRefused(ValueError):
    """A prices file that is not the shape expected; the message names the line."""


def parse_time(text):
    raise NotImplementedError


def folder_name(path):
    raise NotImplementedError


def transcripts_of(store, folder):
    raise NotImplementedError


def count(sessions, helpers, start, end):
    raise NotImplementedError


def read_prices(text):
    raise NotImplementedError


def dollars(by_model, prices):
    raise NotImplementedError
