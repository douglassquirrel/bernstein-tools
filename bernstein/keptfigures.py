"""The context figures `conduct status` keeps from one run to the next (Request 144, PLAN.md), so that `session-check context --measures`, which
reads a whole transcript (up to some 70 MB, one for each session alive), is run only for a transcript that has changed.

A figure is kept with its mark: the size and time of the transcript, the process number of its session, and the window and warning level it was
asked with. It is given again only while the mark is the same. The file (the setting FIGURES) is this program's own; missing, damaged or of
another shape it is no figures kept. Each run writes it whole and takes no lock: a figure that a slower run writes over a newer one no longer
fits its transcript, so the next run asks for it again.
"""

import glob
import json
import os

from bernstein import keeping
from bernstein.context import TRANSCRIPT_ID, figure_of

UNKNOWN = "unknown"         # the process number of a session where the listing of live sessions could not be read


def load(path):
    """What the file keeps: {transcript id: {"mark", "figure"}}, without whatever is not as written here."""
    try:
        with open(path, encoding="utf-8") as f:
            whole = json.load(f)
    except (OSError, ValueError):
        return {}
    return {ident: one for ident, one in (whole.items() if isinstance(whole, dict) else ())
            if isinstance(one, dict) and isinstance(one.get("mark"), dict) and one.get("figure") is not None and figure_of(one["figure"]) == one["figure"]}


def stat_of(transcripts, ident):
    """The size, time and path of the one transcript of that name, or None where there is none, or two, or it cannot be looked at."""
    if not isinstance(ident, str) or not TRANSCRIPT_ID.fullmatch(ident):
        return None
    found = glob.glob(os.path.join(glob.escape(transcripts), "*", ident + ".jsonl"))
    if len(found) != 1:
        return None
    try:
        seen = os.stat(found[0])
    except OSError:
        return None
    return {"size": seen.st_size, "time": seen.st_mtime_ns, "path": found[0]}


class KeptFigures:
    """The figures of one run of conduct status: `figures` (context.Figures) is asked only for those the file at `path` does not hold."""

    def __init__(self, figures, place, path):
        """place(id) gives the sight.Place of the session with that id: where its transcript is, and the environment session-check finds it in."""
        self.figures, self.place, self.path = figures, place, path
        self.before, self.now = load(path), {}

    def of(self, ident, pid):
        """The figure of the session whose transcript has this id, or None when it cannot be told. pid: the process number of the session, None
        where none is alive, UNKNOWN where that is not known, which is no change."""
        store, env = self.place(ident)
        seen = stat_of(store, ident)         # before session-check reads it: what is added meanwhile is then seen next time
        if seen is None:
            return self.figures.of(ident, env)
        old = self.before.get(ident)
        if pid == UNKNOWN and old is not None:
            pid = old["mark"].get("pid")
        mark = {"size": seen["size"], "time": seen["time"], "pid": pid, "window": self.figures.window, "warn": self.figures.warn}
        figure = old["figure"] if old is not None and old["mark"] == mark else self.figures.of(ident, env)
        if figure is not None:
            self.now[ident] = {"mark": mark, "figure": figure}
        return figure

    def keep(self, all_asked=True):
        """Keep this run's figures for the next. A session not asked about is forgotten, but not where all_asked is False: the listing of live
        sessions could not be read, so that some were not known of. The problem as words, or None."""
        now = self.now if all_asked else {**self.before, **self.now}
        if now == self.before:
            return None
        try:
            keeping.write_whole(self.path, json.dumps(now))
        except OSError as why:
            return f"the context figures could not be kept in {self.path} ({why.strerror})"
        return None
