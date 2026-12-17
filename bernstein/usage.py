"""conduct usage (PLAN.md, "`conduct usage`", Settled 214): a reading of the weekly allowance, the burn rate worked out from
dollars between readings, and what is said of them.

Only sums and words live here: nothing is read from or written to a disk (conduct.py does that), and the time is always
given. A reading is a dict as the readings file keeps it, a timeline is a list of (time, family, dollars)."""

import bisect
import datetime
import json
import math
import re
import statistics
from types import SimpleNamespace

from bernstein import tokens

UTC = datetime.timezone.utc
FAMILIES = ("haiku", "sonnet", "opus", "fable")
FIELDS = ("time", "weekly", "resets", "fable", "spent", "cap", "credits", "currency", "source")
TIME_FORM = "give YYYY-MM-DDTHH:MMZ or YYYY-MM-DD (UTC)"
NEWEST = 20                    # the readings that make pairs: the newest this many
SAME_WEEK = datetime.timedelta(hours=1)
WEEK_HOURS = 168
MISS = 2                       # the points an estimate may be out before it is said so
WITHIN = "within the line"
OVER = "over the line"
WITHIN_OUT = "within the line, but the allowance runs out before the reset"
OVER_OUT = "over the line and the allowance runs out before the reset"
RANK = {WITHIN: 0, OVER: 1, WITHIN_OUT: 2, OVER_OUT: 3}
NUMBER = re.compile(r"[0-9]+(\.[0-9]+)?")
WINDOWS = (("1h", 1, "Last 1 h"), ("3h", 3, "Last 3 h"), ("24h", 24, "Last 24 h"))


class ReadingRefused(ValueError):
    """A reading that must not be recorded; the message says which flag and why."""


def family(model):
    """The family of a model id: the word in it (haiku, sonnet, opus, fable), else "other"."""
    low = model.lower()
    return next((word for word in FAMILIES if word in low), "other")


def span(hours):
    """A length of time in words: minutes under an hour, hours and minutes under a day, else days and hours."""
    minutes = max(0, round(hours * 60))
    if minutes < 60:
        return f"{minutes} min"
    if minutes < 1440:
        return f"{minutes // 60} h {minutes % 60} min"
    return f"{minutes // 1440} d {minutes % 1440 // 60} h"


def iso(when):
    return when.strftime("%Y-%m-%dT%H:%M:%SZ")


def minute(when):
    return when.strftime("%Y-%m-%dT%H:%MZ")


def whole(value, flag):
    if value is None:
        return None
    if not re.fullmatch(r"[0-9]{1,3}", value) or int(value) > 100:
        raise ReadingRefused(f"{flag} must be a whole number from 0 to 100")
    return int(value)


def amount(value, flag):
    if value is None:
        return None
    if not NUMBER.fullmatch(value):
        raise ReadingRefused(f"{flag} must be a number of 0 or more")
    return float(value)


def new_reading(now, weekly, resets, fable=None, spent=None, cap=None, credits=None, currency=None, source=None):
    """The reading to record, from the words the flags gave (text, or None for a flag not given): every value checked,
    the time from the clock. ReadingRefused, naming the flag, for any that is not right."""
    percent = whole(weekly, "--weekly")
    try:
        ends = tokens.parse_time(resets)
    except ValueError:
        raise ReadingRefused(f"--resets {resets} is not a time: {TIME_FORM}")
    if ends <= now:
        raise ReadingRefused(f"--resets {resets} is not after now ({minute(now)})")
    found = {"time": iso(now), "weekly": percent, "resets": iso(ends), "fable": whole(fable, "--fable"),
             "spent": amount(spent, "--spent"), "cap": amount(cap, "--cap"), "credits": amount(credits, "--credits")}
    if currency is not None and not re.fullmatch(r"[A-Za-z]{3}", currency):
        raise ReadingRefused("--currency must be three letters, such as GBP")
    found["currency"] = None if currency is None else currency.upper()
    if source is not None and (len(source) > 80 or any(ord(c) < 32 or ord(c) == 127 for c in source)):
        raise ReadingRefused("--source must be one line of at most 80 characters")
    found["source"] = source or None
    return found


def line_of(reading):
    """The reading as the one line of the readings file."""
    return json.dumps({field: reading[field] for field in FIELDS}, ensure_ascii=False)


def number_or_none(value):
    return value is None or (isinstance(value, (int, float)) and not isinstance(value, bool)
                             and math.isfinite(value) and value >= 0)


def whole_or_none(value):
    return value is None or (isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 100)


def check(row):
    """Why a decoded line is not a reading (the words after the field's name), or None."""
    for field in ("time", "resets"):
        try:
            tokens.parse_time(row.get(field))
        except ValueError:
            return f"{field} is not a time"
    if not whole_or_none(row.get("weekly")) or row.get("weekly") is None:
        return "weekly is not a whole number from 0 to 100"
    if not whole_or_none(row.get("fable")):
        return "fable is not a whole number from 0 to 100"
    for field in ("spent", "cap", "credits"):
        if not number_or_none(row.get(field)):
            return f"{field} is not a number"
    for field in ("currency", "source"):
        if row.get(field) is not None and not isinstance(row[field], str):
            return f"{field} is not text"
    return None


def read_readings(text):
    """(the readings of a readings file's text, oldest first; [(line number, why)] for each line that cannot be read)."""
    found, bad = [], []
    for number, line in enumerate(text.split("\n"), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError:
            bad.append((number, "not JSON"))
            continue
        if not isinstance(row, dict):
            bad.append((number, "not an object"))
            continue
        why = check(row)
        if why:
            bad.append((number, why))
            continue
        found.append({field: row.get(field) for field in FIELDS})
    found.sort(key=lambda r: tokens.parse_time(r["time"]))
    return found, bad


class Dollars:
    """A timeline made quick to sum: the dollars between two times, in all or for one family."""

    def __init__(self, timeline):
        ordered = sorted(timeline, key=lambda entry: entry[0])
        self.times = [when for when, _, _ in ordered]
        self.totals = {None: self.running(ordered, None)}
        for fam in FAMILIES + ("other",):
            self.totals[fam] = self.running(ordered, fam)

    @staticmethod
    def running(ordered, fam):
        sums, so_far = [0.0], 0.0
        for _, kind, dollars in ordered:
            so_far += dollars if fam is None or kind == fam else 0.0
            sums.append(so_far)
        return sums

    def between(self, start, end, fam=None):
        """The dollars of the replies from start up to, not including, end."""
        low, high = bisect.bisect_left(self.times, start), bisect.bisect_left(self.times, end)
        return max(0.0, self.totals[fam][high] - self.totals[fam][low]) if high > low else 0.0


def dollars_between(timeline, start, end, fam=None):
    return Dollars(timeline).between(start, end, fam)


def per_point(readings, timeline):
    """Dollars per allowance point from each pair of the newest readings that is in one week (their reset times within
    an hour), the later at least 2 points above the earlier, with dollars spent between them: .values, and .skipped,
    the pairs left out for spanning a reset."""
    dollars = timeline if isinstance(timeline, Dollars) else Dollars(timeline)
    kept = [(tokens.parse_time(r["time"]), tokens.parse_time(r["resets"]), r["weekly"]) for r in readings[-NEWEST:]]
    values, skipped = [], 0
    for i, (first, ends, weekly) in enumerate(kept):
        for later, later_ends, later_weekly in kept[i + 1:]:
            if abs(later_ends - ends) > SAME_WEEK:
                skipped += 1
                continue
            points = later_weekly - weekly
            spent = dollars.between(first, later)
            if points >= MISS and spent > 0:
                values.append(spent / points)
    return SimpleNamespace(values=values, skipped=skipped)


def pace_of(rate, line, runs_out):
    if runs_out:
        return OVER_OUT if rate > line else WITHIN_OUT
    return OVER if rate > line else WITHIN


def projected(now, dollars_left, resets_in, rate, line, usd_per_gbp, currency):
    """What a rate does to what is left: when the allowance would run out, if before the reset, and the credits then needed."""
    runs_out = rate > 0 and dollars_left / rate < resets_in
    out = {"rate": rate, "pace": pace_of(rate, line, runs_out), "runs_out": None, "credits_usd": None,
           "credits_currency": None, "currency": currency}
    if runs_out:
        out["runs_out"] = iso(now + datetime.timedelta(minutes=round(dollars_left / rate * 60)))
        out["credits_usd"] = rate * resets_in - dollars_left
        if currency == "GBP":
            out["credits_currency"] = out["credits_usd"] / usd_per_gbp
    return out


def report(readings, bad, timeline, now, stale_hours=6, usd_per_gbp=1.33, figures=True):
    """Everything `conduct usage` says, as fields (PLAN.md, "`conduct usage`"): readings in file form, oldest first; bad,
    [(line number, why)]; timeline, [(time, family, dollars)]; figures, whether there are dollars to go by at all."""
    rep = {"now": iso(now), "readings": len(readings), "bad_lines": [{"line": n, "why": why} for n, why in bad],
           "newest": None, "rates": None, "per_point": None, "skipped_pairs": 0, "budget_line": None, "estimate": None,
           "estimate_error": None, "projection": None, "projection_why": None, "pace": None}
    dollars = Dollars(timeline)
    hour = datetime.timedelta(hours=1)
    if figures:
        rep["rates"] = {}
        for key, hours in ((k, h) for k, h, _ in WINDOWS):
            window = (now - hour * hours, now)
            by = {fam: dollars.between(*window, fam) / hours for fam in FAMILIES + ("other",)}
            rep["rates"][key] = {"total": dollars.between(*window) / hours,
                                 "by_family": {fam: x for fam, x in by.items() if x > 0}}
    if not readings:
        return rep
    latest = readings[-1]
    taken, resets = tokens.parse_time(latest["time"]), tokens.parse_time(latest["resets"])
    age = (now - taken) / hour
    rep["newest"] = dict(latest, age_hours=age, stale=age > stale_hours, stale_after_hours=stale_hours,
                         resets_in_hours=(resets - now) / hour)
    if not figures:
        return rep
    got = per_point(readings, dollars)
    rep["skipped_pairs"] = got.skipped
    if not got.values:
        return rep
    low, high, median = min(got.values), max(got.values), statistics.median(got.values)
    rep["per_point"] = {"low": low, "high": high, "median": median, "pairs": len(got.values), "skipped": got.skipped}
    rep["budget_line"] = {"low": 100 * low / WEEK_HOURS, "high": 100 * high / WEEK_HOURS,
                          "median": 100 * median / WEEK_HOURS}
    since = dollars.between(taken, now)
    weekly = latest["weekly"]
    rep["estimate"] = {"low": min(100, weekly + since / high), "high": min(100, weekly + since / low), "age_hours": age}
    before = per_point(readings[:-1], dollars).values
    if before:
        earlier = readings[-2]
        guessed = earlier["weekly"] + dollars.between(tokens.parse_time(earlier["time"]), taken) / statistics.median(before)
        if abs(weekly - guessed) > MISS:
            rep["estimate_error"] = weekly - guessed
    resets_in = rep["newest"]["resets_in_hours"]
    if resets_in <= 0:
        rep["projection_why"] = "the newest reading's week has ended"
        return rep
    middle = (rep["estimate"]["low"] + rep["estimate"]["high"]) / 2
    left = max(0.0, 100 - middle)
    projection = {"points_left": left, "dollars_left": left * median}
    for key, _, _ in WINDOWS[1:]:
        projection[key] = projected(now, left * median, resets_in, rep["rates"][key]["total"],
                                    rep["budget_line"]["median"], usd_per_gbp, latest["currency"])
    rep["projection"] = projection
    rep["pace"] = max((projection["3h"]["pace"], projection["24h"]["pace"]), key=RANK.get)
    return rep


def plural(count, one, many):
    return f"{count} {one if count == 1 else many}"


def dollar_line(label, rate):
    if rate is None:
        return f"{label}: no figures (no prices file, or no transcripts to count)."
    shown = ", ".join(f"{fam} ${x:.2f}" for fam, x in rate["by_family"].items())
    return f"{label}: ${rate['total']:.2f} an hour" + (f" ({shown})" if shown else "") + "."


def newest_line(newest):
    taken = tokens.parse_time(newest["time"])
    resets = tokens.parse_time(newest["resets"])
    ends = (f"(in {span(newest['resets_in_hours'])})" if newest["resets_in_hours"] > 0 else "(already past)")
    fable = "" if newest["fable"] is None else f" (fable {newest['fable']}%)"
    old = f" (OLD: more than {newest['stale_after_hours']} h)" if newest["stale"] else ""
    by = f"; recorded by {newest['source']}" if newest["source"] else ""
    return (f"Newest reading: weekly {newest['weekly']}%{fable}, resets {minute(resets)} {ends}; taken {minute(taken)}, "
            f"{span(newest['age_hours'])} ago{old}{by}.")


def extra_line(newest):
    parts = [f"{word} {newest[key]:.2f}" for key, word in (("spent", "spent"), ("cap", "monthly cap"),
                                                           ("credits", "credits bought")) if newest[key] is not None]
    if not parts:
        return None
    return "Extra usage" + (f" ({newest['currency']})" if newest["currency"] else "") + ": " + ", ".join(parts) + "."


def projection_line(label, got):
    said = f"At the last {label} rate (${got['rate']:.2f} an hour): {got['pace']}: "
    if got["runs_out"] is None:
        return said + "the allowance lasts to the reset."
    pounds = "" if got["credits_currency"] is None else f" ({got['credits_currency']:.2f} {got['currency']})"
    return (said + f"out about {minute(tokens.parse_time(got['runs_out']))}; about ${got['credits_usd']:.2f} of credits "
            f"needed to the reset{pounds}.")


def lines(rep):
    """What `conduct usage` prints, line by line, from a report."""
    out = [f"Readings file: line {bad['line']} could not be read ({bad['why']}): left as it is, not used."
           for bad in rep["bad_lines"]]
    newest = rep["newest"]
    if newest is None:
        out.append("No usage reading yet: bernstein records one when it reads the usage tool (conduct usage record "
                   "--weekly N --resets TIME).")
    else:
        out.append(newest_line(newest))
        extra = extra_line(newest)
        if extra:
            out.append(extra)
    for key, _, label in WINDOWS:
        out.append(dollar_line(label, None if rep["rates"] is None else rep["rates"][key]))
    if newest is None:
        return out
    skipped = rep["skipped_pairs"]
    left_out = "" if not skipped else (f" {plural(skipped, 'pair', 'pairs')} spanned a reset and "
                                       f"{'was' if skipped == 1 else 'were'} left out.")
    got = rep["per_point"]
    if rep["rates"] is None:
        out.append("Dollars per allowance point: not worked out (there are no dollar figures).")
    elif got is None:
        out.append("Dollars per allowance point: not enough readings yet (it takes two readings at least 2 points apart "
                   "in one week)." + left_out)
    else:
        out.append(f"Dollars per allowance point: ${got['low']:.2f} to ${got['high']:.2f} (median ${got['median']:.2f}), "
                   f"from {plural(got['pairs'], 'pair', 'pairs')} of readings." + left_out)
    if got is None:
        out.append("Budget line, estimate and projection: not yet (they need dollars per allowance point).")
        return out
    line = rep["budget_line"]
    out.append(f"Weekly budget line: ${line['low']:.2f} to ${line['high']:.2f} an hour (median ${line['median']:.2f}).")
    low, high = (f"{rep['estimate'][side]:.1f}" for side in ("low", "high"))
    out.append(f"Estimated now (not a reading): {low if low == high else f'{low} to {high}'}% weekly, from the reading "
               f"{span(rep['estimate']['age_hours'])} old.")
    if rep["estimate_error"] is not None:
        out.append(f"The newest reading was {abs(rep['estimate_error']):.1f} points from what the readings before it "
                   "estimated for its time.")
    if rep["projection"] is None:
        out.append(f"No projection: {rep['projection_why']}; a new reading is needed.")
        return out
    for key, _, label in WINDOWS[1:]:
        out.append(projection_line(label.removeprefix("Last "), rep["projection"][key]))
    out.append(f"Pace: {rep['pace']}.")
    return out
