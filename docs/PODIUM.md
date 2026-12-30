# podium

This is the section on podium of the `README.md`, moved here whole and unchanged on 25 December 2026. Sections it names that are not here, such as "conduct status", are in the README, as are the settings and the notes for users.

## podium: a page showing every session, with buttons

```
podium [--port N] [--no-open]
```

**Five pages (four since 19 December 2026, Request 94; By result since the 25th).** podium is five pages that link to each other under the same words at
the top, each link carrying the token: **Now** (the front page, `/`), **By result** (`/results`), **Projects** (`/projects`), **Fuel and server** (`/fuel`) and
**Activity** (`/activity`). Nothing it showed before is gone; it has moved. What the rest of this section says of the one page is
now the **Projects** page, but for the usage strip and the server line, which are on **Fuel and server** with each live session's
context window and token budgets, and the runs of podium's own commands, which are on **Activity**. Each page makes itself again every 15
seconds (from `/view?page=now`, `results`, `projects`, `fuel` or `activity`; `/view` alone is the one whole view as it was), keeping your
place and any dialog that is open, and the tab's title starts with the count when someone needs you: `(2) podium`.

**The strip (since 19 December 2026, Request 97).** The **Strip** link at the foot of Now opens Now as a page for a window about 184
points wide, in a window of its own at the left edge of the screen, full height (`window.open`, the same window if you click it twice;
without script the link opens an ordinary tab). The page is `/?t=TOKEN&strip=1` (its refresh `/view?t=TOKEN&page=now&strip=1`; `strip` is
Now's alone and is `1` or absent, else 404). It has the same four groups, and for each session one entry that is wholly a link to it
(plain text with "link not known" on hover where the app's link is not known): the name, a few words that wrap onto as many lines as they
need (nothing is cut, and the name wraps too; since Request 99) and, kept in one piece, how long. No header, Refresh, Open button or foot; one small "podium" link goes to the whole Now page. It brings
itself up to date like the others and says so when podium has stopped. Nothing is wider than the window at 120, 184, 240 or 360 points.
What stops a browser window being narrower is the browser's own least width, not the page: Safari took this one far narrower than the 490 points the full page stopped at (looked at by eye, 19 December 2026; its width in points was not measured).

**Shut down and Restart on the strip (since 20 December 2026, Request 104).** Each entry of the strip on which `conduct` would accept the
verb has two small symbols at its top right, **beside the link and not in it** (pressing one never opens the session): a square, **Shut
down** (`conduct stop NAME --wait 600`, which rings; see Request 105 below), and a circular arrow, **Restart** (`conduct restart NAME`), each 22
points square with a gap between, each with its words ("Shut down NAME", "Restart NAME") on hover and for a screen reader, and reachable and
pressed by keyboard. **Which entries (since 20 December 2026, Request 105):** those for which `conduct status --json` says the verb is `ok` in
the row's `offers` (see "conduct status"): a running, quiet or stale session with one session alive has both; none where `conduct` would send
nothing (two sessions alive with a stale duty, none alive, bernstein's own, a conductor's), no Restart on a dormant session or on a feeler that was asked to finish (Request 153). Where
an entry cannot have one, no dead symbol is drawn. With an older `conduct` that gives no `offers`, the earlier rule holds (a running session).

**Shut down rings, waits and says what is true (since 20 December 2026, Request 105).** The strip's Shut down is `conduct stop NAME --wait 600`:
a session that is not watching its mail is rung, and podium waits up to 10 minutes (a session in the middle of a turn may take that long; the
limit before `conduct` is stopped is 15) for the handover. The question says so. The entry says: "sending the Stop", then **"asked to stop,
waiting up to 10 minutes for the handover"** when `conduct` has sent it, "asked to stop and rung (the line was delivered)…" (or "is queued
behind its turn") when it has rung, and **"shut down" only when `conduct` says the project has handed over** (or its background session was
ended). "had handed over already: nothing was sent" where it had; "nothing was sent: …" with `conduct`'s words where `conduct` sent nothing;
"asked to stop 10 minutes ago, has not handed over" at exit 5; "the Stop was sent and nobody was told (exit 6): …" where the ring failed. The
last three are shown as failures. The Projects page is as it was (open question 157).

**An action's words are inside its card, and short (since 20 December 2026, Request 106).** The card (the tint, the coloured edge, the rounded
corners) is the whole entry's, not the link's: the name and words, the two symbols, the question a symbol opens and what an action says are all inside
it, so it is clear which card they belong to. Pressing the name or its line opens the session; pressing a symbol, the question or the words does not. The
thermometer is the card's bottom edge, outside the link. An action that is **under way** says little on the card: "asked to stop, waiting for its
handover · 2 min" (the minutes since it was sent, from one minute on, moving on at each refresh; the same minutes on a restart's steps and on "sending
the Stop"), and the whole sentence (that it was rung, the line, the 10 minutes) is on the hover (the `title` of the words). What **has ended** and
what is **wrong** is said in full, with no minutes ("shut down", "nothing was sent: …", "asked to stop 10 minutes ago, has not handed over"). A
line under **Just now** at the foot is a card of its own, with an edge and tint no group has.
- **Nothing is sent at one press.** A press opens a small question inside the entry (Escape or Cancel closes it; the focus starts on
  Cancel): what will be done to which project, **what is running under the session** as `conduct status` says it (`live.working`: the job
  and its own description, helper agents writing, a declared end, "Nothing is running under it.", "It is in the middle of a turn.", or
  "What is running under it is not known."), then **Shut down**/**Restart** and **Cancel**. **That nothing runs is said only where `conduct`
  has looked and found nothing** (since 26 December 2026; `live.working.runs`): a command that was never seen to move, or a helper agent that has
  long been silent, is named ("It has a command of its own running ("a server", for 12 minutes). Shutting down ends them."; of a session in the background, which `conduct stop` never
  ends over its own work, "Shutting down waits for them; if they go on, the session is left open."), also in the middle of a
  turn, and where the processes could not be read, or do not show the session, it says that it is not known. The words are text, never markup. The page
  makes the question again at every refresh and keeps only which project and verb is open, so the refresh neither closes it nor moves it to
  another entry, and the focus stays on the same button. If the session has gone by then, a line at the top says "NAME: its session has
  gone: nothing was sent." Nothing is refused because something is running: it is your choice.
- **What became of a press is said where it was pressed** (Request 134, 30 December 2026). The button that is pressed is what is sent, whatever came of an
  earlier press; a refusal that comes once another question is open is said at the top ("NAME: …"). In the Projects page's dialog Escape does nothing
  while it is sending, and an answer for one project is never put in a dialog opened since for another: Activity has it. **No answer is not "nothing was
  run"**: a browser may give up while `conduct` works on, so it says "No answer came (…). It may be under way: look in Activity before you send it again.",
  and there is no Send. The page's script is `bernstein/page.js`; `tests/tier1/test_podium_script.py` runs it, with macOS's own `osascript`.
- **A conductor's own Restart (Request 136).** Where `conduct status --json` offers it (`offers.ask_restart`: one session of the conductor's alive and no
  handover waiting), its entry on the strip has the Restart symbol, and its line on the Projects page a **Restart** button. Both ask first: "It will hand
  over and open its next session; a form will then open for you to set the model and press send", and, where it waits at a question to you, that it will
  see this only once you have answered. Restart sends `{"verb": "ask-restart", "project": NAME}` to `POST /strip`, which runs
  `conduct ask-restart NAME --wait 900`. The message's id is in podium's log at once, in a line ending `(sent ID)`. Both pages then say how far it has got:
  asked to restart, waiting for its handover; handed over: set the model in its form and press send; restarted; or that it has not handed over after 15
  minutes. A second press meanwhile is refused (409). A conductor has no Shut down and no Cancel.
- **Sent at `POST /strip`** (the token in the body, as `/run`): `{"action": {"verb": "stop" | "restart", "project": NAME}}`, answered at
  once with 202 (`{"started", "project", "command"}`), 400 for what podium will not send (bernstein, a conductor, a
  name not in the last listing, any other key), 409 when podium is already working on that project. `/run` is as it was, and refuses
  `restart` ("podium sends a restart from the strip only").
- **At the same time.** The action runs in a thread of its own, `conduct` started with its output read a line at a time, and holds no lock
  of the page's: the other entries, the Stop and Start buttons on Projects and a second restart of *another* project all work meanwhile.
  The one rule: a project has **one action at a time**, whether it came from the strip or from Projects; a second is 409 ("podium is
  already working on NAME (restart): wait for it to finish"), and an action on everything waits for none to be running. `conduct` is
  stopped, and the entry says so, after 15 minutes (Shut down) or an hour (Restart).
- **It goes on when podium is stopped** (gardener's review, 25 December 2026). `conduct` runs apart from podium, and what it prints goes to a small file
  beside the log (`podium-run-*.txt`), so neither Ctrl-C nor a closed window breaks off a Shut down, a Restart or a Cancel. The log has a
  line when one begins, with its process number: `conduct restart NAME  (begun, process 1234)`. When you stop podium with Ctrl-C it names each that is
  under way and how to end it: "Still under way, and goes on without podium: Restart of NAME (process 1234). To end it: …/conduct cancel NAME". The
  next podium says at its start, in Terminal, what still goes on from before and how to end it, and refuses another action on that project (409) until it
  has ended; it does not show it on the strip. What has ended meanwhile it puts in the log (its exit is not known then), names with the last line it
  printed, and clears. A run that cannot be put in the log keeps its file. Podium's limits (15 minutes, an hour) end with podium; `conduct` keeps its own
  waits. One that hangs after the handover cannot be cancelled: end it with `kill` and the process number in the log.
- **An action from the Projects page goes on in the same way**, and so does one on everything: a Stop for all that has told half the projects tells the rest.
  An action on everything that goes on from before podium was stopped holds every project until it has ended. Only a Stop of one project can be ended with
  `conduct cancel`; the others end by themselves, and podium gives the `kill` line for one that hangs. While podium runs it stops an action from this page
  only 15 minutes after the longest `conduct` may itself wait (a Stop's own wait; for a Start `RESTART_GONE_WAIT`, for an old session to go), so that a
  busy Mac does not break off a Stop for all half way.
- **What happened is said on the entry,** under its link: Shut down: "shutting down", "shut down"; Restart: "stopping, waiting for the
  handover", "handed over, starting the next", "waiting for you to send the form", "restarted"; a failure: "restart failed (exit 5): " and
  conduct's last line (cut at 140 characters; the whole output is in **Activity** and the log). A success stays for 10 minutes, a failure
  for 60 or until the next action on that project. While one is under way the entry has no symbols. **An action whose entry has gone**
  (the usual end of a Shut down) is said in a section "Just now" at the foot of the strip, with the project's name ("NAME: shut down. Its
  session has gone."), so a failure's words are never lost with the entry. These words are in memory only: a podium that is stopped
  in the middle of a restart forgets them, but the `conduct restart` it started goes on; look in the project, or in the log after podium's next start.
- **Not there:** the symbols on the whole Now page (they would come at little cost; say if you want them), a preview, and a Stop with
  `--wait` or a dream first (Projects keeps those). The shapes and their place are to be judged by eye in your own podium (restart it).

**Colour (since 19 December 2026, Request 99).** The same four colours on Now and on the strip, on the whole entry (a tint behind it and a
solid edge at its left) and on the group's heading: **Needs you amber** (the one warm colour, used by nothing else), **Waiting on a project
blue-violet**, **Working green**, **Idle grey, no fill**. Never colour alone: each group keeps its heading and count. The shades are in a
light and a dark form in the page's style and are held by a test: the main words at least 7:1 on every tint, the grey words and the links at
least 4.5:1, each heading at least 4.5:1 on the page, the amber and green edges at least 2:1 apart so that red-green colour blindness does not
hide the difference. Each entry and heading has a class of its group (`g-needs`, `g-project`, `g-working`, `g-idle`).

**Now** is made for a window 360 to 500 pixels wide, to sit beside the Claude app, with nothing that scrolls sideways. It shows the
sessions alive on the Mac, each once, in four groups with their counts (an empty group is left out):

- **Needs you:** the listing says the session is waiting (at a question, to accept a plan, to approve a call); or it is idle and its
  last real reply ends in a question; or it is idle and its status waits for the user; or, with no session alive, **a Start from bernstein is still
  unread in its mailbox**, so its form waits for you to press send (`Open` opens that form; never for a Cowork project, whose sessions cannot be
  seen). **The order** (Request 140) is that of the file the setting `NEEDS_ORDER` names, a mailbox's name a line, highest first (`#` lines and
  empty lines are nothing, a name with nothing waiting too), read afresh at each refresh: bernstein first, then the file's, then the rest, the
  longest wait first within one place. With no such file the longest wait is first, and a line under the heading says so and why. **"only you"** marks
  what podium knows only you can do: such a form, and an approval or question box; nothing is guessed from words. A status's own words end in when
  it was set (`which spoon · 40 min · said at 09:00Z`): it is what the session last said, and may be old.
- **Waiting on a project:** idle, and its status names projects (lobster-tools' Request 95: `waiting_for` in `lobster-mail`'s
  `reported`); empty until a session reports one. A session that waits on you and on projects is shown once, under Needs you, with the
  projects it also waits for.
- **Working:** the listing says busy (a wait it also reports is said small beneath).
- **A session in a state podium does not know** is under Idle with that word, or "status not known", and "last reply 12 min ago"; it is never called idle.
  Where it waits for you it is under Needs you like any other.
- **Idle:** how long since its last real reply, and, when it runs a job of its own (a download, a build: not its mail watch), that
  and for how long.

Each session has **Open** (the app's own link). **A session that runs in the background** (Request 155), which the Claude app does not show, has **Open on
claude.ai** instead: the link that `conduct start --background` kept, in a page beside podium's, on Now, the strip and Projects. The app's record of an earlier
session of the project is never taken for it: neither its link nor its unopened reply or question. Where the link was not kept (a session started by hand),
the entry says "link not known". A session that waits for a project is **one sentence**: `waiting for stews-tools: the new
spoon · 40 min` (under Needs you: `which spoon · also waiting for stews-tools · 40 min · said at 09:00Z`), each project's name a small link: it opens that
project's session where one is alive, is a Start (the same dialog as on Projects) where none is, and is plain text where the project has no
mailbox, cannot be started or has no link to open. A project waited for is never a line of its own. A timer's "Keep-warm check" turns are looked past: they neither hide a question nor make a
session look newly active. The foot says how many projects have no session open, whether the server is up and the week's
allowance, and one short line, linking to Projects, when something is wrong there (a session ended without a handover, a listing that
could not be read). A listing that cannot be read is said, never shown as "nobody". No word of a transcript is on the page: only a status
a session reported itself.

**By result (since 25 December 2026, Request 11)** (`/results`, beside Now) answers "what is everybody doing, for which result, and who waits for
me?" It shows Now's own entries, sorted by the result each project serves, and like Now it only reads. Which project serves which result is
written by hand in the file the setting `NEEDS_ORDER` names, the one that orders "Needs you"; no other setting is needed. A line `== NAME` in
it is a result's heading, and the mailbox names under it, down to the next such line, serve that result:

```
bernstein

== the pond
soups-tools
pies-tools

== the stews
spoons-tools
```

For the order of "Needs you" on Now and on the strip such a line is nothing. The file is read afresh at each refresh. The page has no list of all who need you: Now and the strip
have one (Request 12). From the top the page shows:

- **Each result,** in the file's order, with how many of its projects need you, and under it every project with a session alive or a Start waiting: those that
  need you first, then new for you, waiting on a project, working, idle. A result with nothing alive is one grey line: `the stews: no session`. When
  the listing of live sessions could not be read it is `not known`, and the foot says why.
- **Not placed,** last: every project alive that the file puts under no heading, bernstein too, and a name above the first heading.
- **At the foot, what is wrong in the file:** a name under two headings, which is shown under the first; and a line that begins with `==` but is no heading (nothing
  after it, or no space), whose names go to "Not placed". A result's name given twice is one result, at its first place. Then Now's own foot.

With no `NEEDS_ORDER`, a file that cannot be read, or no heading in it, one line says which ("Not by result: … As on Now:") and Now's groups follow: a result is never guessed from
a project's name or words. A Cowork project's session cannot be seen here, as on Now, so a result served only by such projects says "no session". The standing check's lines, the strip's symbols and the
link to the strip are on Now alone.

`podium` shows what `conduct status` shows, as a page in your browser, with each mailbox on one line
only, wherever it is used. First comes one card for each non-code project. Under its own line is its home
claw (its sister), when no other non-code project names that tools project, and any claw named in its
`lobster.conf` that has no mailbox ("no mailbox"). Each other tools project it works with is a small label
at the foot of the card: the name, "home claw" or "claw", and its state in the same words and colour as the
badge on its own line. A label has no buttons; press it to go to that project's line, which is lit so that
you can find it. Then comes "Claws", in order of name: every other tools project, each saying who uses it
("home claw of beyond-ai and wrangling-ai", "used by archivist and audio-description", or both, as "home
claw of stews, used by soups"), and the tools projects that serve no one, whose line says `code` as
before. Then the mailboxes whose project `conduct` could not start, each with the reason, then bernstein's
own, then the conductor's card. Each line has the session's state as a coloured
badge, the kind of session on duty and how long ago it checked in ("Claude Code" for a session on the Mac,
whose mail name is `mac`; "Claude Cowork" for one in the app's virtual machine, whose mail name is `device`),
and the project's model and effort. The pace is
shown only when it is not normal, and mail waiting or claimed only when there is some. A running session that reports a status shows that in the badge (`dreaming
until 10:20 UTC`), and `overdue since` once its finish time has passed. The page makes itself again
every 15 seconds and when you press Refresh, follows your light or dark setting, and works at the
width of a phone. It is set in EB Garamond if that typeface is installed on the Mac, and in Georgia if
not; nothing is fetched from anywhere, so no font is downloaded.

**What the live session is doing.** For a project whose session is a Claude Code session on the Mac, the
line says what `conduct status --json` gives in `live` and `live_note` ("Whether a session is alive",
above), after who is on duty. podium works none of it out but the lengths of time:

- **working**, while the session is busy; or **idle 25 min**, counted from its newest reply. At or past an
  hour it is marked, in words and with a border, not by colour alone: **long idle: 2 h 5 min**. The level
  is the setting `IDLE_WARN`, in minutes (60 unless set; a whole number from 1 to 100000).
- **since 07:36 UTC**: when the session started (with the day, when that is not today).
- **named …**: the session's name, only when it is not the name `conduct start` gives one started that
  day (the project, " · " and the day).
- **2 sessions: …**, marked, with each name, when more than one is alive in the folder.
- **waiting for card (job 241, since 09:12 UTC)**, or **waiting for server (since …)**, in bold, for each wait
  `server_waits` gives (since 10 December 2026); nothing when there is none or the process listing was unread.
- **on the card (job 241)**, **2nd in the queue (job 244)**, in bold, for the project's jobs in the card's queue.

**The server line** (since 10 December 2026), under the time at the top of the page: podium asks `conduct status --json
--server` at its first look and then once every `SERVER_EVERY` minutes (15), and keeps the last answer between, with
the time it was asked (in `/status` too). For example "server aws: up since 06:35 UTC (1 d 3 h, 190.73 EUR at 10:05 UTC);
card: job 241 for soups-tools, 1 waiting; asked 10:12 UTC", or "server aws: not answering (stopped, starting or
unreachable); AWS said stopped at 10:05 UTC". The start and the cost come from `aws-server`'s state file, as of its last
look at AWS; without it, the start from `server-up` and no cost. With nothing running or waiting on the card for
`SERVER_IDLE_WARN` minutes (60) while the server is up, the line is marked in words: "card idle 2 h 5 min while the
server is up". With the server settings empty it says "server: not set up", on the page only.
- **in use: claude-sonnet-5-5, high (lower than asked)**, beside the project's own model and effort, only
  when the model or the effort the session is really running on differs from what the project's
  `lobster.conf` asks for. It is marked "lower than asked" when it is the lower (models from lowest by the
  word in the id: haiku, sonnet, opus, fable; efforts: low, medium, high, xhigh, max). A model whose id
  has none of the four words is shown and not marked.
- **The badge says the disagreement**, where the duty and the listing disagree, with what you can do
  about it when you hover over it:

  | The badge | What you can do |
  |---|---|
  | `alive, not watching mail` (`dormant, not watching mail` for a dormant one) | speak to the session in the app: it reads mail only when you next type to it |
  | `ended without a handover` | `conduct reset NAME`, then Start |
  | `alive after its handover: not archived` | archive it in the app |
  | `alive, not on duty` | it may be starting; if not, speak to it in the app |
  | `a watch with no session` | its duty is fresh but no session is alive in its folder: it may have been opened in another folder |

  A label on a card says the same words as the badge of the line it leads to.
- **The buttons say what the real state means for them**, on hover and in the dialog. **Start**, where a
  session is already alive in the folder and nobody is on duty: "A session is already alive in this
  project's folder (…): a Start is refused. Speak to that session in the app, or archive it
  there, first." **Wake**, where the session is alive and not watching: "it reads the Wake only when you
  next type to it"; where none is alive: "nothing would read a Wake: conduct reset NAME clears its duty,
  and Start then starts it afresh." **Stop all**, **Dormant all** and **Dream all** name the sessions that
  are alive but not watching mail, since `conduct` passes a stale duty over and sends them nothing. (Stop,
  Dormant and Dream are offered on a line only while its duty is fresh, so on a line they need no such
  words.)

A project that is off with no session alive says nothing of it, like everything usual on the page. A
Claude Cowork project's line is exactly as it was. When `conduct` could not read the listing of live
sessions, a project on the Mac says "live state not known", so that a blank is never read as "not alive";
with a `conduct` from before 19 November 2026 the page is the page of before.

A line whose project has a session in the desktop app, or a figure for a session started in the background, also shows how
full that session's context window is, last among its facts: a small bar that fills with the percentage, and the percentage beside it
("14%"). Hover over it for the detail: "14% of context: 135,719 tokens in use at 09:30 UTC, of a window of
1,000,000 (the setting CONTEXT_WINDOW)". At or over the warning level (60% unless `CONTEXT_WARN` says
otherwise) the bar is red, and, so that it is not marked by colour alone, the bar and its figure sit
inside a gold border with the figure in heavier letters. Over 100% (a window set too small) the bar is
full and the figure says the real percentage. When `conduct status` could not tell (a Claude Cowork
session, or a session with no transcript) the line says "context not known" and has no bar, so it is
never taken for an empty one; a line with no session in the app and no figure says nothing. A screen reader is told "14% of
context" once, as the bar's label. The figures are `conduct status --json`'s `context`, described above: the size of the window is
the setting `CONTEXT_WINDOW`, not something read from the app.

A line whose project has a session in the desktop app starts its buttons with **Open**, a link that takes
you straight to the newest one: a non-code project's Claude session, or a tools project's Claude Code
session (your browser may ask once whether the page may open Claude). It is there for bernstein's own line
too.

Each line has buttons for what can be done to that session now: **Start** when nobody is on duty and
`conduct` could start the project; **Stop**, **Dormant** and **Dream** when it is running; **Wake** when
it is dormant, quiet or stale. A bar at the top has **Stop all**, **Dormant all**, **Dream all** and
**Wake all** when any session but bernstein's or a conductor's is in that state; bernstein's own line
and a conductor's have no buttons.
A Wake reaches a dormant Claude Code session on the Mac within moments. Any other session that is asleep
is not watching mail and reads the Wake when you next type to it: its **Wake** button says so when you
hover over it and in the dialog it opens ("This session is not watching mail (a Claude Cowork session, or
one whose watch has stopped): it wakes when you next type to it."), and **Wake all** says so when any such
session is asleep.
Nothing happens at one press, and there are two:

1. The button opens a dialog. Start asks for an optional brief (sent word for word), a name and the mail
   pace; Dream for the minutes (5 to 240) and what comes after; Stop asks "Dream first?" (yes makes it a
   dream that ends in a handover) and for an optional wait for the handover (1 to 600 seconds); Dormant
   and Wake have nothing to choose.
2. **Send** runs the `conduct` command for real, at once, and then shows the command, what `conduct`
   printed and its exit code. Cancel sends nothing. If podium itself refuses what was asked (minutes out
   of range, say) or is busy, nothing is run and the dialog stays on its options with the reason.
   **After a Start that worked the dialog closes by itself**, since the Claude app has come to the front
   by then: the run, and the reminder of what only you can do in the app, are under "Activity". A Start
   that failed keeps its dialog, with `conduct`'s reason.

**After a Start, podium checks where the new session opened.** The desktop app has opened a new session
in another folder after the folder was confirmed, and a Start from podium has nobody to check it. So
podium remembers each Start that worked (in memory: a podium that is restarted has forgotten them), and
each time it makes the page it looks, in what `conduct status --json` says is alive, for a session that
started after the Start. It says what it finds on the project's line and under that Start in "Activity":

- **"Started, in the right folder: NAME. It is running on MODEL, EFFORT."** A new session is alive in the
  project's folder. Once seen it stays said in "Activity"; the line says it for ten minutes.
- **A warning in a border**, when a new session is alive in a folder that is no listed mailbox's and none
  is in the project's: "A session that started after this Start is alive in FOLDER, which is no project's
  folder, and none is in this project's folder: it may have opened in the wrong folder. If so, stop that
  session in the app, press Start again, and before you send the first line change the form's folder to
  another and back." It stands for as long as it is so. It says "may": a session you opened by hand
  elsewhere after the Start looks the same, and when another Start is waited for too it names that one.
- "No new session in this project's folder yet: in the app, confirm the folder and send the first line.",
  for the first ten minutes; then **"No session has appeared: was the first line sent?"**, on the line for
  twenty minutes more and in "Activity" for good.

A session that was alive in the project's folder before the Start is never taken for the new one. Nothing
is checked for a Claude Cowork project (the listing cannot see its session: the reminder is as before),
nor while `conduct` cannot read the listing. podium stops and archives nothing: it only says.

There is no preview since 15 November 2026: podium never runs `conduct` with `--dry-run`. For a dry run,
run `conduct <verb> ... --dry-run` in Terminal.

While `conduct` is running the dialog says what it is waiting for and counts the seconds ("Sending: Stop
recipes… 4 s"); `conduct`'s own output appears when it has finished.

What podium has run since it started is listed under "Activity" at the foot of the page, and each run
is added to a log file (the setting `PODIUM_LOG`, `~/.bernstein/podium.log` unless set; its folder is
made if missing): the time, the command, the exit code and the output.

```
$ ./podium
podium is serving at http://127.0.0.1:8417/?t=<a fresh token each run>
It runs only while this command runs: stop it with Ctrl-C.
```

- It is a small web server on this machine only (`127.0.0.1`), for as long as the command runs in
  your Terminal: Ctrl-C or closing the window stops it. Nothing starts at login, and but for an action that is under way nothing is left
  running.
- Every address needs the token in the link, which is new each run, so no other page in your browser
  and no other program can read it without the link. Without the token the answer is 403.
- It runs `conduct` (the one beside it) and nothing else, but for `ps` where an earlier podium left an action under way: `conduct status --json` each time the page is made,
  and the verb you sent, as a list of arguments, never through a shell. It never runs
  `lobster-mail` itself, so every refusal and every message is `conduct`'s own.
- It writes only two things: the log, added to and never written over; and what an action prints, in a file beside the log
  (`podium-run-*.txt`) that is removed when the action has ended. A brief you typed goes to `conduct` as its standard input (`--brief /dev/stdin`), and no
  copy of it is left on the disk.
- It acts only on a mailbox in the listing it last showed, only with the verbs and options above, only
  one action at a time (a second while one runs is told "busy").
- `--port N` (or the setting `PODIUM_PORT`, 8417 unless set; 0 for any free port) says where to serve.
  If that port is in use, a free one is used and podium says so.
- `--no-open` prints the link without opening the browser. If the browser cannot be opened, podium
  says so and serves all the same.
- **The load word** (Request 145) stands first on the strip, over the Fuel block, and first on Fuel and server, when the setting `LOAD_WORD` names a file of
  `KEY=value` lines (read at each refresh, never run or written):

  ```
  WORD=HOLD LOAD
  SINCE=2026-12-25T03:40Z
  NOTE=two long jobs run
  ```

  `RAISE LOAD`: start more work. `HOLD LOAD`: start a new job only when one ends. `REDUCE LOAD`: start nothing new. `SHED LOAD`: pause the least important
  work. The hover says this, since when, and the note. With no such file, no `WORD` or another word it says "no load word", and the hover why. It does
  not wait for `conduct status`, so it is fresh even over an old picture.
- **"Not known" is never shown as "none"** (gardener's review, 25 December 2026). Where `conduct status` answers but could not read which sessions are
  alive, podium keeps its last good picture for five minutes in the same way, with that reason in the line. After that, or where there is no picture
  before it, the page says it: the strip has "Which sessions are open is not known: the listing of live sessions could not be read (why)." in red, never "No
  session is open.", and says of a Shut down or Restart just made that whether its session is open is not known, not that it has gone.
- **When the Mac is busy podium keeps its last good picture** (Request 144). It runs one `conduct status` at a time, whoever asks, and gives it up to
  120 seconds. A page waits up to 10 seconds for the answer; then, or where it fails, it shows the last good one with a line first on the page, the
  strip too: "As of 10:12Z, 3 min ago: conduct status has not answered yet." (or the reason it failed). The time is when that answer was begun; one that
  took over 30 seconds says so. From 5 minutes on the line is red. "Needs you (3)" then says "as of 10:12Z" beside its count, and so does the tab's title.
  What became of a Start podium sent is said on an old picture only where it was seen to be right. The buttons work as ever: `conduct` looks again
  at every press. Only where no answer has been good since podium started does the page show the failure's message alone; it tries again at the next
  refresh. **No page waits for the usage figures** (docs/USAGE.md, "The strip on podium").
- **If podium itself does not answer, the page says so, and since when it is old:** "podium is not answering (no answer in 30 seconds). What is shown here is
  from 10:12Z. Is its Terminal command still running?" The page asks for one refresh at a time and gives it up after 30 seconds; Refresh, and what you press,
  ask afresh in place of the one under way.
- Addresses: `/` the page, `/view` the part that is made again, `/status` what `conduct status --json`
  printed (the last good answer where a new one is late or failed, with `podium`: `as_of` and `why` put in; 502 with the reason when none has been good), each answering GET with `?t=<token>`. The buttons POST
  JSON to `/run` (`{"t": token, "action": {…}}`), which runs the action; there is no `/preview`.

| Code | Meaning |
|---|---|
| 0 | Stopped (Ctrl-C), having served |
| 2 | Bad arguments or settings |
| 4 | It could not start serving (the message says why) |

