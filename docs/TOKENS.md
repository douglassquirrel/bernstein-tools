# conduct tokens, conduct startup and conduct growth

These are the sections on `conduct tokens`, `conduct startup` and `conduct growth` of the `README.md`, moved here whole and unchanged on 26 December 2026. Sections they name that are not here are in the README, as are the settings and the notes for users.

### conduct tokens: a project's token use and estimated cost over a period

`conduct tokens PROJECT [PROJECT ...] | --all [--from TIME] [--to TIME] [--by-session | --session ID] [--json]` adds up what the replies of a project's
Claude Code sessions used over a period, from their transcripts in `APP_TRANSCRIPTS`, by kind of token, with an estimate in
dollars. It reads only: the transcripts, the prices file and, for `--all`, the duty listing. It writes and sends nothing,
so it has no dry run. Whoever asks works out the period (when a piece of work began, say); the command does not.

- **The period** is from `--from` up to, not including, `--to`: each a time in UTC, `YYYY-MM-DDTHH:MMZ` (seconds allowed)
  or `YYYY-MM-DD` (midnight). No `--from`: from the first reply; no `--to`: up to now.
- **Which transcripts:** every session started in the project's folder or a folder inside it (its checkout, say),
  restarts and background sessions included, and their helper agents (`<session>/subagents/`), **those of a workflow
  too** (`<session>/subagents/workflows/<workflow>/`, at any depth). A session is matched by the working folder its
  transcript records, so `soups` never takes `soups-tools`' sessions.
- **Each reply is counted once:** Claude Code writes a reply as one line for each of its parts, each repeating its figures,
  and a resumed session may copy earlier replies; so a reply is counted by its message id, across all the project's
  transcripts.
- **What it says:** a first line with the period and the prices; then for each project `PROJECT: N replies in N sessions
  and N helper agents; input N, cache read N, cache write 5m N, 1h N, output N; about $N; earliest reply TIME` (the
  earliest reply found at all, so a period that reaches back past what Claude Code has kept shows); `all: …` for several.
  `--json` gives the same figures, and per model.
- **Workflows, counted in and said apart:** a session that runs a workflow (the app's Workflow tool) has helper agents
  whose replies are counted with it, in every figure above. A project that ran any gets a second line, `PROJECT: of which
  workflows: N helper agents in N workflows, N replies; input N, cache read N, cache write 5m N, 1h N, output N; about
  $N`, and so does `all:`. In `--json` each project and `total` have `workflows`: `runs` (how many workflows), `helpers`,
  `replies`, `tokens`, `dollars`, `unpriced`, and for a project `by_model`; all zero where it ran none.

      $ ./conduct tokens demo-tools --from 2026-12-22T09:00Z
      demo-tools: 6 replies in 2 sessions and 3 helper agents; input 2,300,000, cache read 2,000,000, cache write 5m 200,000, 1h 100,000, output 136,000; about $14.23; earliest reply 2026-12-22T08:00Z
      demo-tools: of which workflows: 2 helper agents in 1 workflow, 2 replies; input 500,000, cache read 0, cache write 5m 0, 1h 0, output 30,000; about $1.45
- **Dollars, estimated:** from the file `TOKEN_PRICES` names (default `~/.bernstein/token-prices.conf`): a line
  `DATE=YYYY-MM-DD` (when the prices were read) and one line a model, in dollars per million tokens:

      DATE=2026-12-13
      claude-opus-5-5 input=5 output=25 cache_read=0.5 cache_write_5m=6.25 cache_write_1h=10

  (example figures only). A model with no line is named and left out of the dollars, never guessed. No file: tokens
  only, and the first line says so. What a plan is billed is not this estimate.
- **Each session and each helper agent apart: `--by-session`** (with any projects, or `--all`). Under a project's own
  lines, which stay as they are, one line for each session with a reply in the period, in the order of the first, and under it
  one for each helper agent it started: the id, what the helper was asked, the replies, the first and the last of them, the
  models, the tokens by kind and the dollars.
  - **A session's line leaves its helpers out,** so all the lines together add up to the project's. A session whose helpers alone
    replied in the period says "no replies of its own in the period".
  - **What a helper was asked** is the short description its session gave it when it started it, which Claude Code keeps beside
    the helper's transcript (a workflow's helpers have one too), on one line of at most 200 characters. Nothing else of what
    was said to it or by it is read into the output. Where there is none: "no description recorded".
  - **A session the period cuts in two** has only the replies inside counted, and its line ends "began before the period",
    "went on after the period", or "began before the period and went on after it".
  - **A reply that a resumed session copied** from an earlier one is counted once, under the session whose transcript began
    first. The project's own line does not go by that rule, so where replies were copied its number of sessions may differ
    from the number listed; the replies, tokens and dollars never do.
- **One session alone: `--session ID`** (one project; it lists as `--by-session` does): the id is the transcript's, as
  `--by-session` prints it, or its first 8 characters or more. The project's line too is then of that session and its helpers,
  and says so. An id that names no session, or a beginning that two share, is exit 3 and nothing is listed.

      $ ./conduct tokens demo-tools --from 2026-12-22T09:00Z --by-session
      Tokens from 2026-12-22T09:00Z up to now (2026-12-24T10:22:02Z); dollars estimated at the prices of 2026-12-01 in /Users/you/.bernstein/token-prices.conf:
      demo-tools: 5 replies in 2 sessions and 2 helper agents; input 1,050,000, cache read 2,200,000, cache write 5m 0, 1h 0, output 108,000; about $6.05; earliest reply 2026-12-22T08:55Z
      demo-tools: of which workflows: 1 helper agent in 1 workflow, 1 reply; input 200,000, cache read 0, cache write 5m 0, 1h 0, output 10,000; about $0.25
        session 1f0c2a54-0000-4000-8000-000000000001: 2 replies from 2026-12-22T09:05Z to 2026-12-22T09:40Z by claude-opus-5-5; input 500,000, cache read 2,100,000, cache write 5m 0, 1h 0, output 50,000; about $4.80; began before the period
          helper agent-a1, "Draw the storyboard": 1 reply at 2026-12-22T09:12Z by claude-haiku-5-5; input 300,000, cache read 0, cache write 5m 0, 1h 0, output 40,000; about $0.50
          helper agent-b2 of workflow wf_check, "check:captions": 1 reply at 2026-12-22T09:20Z by claude-haiku-5-5; input 200,000, cache read 0, cache write 5m 0, 1h 0, output 10,000; about $0.25
        session 9b7d4e10-0000-4000-8000-000000000002: 1 reply at 2026-12-22T10:10Z by claude-opus-5-5; input 50,000, cache read 100,000, cache write 5m 0, 1h 0, output 8,000; about $0.50
- **In `--json`, with either flag,** each project also has `by_session`, a list. Each entry has `session` (the id), `replies`,
  `tokens`, `dollars`, `unpriced` and `by_model` (as the project has them, the helpers left out), `first` and `last`,
  `began_before` and `went_on_after` (true or false), `helpers` (how many) and `by_helper`, a list whose entries have
  `helper` (the id), `asked` (or null), `workflow` (its name, or null) and the same figures. With `--session` the project has
  `session`, the whole id, too. Without the flags neither key is there.
- **Said, not hidden:** a project that runs in Claude Cowork (its files hold no token figures), one with no transcripts,
  a mailbox with no project (`--all`), and lines that could not be read or replies not the shape expected (not added in).
- **Transcripts that may not be read** (since 30 December 2026), changed since `--from`, have a line of their own under the project's: "soups-tools: 2 transcripts that
  cannot be read were not counted, so its figures may be too low: PATH and 1 more." In `--json` each project and `total` have `unread_transcripts`, their paths (an empty
  list where there are none). Whose such a file is cannot be told, so one may be named for two projects whose names begin alike; the total has it once. All else is as it was,
  the exit code too.

Exit 0; 2 for a bad argument (`--session` with `--all`, with several projects or with fewer than 8 characters among them)
or a prices file that cannot be read or is wrong (the line is named); 3 for an unknown project, or with `--session` an id
that names no session or two, or a project with nothing to count; 4 when `APP_TRANSCRIPTS` cannot be read.

### conduct startup: how big a session was when its start-up was over, and what it read

`conduct startup [PROJECT ...] [--json]` gives, for the newest session of each project or conductor named, or with no name of each with a session at
work, two sizes in tokens (input, cache creation and cache read), from the main conversation of its transcript in `APP_TRANSCRIPTS`:

- **the fixed load:** the session's first request, before it has read anything of its work: what the app, its tools, `CLAUDE.md` with what it names, and
  the start hook put there.
- **the start-up:** the request with which it answered its Start (the first that `lobster-mail reply` says is its `Re: Start: PROJECT`), wherever its turn
  ends, or the one that closed the Start where no answer is seen; for a session with no Start, the first request that ended its turn. The line says which. The end of the first turn would not do for the others: a session told to
  carry on ends that hundreds of requests into its work. `conduct status`, `waiting`, `watch` and podium go by the same figure (see "Token budgets").

```
$ conduct startup
Start-ups, in tokens, of each project's newest session (at 2026-12-25T17:58Z):
demo-tools: fixed load 81,000; start-up 112,500, at request 3, which answered its Start; session 1a2b3c4d, began 2026-12-25T17:58Z
  the start hook gave it 200 of its 23,165 bytes; the app kept the rest back (in the fixed load)
  read on the way, 58,500 bytes, largest first (the size of 1 is not recorded):
    31,000  file: PLAN.md, lines 1 to 260 of 1,040
    18,400  command: Read where things stand
     9,100  command: Read the opening routine
         ?  tool: ToolSearch
pie-tools: fixed load 81,000; start-up not known: it has not answered its Start yet; session 2a2b3c4d, began 2026-12-25T17:58Z
  the start hook gave it 200 of its 23,093 bytes; the app kept the rest back (in the fixed load)
```

**What was read on the way** is what the session was given between its first request and that one, in bytes, as it was given it: files (with the lines,
where it was a part), commands by the description the session gave them, other tools by name, messages by nothing but their size. The text names the ten
largest and adds up the rest. A file read by a command (`cat`, `sed`) can only be told by the command. The transcript has no size for a picture or for the
tools a search loads (`?`), and what the app adds by itself (lists of tools, servers' instructions) is not in the list.

**Which session:** the newest alive in the project's folder; for a project named, with none alive, the one that began last. Runs that the app's scheduled
tasks started are passed over. **No figure, and why, never another in its place:** a Start not yet answered; a first turn not yet ended; a project in
Claude Cowork; a folder with no transcripts; `NOT SEEN: ...` for a transcript that is not there or cannot be read. After a compaction on the way the
start-up is the size after it, and a line says so. No more than the first 16 MB of a transcript are read (the longest of 911 real start-ups took 6.5): where the
start-up is not over by then, that is said and there is no figure.

`--json`: `now` and `projects`, each with `project`, `folder`, `session` (the whole id), `alive` (null where not known), `note` (why there is nothing more, or null) and, with no
note, `began`, `fixed_load`, `startup`, `request` (its number), `rule` (`answered`, `closed` or `first turn`), `why` (null, or why there is no start-up), `over_at` (when it was over), `compacted`, `hook`
(`bytes` given, `whole_bytes` printed; or null), `read_bytes` and `read`: all of it, each `kind` (`file`, `command`, `tool`, `message`, `hook`), `what`, `bytes` (or null),
`lines` (`from`, `to`, `of`, or null) and `command` (its first line, up to 200 characters, or null). `what` and `command` are the
session's own words and may be private: do not keep this output in a repository, mail it whole or show `command` on a page.

It only reads, and sends nothing. Exit 0, also where a session cannot be seen; 2 for a bad argument; 3 for an unknown project; 4 when `APP_TRANSCRIPTS` cannot
be read or, with no name, the listing of live sessions cannot.

### conduct growth: how fast a session's conversation grows

`conduct growth [PROJECT ...] [--json]` gives, for the newest session of each project or conductor named, or with no name of each with a session at work, how many
tokens its conversation gained for each of its last 50 replies (the setting `GROWTH_STRETCH`, 10 to 1000), the fastest first, and what it read in them. A
conversation is read again at every reply, so one that swells fast makes every later reply dearer.

```
$ conduct growth
Growth over the last 50 replies of each project's newest session, in tokens a reply, fastest first (at 2026-12-25T23:46Z):
pie-tools: 6,600 a reply, OVER the 6,000 of GROWTH_BUDGET: from 152,500 to 482,500; session 2a2b3c4d, newest reply 2026-12-25T23:45Z
  read in that stretch, 533,500 bytes, largest first:
    460,000  file: HISTORY.md, lines 1 to 4,000 of 9,000
      1,500  command: Run the tests
    ...
soup-tools: no figure yet: 12 replies since its start-up, of 50; session 3a2b3c4d
```

- **The stretch** is counted from the reply that ended the start-up at the earliest, since that has a figure of its own ("conduct startup"), and begins
  again after a compaction. With fewer replies than the stretch there is no figure yet, and the line says how many there are. Each reply counts once; a
  helper agent's conversation is not the session's.
- **`GROWTH_BUDGET`** (tokens a reply; 0, the default, is none; else 100 to 1000000): a session that grew by more than that is `OVER` here, and `conduct check` tells
  bernstein of it. Of 97 real
  sessions, over 50 replies, 4,000 would have marked 50 at some time in their life, 5,000 25 and 6,000 8.
- **What was read,** which session is taken, and what is said of one that cannot be seen (`NOT SEEN`, Claude Cowork, no transcripts) are as in "conduct startup".

`--json`: `now`, `stretch`, `budget` and `projects`, in the same order, each with `project`, `folder`, `session`, `alive`, `note` and, with no note, `rate` (tokens a
reply, rounded, or null), `over`, `replies` (how many the stretch has), `from` and `to` (its sizes), `newest` (when it last replied), `why` (null, or why there is no
figure), `read_bytes` and `read`, as `conduct startup --json` gives them, the session's own words too.

It only reads, about 50 milliseconds a session, and sends nothing. Exit codes as `conduct startup`.


### Token budgets: what a session reads (Request 90, parts C and D)

What a session reads is the factory's main cost: its start-up reading, and every reply after it, which reads the whole
conversation again. `conduct` asks lobster-tools' `session-check context --json --measures` for each session it looks at and
passes on five more whole numbers in the figure (`conduct status --json`'s `context`), from the main conversation only:

- `requests`: how many requests the session has made, each counted once.
- `latest`: the size of the newest request (input, cache creation and cache read tokens, the app's fixed part included).
  `read`: every request's total added up, the tokens the session has read in all.
- `first_turn`: the size of the first request that ended its turn, `null` until one has. Until 25 December 2026 this was called `startup`. For a session
  told to carry on it is far into its work, so nothing is held against it.

And from the beginning of the session's transcript, as `conduct startup` reads it (about 10 milliseconds a session):

- `fixed_load`: the size of its first request. `startup`: the size of the request that answered its Start, or, with no Start, the first that ended its
  turn; `null` while the start-up is not over, or where it cannot be told. `growth`: `latest` less `startup`; negative after a compaction, shown as it
  is; `null` when `startup` is.
- `start`: how that is known and what was read on the way: `request`, `rule`, `why` (null, or why there is no start-up), `compacted`, `hook`, `read_bytes`,
  `read_count` and `read`, the ten largest things read (`kind`, `what`, `bytes`, `lines`). No word of a command is in it; `conduct startup --json` has all.

A session whose figure cannot be told, or has no measures, has none of this and is never marked.

**The budgets** are three settings, in tokens: `FIXED_LOAD_BUDGET` (0), `STARTUP_BUDGET` (0) and `REQUEST_BUDGET` (250000), each a whole number from
1,000 to 100,000,000; the first two may be 0, which is no budget, and are until you set them: what is too much depends on your own rules, tools and files, and
`conduct startup` shows what your sessions take. (`STARTUP_BUDGET` was 90000 until 25 December 2026, held against the end of the first turn, and marked
nearly every session.) A fixed load above `FIXED_LOAD_BUDGET` is *over*; a start-up above `STARTUP_BUDGET` is over, and from a fifth more *over by
20%*; a latest request above `REQUEST_BUDGET` is over; exactly at a budget is not over. Nothing is stopped or sent to a project: it
is said to bernstein, and by bernstein to Squirrel.

- **`conduct status`** (text and `--json`; the text form now asks `session-check` too, once for each live session) adds to a
  session's line `  tokens: fixed load 81,374, start-up 143,727, latest 308,744, growth +165,017, read 30,706,507 in 141 requests`, the three largest
  things read at its start (`  read at its start, in bytes: 31,000 file: PLAN.md; ...`) and, in capitals, such as with a `STARTUP_BUDGET` of 90000,
  `  FIXED LOAD OVER BUDGET: ...`, `  START-UP OVER BUDGET: 143,727 of 90,000 tokens, OVER BY 20%` and `  REQUEST OVER BUDGET: 308,744 of 250,000 tokens`.
  `--json` gives the measures in `context` and, with them, `budget`: `{"fixed": 0, "startup": 90000, "request": 250000, "fixed_over": false,
  "startup_over": true, "startup_over_by_20": true, "request_over": true}`.
- **`conduct waiting`** reads `claude agents --json` and `session-check` too, and lists the sessions that are over first:
  `Sessions over their token budget:` and a line for each project, then a blank line. `--json` has `over_budget`, a list (empty when
  none) of `{project, session, fixed_load, startup, latest, marks}`. A listing of live sessions that cannot be read is said on standard error
  and the rest of the report is whole.
- **podium** shows, beside a session's context bar, `95,000 start-up · 120,000 latest`; a session over a budget is red, with a
  border, and says `FIXED LOAD OVER BUDGET`, `START-UP OVER BUDGET`, `OVER BY 20%` or `REQUEST OVER BUDGET` in capitals, so it is not marked by colour alone.
- **`conduct watch`** (in `--problems` mode too) says, as a new line the first time, `its session "NAME": START-UP OVER BUDGET:
  95,000 of 90,000 tokens`, again if the start-up goes over by 20% (`..., OVER BY 20%`), and `REQUEST OVER BUDGET: ...` for a
  request, which is said again if a compaction brings it back within the budget and it goes over a second time. `--json` gives the
  kind `budget`.

`new-lobster --check-template` and `conform` hold the template's own files to a size budget: see "Checking the template".
