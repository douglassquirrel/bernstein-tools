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
FIELDS = ("time", "weekly", "resets", "fable", "spent", "cap", "credits", "currency", "source", "credits_on")
SWITCHED = {None: None, "on": True, "off": False}      # what --credits-switched keeps as credits_on; None is not known
TIME_FORM = "give YYYY-MM-DDTHH:MMZ or YYYY-MM-DD (UTC)"
WEEK_READINGS = 60             # the most readings of this week that `week` gives, the newest
NEWEST = 20                   # the readings that make pairs: the newest this many
SAME_WEEK = datetime.timedelta(hours=1)
WEEK_HOURS = 168
HOUR = datetime.timedelta(hours=1)
DAY = datetime.timedelta(days=1)
CREDIT_MISS = 2                # the pounds the estimate of the spend may be out before it is said so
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


def new_reading(now, weekly, resets, fable=None, spent=None, cap=None, credits=None, currency=None, source=None, credits_switched=None):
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
    if credits_switched not in SWITCHED:
        raise ReadingRefused("--credits-switched must be on or off")
    found["credits_on"] = SWITCHED[credits_switched]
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
    if row.get("credits_on") is not None and not isinstance(row["credits_on"], bool):
        return "credits_on is not true, false or null"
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


def per_point(readings, timeline, changed=None):
    """Dollars per allowance point from each pair of the newest readings that is in one week (their reset times within
    an hour), the later at least 2 points above the earlier, with dollars spent between them: .values, and .skipped,
    the pairs left out for spanning a reset; .old, how many of the pairs counted began before `changed`, the time
    the usage rate changed (none when it is not given)."""
    dollars = timeline if isinstance(timeline, Dollars) else Dollars(timeline)
    kept = [(tokens.parse_time(r["time"]), tokens.parse_time(r["resets"]), r["weekly"]) for r in readings[-NEWEST:]]
    values, skipped, old = [], 0, 0
    for i, (first, ends, weekly) in enumerate(kept):
        for later, later_ends, later_weekly in kept[i + 1:]:
            if abs(later_ends - ends) > SAME_WEEK:
                skipped += 1
                continue
            points = later_weekly - weekly
            spent = dollars.between(first, later)
            if points >= MISS and spent > 0:
                values.append(spent / points)
                old += changed is not None and first < changed
    return SimpleNamespace(values=values, skipped=skipped, old=old)


def rate_note(rep):
    """The sentence that says the dollars per allowance point are, in part, from before the usage rate changed (the
    setting RATE_CHANGED); None when no pair is, or the report does not say. Whatever is in the report, it does not raise."""
    got, changed = rep.get("per_point"), rep.get("rate_changed")
    old, pairs = (got.get("before_change"), got.get("pairs")) if isinstance(got, dict) else (None, None)
    if any(isinstance(n, bool) or not isinstance(n, int) for n in (old, pairs)) or old <= 0 or not isinstance(changed, str):
        return None
    try:
        when = tokens.parse_time(changed)
    except ValueError:
        return None
    return (f"{old} of the {plural(pairs, 'pair', 'pairs')} of readings behind the dollars per allowance point began before "
            f"the usage rate changed ({minute(when)}): the budget line and the projection are off until newer readings "
            "replace them.")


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


CURRENCIES = ("GBP", "USD")
APART = datetime.timedelta(minutes=30)       # readings closer than this make no rate and no pair of credits
SOON = 6                                     # hours: credits that run out within this are said to run out soon
NO_RATE = "no rate yet (it takes two readings with spent at least 30 minutes apart)"
NO_RATE_RESET = ("no rate yet (a pair of readings that spans a reset makes none; it takes two readings with spent at least "
                 "30 minutes apart in one week)")


def spent_runs(readings):
    """The readings with `spent`, as [(time, reading, run)], and the times `spent` fell (a new month, or credits added), each
    fall starting a new run: a pair is only made within a run."""
    kept, fell, run, last = [], [], 0, None
    for r in readings:
        if r["spent"] is None:
            continue
        if last is not None and r["spent"] < last:
            run += 1
            fell.append(r["time"])
        kept.append((tokens.parse_time(r["time"]), r, run))
        last = r["spent"]
    return kept, fell


def one_week(a, b):
    """Whether two readings are of one week: their reset times within an hour."""
    return abs(tokens.parse_time(a["resets"]) - tokens.parse_time(b["resets"])) <= SAME_WEEK


def pounds_per_dollar(kept, dollars):
    """The spend divided by the dollars between each pair of readings, in one run, at least 30 minutes apart, with more spent, and in one
    week: .values, and .skipped, the pairs left out for spanning a reset (Request 98)."""
    values, skipped = [], 0
    for i, (first, a, run) in enumerate(kept):
        for later, b, later_run in kept[i + 1:]:
            if later_run == run and later - first >= APART:
                if not one_week(a, b):
                    skipped += 1
                elif b["spent"] > a["spent"]:
                    spent = dollars.between(first, later)
                    if spent > 0:
                        values.append((b["spent"] - a["spent"]) / spent)
    return SimpleNamespace(values=values, skipped=skipped)


def credit_room(latest, spent):
    """What is left under the credits and under the cap at a spend, and which stops sessions first."""
    credits_left = None if latest["credits"] is None else latest["credits"] - spent
    cap_room = None if latest["cap"] is None else latest["cap"] - spent
    options = [(room, name) for room, name in ((credits_left, "credits"), (cap_room, "cap")) if room is not None]
    amount, binding = min(options, key=lambda option: option[0])
    return credits_left, cap_room, binding, max(0.0, amount)


def credit_rate(label, rate, left, resets_in, currency):
    """What a spend an hour does to the credits left: (rank, how soon, the entry); rank 2 runs out within 6 hours, 1 before the reset."""
    entry = {"label": label, "rate": rate, "runs_out": None, "short_minutes": None, "left_at_reset": None}
    if rate > 0 and left / rate < resets_in:
        hours = left / rate
        entry["short_minutes"] = (resets_in - hours) * 60
        entry["words"] = ("credits run out within 6 hours" if hours < SOON
                          else f"credits run out before the reset (about {span(entry['short_minutes'] / 60)} short)")
        return (2 if hours < SOON else 1), hours, entry, hours
    entry["left_at_reset"] = left - rate * resets_in
    entry["words"] = f"credits last to the reset (about {entry['left_at_reset']:.2f} {currency} left at the reset)"
    return 0, resets_in + 1, entry, None


def credits(readings, dollars, now, usd_per_gbp, figures):
    """(the credits section, None), or (None, why there is none): what is left of the credits bought and under the cap, the spend
    an hour between readings, the spend per API-priced dollar, an estimate of now and when the credits would run out. Only from
    readings with `spent`, and the newest has to have it, with `credits` or `cap`, in pounds or dollars."""
    if not readings:
        return None, None
    latest = readings[-1]
    if all(r["spent"] is None for r in readings):
        return None, "no credits figure in the readings"
    if latest["spent"] is None:
        return None, "the newest reading has no --spent"
    if latest["credits"] is None and latest["cap"] is None:
        return None, "the newest reading has --spent but neither --credits nor --cap"
    currency = latest["currency"]
    if currency not in CURRENCIES:
        return None, f"credits are worked out for GBP and USD only; the reading says {currency or 'no currency'}"
    factor = usd_per_gbp if currency == "GBP" else 1.0
    kept, fell = spent_runs(readings)
    when, _, run = kept[-1]
    credits_left, cap_room, binding, amount = credit_room(latest, latest["spent"])
    out = {"currency": currency, "spent": latest["spent"], "credits": latest["credits"], "cap": latest["cap"],
           "left": {"credits": credits_left, "cap_room": cap_room, "binding": binding, "amount": amount,
                    "amount_usd": amount * factor},
           "rates": {"last_pair": None, "longer": None}, "went_down": fell, "per_dollar": None, "estimate": None,
           "estimate_error": None, "projection": None, "projection_why": None, "skipped_pairs": 0, "allowance_paying": False,
           "drawn_early": False, "weekly": latest["weekly"]}
    resets = tokens.parse_time(latest["resets"])
    same = [(w, r) for w, r, n in kept[:-1] if n == run and when - w >= APART and one_week(r, latest)]
    if same:
        earlier = same[-1][0]
        out["rates"]["last_pair"] = {"per_hour": (latest["spent"] - same[-1][1]["spent"]) / ((when - earlier) / HOUR),
                                     "hours": (when - earlier) / HOUR}
        week = [(w, r) for w, r in same if when - w <= DAY]
        if week and week[0][0] != earlier:
            out["rates"]["longer"] = {"per_hour": (latest["spent"] - week[0][1]["spent"]) / ((when - week[0][0]) / HOUR),
                                      "hours": (when - week[0][0]) / HOUR}
    got = pounds_per_dollar(kept[-NEWEST:], dollars)
    out["skipped_pairs"] = got.skipped
    values = got.values if figures else []
    median = statistics.median(values) if values else None
    if values:
        out["per_dollar"] = {"low": min(values), "high": max(values), "median": median, "pairs": len(values)}
        guess = latest["spent"] + dollars.between(when, now) * median
        if latest["cap"] is not None:
            guess = min(guess, latest["cap"])
        out["estimate"] = {"spent": guess, "left": credit_room(latest, guess)[3], "age_hours": (now - when) / HOUR}
    if len(kept) > 1 and kept[-2][2] == run:
        before = pounds_per_dollar(kept[:-1][-NEWEST:], dollars).values
        if before:
            guessed = kept[-2][1]["spent"] + dollars.between(kept[-2][0], when) * statistics.median(before)
            if abs(latest["spent"] - guessed) > CREDIT_MISS:
                out["estimate_error"] = latest["spent"] - guessed
    resets_in = (resets - now) / HOUR
    if resets_in <= 0:
        out["projection_why"] = "the newest reading's week has ended"
        return out, None
    in_week = [r for _, r, _ in kept if one_week(r, latest)]      # the readings of the newest one's week: the last is the newest
    if latest["weekly"] < 100 and len(in_week) > 1:
        if latest["spent"] == in_week[-2]["spent"]:
            # extra usage is drawn only once the weekly allowance is used up: nothing is being drawn from the credits, so there is nothing to forecast
            out["allowance_paying"], out["estimate"] = True, None
            out["projection_why"] = f"the allowance is paying, not the credits (week at {latest['weekly']}%, spend unchanged)"
            return out, None
        out["drawn_early"] = latest["spent"] > in_week[-2]["spent"]
    left = out["estimate"]["left"] if out["estimate"] else amount
    rates = [(label, got["per_hour"]) for label, got in (("last pair", out["rates"]["last_pair"]),
                                                          ("longer", out["rates"]["longer"])) if got]
    if median is not None:
        rates.append(("last 3 h", dollars.between(now - 3 * HOUR, now) / 3 * median))
    if not rates:
        out["projection_why"] = NO_RATE_RESET if out["skipped_pairs"] else NO_RATE
        return out, None
    worked = [credit_rate(label, rate, left, resets_in, currency) for label, rate in rates]
    worst = min(worked, key=lambda w: (-w[0], w[1]))
    out["projection"] = {"left_now": left, "resets_in_hours": resets_in, "rates": [], "words": worst[2]["words"],
                         "headline": worst[2]["label"]}
    for _, _, entry, hours in worked:
        if hours is not None:
            entry["runs_out"] = iso(now + datetime.timedelta(minutes=round(hours * 60)))
        out["projection"]["rates"].append(entry)
    return out, None


def report(readings, bad, timeline, now, stale_hours=6, usd_per_gbp=1.33, figures=True, rate_changed=None):
    """Everything `conduct usage` says, as fields (PLAN.md, "`conduct usage`"): readings in file form, oldest first; bad,
    [(line number, why)]; timeline, [(time, family, dollars)]; figures, whether there are dollars to go by at all."""
    rep = {"now": iso(now), "readings": len(readings), "bad_lines": [{"line": n, "why": why} for n, why in bad],
           "newest": None, "rates": None, "per_point": None, "skipped_pairs": 0, "budget_line": None, "estimate": None,
           "estimate_error": None, "projection": None, "projection_why": None, "pace": None, "credits": None,
           "credits_why": None, "hours": None, "week": None, "rate_changed": None if rate_changed is None else iso(rate_changed)}
    dollars = Dollars(timeline)
    hour = datetime.timedelta(hours=1)
    if figures:
        # the cost of each of the last 24 hours counted back from now (the windows the 24 h rate is worked out over), oldest first: an hour
        # in which nothing was said is $0, and with no figures at all there are none (Request 109, PLAN.md question 161)
        rep["hours"] = [{"start": iso(now - hour * (24 - k)), "dollars": dollars.between(now - hour * (24 - k), now - hour * (23 - k))}
                        for k in range(24)]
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
    # this week's readings, for the burn-down chart (Requests 112 and 114, PLAN.md questions 164 and 165): the newest reading's week only
    rep["week"] = [{"time": r["time"], "weekly": r["weekly"]} for r in readings if one_week(r, latest)][-WEEK_READINGS:]
    rep["credits"], rep["credits_why"] = credits(readings, dollars, now, usd_per_gbp, figures)
    if not figures:
        return rep
    got = per_point(readings, dollars, changed=rate_changed)
    rep["skipped_pairs"] = got.skipped
    if not got.values:
        return rep
    low, high, median = min(got.values), max(got.values), statistics.median(got.values)
    rep["per_point"] = {"low": low, "high": high, "median": median, "pairs": len(got.values), "skipped": got.skipped,
                        "before_change": got.old}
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


def allowance_lines(rep):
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
        if rate_note(rep):
            out.append(rate_note(rep))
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


def drawn_early_said(weekly):
    """What is said when credits are drawn before the weekly allowance is used up (Request 98): the text and podium's strip say it alike."""
    return f"The spend rose while the week was at {weekly}%: credits are being drawn before the allowance is used up."


def credits_lines(rep):
    """The credits part of what `conduct usage` prints (PLAN.md, "The credits section")."""
    if rep["newest"] is None:
        return []
    c = rep["credits"]
    if c is None:
        return [f"Credits: {rep['credits_why']}."] if rep["credits_why"] else []
    cur, left = c["currency"], c["left"]
    first = f"Credits ({cur}): spent {c['spent']:.2f}"
    if c["credits"] is not None:
        first += f"; credits left {left['credits']:.2f} of {c['credits']:.2f}"
    if c["cap"] is not None:
        first += f"; room under the monthly cap {left['cap_room']:.2f} of {c['cap']:.2f}"
    out = [first + f"; the {left['binding']} would stop sessions first ({left['amount']:.2f} {cur}, about "
           f"${left['amount_usd']:.2f})."]
    said = [f"{got['per_hour']:.2f} over the {span(got['hours'])} since {since}" for got, since in (
        (c["rates"]["last_pair"], "the reading before"), (c["rates"]["longer"], "the earliest of the week")) if got]
    out.append(f"Spend an hour ({cur}): " + (", ".join(said) if said else
               "not enough readings yet (it takes two readings with --spent at least 30 minutes apart)") + ".")
    if c["skipped_pairs"]:
        out.append(f"{plural(c['skipped_pairs'], 'pair', 'pairs')} of readings spanned a reset and "
                   f"{'was' if c['skipped_pairs'] == 1 else 'were'} left out of the credits figures.")
    out += [f"A spent that went down at {minute(tokens.parse_time(when))} (a new month, or credits added) was not used."
            for when in c["went_down"]]
    got = c["per_dollar"]
    out.append(f"Per API-priced dollar ({cur}): " + ("not enough readings yet." if got is None else (
        f"{got['low']:.2f} to {got['high']:.2f} (median {got['median']:.2f}), from {plural(got['pairs'], 'pair', 'pairs')} "
        "of readings.")))
    if c["estimate"]:
        out.append(f"Credits estimated now (not a reading): spent {c['estimate']['spent']:.2f}, {c['estimate']['left']:.2f} "
                   f"left, from the reading {span(c['estimate']['age_hours'])} old.")
    if c["estimate_error"] is not None:
        out.append(f"The newest reading's spend was {abs(c['estimate_error']):.2f} from what the readings before it "
                   "estimated for its time.")
    if c["drawn_early"]:
        out.append(drawn_early_said(c["weekly"]))
    if c["projection"] is None:
        return out + [f"Credits: {c['projection_why']}."]
    for entry in c["projection"]["rates"]:
        out.append(f"At the {entry['label']} rate ({entry['rate']:.2f} {cur} an hour): {entry['words']}"
                   + (f": out about {minute(tokens.parse_time(entry['runs_out']))}" if entry["runs_out"] else "") + ".")
    return out + [f"Credits: {c['projection']['words']}."]


def lines(rep):
    """What `conduct usage` prints, line by line, from a report: the allowance, then the credits."""
    return allowance_lines(rep) + credits_lines(rep)
