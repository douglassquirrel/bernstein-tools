"""Keeping a small file that several runs of `conduct status` read, change and write at the same time (Request 108, PLAN.md question 160).

A stub: the tests come first.
"""

LOCK_WAIT = 2.0


def locked(path, wait=None, sleep=None, clock=None):
    raise NotImplementedError


def write_whole(path, text):
    raise NotImplementedError
