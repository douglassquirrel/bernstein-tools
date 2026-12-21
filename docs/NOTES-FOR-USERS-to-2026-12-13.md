# Notes for users before 14 December 2026

The dated notes of bernstein's `README.md`, "Notes for users", from before 14 December 2026, moved here whole and unchanged (newest first, as they were). Newer notes are in the README.

- 13 December 2026 (midday): **new verb `conduct tokens PROJECT ... | --all [--from TIME] [--to TIME] [--json]`**: a
  project's token use by kind, and its cost estimated in dollars, over a period, from its transcripts and its helper
  agents', each reply counted once. Reads only. Prices come from the file the new setting `TOKEN_PRICES` names (default
  `~/.bernstein/token-prices.conf`), which you keep; without it, tokens only.

- 13 December 2026: **`conduct restart` waits for the old session to leave its folder before opening the link** (up to
  `RESTART_GONE_WAIT`, 120 seconds, then opens anyway), and **opens the same link once more** if no new session is alive
  `RESTART_REOPEN_WAIT` (60) seconds after the first opening, never with a second Start; the dry run says both. **`conduct
  start` waits the same** for a session still alive just after its project's handover (under ten minutes old), and
  refuses as before if it stays. **`conduct` no longer takes a flag from its first letters:** `--wai`, `--dry` and the
  like are refused with exit 2 (`unrecognized arguments`); write each flag in full. New settings `RESTART_GONE_WAIT` and
  `RESTART_REOPEN_WAIT`. Exit codes unchanged.

- 12 December 2026 (late evening): **`conduct watch --problems`** says only what is wrong: unread mail, not-watching, the
  card (with `--card`, now also a job still running past its limit), context from `PROBLEM_CONTEXT` (80), and a question
  waiting more than `QUESTION_WAIT` minutes (60, kind `question-waiting`). New settings `PROBLEM_CONTEXT` and
  `QUESTION_WAIT`. Without the flag nothing changes.
- 12 December 2026 (evening): **new command `rename-lobster OLD NEW [--github] [--facts-to FILE] [--dry-run]`**
  ("rename-lobster"): renames a lone claw or a ganglion, its folder, mailbox, `SELF` and the lines of other projects that
  name it, and with `--github` its GitHub repository and origin. Read its dry run first; stop its session first.
- 12 December 2026 (afternoon): **`conduct watch` says mail waiting unread in a watched project's mailbox** (kind
  `unread`, over `MAIL_UNREAD_WARN` minutes, a new setting, default 10, at the normal pace; half at eager; never at
  relaxed), and **its stale-duty event is now kind `not-watching`**, worded `its session is alive but not watching mail
  (its duty is stale, last beat TIME)`. **`--card` takes short from the card's own `status --json`**; `CARD_SHORT` is
  used only with an older card, and a line of it left in the settings is named once as ignored: take it out.
- 12 December 2026 (late morning): **new verb `conduct restart <project> [--brief FILE] [--wait SECONDS] [--dry-run]`**
  ("conduct restart"): stop, wait for the handover, start the next with a brief to carry on, and wait for it to be
  opened. Exit 0 once a new session is in its folder, 5 when the handover does not come, 8 when no new session is opened
  in `RESTART_OPEN_WAIT` seconds (a new setting, default 900).
- 12 December 2026 (later still): **`conduct watch` says when a live session's context window reaches a level**: `its
  session "NAME" is at N% of its context window`, at `CONTEXT_WARN` (60) and each 10 more (70, 80, 90), once each. No new
  flag or setting; `--json` events of this kind carry `percent`.
- 12 December 2026 (later): **`conduct watch --card` says only the waits that are obstacles**: a short job behind a
  running long job that can be stopped, outside the long-jobs window (`card job N "NAME" (short) has waited M minutes
  behind job R (WHO), a long job that can be stopped and has not given way`), and the card stuck only for jobs not held
  for the window. New setting `CARD_SHORT` (minutes, default 30): keep it the same as `SHORT` in the server's card.conf.
- 12 December 2026: **new verb `conduct watch <project> … [--card] [--timeout SECONDS] [--json]`** ("conduct watch"):
  run as a background command, it returns (exit 0) the moment a named project's session waits for Squirrel or is idle
  on a question, mails bernstein, or has a stale duty while alive, or, with `--card`, a job of it waits too long or the
  card is stuck; exit 5 at the timeout. It reads only, and keeps what it said in `WATCH_STATE`. New settings:
  `WATCH_STATE`, `WATCH_EVERY`, `WATCH_CARD_EVERY`, `CARD_WAIT`. The `conduct` command file now also passes the clock.
  Nothing else changes.
- 10 December 2026 (night): **new `new-lobster --for-claw CLAW <name>`** ("A ganglion for a claw that exists"): makes
  a ganglion for a lone claw that exists and sets the claw's `SISTER` to it, as `set-conf` would, last; `--facts-to`
  for the notice the claw is owed. The `new-lobster` command file now passes the time in UTC, which names that kept
  copy. Nothing else changes.
- 10 December 2026 (evening): **new `new-lobster --github-only <name> [--dry-run]`, and `--github` on a making run**
  ("A project's GitHub repository"): creates the project's GitHub repository (private, or public as its rules and
  folders say), adds `origin`, pushes `main` once and checks it is level; nothing else on GitHub. It needs
  `GITHUB_TOKEN`, given by `secrets run github --need GITHUB_TOKEN -- …`, and the Mac's own `curl`. Without these
  flags `new-lobster` is unchanged.
- 10 December 2026 (later still): **new verb `conduct ring <project> … | --all [--dry-run]`, and `notice --ring`**
  ("conduct ring"): after a message is sent, ring each project's session so it reads it now, busy, idle or waiting for an
  answer, at any pace; never a Cowork one, or one of several in a folder; nothing is sent. Exit 6 when a ring fails.
  `stop`, `dormant`, `wake` and `dream` ring as before.
- 10 December 2026 (later): **podium shows the rented server's state and the card's queue, with no AWS key** ("The
  server line"): new `conduct status --json --server`, new settings `SERVER_TOOLS`, `SERVER_SETTINGS`, `SERVER_EVERY`
  (15) and `SERVER_IDLE_WARN` (60). Set the first two to use it; until then podium says "server: not set up". podium
  runs server-tools' `server-up --json` at most every 15 minutes and `server-card status --json` only while the server
  is up, and reads `aws-server`'s state file; nothing else of server-tools, and no AWS call.
- 10 December 2026: **podium and `conduct status --json` say when a project waits on the card or the server**
  ("waiting for card (job 241, since 09:12 UTC)", "waiting for server (since …)"), from the Mac's own process
  listing: new `server_waits` on each row and `server_waits_listing` at the top of the JSON; `conduct status
  --json` now runs `ps` once (the setting `PS`); the text form is unchanged. Nothing of server-tools is run. The
  server's state and the card's queue are not shown yet.
- 6 December 2026: **`conduct reset` resets a fresh duty whose session is gone**: no session alive in the
  project's folder (`claude agents --json`) and no mail watch for it running on the Mac (`ps`). No new flag:
  where it refused every fresh duty, it now looks, and resets only when both are so, saying the facts first.
  Otherwise it refuses (exit 3) as before, the reason added to the words. New setting `PS` (`/bin/ps`). Never for
  a Cowork project or a duty held by a Cowork session. A stale duty, and nobody on duty, are as before.
- 4 December 2026: **`conduct start` puts lobster-tools' compaction hook in every project on the Mac** ("The
  compaction hook"): a `SessionStart` entry running `session-check compacted`, from the template's
  `.claude/settings.json`, in every tools project and every ganglion and **feeler** with `SESSION=code`; the file
  as it was is kept in `_to_delete/before-compact-<stamp>/`. New lines in `start` and its dry run: "Would add the
  compaction hook to …", "Would bring the compaction hook in … up to date", "Would put the template's
  .claude/settings.json, with the compaction hook, in …", and, while the template has none, "The template's
  <half>/.claude/settings.json has no compaction hook: none would be added." (`none was added` in a real start),
  which every such start prints until the template has the hook. New refusals (exit 3), as for the guard; exit 4
  if the hook cannot be written. `conform` lists a missing or older hook. Never a Cowork project or the conductor.
- 29 November 2026 (later): **`conduct stop` ends a background session once it has handed over** ("Ending a background session").
  New: `--keep` (as before), a wait of up to 120 seconds when there is such a session and no `--wait`, exit 7 (it was not ended), and, for a project
  that has handed over already, "NAME has handed over already: no Stop was sent.". `stop` now reads `claude agents --json` for every
  project on the Mac it acts on, unless `--keep`. podium's Stop does the same.
- 29 November 2026 (later): **`conduct start --background` lets its session edit its git checkout directly**, with Claude Code's
  worktree isolation off for that session alone. `--isolation worktree`, or `BACKGROUND_ISOLATION=worktree`, leaves it on.
- 29 November 2026 (later): **`conduct start` refuses a live folder**: where `claude agents --json` shows a session alive in
  the project's folder, on duty or not, it is exit 3 and nothing is sent, opened or written, the dry run too, and --again does
  not pass it. A session that has handed over but is not archived counts: archive it, or stop it, first. Where the listing cannot
  be read it says so and goes on. Only a Claude Code session on the Mac is looked for. podium's Start button is told so.
- 29 November 2026 (later): **the doorbell's prompt and line are plainer**, since the first was declined as reading like a
  trick. The line is now "You have mail from bernstein, …"; a one-shot that makes no call is reported with the first
  line of what it said, where it was "the one-shot sent nothing". Nothing else changed.
- 29 November 2026: **`conduct stop`, `dormant`, `wake` and `dream` ring a session that is alive but not watching its
  mail** ("The doorbell"), where they refused a stale duty or left the message unread. New: `--no-ring` (as before), the
  lines "Rang …" and "Would ring …", and exit 6 (the message was sent, the ring was not made as it should be; or the
  listing could not be read). These verbs now read `claude agents --json` for a mailbox with nobody on duty too. podium
  passes `--no-ring`, and its log says so.
- 29 November 2026: **`conduct start --background`** starts a project's session with `claude --bg` in place of
  opening the app ("Starting a session in the background"). New: the flags `--background` and `--permission-mode`,
  the setting `BACKGROUND_MODE` (`auto`), and exit 6 (the Start was sent, `claude --bg` failed). A plain start is as it was.
- 28 November 2026: **`conduct start` puts lobster-tools' script guard in every tools project and every ganglion
  on the Mac** ("The script guard"): a `PreToolUse` hook for `Bash` from the template's `.claude/settings.json`,
  added beside every other hook, the file as it was kept in `_to_delete/before-guard-<stamp>/`. New lines in
  `start` and its dry run: "Would add the script guard to …", "Would bring the script guard in … up to date",
  "Would put the template's .claude/settings.json, with the script guard, in …", and, while the template has
  none, "The template's <half>/.claude/settings.json has no script guard: none would be added." (`none was
  added` in a real start). New refusals (exit 3): a settings file that is not one the guard can be put in, a
  folder, a link, or unreadable. `conform` lists a missing or older guard. Never a feeler, a Cowork ganglion or
  the conductor.
- 27 November 2026: **a feeler may run on the Mac as a Claude Code session**: `SESSION=code` in its
  `lobster.conf` ("A feeler on the Mac"). New: `new-lobster --feeler --session code <name>` (refused until
  now); `set-conf <feeler> SESSION=code` and `SESSION=cowork` (refused until now); `conduct start` for such a
  feeler opens `claude://code/new` in its folder and puts the hook from the template's
  `feeler/.claude/settings.json` in place, exit 4 if the template has none. Changed: a new Cowork feeler's
  `lobster.conf` says `SESSION=cowork` where it said `SESSION=` (both mean the same); the refusal of a
  `SESSION` on a tools project or a conductor now reads "only a non-code project or a feeler says which kind
  of session it runs in (a tools project and a conductor run in Claude Code)"; `new-lobster
  --check-template` renders 34 ways, not 31 (`feeler,mac`, `feeler,mac,claw`, `feeler,mac,claws`), and
  reports a fault in each of those three until the template has `feeler/.claude/settings.json`. Nothing
  changes for a feeler with no `SESSION` line.
- 19 November 2026, later still: **podium says what each live session is doing.** For a project on the
  Mac the line now says "working" or "idle 25 min" (marked "long idle" at or past an hour: the new setting
  `IDLE_WARN`, in minutes), "since 07:36 UTC", the session's name when it is not the one a Start gives,
  "2 sessions: …" when more than one is alive in the folder, and "in use: …" when the model or effort the
  session is really running on differs from what the project asks for, marked "lower than asked" when it
  is the lower. Where the duty and the listing disagree, the badge says so ("alive, not watching mail",
  "ended without a handover", "alive after its handover: not archived", "alive, not on duty", "a watch with
  no session"), with what to do on hover. Start, Wake and the "all" buttons say in their dialogs what the
  real state means for them, and a button's note now comes first in its dialog. A Claude Cowork project's
  line has not changed. `conduct status --json` has one more key for each mailbox, `runs_in` (`code`,
  `cowork` or `null`). **After a Start that worked, podium checks where the new session opened**, and says
  on the project's line and under "Activity": "Started, in the right folder: …"; or, in a border, that a
  new session is alive in a folder that is no project's and none in the project's, with what to do; or,
  after ten minutes, "No session has appeared: was the first line sent?". It remembers the Starts only
  while it runs. Restart podium to see all of this.
- 19 November 2026, later: **`conduct status --json` says what each live session is running on, and which
  sessions are in no project's folder.** `live` has four more keys: `id` (the session's id, its
  transcript's name), and `model`, `effort` and `last_reply` from the newest reply in that transcript
  (`null` when it cannot be read). At the top level, `live_elsewhere` lists the sessions alive in a folder
  that is no listed mailbox's (`null` when the listing could not be read). The text form has not changed.
- 19 November 2026: **`conduct status` says whether a session is alive.** It now runs `claude agents
  --json` once (read only, no model) and, for each project whose session is a Claude Code session on the
  Mac, adds one field after the pace: `alive ("NAME", idle)`, `no session alive`, or the sentence where
  the duty and the listing disagree (`alive, not watching mail`; `no session alive: it ended without a
  handover`; `alive after its handover: not archived`; `alive, not on duty`; `no session alive, though
  its duty is fresh: a watch has outlived its session`). `--json` has two new keys for each mailbox,
  `live` and `live_note`, and `live_listing` at the top level. A Claude Cowork project's line has not
  changed. One new setting, optional: `CLAUDE`, the command's path (`claude`, as `PATH` finds it). If the
  listing cannot be read, every line is as it was and one line on standard error says why; the exit
  code is still 0. **Anything that reads the text form by its columns should know a field was added.**
  **`stop`, `dormant` and `reset` use the same fact in their words, and do nothing differently.** Of a
  stale duty of a project on the Mac, `stop NAME` and `dormant NAME` now say "NAME's duty is stale (last
  beat …) and a session is alive in its folder ("…", idle): it is not watching mail, so a Stop would wait
  … none was sent", or "… and no session is alive in its folder: it ended without a handover, and no Stop
  was sent. conduct reset NAME clears it.", where they said "Nobody is on duty for NAME: nothing to
  stop."; with `--all` they say it for each stale duty passed over, after what was sent, where they said
  nothing. `reset` of a stale duty says the fact first, in its dry run too, and still resets. These
  three run `claude agents --json` only when they have such a duty to speak of; with the listing unread,
  or for a Cowork project, their words are exactly as before. `wake`, `dream` and `finish` have not
  changed. **podium** shows the fact on each line: restart it to see it.
- 16 November 2026, late: **podium shows each tools project once.** A tools project that two or more
  non-code projects use, and any further claw, is no longer drawn on each of their cards: it has one line,
  with its buttons, in a section "Claws" (which takes the place of "Lone claws"), saying who uses it, and
  each card names it by a label that leads there. A card keeps in full only its home claw that no other
  project names. `conduct status`, in words and in `--json`, has not changed; restart podium to see it.
- 16 November 2026, later still: **a Wake wakes a dormant session on the Mac.** `conduct dormant` (and a
  dream that ends dormant) now tells a Claude Code session on the Mac to keep one quiet watch for
  bernstein's mail, and no longer sets its pace to `relaxed`; `conduct wake` and `conduct stop` then reach
  it within moments, and `wake` leaves its pace alone unless it is `relaxed`. A Claude Cowork session is
  as before. New words on standard output: `dormant` says "…, a session on the Mac: it keeps a quiet watch
  for bernstein's mail, and its pace is left as it is."; `wake` says "Sent the Wake message to X; its pace
  was left at normal." and, for a session that is not watching, adds "It is not watching mail …"; `stop`
  says "X reports itself dormant and its duty is stale …" where it said "Nobody is on duty for X" of such
  a session; `reset` has a new sentence for a dormant session on the Mac. No new flag and no exit code
  changed. `podium`'s Wake button says when a Wake will wait. A session already dormant wakes the old way,
  once.
- 16 November 2026, later: `podium` draws the context figure as a bar that fills, with the bare
  percentage beside it ("14%"); "of context", the window's size, the tokens and the time are in the hover.
  At or over the warning level the bar is red. Nothing changes in `conduct status --json`.
- 16 November 2026: `conduct status --json` gives each mailbox a new key, `context`, beside `session`:
  how full the session's context window is (`tokens`, `window`, `percent`, `as_of`, `warn`), or `null`.
  `podium` shows it on each line that has a session ("14% of context (of 1,000,000)"), marked at or over
  60%. Three new settings, all optional: `CONTEXT_WINDOW` (1000000), `CONTEXT_WARN` (60) and
  `APP_TRANSCRIPTS` (`~/.claude/projects`). A `CONTEXT_WINDOW` or `CONTEXT_WARN` that is not a whole
  number in range stops every command with exit 2, naming the line. The text form of `conduct status`
  is unchanged.
- 15 November 2026: `podium` has no preview any more. A button opens its dialog as before, and the
  dialog's one button, **Send**, runs the `conduct` command for real at once; Dormant and Wake show the
  dialog with nothing to choose. After a Start that worked the dialog closes by itself; every other run,
  and a Start that failed, still shows what `conduct` printed. For a dry run use `conduct ... --dry-run`
  in Terminal. For a program that talked to podium: `POST /preview` is gone (404) and `POST /run` takes
  `{"t": token, "action": {…}}` in place of a ticket.
- 15 November 2026: a non-code project may run as a Claude Code session on the Mac: `SESSION=code` in its
  `lobster.conf` ("A ganglion on the Mac: SESSION=code" above). New: `set-conf <project> SESSION=code`
  (and `SESSION=cowork` to switch back), `new-lobster <name> --session code`, and for such a project
  `conduct start` opens Claude Code in its folder and puts the mail hook in `.claude/settings.json` when
  it is missing, keeping any file it replaces in `_to_delete/before-hook-<stamp>/`. A project with no
  `SESSION` line is treated exactly as before. Changed for everyone: `new-lobster --check-template` now
  renders 31 ways, not 23 (eight named with `mac`), and reports a fault in each of those eight until the
  template's `common/lobster.conf` has the line `SESSION={{SESSION}}`; and `set-conf`'s message for a
  setting it does not know now lists six settings.
- 15 November 2026: new form `new-lobster --check-template [--template DIR] [--show WAY FILE]` renders
  the template all 23 ways the commands can (each kind of project, public or private, tickets or none,
  further claws or none), lists each fault with its file, and writes nothing. Exit 0 only if every way
  renders clean, 4 otherwise. `--show WAY FILE` prints one rendered file. It is the check to run after a
  change to the template, in place of several dry runs. Every other form of `new-lobster` is as it was.
- 15 November 2026: new command `manifest save FILE PROJECT...` and `manifest compare FILE [--expect-only
  PATTERN]...`: a record of every file of some projects (size and SHA-256), and afterwards exactly what
  was changed, moved, added or gone, with a plain yes or no when you say which paths may differ. It
  reads the projects and writes only FILE, never over an existing file. Exit codes: 0 no difference or
  only expected ones, 1 other differences, 2 bad arguments, 3 a project not found, 4 a file not readable.
- 15 November 2026: new verb `conduct waiting [--json]` shows what is waiting across every project:
  commits not pushed, files not committed (in a public tools project, in the checkout and in the folder
  around it), bernstein's messages to each project not yet dealt with, and each project's messages to
  bernstein not yet closed; then the other git repositories in the project folders, a line of totals,
  and how many have nothing waiting. It reads only: it never fetches, so "not pushed" is as last
  fetched. It exits 0 whenever it could make its report, whatever is waiting, and 4 if `git` or
  `lobster-mail` failed. Nothing else changes: `conduct status` is as it was.
- 14 November 2026: new command `notice [--dry-run] --subject TEXT --body FILE [--facts FILE] [--keep DIR]
  PROJECT ...` sends one notice to several projects as `bernstein`, each with its own facts filled in,
  checks everything before sending anything, and passes over a project that already has the notice
  unread. And `drop-backlog`, `set-conf` and `conduct start` take a new flag, `--facts-to FILE`, which
  writes what they did as the facts file `notice --facts` reads. Without the flag they behave as before.
- 14 November 2026: new form `conform --all [--json]` checks every lobster project the settings can
  find in one run, each once, and counts apart the gaps a `conduct start` mends by itself ("a start
  mends:") from those nothing mends ("missing:"). Its exit code is 0 unless something is of the second
  kind or a project could not be checked. `conform` with a project named prints and exits as before.
- 14 November 2026: **a conductor is a kind of project.** The project whose session runs these commands
  can say `KIND=conductor` and `SISTER=<its claw>` in a `lobster.conf` of its own, and its claw
  `SISTER=<the conductor>`: `conduct status` and `podium` then show the two as a pair, `conform <conductor>
  <claw>` checks both, and the claw's global files are rendered for a conductor, which needs a new
  section in the template, `common/sections/served-conductor.md`. `conduct start`, `finish`, `dormant`,
  `wake` and `dream` refuse a conductor, `--all` passes it over, and `set-conf` and `drop-backlog` refuse
  it. `conduct status --json`: a row's `kind` may now be `conductor`. An unknown `KIND` is now refused
  with "it must be code, non-code, feeler or conductor". Nothing changes for other projects.
- 14 November 2026: new command `set-conf [--dry-run] PROJECT KEY=VALUE` sets one of `SISTER`, `CLAWS`,
  `FOLDERS`, `MODEL` or `EFFORT` in a project's `lobster.conf`, keeping the file as it was in the
  project's `_to_delete/`. It refuses while anyone is on duty for the project, and any value with which
  `conduct start` would refuse the project. Run it with `--dry-run` first. Exit codes 0, 2, 3, 4 as
  `drop-backlog`'s.
- 14 November 2026: this repository is now named `bernstein-tools` (it was `bernstein`). An existing
  clone needs its address changed once: `git remote set-url origin
  https://github.com/douglassquirrel/bernstein-tools.git`.
- 14 November 2026: a non-code project or a feeler can name further folders for its session in its
  `lobster.conf`, `FOLDERS=~/models/kokoro` (colons between several); `conduct start` connects them and
  `conform` checks they are there.
- 14 November 2026: **Backlog is optional.** `new-lobster` no longer sets it up unless you add
  `--backlog`; `conform` no longer asks for a `backlog/` folder; a template can choose a section by
  `{{BACKLOG}}` (`yes` or `no`); and the new command `drop-backlog` moves an unused `backlog/` out of an
  existing project into its `_to_delete/`. A project that holds tickets is never touched.
- 14 November 2026: new verb `conduct reset <project> [--handover FILE] [--dry-run]`, for a session that
  ended without handing over: it closes the messages `conduct` had sent it, gives up its duty and leaves a
  note for the next session. Run it with `--dry-run` first.
- 14 November 2026: a project's global files now give the ticket prefix its own Backlog uses
  (`task_prefix` in `backlog/config.yml`) where that differs from the first two letters of its name. A
  project set up before the template with a prefix of its own gets its shared rules corrected at its
  next `conduct start`; until then `conform` lists the file as behind.
- 14 November 2026: `conduct start` now refuses (exit 3) while a Start it sent to the same project less
  than ten minutes ago still waits unread, so pressing Start twice no longer sends two. To send another
  anyway, add `--again`.
- 13 November 2026: `new-lobster --public` (with or without `--claw`) now also starts a local history, with
  no remote, in the new tools project's outer folder. A private tools project is made as before.
- 13 November 2026: new command `local-history`: a git repository with no remote for the folder around a
  public checkout, where the rules, plan and diary live. It changes no file and never pushes.
- 18 October 2026: first versions of `new-lobster` and `conduct`.
- 18 October 2026: `conduct start` now refuses, sending and opening nothing, a project that lacks
  `START-HERE.txt`, a readable `lobster.conf`, a known KIND, MODEL or EFFORT, or (non-code) its
  sister tools project, instead of starting it or failing with a traceback.
- 18 October 2026: `conduct` also finds a project, and a non-code project's sister, one subfolder down
  (`~/projects/code/videos/video-tools`), so related projects can be kept together.
- 18 October 2026: `conduct` treats `lobster-mail`'s exit 7 (delivered, no sent copy) as sent, and never
  sends the message again.
- 18 October 2026: `new-lobster --render-into` renders the template for an existing pair into a new folder,
  for bringing it into line by hand.
- 18 October 2026: `conform <non-code> <tools>` lists what an existing pair lacks against the template.
- 1 November 2026: `conduct dormant` and `conduct wake`: a session sleeps without a handover (no mail
  checks, pace `relaxed`) and is woken by Squirrel speaking to it, or by `wake`.
- 1 November 2026: ganglia and claws. `lobster.conf` may name further claws (`CLAWS=a b`); a tools
  project with an empty `SISTER` is a lone claw. `new-lobster --claw <name>` makes one; `--render-into`
  takes `--claw` and `--claws`; `conduct start` connects every claw and its `<claw>-secrets` folder
  and finds a claw whose name does not end `-tools`; `conform <claw>` checks one alone, and a pair's
  check lists a claw that is missing.
- 1 November 2026: `conform` also lists a start hook without this mail root's `--root`, and an Inbox or
  Mail section whose wording is not the template's. A pair that was in line may now show new gaps.
- 8 November 2026: `conduct dream` asks a session to write proposals in its `dreams/` for a while, then go
  dormant (or hand over with `--then stop`). `conform` also checks the wording of the template's new
  "Dreams" section, and the template's Mail section now says a request from bernstein for a tool waits
  for Squirrel's OK, so a pair that was in line will show these as gaps.
- 8 November 2026: a dormant session, after `conduct dormant` or a dream, asks Squirrel nothing (no question,
  offer or reminder) until he next speaks to it.
- 10 November 2026: `conduct status [--json]` shows what every mailbox's session is doing. It reads only.
  The state `dormant` and the reported status need a `lobster-tools` that has `lobster-mail status`.
- 10 November 2026: `podium` shows the same on a page in your browser, served on this machine only while
  its command runs. A new setting, `PODIUM_PORT` (8417 unless set).
- 10 November 2026: `podium` has buttons for `conduct`'s verbs. Each shows a preview (the dry run) before
  anything is sent. Every run is added to a log, `~/.bernstein/podium.log` unless the new setting
  `PODIUM_LOG` says otherwise.
- 10 November 2026: podium's dialog shows what it is waiting for, and for how long, while `conduct` runs.
- 11 November 2026: `conduct status --json` gives each project a `session` link to its newest Claude Code
  session in the desktop app, and podium shows it as "Open". A new setting, `APP_SESSIONS`, says where the
  app keeps its sessions.
- 11 November 2026: podium names the session on duty "Claude Code" or "Claude Cowork", where it showed the
  mail names `mac` and `device`. `conduct status` still prints the mail names.
- 11 November 2026: the Stop message, and a dream that ends in a handover, now tell the session to archive
  itself as its last act, so finished sessions leave your list.
- 11 November 2026: the `session` link and podium's "Open" now cover a non-code project's Claude session
  too. `session` gains `app` (`code` or `cowork`), and there is a new setting, `APP_COWORK_SESSIONS`.
- 10 November 2026: podium's page is restyled (a cream page, white cards, an orange accent, a serif face) and
  made more compact: a line no longer says "nobody on duty", "pace normal", "0 new" or "0 open".
- 10 November 2026: the Dormant and Dream messages now tell a session to report `dormant` or `dreaming`
  with `lobster-mail status` and to clear it on waking; the Wake message tells it to clear it; the Start
  message tells a new session to clear a status an earlier one left. A session made dormant before this
  date shows as `quiet` once its duty is stale.
- 13 November 2026: `conduct start` names each session: the project and the day by default, or
  `--name TEXT`. The Start message now asks the session to title itself, and the first line you
  send begins with the name. podium's Start dialog has a "name" field.
- 13 November 2026: a template can name **global files** (`common/global-files`), which it owns in
  every project's folder. `conform` lists one that is missing or behind, and `conduct start` brings
  those that are behind up to date before it opens the session, keeping the old copies in the
  project's `_to_delete/`. A project without them all is not touched.
- 13 November 2026: **feelers**: `new-lobster --feeler <name>` makes a light project for one-off work
  (no tools project, Backlog or inbox; mail at the relaxed pace), `conduct` starts it like any
  project, and `conduct finish <feeler>` asks it to write up and hand over. A project's
  `lobster.conf` may now say `KIND=feeler`.
- 13 November 2026, later: the first line of a new session now begins "Session title: <name>.", and
  only a Claude Code session is asked to rename itself: a Claude Cowork session cannot (its first
  start under the new naming was titled "Literary agent folder setup" by the app).
