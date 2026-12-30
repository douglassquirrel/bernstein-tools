"""The Fuel block of podium's strip (Requests 109 and 110, PLAN.md question 161, Settled 233; said in less and in a bigger font by Requests 112 and
114, questions 164 and 165, Settled 235).

Three small pictures made from what `conduct usage --json` says, so that someone who reads no number can still see how the week's allowance
stands: the per cent left, the largest thing, with one state beside it ("under budget", "on budget" or "over budget") and a gauge with a mark
where an even week would be; a column for each of the last 24 hours, with a dashed line at the rate that lasts to the reset; and a burn-down
chart of the week: the even week as a thin line, what was really left as a thick one through this week's readings to now, a dashed line on from
now at the average usage since the reset to where it meets the bottom axis, and the first letters of the seven days under it. They are worked out
first (`model`, pure) and drawn after (`html`): inline markup and two SVGs, no library, nothing fetched. The block is one link to Fuel and server,
and its hover (and its name for a screen reader) says each picture's figures in words, in full. Old and missing figures are said in words, never
an empty gauge or a flat row of columns; whatever is in the figures, nothing here raises.
"""

import datetime
import html as htmllib
import math
import urllib.parse

from bernstein import tokens
from bernstein.usage import rate_note

MARK = "<span data-fuel-end hidden></span>"       # what the strip puts after the block, so that the page can lift it above its own lines
WEEK = 168.0                        # hours
EVEN = 5.0                          # points: within this of the mark the week is on budget
MIN_AVERAGE = 12.0                  # hours: the average since the reset says too little before this many hours of a week have gone
SOON = 24.0                         # hours: an average that ends the allowance within this is the stronger warning
BUDGET = ("under budget", "on budget", "over budget")
LEAST = 0.06                        # the shortest a column is drawn when its hour cost anything, as a share of the picture's height
HEAD = 1.25                         # the dashed line is drawn at most this far up as a share of the dearest hour or of itself
GAP = 0.04                          # the share of the road kept between a cross and the post
DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
FULL = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
NO_FIGURES = "no dollar figures (no prices file, or no transcripts to count)"
NO_READING = "no usage reading yet: bernstein records one when it reads the usage tool"
RATE_SHORT = "budget line predates the rate change"       # the block's line for usage.rate_note, whose sentence the hover says
SHADING = "The shading is what was really left so far, and the dot is now."
CHART = "the thin line is an even week, the thick line what was really left"        # what the hover says of the chart's lines
CHART_TARGET = "the thin line is the pace to the target, the faint line an even week, the thick line what was really left"
COLUMNS, HIGH = 24, 40              # the burn's drawing: columns, and the height of its viewBox
SWITCHED = {True: "Usage credits are switched on.", False: "Usage credits are switched off."}
UNKNOWN_CREDITS = "Whether usage credits are switched on is not known to podium."       # no reading has said (Requests 127 and 01)
PAUSED = "The sessions pause until the reset"       # 100% used with credits off: nothing is drawn, so nothing is spent
TARGET_WORDS = " for the target"    # what the strip's word adds when it is judged against the pace to a target (Request 127)


def e(text):
    return htmllib.escape(str(text), quote=True)


def num(value):
    """A finite number or None; a truth value is no number."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return None
    return float(value)


def whole(x):
    """x rounded half up, as a number."""
    return math.floor(x + 0.5)


def when_of(text):
    try:
        return datetime.datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
    except (TypeError, ValueError):
        return None


def money(x):
    """Dollars as the block says them: whole from ten up, with cents under, and $0 for none."""
    return "$0" if x <= 0 else (f"${x:.2f}" if x < 10 else f"${whole(x)}")


def ago(hours):
    if hours < 1:
        return f"{whole(hours * 60)} min"
    if hours < 24:
        return f"{int(hours)} h"
    days, rest = int(hours // 24), int(hours - 24 * int(hours // 24))
    return f"{days} d" + (f" {rest} h" if rest else "")


def day_time(when, full=False):
    """"Mon about 15:30" ("Monday about 15:30" with full): the day and the time to the nearest half hour, in UTC."""
    half = when.replace(second=0, microsecond=0)
    minutes = half.hour * 60 + half.minute + (when.second >= 30)
    rounded = half.replace(hour=0, minute=0) + datetime.timedelta(minutes=30 * whole(minutes / 30))
    return f"{(FULL if full else DAYS)[rounded.weekday()]} about {rounded:%H:%M}"


def g(x):
    return f"{round(x, 1):g}"


def target_of(usage, now):
    """The target the figures carry (Request 122), when it counts: {"reset": TIME, "percent": N}, the reset that is meant and the per
    cent used meant by then, with the time ahead of now and within this week, the per cent from 0 to 100, and no reading of this week
    lower than the one before it (which says the reset has happened). As x (hours into the week), left (100 less the per cent), the
    pace line to it, and at_average, which down_of fills in. None otherwise; whatever is in the figures, it does not raise."""
    newest, given, week = usage.get("newest"), usage.get("target"), usage.get("week")
    if not isinstance(newest, dict) or not isinstance(given, dict):
        return None
    resets_in, when, percent = num(newest.get("resets_in_hours")), when_of(given.get("reset")), num(given.get("percent"))
    if resets_in is None or when is None or percent is None or not 0 <= percent <= 100:
        return None
    elapsed = max(0.0, min(WEEK, WEEK - resets_in))
    x = elapsed + (when - now).total_seconds() / 3600
    if not elapsed < x <= WEEK:
        return None
    seen = [num(r.get("weekly")) for r in (week if isinstance(week, list) else []) if isinstance(r, dict)]
    seen = [w for w in seen if w is not None]
    if any(later < earlier for earlier, later in zip(seen, seen[1:])):
        return None
    return {"x": x, "left": 100.0 - percent, "percent": percent, "when": when, "line": [(0.0, 100.0), (x, 100.0 - percent)],
            "at_average": None}


def kept_at(usage):
    """The time of figures that podium kept because there are no newer ones ("09:12Z"), or None for new ones."""
    kept = usage.get("kept") if isinstance(usage, dict) else None
    return f"{when_of(kept['as_of']):%H:%M}Z" if kept else None


def source_note(usage):
    """(the sentence, the block's short line) for figures that are conduct usage's own because the usage source could not say or its
    figures were old (podium puts source_why and source_age into them), and for figures that podium kept (Panel.usage puts `kept` in); (None, None)
    when there is nothing to say of where they come from."""
    why = usage.get("source_why") if isinstance(usage, dict) else None
    said, short = [], []
    if isinstance(why, str) and why.strip():
        age = num(usage.get("source_age"))
        said.append(f"Not known from the usage source: {' '.join(why.split())}. These are conduct usage's own figures.")
        short.append("usage source not known" if age is None else f"usage source {ago(age)} old")
    if kept_at(usage):
        said.append(f"These figures are of {kept_at(usage)}, for there are no newer ones: {' '.join(usage['kept']['why'].split())}.")
        short.append(f"figures of {kept_at(usage)}")
    return " ".join(said) or None, "; ".join(short) or None


def unpriced_note(usage):
    """(the sentence, the block's short line) for the models whose replies are not in the dollars because no price is known for them; (None, None)
    where there are none or it is not said."""
    names = usage.get("unpriced") if isinstance(usage, dict) else None
    if not isinstance(names, list) or not names or not all(isinstance(name, str) for name in names):
        return None, None
    return (f"Not in the dollars, having no price: {', '.join(names)}.",
            "1 model has no price" if len(names) == 1 else f"{len(names)} models have no price")


def unread_note(usage):
    """(the sentence, the block's short line) for the transcripts whose replies are not in the dollars because they may not be read; (None, None) where
    there are none or it is not said."""
    paths = usage.get("unread_transcripts") if isinstance(usage, dict) else None
    if not isinstance(paths, list) or not paths or not all(isinstance(path, str) for path in paths):
        return None, None
    count = "1 transcript" if len(paths) == 1 else f"{len(paths)} transcripts"
    return f"The dollars may be too low: {count} cannot be read ({tokens.and_more(paths)}).", f"{count} not read"


def minute_of(text):
    """A time of quartermaster-tools' forecast (`lasts_to`, `reaches`: YYYY-MM-DDTHH:MMZ), or None."""
    try:
        return datetime.datetime.strptime(text, "%Y-%m-%dT%H:%MZ").replace(tzinfo=datetime.timezone.utc)
    except (TypeError, ValueError):
        return None


def words_of(value):
    """Some words, as one line, or None."""
    return " ".join(value.split()) if isinstance(value, str) and value.strip() else None


MAIN_BAR, FABLE_BAR = "all models", "Fable"         # the names quartermaster-tools gives its bars
USED = "reached"                                    # its word for a bar at or over the per cent its times are about


def aims_at_target(usage):
    """Whether the times of a forecast are about the target's per cent: a target applies, and the source still aims at it, which it says by naming a
    bar. It names none once the target's time has passed."""
    given = usage.get("allowance") if isinstance(usage, dict) else None
    return isinstance(given, dict) and given.get("target_applies") is True and words_of(given.get("bar")) is not None


def goal_of(usage):
    """The per cent those times are about: the target's while the source aims at it, None where the figures give none from 0 to 100; else 100, a full
    bar's."""
    if not aims_at_target(usage):
        return 100.0
    target = usage.get("target")
    percent = num(target.get("percent")) if isinstance(target, dict) else None
    return percent if percent is not None and 0 <= percent <= 100 else None


def meant_of(usage):
    """That per cent in words ("90%", or "the target per cent" when the figures give none); None when the time is that of a full bar."""
    goal = goal_of(usage)
    return (f"{g(goal)}%" if goal is not None else "the target per cent") if aims_at_target(usage) else None


def time_said(text, used, usage):
    """The words of a bar's time in a forecast, or None. USED for a bar whose per cent used is at or over the per cent meant, whatever time is given;
    "the reset" for a time at or after the reading's own reset, which never comes: the bar starts afresh then, and podium says a time by its weekday
    alone."""
    used, goal = num(used), goal_of(usage)
    if used is not None and goal is not None and used >= goal:
        return USED
    words, newest = words_of(text), usage.get("newest")
    at, reset = minute_of(words), when_of(newest.get("resets")) if isinstance(newest, dict) else None
    return "the reset" if at and reset and at >= reset else words


def reached(text, meant=None):
    """When the per cent meant (100% with none) is reached, in the forecast's own words, as a whole phrase: "90% is reached Monday 08:43 UTC", "90% is
    not reached before the reset", "90% is never reached at this pace", "90% is already used", "when 90% is reached: " and its words; with no target,
    "the bar lasts to the reset" for the reset. Never "the bar is reached", which would read as the moment sessions pause. None when it says
    nothing."""
    words = words_of(text)
    if words is None:
        return None
    what = meant or "100%"
    when = minute_of(words)
    if when:
        return f"{what} is reached {FULL[when.weekday()]} {when:%H:%M} UTC"
    if words == "the reset":
        return f"{what} is not reached before the reset" if meant else "the bar lasts to the reset"
    if words == "never at this pace":
        return f"{what} is never reached at this pace"
    if words == USED:
        return f"{what} is already used"
    return f"when {what} is reached: {words}"


def fable_of(usage):
    """The Fable bar (Request 127): its per cent used and left, and, from the forecast's fable part, its state and when it is
    reached; None at 0, or with no figure from 0 to 100."""
    newest = usage.get("newest") if isinstance(usage, dict) else None
    used = num(newest.get("fable")) if isinstance(newest, dict) else None
    if used is None or not 0 < used <= 100:
        return None
    given = usage.get("allowance")
    part = given.get("fable") if isinstance(given, dict) else None
    part = part if isinstance(part, dict) else {}
    left = 100.0 - used
    return {"used": used, "left": left, "percent": "under 1%" if 0 < left < 1 else f"{whole(left)}%", "state": words_of(part.get("state")),
            "reaches": time_said(part.get("reaches"), part.get("percent", used), usage)}


def forecast_of(usage):
    """quartermaster-tools' forecast, from the figures' allowance object (Request 127): the reading it is of, its state, which bar,
    whether a target applies, the recent points a day, each None when not given; None when there is no allowance object. `rows` has the figures of
    each bar, the one named first: the per cent used, that at the target, when the per cent meant is reached, and dollars a point (and whether they
    are only assumed). The figures of the bar named are given beside them too. A bar has its own figures only: a time that the bar named does not
    give, or any figure of a bar that podium does not know, is "not known", never the main bar's."""
    given = usage.get("allowance") if isinstance(usage, dict) else None
    if not isinstance(given, dict):
        return None
    ahead = given.get("forecast") if isinstance(given.get("forecast"), dict) else {}
    point = given.get("per_point") if isinstance(given.get("per_point"), dict) else {}
    part = given.get("fable") if isinstance(given.get("fable"), dict) else {}
    newest = usage.get("newest") if isinstance(usage.get("newest"), dict) else {}
    applies, bar = given.get("target_applies") is True, words_of(given.get("bar"))

    def row(name, used, time, at_target, dollars, state=None, assumed=False):
        return {"name": name, "state": state, "used": num(used), "lasts_to": time_said(time, used, usage),
                "at_target": num(at_target) if applies else None, "per_point": num(dollars), "assumed": assumed}
    assumed = all(key in point and point[key] is None for key in ("recent", "week"))         # the source has no reading to take them from yet
    rows = [row(MAIN_BAR, given.get("weekly", newest.get("weekly")), ahead.get("lasts_to"), ahead.get("at_target"), point.get("used"), None, assumed)]
    fable = row(FABLE_BAR, part.get("percent", newest.get("fable")), part.get("reaches"), part.get("at_target"), part.get("per_point"),
                words_of(part.get("state")))
    if bar == FABLE_BAR:
        rows.insert(0, dict(fable, state=None))         # the state of the bar named is the forecast's own
    elif fable["used"]:
        rows.append(fable)
    if bar not in (None, MAIN_BAR, FABLE_BAR):
        rows.insert(0, row(bar, None, None, None, None))
    if bar not in (None, MAIN_BAR):
        rows[0]["lasts_to"] = rows[0]["lasts_to"] or "not known"
    pace = num(ahead.get("points_a_day"))
    return {**rows[0], "time": when_of(given.get("time")), "state": words_of(given.get("state")), "bar": bar, "applies": applies,
            "points_a_day": pace if pace is not None and pace >= 0 else None, "meant": meant_of(usage), "rows": rows}


def gauge_of(newest, estimate, target=None):
    """What is left, and where an even week would be (or, with a target, where the pace to it would be), or None when the week has
    ended or the figures are not numbers."""
    weekly, resets_in = num(newest.get("weekly")), num(newest.get("resets_in_hours"))
    if weekly is None or resets_in is None or resets_in <= 0:
        return None
    low, high = (num(estimate.get(k)) for k in ("low", "high")) if isinstance(estimate, dict) else (None, None)
    now_at = (low + high) / 2 if low is not None and high is not None else weekly
    left = 0.0 if weekly >= 100 or now_at >= 100 else 100.0 - now_at
    even = max(0.0, min(100.0, resets_in / WEEK * 100.0))
    if target:
        even = max(0.0, min(100.0, 100.0 - target["percent"] * max(0.0, min(WEEK, WEEK - resets_in)) / target["x"]))
    used = left <= 0
    about = "about " if estimate and abs(now_at - weekly) >= 0.5 else ""
    guessed = used and weekly < 100             # used up by the estimate alone: no reading says 100 yet
    if used:
        figure, percent = None, None
        text = words = "about used up" if guessed else "used up"
    else:
        percent = "under 1%" if left < 1 else f"{whole(left)}%"          # what the block says: never "about"; the hover says when it is an estimate
        figure = percent if left < 1 else about + percent
        text = f"{figure} left"
        words = BUDGET[0] if left - even > EVEN else BUDGET[2] if left - even < -EVEN else BUDGET[1]
    return {"left": left, "even": even, "figure": figure, "percent": percent, "text": text, "words": words, "used": used, "guessed": guessed,
            "target": target}


def burn_of(usage):
    """(the 24 columns and the two figures, None) or (None, why not)."""
    rates, hours = usage.get("rates"), usage.get("hours")
    if not isinstance(rates, dict) and hours is None:
        return None, NO_FIGURES
    if not isinstance(hours, list) or len(hours) != COLUMNS:
        return None, "the hours were not given by conduct usage"
    values = [num(h.get("dollars")) if isinstance(h, dict) else None for h in hours]
    if any(v is None or v < 0 for v in values):
        return None, "the hours were not given by conduct usage"
    line = usage.get("budget_line")
    line = num(line.get("median")) if isinstance(line, dict) else None
    line = line if line is not None and line > 0 else None
    scale = max(max(values), line * HEAD if line else 0.0) or 1.0
    rate = rates.get("3h") if isinstance(rates, dict) else None
    hour = num(rate.get("total")) if isinstance(rate, dict) else None
    hour = hour if hour is not None else sum(values[-3:]) / 3
    day = sum(values)
    return {"hours": values, "line": line, "line_at": line / scale if line else None, "over": [bool(line and v > line) for v in values],
            "heights": [0.0 if v <= 0 else max(v / scale, LEAST) for v in values], "hour": hour, "day": day,
            "words": f"{money(hour)}/hr · {money(day)}/day"}, None


def road_of(newest, projection, now):
    """The road to the reset: where now is, where the thick line ends and with what, and the words under it."""
    resets_in = num(newest.get("resets_in_hours"))
    if resets_in is None or resets_in <= 0:
        return None
    here = max(0.0, min(1.0, (WEEK - resets_in) / WEEK))
    got = {"now": here, "end": None, "ends": None, "post": 1.0, "words": "no projection yet", "small": None, "runs_out": None}
    longer = projection.get("24h") if isinstance(projection, dict) else None
    if not isinstance(longer, dict):
        return got
    ends = when_of(longer.get("runs_out"))
    to = max(0.0, (ends - now).total_seconds() / 3600) if ends else None
    if ends and to < resets_in:
        got.update(end=min(here + to / WEEK, 1.0 - GAP), ends="cross", words=f"Runs out {day_time(ends)}", runs_out=to)
        return got
    got.update(end=1.0, ends="post", words="Lasts to the reset")
    shorter = projection.get("3h")
    short = when_of(shorter.get("runs_out")) if isinstance(shorter, dict) else None
    if short and (short - now).total_seconds() / 3600 < resets_in:
        got["small"] = f"At the last 3 hours' rate: out {day_time(short)}"
    return got


def credits_left(usage):
    """(what is left of the credits by the estimate of now, what was left at the reading, how long ago that was in words), each amount with its sign,
    each None where it is not known."""
    def part(of, name):
        return of.get(name) if isinstance(of, dict) else None
    spend = part(usage, "credits")
    sign = "£" if part(spend, "currency") == "GBP" else "$"
    now_left, then = (num(part(part(spend, one), name)) for one, name in (("estimate", "left"), ("left", "amount")))
    age = num(part(part(usage, "newest"), "age_hours"))
    return (*(None if x is None else f"{sign}{whole(x)}" for x in (now_left, then)), None if age is None else f"{ago(age)} ago")


def credits_short(text, usage):
    """The block's line for credits: "Credits: £3 left" by the estimate of now, "Credits: £43 left 5 h ago" where there is none, "Using credits" when
    how much is left is not known, or "Sessions pause" with credits off (the hover has the whole sentence)."""
    if text == PAUSED:
        return "Sessions pause"
    if text is None:
        return None
    now_left, then, when = credits_left(usage)
    if now_left:
        return f"Credits: {now_left} left"
    return f"Credits: {then} left {when or 'at the reading'}" if then else "Using credits"


def carried(elapsed, left, per_hour):
    """A line from now at per_hour points an hour: to where it meets the bottom axis, or to the reset."""
    when = elapsed + left / per_hour if per_hour > 0 else None
    if when is not None and when < WEEK - 1e-6:
        return [(elapsed, left), (when, 0.0)], when
    return [(elapsed, left), (WEEK, max(0.0, left - per_hour * (WEEK - elapsed)))], None


def down_of(newest, gauge, week, now, target=None, recent=None):
    """The burn-down chart: hours across from the reset, the share left up (100 at the top), as (hours, left) points: the even week, what was
    really left (the start, each of this week's readings, now), the average carried on (none in a week's first 12 hours or when it is used up),
    where it lands, the recent pace carried on when it is given (recent, points a day), and the days' letters and names from the day of the
    reset on. The week starts a week before the reading's reset, so that an answer kept a while does not move it."""
    resets_in = num(newest.get("resets_in_hours"))
    elapsed = max(0.0, min(WEEK, WEEK - resets_in))
    resets = when_of(newest.get("resets"))
    start = resets - datetime.timedelta(hours=WEEK) if resets else now + datetime.timedelta(hours=resets_in - WEEK)
    kept = []
    for r in week if isinstance(week, list) else []:
        when = when_of(r.get("time")) if isinstance(r, dict) else None
        weekly = num(r.get("weekly")) if isinstance(r, dict) else None
        hours = (when - start).total_seconds() / 3600 if when else None
        if weekly is not None and hours is not None and 0 < hours < elapsed:
            kept.append((hours, 100.0 - max(0.0, min(100.0, weekly))))
    real = [(0.0, 100.0)] + sorted(kept) + [(elapsed, gauge["left"])]
    left, used = gauge["left"], 100.0 - gauge["left"]
    projection = lands = None
    if not gauge["used"] and elapsed >= MIN_AVERAGE:
        projection, lands = carried(elapsed, left, used / elapsed)
    pace = carried(elapsed, left, recent / 24.0)[0] if recent is not None and not gauge["used"] else None
    first = start.weekday()
    names = [FULL[(first + k) % 7] for k in range(7)]
    land_day = None if lands is None else min(6, int(lands // 24))
    land_at = None if lands is None else start + datetime.timedelta(hours=lands)
    if target and not gauge["used"] and elapsed >= MIN_AVERAGE:
        target = dict(target, at_average=min(100.0, used / elapsed * target["x"]))
    return {"even": [(0.0, 100.0), (WEEK, 0.0)], "real": real, "projection": projection, "lands": lands, "land_day": land_day,
            "land_name": None if land_at is None else FULL[land_at.weekday()], "land_at": land_at,
            "letters": [n[0] for n in names], "names": names, "starts": f"{start:%H:%M}", "elapsed": elapsed, "target": target or None,
            "recent": pace, "points_a_day": recent if pace else None}


def switched_on(newest):
    """Whether usage credits are switched on, as the newest reading says: True, False, or None for not known (nothing else counts as said)."""
    said = newest.get("credits_on")
    return said if isinstance(said, bool) else None


def switched_said(newest):
    """The sentence that goes wherever podium speaks of credits."""
    return SWITCHED.get(switched_on(newest), UNKNOWN_CREDITS)


def paused(newest):
    """Whether the allowance is used up with credits off: the sessions pause and no credits are drawn."""
    weekly = num(newest.get("weekly"))
    return weekly is not None and weekly >= 100 and switched_on(newest) is False


def credits_of(usage, newest):
    """The line for 100% used: the sessions pause with credits off; else credits are being drawn, and how much is left when that is known."""
    weekly = num(newest.get("weekly"))
    if weekly is None or weekly < 100:
        return None
    if paused(newest):
        return PAUSED
    now_left, then, when = credits_left(usage)
    if then is None:
        return "Credits are being drawn"
    under = " left under the cap" if usage["credits"]["left"].get("binding") == "cap" else " of credits left"
    read = " ".join(x for x in ("at the reading", when) if x)
    return "Credits are being drawn: " + (f"{now_left}{under} by the estimate of now; {then} {read}" if now_left else f"{then}{under} {read}")


def model(usage, now):
    """The three pictures worked out, or None when podium is not to say (usage is None). state is the colour: lasts, out, soon, used,
    unknown or none; why says what could not be drawn at all."""
    if usage is None:
        return None
    got = {"state": "none", "why": None, "why_short": None, "stale": None, "stale_short": None, "gauge": None, "burn": None, "burn_why": None,
           "burn_why_short": None, "road": None, "down": None, "credits": None, "credits_short": None, "title": "",
           "rate_note": None, "rate_note_short": None, "source_note": None, "source_note_short": None, "unpriced": None, "unpriced_short": None, "unread": None, "unread_short": None,
           "fable": None, "forecast": None}
    if isinstance(usage, str):
        got["why"] = got["why_short"] = "not known: " + " ".join(usage.split())
        got["title"] = got["why"]
        return got
    if not isinstance(usage, dict):
        usage = {}
    got["source_note"], got["source_note_short"] = source_note(usage)
    got["unpriced"], got["unpriced_short"] = unpriced_note(usage)
    got["unread"], got["unread_short"] = unread_note(usage)
    got["burn"], got["burn_why"] = burn_of(usage)
    if got["burn_why"]:
        got["burn_why_short"] = "no dollar figures" if got["burn_why"] == NO_FIGURES else "no hourly figures"
    newest = usage.get("newest")
    if not isinstance(newest, dict) or num(newest.get("weekly")) is None or num(newest.get("resets_in_hours")) is None:
        got["why"], got["why_short"] = NO_READING, "no usage reading yet"
        got["title"] = got["why"]
        return got
    if newest.get("stale") is True:
        age = num(newest.get("age_hours"))
        got["stale_short"] = (ago(age) + " old" if age is not None else "old")
        got["stale"] = "reading " + got["stale_short"]
    target = target_of(usage, now)
    got["gauge"] = gauge_of(newest, usage.get("estimate"), target)
    if got["gauge"] is None:
        got["why"], got["why_short"] = "its week has ended: a new reading is needed", "week ended: needs a new reading"
        got["title"] = got["why"]
        return got
    got["rate_note"] = rate_note(usage)
    got["rate_note_short"] = RATE_SHORT if got["rate_note"] else None
    got["fable"], got["forecast"] = fable_of(usage), forecast_of(usage)
    projection = usage.get("projection")
    got["road"] = road_of(newest, projection, now)
    got["credits"] = credits_of(usage, newest)
    got["credits_short"] = credits_short(got["credits"], usage)
    forecast = got["forecast"]
    recent = forecast["points_a_day"] if forecast and forecast["bar"] in (None, MAIN_BAR) else None      # a forecast of another bar is not this chart's
    got["down"] = down_of(newest, got["gauge"], usage.get("week"), now, target, recent)
    road = got["road"]
    if got["gauge"]["used"]:
        words = got["gauge"]["words"]
        road.update(end=None, ends=None, small=None, runs_out=None, words=f"{words[0].upper()}{words[1:]} before the reset")      # nothing is left to run out
        got["state"] = "used"
    elif got["gauge"]["words"] == BUDGET[2]:
        # one rule for the word and the colour: over budget is the warning, and stronger when the average ends it within a day
        lands, elapsed = got["down"]["lands"], got["down"]["elapsed"]
        got["state"] = "soon" if lands is not None and lands - elapsed < SOON else "out"
    else:
        got["state"] = "lasts"
    got["title"] = hover(got, usage, newest)
    return got


def chart_words(down, gauge, forecast=None):
    """What the hover says of the burn-down chart: its lines, when the average ends the allowance, the recent pace when it is drawn, and
    the time its days run from."""
    target, chart = down["target"], CHART_TARGET if down["target"] else CHART
    if down["projection"] is None:
        said = [f"In the chart, {chart}.", SHADING]
        if not gauge["used"]:
            said.append(f"It is too early in the week to say what its average will do (under {whole(MIN_AVERAGE)} hours of it have gone).")
    else:
        said = [f"In the chart, {chart}, and the dashed line this week's average carried on.", SHADING]
        said.append("At this week's average usage the allowance " + (f"runs out on {day_time(down['land_at'], full=True)} UTC."
                                                                    if down["lands"] is not None else "lasts to the reset."))
    if target:
        said.append(f"The upright mark is the target: {g(target['percent'])}% used by {day_time(target['when'], full=True)} UTC.")
        if target["at_average"] is not None:
            said.append(f"At this week's average usage it will be at about {whole(target['at_average'])}% then.")
    if down["recent"]:
        at = reached(forecast["lasts_to"], forecast["meant"]) if forecast else None
        said.append(f"The dotted line is the recent pace, {g(down['points_a_day'])} points a day, from quartermaster-tools' forecast"
                    + (f"; {'' if forecast['lasts_to'] == USED else 'at it '}{at}." if at else "."))
    said.append(f"The chart's days run from {down['starts']} UTC, the time of the reset.")
    return said


def fable_words(fable, meant=None):
    """The hover's sentence on the Fable bar; meant, the per cent its forecast's time is about (meant_of)."""
    told = [w for w in (fable["state"], reached(fable["reaches"], meant)) if w]
    return (f"The Fable bar, a limit of its own: {g(fable['used'])}% used, {fable['percent']} left"
            + (f"; quartermaster-tools' forecast for it: {', '.join(told)}." if told else "."))


def used_words(usage):
    """"about 71% of the week used (reading 22 h old)", for a page with no gauge: what the gauge goes by, and the reading's age once it is old; None
    where there is no figure for now."""
    newest = usage.get("newest") if isinstance(usage, dict) else None
    gauge = gauge_of(newest, usage.get("estimate")) if isinstance(newest, dict) else None
    if gauge is None:
        return None
    weekly, used = num(newest["weekly"]), 100.0 - gauge["left"]
    said = f"{g(weekly)}%" if abs(used - weekly) < 0.5 or weekly >= 100 else f"about {whole(used)}%"
    age = num(newest.get("age_hours")) if newest.get("stale") is True else None
    more = ([f"reading {ago(age)} old"] if age is not None else []) + ([f"as of {kept_at(usage)}"] if kept_at(usage) else [])
    return f"{said} of the week used" + (f" ({', '.join(more)})" if more else "")


def hover(got, usage, newest):
    """Each picture's figures in words, that the dollars are list prices, and which clock the times are in."""
    gauge, burn, road = got["gauge"], got["burn"], got["road"]
    goal = gauge["target"]
    against = (f"the pace to the target ({g(goal['percent'])}% used by {day_time(goal['when'])})" if goal else "an even week")
    if gauge["guessed"]:
        when = credits_left(usage)[2]
        said = ["By the estimate of now the week's allowance is about used up; the reading " + (when + " " if when else "")
                + f"said {g(num(newest['weekly']))}%."]
    elif gauge["used"]:
        said = ["The week's allowance is used up."]
    else:
        said = [f"{gauge['figure']} of the week's allowance is left; {against} would have {whole(gauge['even'])}% left ({gauge['words']})."]
    if got["fable"]:
        said.append(fable_words(got["fable"], meant_of(usage)))
    if burn:
        over = sum(burn["over"])
        said.append(f"In the last 24 hours it cost {money(burn['day'])} at list prices (a yardstick, not a bill); {money(burn['hour'])} an hour "
                    "over the last 3 hours." + (f" The dashed line, {money(burn['line'])} an hour, is the rate that lasts to the reset; "
                                                f"{'none' if not over else over} of the last 24 hours {'was' if over <= 1 else 'were'} over the line."
                                                if burn["line"] else ""))
    else:
        said.append(got["burn_why"][0].upper() + got["burn_why"][1:] + ".")
    said.extend(chart_words(got["down"], gauge, got["forecast"]))
    if got["down"]["recent"]:           # the recent pace has said when the bar is reached: the list-price 24 hours' rate is not said too
        said.append("Times are UTC.")
    else:
        said.append(road["words"] + (" at the last 24 hours' rate" if road["ends"] else "") + (f"; {road['small']}" if road["small"] else "")
                    + ". Times are UTC.")
    said.extend(got[key] for key in ("unpriced", "unread", "rate_note", "source_note") if got[key])
    if got["stale"]:
        said.append(got["stale"][0].upper() + got["stale"][1:] + ".")
    if got["credits"]:
        said.append(got["credits"] + ".")
        said.append(switched_said(newest))
    return "\n".join(said)


def style(**props):
    return "; ".join(f"{k.replace('_', '-')}: {v}%" for k, v in props.items())


def gauge_html(gauge):
    if gauge["used"]:
        bar = (f'<span class="gbar" aria-hidden="true" data-left="0" data-even="{g(gauge["even"])}">'
               f'<span class="gmark" style="{style(left=g(gauge["even"]))}"></span></span>')
        top = f'<span class="fpct"><b class="fnum">{"About used up" if gauge["guessed"] else "Used up"}</b></span>'
    else:
        bar = (f'<span class="gbar" aria-hidden="true" data-left="{g(gauge["left"])}" data-even="{g(gauge["even"])}">'
               f'<span class="gfill" style="{style(width=g(gauge["left"]))}"></span>'
               f'<span class="gmark" style="{style(left=g(gauge["even"]))}"></span></span>')
        top = (f'<span class="fpct"><b class="fnum">{e(gauge["percent"])}</b> <span class="fleft">left</span> '
               f'<span class="fstate">{e(gauge["words"] + (TARGET_WORDS if gauge["target"] else ""))}</span></span>')
    return f'<span class="fpic" data-picture="gauge">{top}{bar}</span>'


def fable_html(fable):
    """The Fable bar: what is left as a thin bar under the weekly gauge, with its state when the forecast gives one."""
    words = f"Fable {fable['percent']} left" + (f" · {fable['state']}" if fable["state"] else "")
    left = g(fable["left"])
    return (f'<span class="fpic" data-picture="fable"><span class="fsay">{e(words)}</span>'
            f'<span class="gbar thin" aria-hidden="true" data-left="{left}"><span class="gfill" style="{style(width=left)}"></span></span></span>')


def burn_html(burn, why):
    if burn is None:
        return f'<span class="fpic" data-picture="burn"><span class="fsay">{e(why)}</span></span>'
    step = 96 / COLUMNS
    cols = "".join(f'<rect class="col{" over" if over else ""}" x="{k * step + 0.5:.2f}" width="{step - 1:.2f}" '
                   f'y="{HIGH - h * HIGH:.2f}" height="{h * HIGH:.2f}"/>' for k, (h, over) in enumerate(zip(burn["heights"], burn["over"])))
    line = ""
    if burn["line_at"] is not None:
        y = f"{HIGH - burn['line_at'] * HIGH:.2f}"
        line = f'<line class="line" x1="0" x2="96" y1="{y}" y2="{y}" stroke-dasharray="3 2" vector-effect="non-scaling-stroke"/>'
    return (f'<span class="fpic" data-picture="burn"><span class="fsay">{e(burn["words"])}</span>'
            f'<svg class="cols" viewBox="0 0 96 {HIGH}" preserveAspectRatio="none" width="100%" height="30" aria-hidden="true" '
            f'focusable="false">{cols}{line}</svg></span>')


def polyline(kind, points):
    shown = " ".join(f"{g(x)},{g(100.0 - y)}" for x, y in points)
    return f'<polyline class="{kind}" points="{shown}" fill="none" vector-effect="non-scaling-stroke"/>'


def down_html(down):
    """The burn-down chart: x is the hours from the reset (0 to 168), y the share used (0 at the top, so what is left is 100 minus it)."""
    days = "".join(f'<line class="div" x1="{24 * k}" x2="{24 * k}" y1="0" y2="100" vector-effect="non-scaling-stroke"/>' for k in range(1, 7))
    now_x, now_left = down["real"][-1]
    shade = ('<polygon class="shade" points="0,100 ' + " ".join(f"{g(x)},{g(100.0 - y)}" for x, y in down["real"]) + f' {g(now_x)},100"/>')
    target = down["target"]
    pace = flag = ""
    if target:
        x = g(target["x"])
        pace = polyline("pace", target["line"]) + f'<line class="target" x1="{x}" x2="{x}" y1="0" y2="100" vector-effect="non-scaling-stroke"/>'
        flag = f'<span class="ftarget" style="{style(left=g(target["x"] / WEEK * 100))}"></span>'
    lines = (polyline("even faint" if target else "even", down["even"]) + pace + polyline("real", down["real"])
             + (polyline("proj", down["projection"]) if down["projection"] else "")
             + (polyline("recent", down["recent"]) if down["recent"] else ""))
    axis = '<line class="axis" x1="0" x2="168" y1="100" y2="100" vector-effect="non-scaling-stroke"/>'
    tick = (f'<span class="tick" style="left:{g(down["lands"] / WEEK * 100)}%"></span>' if down["lands"] is not None else "")
    dot = f'<span class="fnow" style="{style(left=g(now_x / WEEK * 100), top=g(100.0 - now_left))}"></span>'
    letters = "".join(f'<span class="day{" land" if k == down["land_day"] else ""}">{e(c)}</span>' for k, c in enumerate(down["letters"]))
    return (f'<span class="fpic" data-picture="down"><span class="dwrap"><svg class="down" viewBox="0 0 168 100" preserveAspectRatio="none" '
            f'width="100%" height="72" aria-hidden="true" focusable="false">{shade}{days}{axis}{lines}</svg>{tick}{flag}{dot}</span>'
            f'<span class="days" aria-hidden="true">{letters}</span></span>')


def html(usage, now, token=""):
    """The block as markup, or nothing when podium is not to say."""
    got = model(usage, now)
    if got is None:
        return ""
    inside = ""
    if got["why"]:
        inside += f'<span class="fnote">{e(got["why_short"])}</span>'
    if got["gauge"]:
        inside += gauge_html(got["gauge"])
    if got["gauge"] and got["fable"]:
        inside += fable_html(got["fable"])
    if got["burn"] or got["burn_why"]:
        inside += burn_html(got["burn"], got["burn_why_short"])
    if got["unpriced_short"]:
        inside += f'<span class="fnote">{e(got["unpriced_short"])}</span>'
    if got["unread_short"]:
        inside += f'<span class="fnote">{e(got["unread_short"])}</span>'
    if got["down"]:
        inside += down_html(got["down"])
    if got["rate_note_short"]:
        inside += f'<span class="fnote">{e(got["rate_note_short"])}</span>'
    if got["stale_short"]:
        inside += f'<span class="fnote">{e(got["stale_short"])}</span>'
    if got["source_note_short"]:
        inside += f'<span class="fnote strong">{e(got["source_note_short"])}</span>'
    if got["credits_short"]:
        inside += f'<span class="fnote strong">{e(got["credits_short"])}</span>'
    link = "/fuel?t=" + urllib.parse.quote(token, safe="")
    return (f'<a class="fuel fuel-{got["state"]}" href="{e(link)}" target="podium-main" rel="noopener" title="{e(got["title"])}" '
            f'aria-label="{e("Fuel and server. " + got["title"])}" data-state="{got["state"]}">{inside}</a>')
