# conduct usage

This is the section on `conduct usage` of the `README.md`, moved here whole and unchanged on 26 December 2026. Sections it names that are not here are in the README, as are the settings and the notes for users.

### conduct usage: the weekly allowance, its burn rate, and the strip on podium

The weekly allowance's percent and reset time exist only in the app's usage tool, which no program can call. So a session that
has the tool hands each reading over, and everything between readings is worked out from dollars, which come from the transcripts
on disk (as `conduct tokens` counts them) and cost nothing against the allowance.

```
conduct usage record --weekly PERCENT --resets TIME [--fable PERCENT] [--spent AMOUNT] [--cap AMOUNT] [--credits AMOUNT]
                     [--currency GBP] [--credits-switched on|off] [--source TEXT] [--dry-run]
conduct usage [--json]
```

- **`record`** appends one line to `USAGE_READINGS` (default `~/.bernstein/usage-readings.jsonl`; the folder is made), with the time
  from the clock. `--weekly` and `--fable` are whole numbers from 0 to 100; `--resets` is `YYYY-MM-DDTHH:MMZ` (or a date) and must
  be after now; amounts are plain numbers of 0 or more; `--currency` is three letters; `--source` is free text, one line of at most 80
  characters, saying who recorded it (kept with the reading, used in no sum); `--credits-switched on` or `off` is whether usage credits are
  switched on, as the app's usage tool says (`extraUsage.enabled`): kept as `credits_on`, `true` or `false`, and `null` ("not known") without
  the flag, never a guess; any other word is refused. `--dry-run` says the line and writes nothing, not even
  the folder. Refused with exit 2, naming the flag, and nothing is written. Exit 4: the file cannot be read or written, or its last
  line has no line break (appending would join two readings). The file is only ever appended to, never rewritten.
- **`conduct usage`** reads only: the newest reading and its age (marked "OLD" past `USAGE_STALE` hours); dollars an hour over the
  last 1, 3 and 24 hours, by model family (the word in the model id: haiku, sonnet, opus, fable, else other); **dollars per allowance
  point**, from each pair of the newest 20 readings in one week (reset times within an hour), the later at least 2 points above the
  earlier and with dollars spent between them, as a range and its median ("not enough readings yet" with fewer; a pair across a
  reset is counted and said, not used); the **weekly budget line** (100 points times dollars per point, over 168 hours); an
  **estimate of now** (the newest reading plus the dollars since it, over dollars per point, as a range, never over 100, always
  called an estimate, and how far the last estimate was out when over 2 points); and, at the last 3 h and 24 h rates, whether the
  pace is "within the line", "over the line", "within the line, but the allowance runs out before the reset" or "over the line and
  the allowance runs out before the reset", when it would run out, and the credits needed to the reset (in pounds too for a GBP
  reading, at `USD_PER_GBP`). The pace of the whole is the worse of the two. A window with no figures (no prices file, no
  transcripts) says "no figures", never zero. A line of the file that cannot be read is named and left alone. **Transcripts that may not be read** (changed since the oldest
  reading that counts) are named last: "Not counted, 2 transcripts that cannot be read, so every figure in dollars may be too low: PATH and 1 more."; in `--json`,
  `unread_transcripts`, their paths. The exit code is as it was. podium says it in the block Fuel ("2 transcripts not read"), its hover, and on Fuel and server. `--json` gives the
  same as fields, with `file` and `prices`; `newest.credits_on` is `true`, `false` or `null`, and a line from before that field reads as `null`.
- **The strip on podium** is a line under the time, from `conduct usage --json`, asked at most every `USAGE_CACHE` minutes (5; 0 asks
  at every refresh; a new reading shows within that time) and kept between; the rest of the page goes on whatever becomes of it. **No page waits for it:** it
  is asked in the background, once at a time, and only by the pages that show any of it (Now, By result, Fuel and server, the strip); the page that begins an
  ask gives it a second. Until the first figures have come the page says "the usage figures have not come yet"; after that the last good ones stand, and
  where newer ones are late or fail they say so: "These figures are of 09:12Z, for there are no newer ones: …" ("figures of 09:12Z" in the Fuel block, "(as of
  09:12Z)" at the foot of Now), until they are `USAGE_STALE` hours old; then the failure alone is said. A failure is asked again after a minute. **At the foot
  of Now and By result** the week used is the estimate of now ("about 71% of the week used"), with the reading's age once it is old. **Models with no price**
  are named on Fuel and server and in the hover of the Fuel block, which has the line "1 model has no price". With no reading it says "no usage reading yet: bernstein records one when it reads
  the usage tool". It never records a reading and has no button that does.
- **The Fuel block on podium's strip** (Requests 109 and 110, said in less and in a bigger font by 112 and 114): the first thing on the strip, above every
  group and above the page's own small link, always (no session open, `conduct status` failing, a question open on an entry), and it scrolls with the strip.
  From the same `conduct usage --json`, one under another: (1) **the per cent left**, the largest thing in the block ("77%" at 32 px, bold, with a smaller
  "left"), and beside it one state: **"under budget"** (more left than an even week would have), **"on budget"** (within 5 points of it) or **"over budget"**
  (less); where the state does not fit beside the figure it goes on a line of its own, and nothing is made smaller; at 100% used it says "Used up" instead,
  with "Credits: £3 left", the estimate of now, or, where there is no estimate, "Credits: £43 left 5 h ago", what the reading said (or "Using credits", or "Sessions pause" when the reading says usage credits are switched off; the hover names both the estimate and the reading); where only the estimate says 100% and no reading does yet, it says "About used up"; (2) **a gauge** with a mark where an even week would be; (3) **"$24/hr · $316/day"** (the last 3 hours; the
  sum of the 24; list prices, not a bill) over **a column for each of the last 24 hours**, the dashed line at the rate that lasts to the reset
  (`budget_line.median`), the columns over it drawn dark with an outline; (4) **a burn-down chart**, 72 points high: across, the week from one reset to the
  next, with **the first letter of each of its seven days** under it ("W T F S S M T" for a week that began on a Wednesday; a day runs from the time of the
  reset to the same time next day, which the hover says); up, the share of the allowance left; **a thin straight line** for an even week; **a thick line** for
  what was really left, from 100% at the reset through each reading of this week to now; and **a dashed line on from now at the average usage** (what has been
  used since the reset over the time since it) to where it meets the bottom axis, or to the right-hand edge when it lasts. **What was really left is shaded** (a quarter-strength tint of its blue, from the reset to now, down to the axis; nothing under the dashed line) and **a round dot marks now**, where
  the solid line ends and the dashed one begins (9 points across, an edge in the card's colour; a span laid over the drawing, since the drawing is stretched and a circle in it would
  not be round). Where it meets the axis the day's
  letter is bold and a short tick stands on the axis; the hover names that day in full. In a week's first 12 hours the average says too little and no dashed
  line is drawn. The two lines differ in colour (a light warm grey for the even week, a blue for what was left and its projection, in light and dark; they differ in lightness as well as hue, a test reads the contrast) and in thickness,
  and neither is the red of the warning or the amber of Needs you. **One rule gives the word and the colour:** quiet grey under or on budget; red over budget;
  a heavier red edge when the average ends it within a day, or when the allowance is used up. Never colour alone: the state is in words. No size is under
  12 px; a line too long wraps and is never cut. A reading that is old says how old ("9 h old"); no reading, no dollar figures, a failing `conduct usage` or a
  week that has ended is said in a few words, never an empty gauge or a row of columns that could read as "none". The whole block is one link to Fuel and
  server (in a window of its own, so the strip stays); its hover and its name for a screen reader give every figure in full, with no abbreviation: the per
  cent (and when it is an estimate), the even week, what each line of the chart is, when the average runs out to the half hour (UTC), the last 24 hours'
  rate and the last 3 hours', the dollars at list prices, a stale reading and the credits. No library, nothing fetched. With `USAGE_CACHE` not given, or on any
  other page, there is no block. **In `conduct usage --json`:** `hours`, the dollars of each of the last 24 hours counted back from now (oldest first,
  `{"start", "dollars"}`; `null` when there are no dollar figures); and `week`, this week's readings (`{"time", "weekly"}`, oldest first, at most the newest 60,
  only those whose reset time is within an hour of the newest reading's; `null` with no reading).
- **Credits** (17 December 2026, Request 88; nothing new to type): when the newest reading has `--spent` and `--credits` or `--cap`,
  in GBP or USD, `conduct usage` (and `--json`, under `credits`, and the strip) also says: the credits left (`credits - spent`) and
  the room under the cap, the smaller being the one that stops sessions first; the **spend an hour** between the newest reading and the
  one at least 30 minutes before it, and the earliest of its week within 24 hours; the **spend per API-priced dollar** of each pair
  (spend divided by the dollars `conduct tokens` counts between the two readings), as a range and a median; an **estimate of now**
  (the newest `spent` plus the dollars since, times the median; never over the cap; called an estimate); and **when the credits
  would run out** at each of those rates and at the last 3 hours' dollars times the median, in words ("credits last to the reset",
  "credits run out before the reset (about N short)", "credits run out within 6 hours"). A `spent` that fell is said and not used
  (taken as a new month or credits added: the cap is assumed monthly and the credits counted from purchase). It says, never guesses,
  when there is no `spent`, neither `--credits` nor `--cap`, another currency, a week that has ended, or fewer than two readings. At 100%
  weekly the strip puts the credits first. The pounds per dollar comes from the readings, never a setting: other use of the credits
  shows as a drift in it.
- **Credits and the weekly allowance** (19 December 2026, Request 98). Extra usage is drawn only once the weekly allowance is used up, so:
  **a pair of readings that spans a reset** (reset times more than an hour apart) is left out of every credits figure that comes from a pair
  (the spend an hour, the pounds per dollar, so the estimate of now and the run-out time); `credits.skipped_pairs` counts them and the text says
  `N pair(s) of readings spanned a reset and was/were left out of the credits figures.` With no rate left the reason is `no rate yet (a pair of
  readings that spans a reset makes none; ...)`. **While the newest weekly figure is under 100% and the newest two readings of that week show the
  same `spent`,** there is no credits forecast and no estimate of now: `credits.allowance_paying` is true, `projection` and `estimate` are null,
  and the reason is `the allowance is paying, not the credits (week at 14%, spend unchanged)` (text, `--json` and the strip say the same). If the
  spend **rose** in such a week it is forecast as before and `credits.drawn_early` is true, with `The spend rose while the week was at 14%:
  credits are being drawn before the allowance is used up.` At 100% nothing changes, and the forecast of the allowance itself (and the
  credits it would need after it runs out) is as before.
- **Settings** (all optional, `bernstein.conf.example`): `USAGE_READINGS`, `USAGE_STALE` (hours, 1 to 168, default 6), `USD_PER_GBP`
  (a number over 0, default 1.33), `USAGE_CACHE` (minutes, 0 to 60, default 5), `RATE_CHANGED` (a time in UTC, empty by default), `USAGE_SOURCE` (a path, empty by default).
- **Another command as the source of the figures (`USAGE_SOURCE`).** Where another project works the usage figures out, set
  `USAGE_SOURCE` to the full path of its command and podium runs `COMMAND --json` (no shell, 120 seconds at most) in place of
  `conduct usage --json`. It must print one JSON object in the shape `conduct usage --json` prints; it may add `as_of` (when
  the figures were worked out) and `target` (below). Empty, the default, is `conduct usage --json`, and that is the way back.
  When the command fails, prints something else, leaves out a figure that the page needs, takes too long, or its `as_of` is older than `USAGE_STALE` hours, podium
  asks `conduct usage --json` and shows its figures instead, with no target, and says so: the Fuel block has the line "usage
  source not known" (or "usage source 7 h old"), and its hover and the Fuel page say `Not known from the usage source: the
  usage source /path/to/command failed (exit 3) …. These are conduct usage's own figures.` If `conduct usage` fails too, the
  strip says "not known" and both reasons, or shows the last good figures with their time. Figures from an earlier answer are never shown as if new.
- **A target reset.** When the figures carry `"target": {"reset": "2026-12-25T07:59:00Z", "percent": 97}` (a reset you mean
  to make before the week's own, and the per cent used you mean to be at by then), the Fuel block's burn-down chart draws the
  pace to it as the thin line, from the week's start to that time and per cent, with a dashed upright mark and a small flag
  at that time; the even week's line stays, fainter. "under budget", "on budget" and "over budget", the gauge's mark and the
  block's colour are then judged against that pace (within 5 points of it: on budget). The hover says `the pace to the target
  (97% used by Thu about 08:00) would have 36% left`, what each line is, and `At this week's average usage it will be at
  about 67% then.`; the Fuel page's sentence gains `Target: 97% used by Thu 07:59Z.` The target counts only while its time is
  ahead and within this week, its per cent is from 0 to 100, and no reading of this week is lower than the one before it: a
  lower reading means the reset has happened, and the mark goes. Other keys of `target` are not read. `conduct usage`
  itself gives no target.
- **The Fable bar and a source's own forecast.** When the newest reading's `fable` is over 0, the Fuel block draws the Fable
  bar as a thin bar under the weekly gauge ("Fable 83% left"), and the Fuel page says "Fable bar 17% used." When the figures
  carry an `allowance` object (quartermaster-tools' `allowance-figures --json` gives one), podium shows its forecast in place
  of the list-price lines and of that sentence, as a table (since 26 December 2026) under the verdict, `CLICK NOW against the target, by the Fable bar`:

  | | Used | At the target | 90% reached | Cost a point |
  |---|---|---|---|---|
  | Fable | 92% | 113.5% | already used | $4.55 |
  | Main bar | 30% | 34.9% | not before the reset | $20.00 |

  The bar that `allowance.bar` names, the one nearer its limit, comes first; the Fable bar has a row wherever it is over 0, with its own state behind its
  name when it is not the one named. Each row has its bar's own figures only (`allowance.fable` for the Fable bar): what is not given is `not known`, also
  for a bar of any other name. The third column heads with the target's per cent while `allowance.target_applies` and `allowance.bar` names a bar
  (it is null once the target's time has passed), "the target per cent" when the figures give none, else 100%. A time at or after the reading's reset is
  `not before the reset`, a bar at or over the per cent is `already used` whatever time is given, and `$28.00 assumed` is a figure the source has no
  reading for yet (`per_point.recent` and `week` null). "At the target" is left out where no bar has it. Under the table comes the rest of the line, the
  reading's age and, last, the words of `allowance_why` (`quartermaster-tools adds: …`). The burn-down chart draws the recent pace (`forecast.points_a_day`)
  as a dotted line from now beside the dashed week's average, and the hover says when 90% is reached at it; `allowance.fable`
  adds the Fable bar's state to the block ("Fable 83% left · short"). Without an `allowance` object (`conduct usage`'s own figures, or a
  source that failed), the old lines stay, named `Pace against the week's own reset (no click), conduct usage's own figures
  at list prices: …`, and `allowance_why`, when given, is said. With a target the Fuel block's word says "under budget for the
  target". Wherever podium speaks of credits it says whether they are switched on, off or not known, from `newest.credits_on` of whichever
  source gives the figures; a source that leaves the key out, or gives anything but `true` or `false`, is "not known". At 100% used with
  credits off nothing is drawn: the block says "Sessions pause", its hover and the Fuel page "The sessions pause until the reset. Usage
  credits are switched off." The reading's age on the Fuel page, and the time the chart's days run from, come from the reading's own times.
- **When the usage rate changes** (a promotion that counts usage at half toward the limit, say), the dollars for each point
  worked out from readings taken before the change no longer hold, and the budget line and the projection rest on them. Set
  `RATE_CHANGED=2026-12-21T19:00Z` (or a date) and `conduct usage` adds, after "Dollars per allowance point", `2 of the 3 pairs of
  readings behind the dollars per allowance point began before the usage rate changed (2026-12-21T19:00Z): the budget line and
  the projection are off until newer readings replace them.`; podium's Fuel page says the same sentence, and the Fuel block on
  the strip has the line "budget line predates the rate change" (the sentence on its hover). `--json`: `rate_changed` (the time,
  or null) and `per_point.before_change` (how many of its `pairs`). It is a note only: no sum changes, and it goes by itself
  when no pair of the newest 20 readings began before the change. Set it again when the rate changes back.

Exit 0; 2 for a bad argument, a reading not right, or a prices file wrong; 3 for an unknown project; 4 for transcripts, the duty
listing or the readings file that cannot be read, or written. The percent only comes from the app's tool: until a session records it,
the figures between readings are estimates, and a reading of a past week gets no projection.

