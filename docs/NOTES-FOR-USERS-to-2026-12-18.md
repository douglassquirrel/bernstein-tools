# Notes for users before 19 December 2026

The dated notes of bernstein's `README.md`, "Notes for users", from before 19 December 2026, moved here whole and unchanged (newest first, as they were). Newer notes are in the README.

- 18 December 2026: **the doorbell's login** (Request 89, open question 138, "A with expiry warning"): `conduct ring --check` says whether
  `claude` is signed in and when its login ends (exit 6 if not); a `claude auth status` that exits 0 but says `loggedIn` false now stops a
  ring as a failed one does; a login ending within the new setting `LOGIN_WARN` days (3) is said once in any run that rings. No token
  is read, kept or asked for; the choice of `claude setup-token` was not taken (see PLAN.md, open question 138). `bernstein.conf.example`
  names `LOGIN_WARN`.
- 17 December 2026 (evening): **`conduct usage` and podium's strip gain a credits section** (Request 88): from the readings' `--spent`
  and `--credits` or `--cap` (GBP or USD), the credits left, the spend an hour, the spend per API-priced dollar, an estimate of now and
  when the credits would run out; the strip puts it first at 100% weekly. No new flag or setting; `--json` gains `credits` and
  `credits_why`. The lines `conduct usage` printed before are unchanged, and the credits lines come after them. Restart podium to get it.
- 17 December 2026: **new verb `conduct usage` and `conduct usage record`, and a usage strip on podium** (Request 87): `conduct usage
  record --weekly N --resets TIME [--fable N] [--spent X] [--cap X] [--credits X] [--currency GBP] [--source TEXT] [--dry-run]` appends
  a reading of the weekly allowance (from the app's usage tool, handed over by a session) to `USAGE_READINGS`; `conduct usage [--json]`
  says the dollars an hour, dollars per allowance point, the budget line, an estimate of now and when the allowance would run out
  (see "conduct usage" above). Reads and writes nothing else; run `record --dry-run` first. New settings `USAGE_READINGS`,
  `USAGE_STALE`, `USD_PER_GBP`, `USAGE_CACHE`. podium asks `conduct usage --json` at most every `USAGE_CACHE` minutes for its strip; it
  never records a reading. `conduct tokens` is unchanged.
- 16 December 2026: **new command `promote-lobster [--public] [--facts-to FILE] [--dry-run] FEELER NEW-NAME`** (Request 81): turns a
  feeler on the Mac into a ganglion with a sister claw NEW-NAME-tools, in place (see "promote-lobster" above). Run its dry run first
  and then `conduct start NEW-NAME --dry-run`. **Two things differ from the request:** there is no `--github` (use `new-lobster
  --github-only NEW-NAME` afterwards), and the ganglion's global files and hooks are left to its next `conduct start`, which now adds
  and brings them up to date (Request 84). **`rename-lobster` now also moves Claude Code's history for the renamed folder**, as
  `promote-lobster` does (a session there keeps its memory and can be resumed). `promote-lobster` refuses a shortened flag;
  `rename-lobster` does not yet.

- 16 December 2026: **`conform` notes what a session loads at its start** (Request 83): flags a project whose `CLAUDE.md` is over
  the new setting `CLAUDE_MD_WARN` (default 40000 bytes) or whose auto-memory is over `MEMORY_WARN` (default 20000), and with the new
  `--sizes` gives each project's bytes (CLAUDE.md, `LOBSTER-RULES.md` and `START-HERE.txt`, the memory folder, the total) and, with
  `--all`, a table largest first. **The flags are always shown and are not gaps (the exit code is unchanged); the figures and
  the table are behind `--sizes`**, so that what you already read from `conform` is as it was: say if you want them always.
  The memory folder is found by the folder's path with every character that is not a letter or a digit as a dash, under
  `APP_TRANSCRIPTS`: check one against `ls ~/.claude/projects`.

- 16 December 2026: **`conduct start` adds a global file a project lacks** (Request 84), so the template can gain a new
  global file. Before, a project that lacked any of the template's global files was left exactly as it was ("does not keep
  the template's global files apart yet"); now every project is given the files it lacks (the folder too, for `inbox/`),
  has the ones that are behind replaced as before, and has any file it must not write over left and said: a file of the
  project's own that does not name the template where the template's render does ("lobster-project template" in its
  first five lines), or something that is not a file in the way. Where the render does not name the template (a small
  invented one) a differing file is replaced, as always. The dry run says "Would add in …" and "Would leave as it is
  in …"; the Start message names the files added and left; `--facts-to` has an empty KEPT when only files were added and
  a new fact ADDED. **`conform`** now counts a missing global file among the gaps a start mends (`a start mends:` in
  `--all`, `missing:` as ever in the pair's own listing), so `conform --all` exits 0 for projects whose only gaps are those.
  A project that lacks a global file is now given it at its next start: run `conduct start --dry-run` first.

- 16 December 2026: **the context figure comes from lobster-tools' `session-check context`** (the new setting
  `SESSION_CHECK`, default `~/projects/code/lobster-tools-code/lobster-tools/session-check`), run for each live session
  by `conduct status --json` (and so podium) and by `conduct watch`, as a program with each argument apart. **A session
  started in the background now has a `context`** (it was `null`), and podium draws its bar. The figure's shape and its
  figures are as before. Where `session-check` cannot be run, `context` is `null` for every session and one line on
  standard error says why. The text form of `conduct status` runs nothing for it. `conduct status --json` now starts one
  short program for each live session (about 0.05 to 0.1 seconds each).

- 18 December 2026 (Request 90): **template budget.** `new-lobster --check-template` reads the template's optional `common/budget`
  (`[WAY] FILE MAX_BYTES`) and shows each budgeted file's size, the always-read total and `over budget` ("The size budget" above).
  **New exit code: 6**, when a file is over its budget and nothing else is wrong (a fault is still 4). **Changed for everyone:** the
  report has one more header line, `Budget: none (the template has no common/budget)`, until the template gets the file. `conform`
  flags a global file over the cap as a `large:` note (no change to its exit code). **Token budgets** ("Token budgets" above): new
  settings `STARTUP_BUDGET` and `REQUEST_BUDGET`; `conduct status`, `conduct waiting`, podium and `conduct watch` show and mark a
  session's start-up size, latest request and tokens read. **Changed for everyone:** the text form of `conduct status` now runs
  `session-check context --measures` once for each live session (it ran nothing before); `conduct waiting` now runs `claude agents
  --json` and `session-check` too, and its `--json` has a new top-level `over_budget`; `conduct` passes `--measures` to
  `session-check`, which needs lobster-tools from 18 December 2026 (`351df07`) or later.



