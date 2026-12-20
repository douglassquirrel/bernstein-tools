"""The Fuel block of podium's strip (Requests 109 and 110, PLAN.md question 161, Settled 233).

Three small pictures made from what `conduct usage --json` says, so that someone who reads no number can still see how the week's allowance
stands: a gauge of what is left, with a mark where an even week would be; a column for each of the last 24 hours, with a dashed line at the rate
that lasts to the reset; and the road to the reset, a dot for now, a post for the reset and a thick line to the post, or to a cross where the
allowance runs out at the last 24 hours' rate. They are worked out first (`model`, pure) and drawn after (`html`): inline markup and one SVG, no
library, nothing fetched. The block is one link to Fuel and server, and its hover says each picture's figures in words. Old and missing figures
are said in words, never an empty gauge or a flat row of columns; whatever is in the figures, nothing here raises.
"""

import datetime
import html as htmllib
import math
import urllib.parse

MARK = "<span data-fuel-end hidden></span>"       # what the strip puts after the block, so that the page can lift it above its own lines
WEEK = 168.0                        # hours
EVEN = 5.0                          # points: within this of the mark the week is about even
LEAST = 0.06                        # the shortest a column is drawn when its hour cost anything, as a share of the picture's height
HEAD = 1.25                         # the dashed line is drawn at most this far up as a share of the dearest hour or of itself
GAP = 0.04                          # the share of the road kept between a cross and the post
DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
NO_FIGURES = "no dollar figures (no prices file, or no transcripts to count)"
NO_READING = "no usage reading yet: bernstein records one when it reads the usage tool"
COLUMNS, HIGH = 24, 40              # the burn's drawing: columns, and the height of its viewBox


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


def day_time(when):
    """"Mon about 15:30": the day and the time to the nearest half hour, in UTC."""
    half = when.replace(second=0, microsecond=0)
    minutes = half.hour * 60 + half.minute + (when.second >= 30)
    rounded = half.replace(hour=0, minute=0) + datetime.timedelta(minutes=30 * whole(minutes / 30))
    return f"{DAYS[rounded.weekday()]} about {rounded:%H:%M}"


def g(x):
    return f"{round(x, 1):g}"


def gauge_of(newest, estimate):
    """What is left, and where an even week would be, or None when the week has ended or the figures are not numbers."""
    weekly, resets_in = num(newest.get("weekly")), num(newest.get("resets_in_hours"))
    if weekly is None or resets_in is None or resets_in <= 0:
        return None
    low, high = (num(estimate.get(k)) for k in ("low", "high")) if isinstance(estimate, dict) else (None, None)
    now_at = (low + high) / 2 if low is not None and high is not None else weekly
    left = 0.0 if weekly >= 100 or now_at >= 100 else 100.0 - now_at
    even = max(0.0, min(100.0, resets_in / WEEK * 100.0))
    used = left <= 0
    about = "about " if estimate and abs(now_at - weekly) >= 0.5 else ""
    if used:
        figure, text, words = None, "used up", "used up"
    else:
        figure = "under 1%" if left < 1 else f"{about}{whole(left)}%"
        text = f"{figure} left"
        words = ("fuel in hand" if left - even > EVEN else "ahead of budget" if left - even < -EVEN else "about even")
    return {"left": left, "even": even, "figure": figure, "text": text, "words": words, "used": used}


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
            "words": f"{money(hour)} an hour · {money(day)} a day"}, None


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


def credits_of(usage, newest):
    """The line for 100% used: credits are being drawn, and how much is left under the cap when that is known."""
    weekly = num(newest.get("weekly"))
    if weekly is None or weekly < 100:
        return None
    spend = usage.get("credits")
    left = spend.get("left") if isinstance(spend, dict) else None
    amount = num(left.get("amount")) if isinstance(left, dict) else None
    if amount is None:
        return "Credits are being drawn"
    sign = "£" if spend.get("currency") == "GBP" else "$"
    return (f"Credits are being drawn: {sign}{whole(amount)} left under the cap" if left.get("binding") == "cap"
            else f"Credits are being drawn: {sign}{whole(amount)} of credits left")


def model(usage, now):
    """The three pictures worked out, or None when podium is not to say (usage is None). state is the colour: lasts, out, soon, used,
    unknown or none; why says what could not be drawn at all."""
    if usage is None:
        return None
    got = {"state": "none", "why": None, "stale": None, "gauge": None, "burn": None, "burn_why": None, "road": None, "credits": None,
           "title": ""}
    if isinstance(usage, str):
        got["why"] = "not known: " + " ".join(usage.split())
        got["title"] = got["why"]
        return got
    if not isinstance(usage, dict):
        usage = {}
    got["burn"], got["burn_why"] = burn_of(usage)
    newest = usage.get("newest")
    if not isinstance(newest, dict) or num(newest.get("weekly")) is None or num(newest.get("resets_in_hours")) is None:
        got["why"] = NO_READING
        got["title"] = got["why"]
        return got
    if newest.get("stale") is True:
        age = num(newest.get("age_hours"))
        got["stale"] = "reading " + (ago(age) + " old" if age is not None else "old")
    got["gauge"] = gauge_of(newest, usage.get("estimate"))
    if got["gauge"] is None:
        got["why"] = "its week has ended: a new reading is needed"
        got["title"] = got["why"]
        return got
    projection = usage.get("projection")
    got["road"] = road_of(newest, projection, now)
    got["credits"] = credits_of(usage, newest)
    road = got["road"]
    if got["gauge"]["used"]:
        road.update(end=None, ends=None, small=None, runs_out=None, words="Used up before the reset")      # nothing is left to run out
        got["state"] = "used"
    elif road["end"] is None:
        got["state"] = "unknown"
    elif road["ends"] == "cross":
        got["state"] = "soon" if road["runs_out"] < 24 else "out"
    else:
        got["state"] = "lasts"
    got["title"] = hover(got, usage, newest)
    return got


def hover(got, usage, newest):
    """Each picture's figures in words, that the dollars are list prices, and which clock the times are in."""
    gauge, burn, road = got["gauge"], got["burn"], got["road"]
    said = ["The week's allowance is used up." if gauge["used"] else
            f"{gauge['figure']} of the week's allowance is left; an even week would have {whole(gauge['even'])}% left ({gauge['words']})."]
    if burn:
        over = sum(burn["over"])
        said.append(f"In the last 24 hours it cost {money(burn['day'])} at list prices (a yardstick, not a bill); {money(burn['hour'])} an hour "
                    "over the last 3 hours." + (f" The dashed line, {money(burn['line'])} an hour, is the rate that lasts to the reset; "
                                                f"{'none' if not over else over} of the last 24 hours {'was' if over <= 1 else 'were'} over the line."
                                                if burn["line"] else ""))
    else:
        said.append(got["burn_why"][0].upper() + got["burn_why"][1:] + ".")
    said.append(road["words"] + (f"; {road['small']}" if road["small"] else "") + ". Times are UTC.")
    if got["stale"]:
        said.append(got["stale"][0].upper() + got["stale"][1:] + ".")
    if got["credits"]:
        said.append(got["credits"] + ".")
    return "\n".join(said)


def style(**props):
    return "; ".join(f"{k.replace('_', '-')}: {v}%" for k, v in props.items())


def gauge_html(gauge):
    if gauge["used"]:
        bar = (f'<span class="gbar" aria-hidden="true" data-left="0" data-even="{g(gauge["even"])}">'
               f'<span class="gmark" style="{style(left=g(gauge["even"]))}"></span></span>')
        say = f"<b>{e(gauge['text'])}</b>"
    else:
        bar = (f'<span class="gbar" aria-hidden="true" data-left="{g(gauge["left"])}" data-even="{g(gauge["even"])}">'
               f'<span class="gfill" style="{style(width=g(gauge["left"]))}"></span>'
               f'<span class="gmark" style="{style(left=g(gauge["even"]))}"></span></span>')
        say = f"<b>{e(gauge['text'])}</b> · {e(gauge['words'])}"
    return f'<span class="fpic" data-picture="gauge">{bar}<span class="fsay">{say}</span></span>'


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
            f'<svg class="cols" viewBox="0 0 96 {HIGH}" preserveAspectRatio="none" width="100%" height="24" aria-hidden="true" '
            f'focusable="false">{cols}{line}</svg></span>')


def road_html(road):
    here = road["now"] * 100
    thick = (f'<span class="thick" style="left:{g(here)}%; width:{g(road["end"] * 100 - here)}%"></span>' if road["end"] is not None else "")
    cross = f'<span class="cross" style="left:{g(road["end"] * 100)}%"></span>' if road["ends"] == "cross" else ""
    small = f'<span class="fsmall">{e(road["small"])}</span>' if road["small"] else ""
    return (f'<span class="fpic" data-picture="road"><span class="rbar" aria-hidden="true"><span class="rline"></span>{thick}'
            f'<span class="post" style="left:100%"></span>{cross}<span class="dot" style="left:{g(here)}%"></span></span>'
            f'<span class="fsay">{e(road["words"])}</span>{small}</span>')


def html(usage, now, token=""):
    """The block as markup, or nothing when podium is not to say."""
    got = model(usage, now)
    if got is None:
        return ""
    inside = '<span class="fhead">Fuel</span>'
    if got["why"]:
        inside += f'<span class="fnote">{e(got["why"])}</span>'
    if got["gauge"]:
        inside += gauge_html(got["gauge"])
    if got["burn"] or got["burn_why"]:
        inside += burn_html(got["burn"], got["burn_why"])
    if got["road"]:
        inside += road_html(got["road"])
    for note in (got["stale"], got["credits"]):
        if note:
            inside += f'<span class="fnote{" strong" if note == got["credits"] else ""}">{e(note)}</span>'
    link = "/fuel?t=" + urllib.parse.quote(token, safe="")
    return (f'<a class="fuel fuel-{got["state"]}" href="{e(link)}" target="podium-main" rel="noopener" title="{e(got["title"])}" '
            f'data-state="{got["state"]}">{inside}</a>')
