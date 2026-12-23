# Notes for users before 22 December 2026

The dated notes of bernstein's `README.md`, "Notes for users", from before 22 December 2026, moved here whole and unchanged (newest first, as they were). Newer notes are in the README.

- 21 December 2026 (Request 116): **`conduct cancel NAME` takes back a Stop or a Restart; the strip has Cancel and says what it is about to end; a session whose mail watch has ended is rung.** **(1) New verb `conduct cancel NAME [--no-ring] [--dry-run]`:** ends a `conduct stop` or `conduct restart` still running for NAME (SIGTERM; found in `ps` as `conduct stop|restart … NAME`, nothing else touched), then sends NAME, as bernstein, "Stop withdrawn: carry on" (the Stop's time and id, "do not hand over because of it; carry on as before it came; close both with `done`; keep your timer and your mail watch") and rings it as a Stop does; not twice for one Stop. Refused (exit 3, nothing done): bernstein's own and a conductor's, no such mailbox, a session that has **handed over already** (a Stop cannot be taken back; a Start is the way on), no Stop or Restart sent in the last hour and none running. Exit 5 when the process will not go (nothing is sent), 4 when `ps` cannot be read (the withdrawal is sent all the same), 6 when the ring failed. **On the strip:** a **Cancel** button on an entry whose Shut down or Restart podium sent, until the handover; it runs `conduct cancel NAME` and the entry says "cancelling, telling its session", then **"cancelled"** (also in the log in place of `(exit -15)`, whoever sent the SIGTERM). **(2) The question before a Shut down or a Restart** says two more lines when there is something to say: **"It reported: <the session's own status line>"** and **"It holds: job 241 on the card; job 244 2nd in the queue"** (its jobs on the server's card), above what runs under it as before; nothing is refused; it did ask before already (Request 104). **(3) The doorbell rings a session alive and idle on the Mac with a fresh duty at the normal pace when no `lobster-mail wait` or `checkin` for it is running** (it was never rung before): for `conduct stop`, `dormant`, `wake`, `dream` and `restart`. A busy one, one of several, a dormant one, a Cowork one and one with a watch running are not; if `ps` cannot be read it is rung all the same (the dry run says so). `conduct status --json` is unchanged. **To try it:** `conduct cancel --dry-run NAME` while a Shut down is waiting; restart podium for the strip.
- 21 December 2026 (Request 120): **`promote-lobster FEELER FEELER` promotes a feeler under its own name, in place; and its dry run says "would refuse".** With NEW-NAME the same as FEELER it makes the claw `FEELER-tools` and changes the feeler's `lobster.conf` (`KIND=non-code`, `SISTER=FEELER-tools`; the old file kept in `_to_delete/before-promote-<time>/`) and does nothing else: no folder rename, no mailbox move, no move of Claude Code's history, no change to another project (it says so). It refuses what it refuses now, a same-name promotion of anything but a feeler too, and a claw whose name is taken as a folder, mailbox, project **or Claude Code history** (the history check is new, in this form only). `promote-lobster FEELER OTHER` is exactly as before, **but the message for a different name that was "FEELER is its name already" (exit 2) is gone: that form is now the in-place one.** In both forms the dry run refuses for a feeler on duty or with a session alive, saying "would refuse: " first (exit 3, as the real run); nothing else in a refusal's words changed. Exit codes as before. **To try it:** `promote-lobster --dry-run FEELER FEELER`, and when it is clean `promote-lobster FEELER FEELER`, then `conduct start FEELER --dry-run`.
- 20 December 2026 (Request 115): **the Fuel block's burn-down chart shades what was really left, has a dot at now and is taller.** The area under the thick line (from the reset to now, down to the bottom axis) is tinted a quarter of the line's blue and nothing is shaded under the dashed projection; a round dot of the same blue, 9 points across with an edge in the card's colour, stands where the solid line ends and the dashed one begins; the chart is 72 points high (50 before); the hover says what the shading and the dot are. The grey line, the day lines and the axis are drawn over the shading and show through it. Nothing of `conduct`'s output changes. **To try it, restart podium.**
- 20 December 2026 (Request 113): **podium's strip opens at the left edge of the screen, not the right.** The same window (narrow, full height, `podium-strip`) is opened with `left` the screen's own left edge (`screen.availLeft`, so a Dock on the left or a second screen is allowed for; 0 where the browser has none) instead of `screen.availWidth - 184`. A strip that is already open is not moved: close it and open it again from the page's small link. Width, height and top as before; no setting for the place. **To try it, restart podium.**
- 20 December 2026 (Requests 112 and 114): **the Fuel block on podium's strip says less, in a bigger font, with a burn-down chart.** The per cent left is the largest thing (32 px, bold) with one state beside it, "under budget", "on budget" or "over budget" (within 5 points of an even week); the dollars are "$24/hr · $316/day"; the road to the reset is gone, and a burn-down chart takes its place (an even week, what was really left through this week's readings, the average usage carried on to the day it runs out, with the seven days' first letters under it); "Fuel", "Lasts to the reset", "Runs out", "about" and "≈" are gone from the block, and stay in the hover, which says everything in full. **The colour is now the budget's:** red when over budget (heavier within a day of the average's end), not when the last 24 hours' rate would end it. **New in `conduct usage --json`:** `week`, this week's readings as `{"time", "weekly"}`, oldest first, at most 60 (`null` with no reading); nothing else of `conduct`'s output or exit codes changes. **To try it, restart podium.**
- 20 December 2026 (Request 111): **a card under Working says in a few words what the session is working on, in place of "working".** `conduct status --json` gives each
  live session `live.doing`: `null` unless it is busy, else `{words, kind, task, step, of, step_words, call, reported}` from the **end of the session's own transcript, one
  turn only** (it starts at the newest user line that is not a tool result and not a helper agent's; a keep-warm turn says nothing). `words` (one line, cut to 90
  characters with an ellipsis) is the first of: **`reported`**, a status the session reported with lobster-mail that is about work (not starting "waiting", "dormant", "idle"
  or "handed", with no `waiting_for`) and was set in this turn; **`plan`**, the step under way of the plan the app's `update_plan` calls make (the newest full call, then the short
  ones `advance`, `done`, `start`; numbers that name no step are passed over), or, with no step under way, the task (its `intro`); a plan counts only if it was made or moved on in this
  turn; **`call`**, the `description` of its own newest call in the turn, held steady: the newest one at least a minute old, else the first of the turn (so the card does not change at every
  refresh). `task`, `step`, `of`, `step_words`, `call` and `reported` (each cut to 400 characters) are for the hover: "It reported: …", "Task: …", "Step 2 of 6: …", "Newest call: …".
  Only text leaves `conduct`: no command line, no path, nothing a call was given but its `description` (a call without one gives nothing); nothing is kept on disk. **Cost:** one
  1 MiB block from the transcript's end in the usual case (only busy sessions are read, at each `--json` run, every 15 seconds under podium); a plan moved on in this turn reads back to
  the plan's own call, at most 8 MiB. The app documents none of the plan's shape: anything that does not fit falls to the next source, never an error. podium shows `words` on the strip
  and the Now page on one line with an ellipsis (**the strip's style no longer cuts nothing: this one line is cut**), bernstein's own card too; "4 of 6" is on the hover only. A background job
  is as it was. **A new key in `live`** (after `working`), so a reader that lists its keys sees `doing`. **To try it, restart podium.**
- 20 December 2026 (Requests 109 and 110): **podium's strip has a Fuel block at the very top: three small pictures of the week's allowance.** A gauge of what is
  left with a mark for an even week; a column for each of the last 24 hours with a dashed line at the rate that lasts; the road to the reset with a cross where
  the allowance runs out at the last 24 hours' rate. It is above every group and above the page's own "podium" link, whatever the strip holds, and scrolls with
  the strip; one link to Fuel and server (it opens in a window of its own); the hover has the figures in words. **New in `conduct usage --json`:** `hours`, 24
  entries `{"start", "dollars"}`, oldest first (`null` with no dollar figures); nothing else of `conduct`'s output or exit codes changes, and `conduct usage`'s
  text is as it was. The block exists only where podium is asked to say usage (`USAGE_CACHE`, as the line on Fuel and server). **To try it, restart podium.**
- 20 December 2026 (Request 108): **two runs of `conduct status` at once no longer lose what `LOOKS` keeps, and no longer say the file could not be kept.**
  (1) The last look at the jobs and the accounts of the app's turns, which share `LOOKS` (`~/.bernstein/looks.json`), are now read, changed and written
  under a lock (`fcntl.flock` on `looks.json.lock` beside it, held for that alone), and each run writes through a temporary file of its own name, where all
  runs used `looks.json.part`. A run that cannot have its turn within 2 seconds (`keeping.LOCK_WAIT`) gives its status as it always does and keeps nothing,
  **saying nothing**: that is no fault. The line `conduct status: the last look could not be kept in …` stays for a real fault (no room, no permission, a
  folder that cannot be made). (2) A run with no account to keep and none to forget takes no lock and makes no folder or file, as before. (3) The lock is the
  system's: it goes with its process, so a `looks.json.lock` left by a killed run hinders no one (the file itself is empty and may be left). (4) `conduct watch`'s
  `WATCH_STATE` is written through a temporary of its own name too; `BACKGROUND_LINKS` already was, and is written only when a background session is started.
  Not mended: two `conduct watch` runs at once may still lose each other's "already said", since each reads its state at the start and writes it as it changes,
  over minutes. New: a file `looks.json.lock` beside `looks.json`; `.looks.json.….tmp` files exist for a moment during a write. Nothing else in `conduct`'s output
  or exit codes changes. **To try it:** restart podium (a running one holds the old code).
- 20 December 2026 (Request 106): **podium's strip: an action's words are inside the card they belong to, and are shorter.** (1) The box (tint, edge, corners)
  moves from the link to the whole entry, so the symbols, the question and the words are inside it; the thermometer is its bottom edge, outside the link;
  pressing the name opens the session, pressing the symbols, the question or the words does not. (2) An action under way says "asked to stop, waiting for its
  handover · 2 min" in place of the long sentence (the minutes since it was sent, from a minute on); the ring and the 10-minute limit are on the hover. A restart's
  steps and "sending the Stop" get the minutes too. What is wrong, and what has ended, is said in full as before. (3) A line under "Just now" is a card of its
  own. Nothing in `conduct` changed. The panel's record of an action under way has a new key `since` (when it was sent). **To try it, restart podium.**
- 20 December 2026 (Request 107): **the app's account of a keep-warm turn is passed over, and the account of the real reply before it is shown instead.** The
  desktop app keeps one short account of the turn that has just ended; half an hour after a session asked you something, its keep-warm check answers "warm" and the
  app's account is then about the "warm" ("last message truncated, unclear what's pending"). Now (1) `conduct status --json` reads the session's transcript (as
  `last_reply` and `asked` already do) and, in `session.summary`, says **`passed_over`** (the newest reply answers a keep-warm prompt) and **`real`** (the id of the
  newest real reply); the keys are absent where the transcript cannot be read. (2) For a session whose account is about a keep-warm turn, `session.summary` is
  **the account that was about the real reply before it** (marked `"remembered": true`) if conduct saw it, else `null`; so a "warm" never puts an idle session
  under Needs you or gives the card its words. (3) What is remembered is only the few fields podium uses, per session, in the file `LOOKS`
  (`~/.bernstein/looks.json`, under `"accounts"`, beside the last look at the jobs, which it does not disturb); it goes when its session has gone from the app's store
  or a newer real reply has come, and is written only by `conduct status --json` (which podium runs), only when it changes. Where it cannot be written, one line says so on
  stderr and the status is still given. With none remembered (conduct not looking when the account was written), the card says "its last reply ends in a question" or
  "waiting for you", as before. "Idle: still needed?" is a real question and stays. **The remembering is conduct's, not podium's as the proposal said:** conduct is
  where `LOOKS` is already written and podium's refreshes call it; podium only ignores an account flagged `passed_over`. **To try it, restart podium.**
- 20 December 2026 (Request 105): **the strip's Shut down rings and waits and says "shut down" only after the handover, and the symbols show wherever `conduct`
  can reach; `conduct status --json` has a new key, `offers`.** (1) Each row of `conduct status --json` whose session runs on the Mac has **`offers`**: `{"stop":
  {"ok", "why"}, "restart": {"ok", "why"}}`, made by the rule `conduct stop` and `conduct restart` themselves follow (`null` for any other row); nothing else of the
  JSON, and nothing in the text of `conduct status`, changed. The doorbell's decision is now one function used by both (`look_for`); its behaviour is unchanged.
  (2) podium's strip draws Shut down and Restart where `offers` says `ok`: so a **quiet** or **stale** session, with one session alive, has them again.
  (3) The strip's Shut down is **`conduct stop NAME --wait 600`** (no `--no-ring`): rung if it is not watching its mail, then up to 10 minutes for the handover.
  The entry says "asked to stop" from the sending and **"shut down" only after the handover**; exit 5, exit 6 and "nothing sent" are said as what they are (see the
  strip). (4) The Projects page is as it was: its Stop, Dormant, Wake and Dream still pass `--no-ring`, and say "Done" at the sending (open question 157).
  **To try it, restart podium** (and `conduct status --json` once, to see `offers`); nothing is sent until you press Shut down or Restart.
- 20 December 2026 (Request 104): **podium's strip has Shut down and Restart on each entry, as two small symbols.** (1) On an entry where
  `conduct` would accept the verb, a square (`conduct stop NAME --no-ring`) and a circular arrow (`conduct restart NAME`), beside the link
  and not in it; none on bernstein's or a conductor's, none on a dormant session, no Restart on a feeler. (2) A press only opens a question in
  the entry, with what is running under the session; Shut down/Restart and Cancel; Escape cancels. (3) New `POST /strip` runs it in a
  thread of its own and answers 202 at once, so a restart that takes minutes holds nothing but its own project: one action at a time per
  project (409 otherwise), whether from the strip or Projects. `/run` refuses `restart`. (4) The entry says how far it has got ("handed
  over, starting the next", "waiting for you to send the form", or "restart failed (exit 5): …"), and an entry whose session has gone is
  said in a "Just now" section at the strip's foot. `conduct` is not changed. **Changed with it:** the strip's entry holds more than the
  link now (`<li class="sl …">` has the symbols and their questions after the `<a class="slink">`). **To try it:** restart podium, press
  the square on a session you name and read the question, then Cancel. Nothing is sent until you press Shut down or Restart. The shapes
  and their place are for you to judge by eye.
- 19 December 2026 (Request 100, second part): **a session that uses no tokens but is doing something is no longer called idle: podium shows it under
  Working, in a lighter green, "in the background", and `finish` and `restart` say what is under a session before they send.** (1) `conduct status --json`
  gives each live session `live.working`: `background` (true when anything below counts), `kinds` (in this order: `job`, `helpers`, `declared`, `server`,
  `card`), `label` (the words of the first counted job that has a description, else a declaration's), `seconds` (how long that job has run),
  `still_minutes` and `stilled` (only where jobs that moved and stopped are all there is), `declared` and `helpers`. **A job counts** while it moves, while
  it is not yet known to (in doubt it is working) and once it has moved and stopped (it still counts, and says "has not moved for 12 min" from
  `STILL_MINUTES` on); one never seen to move does not. **Helper agents count** while a transcript of theirs in `<session>/subagents/` was written in the last
  `HELPER_MINUTES` (new setting, 3). **A declared end counts** when the session's status says `running: ...` with `--until` and the time is not yet
  past (`lobster-mail status "running: tonight's batch" --until TIME`); after the time `declared.passed` is true, the page says so and it does not count;
  a status with no `--until` never counts. **A wait on the server and a place in the card's queue count** (`server_waits`, `card_places`, as before).
  (2) **The one place a word of a transcript is read:** for a job that counts, conduct looks in the session's transcript for the Bash call that ran in the
  background with the job's very command and takes its `description`, as one line cut at 160 characters. Nothing else of a transcript leaves conduct;
  the page shows it as text. It reads the transcript from its end, no further back than 64 MB, and only when a job counts. A job with no matching call or no
  description is still working, with no words of its own ("a job of its own"). (3) **On Now and the strip** such a session is under Working, after the
  sessions that use tokens, in a lighter green: `in the background: tonight's seven items · 1 h 24 min`, then ` · has not moved for 12 min` once the job has
  stood still for `STILL_MINUTES`; a declared end says `until 11:00 UTC`, helper agents say `2 helper agents`, a wait `waiting on the server`, and what
  else it is working at is in small. A session that needs you, waits for a project or has a reply for you keeps its group, with `in the background: ...` in
  small. An idle session whose declared end has passed says so. (4) **`conduct finish`** (for a feeler that runs on the Mac, `SESSION=code`) and `conduct
  restart` (through its stop) now name, in capitals before anything is sent, as `stop` and `dormant` already did: `AGENTS HAS 1 JOB MOVING UNDER ITS
  SESSION (...)`, and, new in all four, `SOUPS-TOOLS HAS 2 HELPER AGENTS WRITING INSIDE ITS SESSION.` and `SOUPS-TOOLS HAS DECLARED IT IS RUNNING "THE NIGHTLY
  RUN" UNTIL 11:00 UTC.` (a day is added when it is not today's); one ending, `NOTHING IS REFUSED: IT IS SQUIRREL'S CHOICE.`; the job's description is not in
  them. Nothing is refused. With nothing running nothing is said and `claude` is not asked who is alive. **Not changed:** the text of `conduct status` (it
  would need `ps` in the text run too; open question 152). Tier 3 on the real Mac: of 5 job shells running, 5 were read back and 4 were matched to a call with a
  description (the fifth was not matched; why was not looked into); only counts were printed.
- 19 December 2026 (Request 100, first part): **conduct tells whether the jobs under a session are moving, and `stop` and `dormant` say so before they
  send.** (1) `conduct status --json` gives each live session `live.background`: for each job the session runs of its own (the shells the app starts for a
  run, with every program under them) `moving` (`true` when the programs' processor time rose by `MOVE_CPU` seconds (0.1) or their network bytes in and out by
  `MOVE_BYTES` (100000) since the look before, scaled to 15 seconds; `false`; `null` when there is no look before yet, which counts as working), `cpu`,
  `bytes`, `still_minutes` (since it last moved, for a job that moved and stopped) and `stilled` (true from `STILL_MINUTES`, 5, on), and the session's
  `moving`, `unknown`, `network` and `network_why` (`nettop` could not be read: the processor alone decides). The mail watch, `sleep`, `caffeinate` and `git`
  are left out of the figures. Never a command line. (2) **It reads one more program and keeps one small file:** a second `ps` (processor time), one `nettop`
  (the new setting `NETTOP`, `/usr/bin/nettop`; about 0.25 s together, only when some session has a job) and the last look in `LOOKS`
  (`~/.bernstein/looks.json`), so that a run has a look before it; podium's refresh every 15 seconds keeps it fresh, and a run by hand within 15 seconds
  of the kept look says what that look said and leaves it in place. If the file cannot be written conduct says so on standard error and goes on. (3)
  `conduct stop` and `conduct dormant`, in the dry run and the real run, print before anything is sent, in capitals, for each project: `SOUPS-TOOLS HAS 1
  JOB MOVING UNDER ITS SESSION (JOB 4260, RUNNING 3 H 6 MIN, MOVING)`, and jobs not yet known to be still; they never refuse for it. New settings
  `MOVE_CPU`, `MOVE_BYTES`, `STILL_MINUTES`, `LOOKS`, `NETTOP` (`bernstein.conf.example`). **Not built yet:** podium's "working in the background" group,
  helper agents, a declared end time, and the same capitals in `finish` and `restart` (PLAN.md "Idle or working in the background"). A session with a
  job and no token use is still called Idle on the page until then.
- 19 December 2026 (Request 101): **a context thermometer on every box of podium's Now page and strip.** A bar 7 points high along the bottom edge
  of a session's box, filled from the left by `context.percent` (the figure `conduct status --json` already gives; `conduct` is unchanged),
  never longer than its track, the real figure said when it is over 100. The whole fill is one colour taken from its figure: blue when nearly
  empty, through silver (no green) and amber towards orange (79%), red from 80%. Two marks across the bar at 50% and 80%. The figure ("57%") stands right beside
  the bar it labels, at the right end of the same row, at every level (first from 50% only; changed the same evening at Squirrel's word), red from 80%; the bar's length is the same in every
  box, with or without a figure. A screen reader is told "57% of context" once (the bar's label; the figure is hidden from it). A session with
  no figure has no bar and nothing is said. The bar has its own edge and dark track, so it shows against every box tint; the box's own colour
  (who needs you) is unchanged, and the small bars on Projects and on Fuel and server are as they were. Nothing is written and no new flag,
  setting or exit code: open the page and look.
- 19 December 2026 (Request 102): **a fifth state on Now and the strip, "New for you", and Needs you taking the app's own word.** (1) `conduct
  status --json` gives each row's `session` two more facts, read from the desktop app's own record (which the app does not document and may change:
  anything not as expected gives `null`, never an error): `focused`, when you last opened the session, and `summary`, the app's short account of
  the turn that has just ended (`category`, `detail`, `needs_action`, `asks_user`, and `newest`: whether it is about the newest reply). Nothing
  else of the record is passed on, and the words are cut to one line. (2) **New for you**, directly under Needs you: an idle session that waits
  for no one, whose newest real reply (keep-warm turns do not count) is later than the last time you opened it; its words are the app's `detail`
  and how long ago (or "has a reply for you"). Opening the session clears it. Where the time of opening is not known nothing is guessed (the
  session stays Idle). The tab's title still counts Needs you only. (3) **Needs you** also holds an idle session the app says is blocked on you
  (`asks_user`, or `blocked` with something `needs_action`, about the newest reply), with `needs_action` as its words unless the session reports a
  status of its own; one that waits for a project stays where it is. (4) The new state's colour is a lighter, quieter shade of Needs you's warm
  family, light and dark. Not built yet: `conduct watch`'s "asked" taking the app's word, the session on screen not counting as new, a message you
  typed counting as seen, and a line saying the record could not be read (PLAN.md, open question 151). Nothing is written.
- 19 December 2026 (Request 98): **`conduct usage` no longer forecasts credits while the weekly allowance is paying.** (1) A pair of readings that
  spans a reset is left out of the credits figures (the spend an hour, the pounds per dollar, the estimate of now, the run-out time) and counted:
  new `credits.skipped_pairs` in `--json`, a new text line `N pair(s) of readings spanned a reset and was/were left out of the credits figures.`
  (2) While the newest weekly figure is under 100% and the newest two readings of the week show the same `spent`: no credits forecast and no
  estimate of now, `credits.allowance_paying` true, the reason `the allowance is paying, not the credits (week at 14%, spend unchanged)`; if the
  spend rose, it is forecast as before and `credits.drawn_early` is true, with a sentence saying so. New fields in `credits`: `skipped_pairs`,
  `allowance_paying`, `drawn_early`, `weekly`. The strip on podium says the same. Nothing is written: `conduct usage` reads and prints, so its
  own output is the check against the real readings. No new flag or exit code.
- 19 December 2026 (Request 99): **colour on Now and on the strip, and the strip's words wrap.** (1) Each of the four states has its own colour,
  the same on both pages, on the whole entry (a tint and a solid edge at its left) and on the group's heading: Needs you amber, Waiting on a
  project blue-violet, Working green, Idle grey with no fill; a light and a dark form; each entry and heading carries a class `g-needs`,
  `g-project`, `g-working` or `g-idle`. The headings and counts stay. (2) **Changed from Request 97:** on the strip the words under the name
  wrap onto as many lines as they need and nothing is cut (no ellipsis); how long is kept in one piece; an entry with a link has no hover
  text any more (one with no link keeps "link not known"). No setting, no new command, no change to `conduct`. Try: `./podium`, then Strip on Now.
- 19 December 2026 (Request 97): **podium's strip, and a session that waits for a project as one sentence.** (1) Now has a small **Strip**
  link at its foot that opens Now as a narrow page (`/?t=TOKEN&strip=1`) in a window of its own, about 184 points wide, full height, at the
  left edge of the screen; one entry per session, the whole entry the link to it, no header, Refresh, Open button or foot, one small
  "podium" link to the whole Now page. A new `strip=1` on Now's address and on `/view?page=now`; anything else with `strip` is a 404.
  (2) On Now, a session that waits for a project is now one sentence, `waiting for stews-tools: the new spoon · 40 min`, with each project's
  name a small link (Open where a session is alive there, Start where none is, plain where it cannot be started); the bold name with its
  own Open and the row beneath are gone, and "waited" is gone from the time. **Changed from Request 96:** the words under a group no longer
  leave out "waiting for NAMES:" for a project group, since the sentence is made of it. No setting, no new command, no change to
  `conduct`. Try: `./podium`, then Strip on Now.

- 19 December 2026 (Request 96): **three faults of podium's Now page mended.** (1) **Open for a background session:** `conduct start
  --background` now keeps the `claude.ai/code` link it finds, in the new setting `BACKGROUND_LINKS` (default
  `~/.bernstein/background-links.json`, written whole beside itself and moved into place; entries more than 30 days old are dropped; a
  file that is not a JSON object is left as it is and the start goes on, saying so; each entry is `"0a1b2c3d": {"link":
  "https://claude.ai/code/session_…", "project": "soups-tools", "saved": "2026-12-19T18:00:00Z"}`, and `conduct status` only reads the
  file). **New output:** `Its link is kept for conduct status in
  PATH.` after the link, and in `--dry-run` `Would keep its link, when it is found, in PATH.` `conduct status --json` gives a background
  session `live.link` (that link, or null when it is not known: sessions started before this have none); a session of another kind has
  no `link` key. Now's Open goes to it; where it is null Now says "link not known" in place of the button. Only a link of the app's own
  shape is ever shown. (2) **The week's allowance:** the foot of Now says nothing of it once the newest reading's week has ended, and
  the strip on Fuel and server says "100% at the last reading, but its week has ended" in place of "Weekly 100%", with no estimate.
  (3) **Under Needs you and Waiting on a project** the words of a status leave out the "waiting for user:" / "waiting for NAMES:"
  the group already says; a working session keeps the whole of its wait; Open is on the line of the session's name, at the right.
- 19 December 2026 (Request 94): **podium is four linked pages, and `conduct status --json` says more.** `/` is now **Now** (who needs
  you, who waits on a project, who works, who is idle); the cards, the buttons and the "all" buttons are at `/projects`, the usage strip,
  server line and each session's context and budgets at `/fuel`, the runs at `/activity`; every link carries the token; `/view?page=NAME`
  is a page's fragment and `/view` alone is the whole view as before; an unknown or doubled `page` is 404. **New in `conduct status
  --json`:** for a live session, `live.asked` (its last real reply ends in a question: true, false, or null when not known), `live.tool` (the tool its
  last reply ends in a call of) and `live.own_jobs` (`{count, seconds}` of the shells the app started for it, not its mail watch;
  null when `ps` could not be read); for each row, `waiting_for` (`lobster-mail`'s list of mailbox names or `user`, or `["user"]` for an
  older "waiting for user" status) and `waiting_since`. **Mended:** a timer's "Keep-warm check" turn is looked past when `last_reply`,
  `conduct watch`'s `asked` and `question-waiting` read the newest reply, so a session idle for hours no longer shows "idle 30 min"
  and a question asked before them is still seen. Nothing is written anywhere by any of this.
- 19 December 2026 (Request 93): **plans and diaries over their limit.** `conform` flags a project's `PLAN.md` or `DIARY.md` over its
  limit as a `large:` note (no change to its exit code) and `--sizes` shows both, outside the start-up total; `conduct waiting` lists
  every project over, largest first, and its `--json` has a new top-level `papers_over`. The limits are `PLAN_MD_WARN` and
  `DIARY_MD_WARN` in lobster-tools' settings file (100,000 bytes each when not set), which the new setting `LOBSTER_TOOLS_CONF` names
  (default `~/.lobster-tools.conf`). **New for both commands:** exit 2 when one of those two lines is not a whole number of bytes or
  that file cannot be read, and `conduct waiting` names on standard error a folder it cannot open.
