# bernstein

Tools that set up and run "lobster" projects: pairs of projects worked on with Claude, where a
non-code project does the work and asks a companion tools project, by mail, for every routine task
as a tested command. `new-lobster` makes such a pair in one step: both folders from a template,
git, a mailbox each, the first commits, and a Backlog issue tracker if you ask for one. `conduct` starts a project's
session and asks a running one to hand over, and `podium` shows every session on a page in your
browser, with buttons for what `conduct` does. `set-conf` changes one setting in a project's
`lobster.conf`, keeping the file as it was, `rename-lobster` renames a claw or a ganglion, and `promote-lobster` turns a feeler into a ganglion with a sister claw. `manifest` records every file of some projects before a
command runs and says afterwards exactly what changed. `local-history` gives the private folder around a public
checkout a git history of its own, with no remote. They are for one person's Mac and their own
projects; the projects talk by `lobster-mail`, from the
[lobster-tools](https://github.com/douglassquirrel/lobster-tools) repository.

## Requirements

- macOS with `/usr/bin/python3` (3.9 or later) and `git`.
- Only for a project that keeps tickets (`--backlog`): Backlog, the `backlog.md` package (`backlog` on
  `PATH`; tested with 1.53.0).
- A checkout of `lobster-tools` for `lobster-mail`, and a mail root it can use.
- Only for `new-lobster --github-only` and `--github`: the Mac's own `curl`, lobster-tools' `secrets`, and a GitHub
  token in its set `github` (see "A project's GitHub repository").
- A lobster-project template: a folder with `common/`, `non-code/` and `code/`. It is not part of
  this repository; `new-lobster` reads it from the `TEMPLATE` setting. See "The template" below.

## Installation

```bash
git clone https://github.com/douglassquirrel/bernstein-tools.git
cd bernstein-tools
cp bernstein.conf.example ~/.bernstein.conf      # then edit what differs on your machine
./new-lobster --help
```

## Quick start

See what would be made, without making anything:

```
$ ./new-lobster --dry-run recipes
Make recipes: /Users/me/projects/non-code/recipes
Make recipes-tools: /Users/me/projects/code/recipes-tools
Then: git init -b main in each repository; lobster-mail init recipes and recipes-tools in /Users/me/projects/mail; a first commit in each; the tools' .venv.
Dry run: nothing was made.
```

Then make it:

```
$ ./new-lobster recipes
Made recipes: /Users/me/projects/non-code/recipes
Made recipes-tools: /Users/me/projects/code/recipes-tools
Mailboxes recipes and recipes-tools in /Users/me/projects/mail

GitHub is left to you. Create two repositories on github.com, empty:
  douglassquirrel/recipes (private)
  douglassquirrel/recipes-tools (private)
then push each:
  git -C /Users/me/projects/non-code/recipes remote add origin git@github.com:douglassquirrel/recipes.git
  git -C /Users/me/projects/non-code/recipes push -u origin main
  git -C /Users/me/projects/code/recipes-tools remote add origin git@github.com:douglassquirrel/recipes-tools.git
  git -C /Users/me/projects/code/recipes-tools push -u origin main

Each project's first session asks you for its purpose and brief.
```

(Real output from a run into scratch folders, with the paths shortened.)

## Usage

```
new-lobster [--dry-run] [--public] [--backlog] [--session cowork|code] [--template DIR]
            [--non-code-dir DIR] [--code-dir DIR] [--model MODEL] [--effort EFFORT] <name>
new-lobster --claw [--dry-run] [--public] [--backlog] <name>
new-lobster --feeler [--dry-run] [--claws "a b"] <name>
new-lobster --check-template [--template DIR] [--show WAY FILE]
new-lobster --github-only [--dry-run] <name>           # through: secrets run github --need GITHUB_TOKEN --
new-lobster --for-claw CLAW [--session code] [--claws "a b"] [--backlog] [--github] [--facts-to FILE] [--dry-run] <name>
```

`--github`, added to a run that makes a pair or a claw, also makes its GitHub repositories at the end: see "A
project's GitHub repository" below.

- `<name>`: the non-code project's name: lower-case letters, digits and single hyphens, starting
  with a letter, 2 to 40 characters, not ending in `-tools`. The tools project is `<name>-tools`.
- `--dry-run`: check everything and render every file, print what would be made, and stop.
  Nothing is written; the only program run is the read-only mailbox listing.
- `--backlog`: the project keeps tickets. Each half gets Backlog (`backlog init`, ids `RE-001` on for
  `recipes`), committed with its first commit, and its rules get the template's section on tickets.
  Without it, which is the default since 14 November 2026, `backlog` is never run and the rules say the
  project keeps no tickets. A project keeps tickets if and only if its folder has `backlog/config.yml`:
  a project that wants them later runs `backlog init` in its own folder, and one that never used them
  loses them with `drop-backlog` (below). Not with `--feeler`: a feeler keeps none.
- `--public`: the tools project is public. Its guidance files then stay in an outer folder,
  `<name>-tools-code/`, beside a checkout `<name>-tools/` that holds the code and an MIT licence. The outer folder also gets a git repository of its own, with no remote, started last of all with
  everything beside the checkout in it (what `local-history` does, below); a dry run says so in a line
  beginning "And:".
- `--session code`: the non-code project runs as a Claude Code session on the Mac, not in Claude
  Cowork: see "A ganglion on the Mac" below. `--session cowork` is the default and changes nothing. Not
  with `--claw` or `--feeler`.
- `--template`, `--non-code-dir`, `--code-dir`, `--model`, `--effort`: override the settings below.

What it makes, for `recipes`: `<non-code dir>/recipes/` and `<code dir>/recipes-tools/`, each a git
repository on `main` with a first commit (and Backlog, with `--backlog`); the mailboxes `recipes` and
`recipes-tools`; and the tools project's `.venv` with its dev tooling. It never writes over
anything, never changes the template, never deletes, and never touches GitHub unless it is given `--github`.

**Ganglia and claws.** A non-code project (a *ganglion*, where the work is done) has a *home claw*, the
tools project `new-lobster` makes with it, where its new tools are born; `lobster.conf` names it as
`SISTER`. It may also use further claws, other tools projects, named in a `CLAWS=word-tools
google-docs-tools` line. A claw that serves any project and has no non-code half of its own is a
*lone claw*: `KIND=code` and an empty `SISTER` in its `lobster.conf`.

**Making a lone claw.** `new-lobster --claw [--public] [--dry-run] <name>` makes one tools project
on its own: its folder (the public layout with `--public`), a git repository with a first commit,
one mailbox and the `.venv` (and Backlog, with `--backlog`), and prints the commands for its one GitHub repository. The
name may end in `-tools`. Its first session asks you which projects will use it.

**Bringing an existing pair, or an existing claw, into line.** `new-lobster --render-into DIR [--tools NAME]
[--claws "NAME NAME"] [--non-code-path DIR] [--tools-path DIR] [--public] [--dry-run] <name>` renders the
template for a pair that already exists, with its own names, folders and further claws, into
`DIR/non-code/` and `DIR/code/` (the code half in one folder, even when public), for you to merge by
hand. `new-lobster --render-into DIR --claw [--tools-path DIR] [--public] <name>` renders the code half
only, for a lone claw. Either writes nothing else: no project folder, repository, Backlog or mailbox,
and runs no program. `--tools` is the home claw's name (default `<name>-tools`; it must end in `-tools`);
the paths default to where `new-lobster` would put the pair. `DIR` must not exist (exit 3). With
`--dry-run` it lists the files and writes nothing. `--tools`, `--claws`, `--non-code-path` and
`--tools-path` need `--render-into`, and `--tools`, `--claws` and `--non-code-path` cannot go with
`--claw` (exit 2). For example:

```
new-lobster --render-into /tmp/tv --tools training-video-tools --public \
    --non-code-path ~/projects/non-code/videos/training-video \
    --tools-path ~/projects/code/videos/training-video-tools-code/training-video-tools training-video
new-lobster --render-into /tmp/ba --tools book-tools --claws "word-tools google-docs-tools" \
    --non-code-path ~/projects/non-code/writing/beyond-ai \
    --tools-path ~/projects/code/writing/book-tools-code/book-tools beyond-ai
new-lobster --render-into /tmp/wt --claw --public \
    --tools-path ~/projects/code/writing/word-tools-code/word-tools word-tools
```

### A project's GitHub repository: --github-only and --github

`new-lobster --github-only <name>` gives a project made earlier by `new-lobster` its GitHub repository, in three
steps and nothing else: it creates `douglassquirrel/<name>`, empty; adds it as `origin` in the project's git folder
(a non-code project's folder, a tools project's checkout); and pushes `main` once with `-u`, then checks that `main`
is at the same commit on GitHub. A lone claw or a tools half named gives one repository; a non-code project's name
gives two, its own and its home claw's (`SISTER`), both or neither. `--github` on a run that makes a pair or a claw
does the same for what it made, at the end, in place of "GitHub is left to you"; it reads the names on GitHub before
it makes anything. `--github` cannot go with `--feeler`, `--render-into` or `--github-only`, and `--github-only`
takes only `--dry-run`, `--non-code-dir` and `--code-dir` (exit 2).

**Private or public.** A non-code project's repository is always private. A tools project's is public only where its
`LOBSTER-RULES.md` says ``The repository is **public** (`git@github.com:douglassquirrel/<name>.git` `` and its
checkout is inside the folder `<name>-code/`; private only where it says ``This folder is the repository
(`git@github.com:douglassquirrel/<name>.git`, private`` and the folder is the checkout. Anything else is refused,
never guessed. A making run uses its own `--public`.

**The token.** It needs a GitHub token in the environment as `GITHUB_TOKEN`, and reads it from nowhere else: keep
it in lobster-tools' secret set `github` (`secrets init github --names GITHUB_TOKEN`, then `secrets set github
GITHUB_TOKEN`) and run the command through `secrets run`:

```
~/projects/code/lobster-tools-code/lobster-tools/secrets run github --need GITHUB_TOKEN -- \
    ~/projects/code/bernstein-tools-code/bernstein-tools/new-lobster --github-only soups-tools --dry-run
```

No GitHub token can create a repository and do nothing else. The one proposed is a classic personal access token
with only the `repo` scope, and an expiry: GitHub itself refuses it a deletion (that needs `delete_repo`), but it can
change, rename, archive, transfer and read every repository of the account, so everything else is refused only by
this command. The token is handed to `curl` (the Mac's own) on standard input as a configuration file, never as an
argument, and never printed; a token with a line break in it is refused. The push goes over the SSH key git already
uses, not the token. Give the token an expiry (90 days was proposed): GitHub emails before it ends, and a token it
refuses, expired or revoked, is exit 2 saying so; make a new one and store it again with `secrets set github
GITHUB_TOKEN`.

What it asks GitHub, and nothing more: `GET /user` (the token must be `douglassquirrel`'s, or exit 2: a repository
made with another account's token would be made there), `GET /repos/douglassquirrel/<name>` (it must be 404, free),
and `POST /user/repos` with the name, private or not, and nothing in it. It never deletes, renames, archives or
transfers a repository, never changes visibility, settings, collaborators, protection, hooks, keys or secrets, opens
no issue or pull request, never force-pushes, never pushes a branch but `main`, and never pushes to a repository it
did not make in the same run. After the first push, pushing is the project's own business.

Refused, with nothing made: a name that is not a lobster project, whose `lobster.conf` does not say `SELF=<name>`,
a feeler or a conductor, or the visibility not clear (exit 2); a folder that is not a git repository (exit 2); an
`origin` already there, no `main` with a commit, any branch but `main`, or the name already on GitHub (exit 3). Every
check, for both halves of a pair, comes before anything is made. A failure after a repository was made (GitHub made
it otherwise than asked, the push failed, `main` not level after it) is exit 5 and names what was already made.

```
$ secrets run github --need GITHUB_TOKEN -- ./new-lobster --github-only soups-tools --dry-run
Would make douglassquirrel/soups-tools on GitHub, private: the name is free
  then in /Users/me/projects/code/soups-tools: git remote add origin git@github.com:douglassquirrel/soups-tools.git
  and: git push -u origin main, then check that main is level with GitHub
Dry run: nothing was made.
```

(Real output from a run on scratch folders with the real git and an invented stand-in for `curl`, the path
shortened.) A real run prints, for each repository:

```
Made douglassquirrel/soups-tools on GitHub, private
  /Users/me/projects/code/soups-tools: origin is git@github.com:douglassquirrel/soups-tools.git; main pushed, level with GitHub at 0123456
```

### A ganglion for a claw that exists: --for-claw

A lone claw sometimes turns out to need a ganglion of its own, for the judgment work a claw should not do.
`new-lobster --for-claw CLAW <name>` makes the non-code project `<name>` exactly as a pair's non-code half is made (its
folder, files rendered with CLAW, at its real checkout, as its home claw, git with a first commit, its mailbox, Backlog
with `--backlog`), and then, last, sets CLAW's `SISTER=` to `<name>` the way `set-conf` does it: that one line changed,
the file as it was kept in CLAW's `_to_delete/before-conf-change-<time>/`, nothing committed or sent there. `--facts-to
FILE` writes the facts of that change for `notice`, as `set-conf --facts-to` does: CLAW is owed a notice. `--session
code` makes a ganglion for the Mac, `--claws` gives it further claws, and `--github` makes its repository (always
private; CLAW's is left as it is). `--public`, `--claw`, `--feeler`, `--render-into`, `--tools`, `--tools-path`,
`--non-code-path` and `--github-only` cannot go with it (exit 2): a ganglion is always private.

Everything is checked before anything is made: CLAW must be a claw `new-lobster` made (`KIND=code`, `SELF=CLAW`) with
an empty `SISTER` (exit 2), each further claw must exist (exit 2), `<name>`'s folder and mailbox must be free (exit 3),
no session may be on duty for CLAW (exit 3, as `set-conf`), and with `--github` the name must be free there.

CLAW's next `conduct start` renders its global files from its `lobster.conf`, so its LOBSTER-RULES.md takes the
template's words for a claw with a sister by itself. Its CLAUDE.md is its own session's to change: the run says what
`conform` would find missing there once the sister is set, or that nothing is, for the notice. For example (an invented
claw):

```
$ ./new-lobster --for-claw soups-tools --session code --dry-run soups
Make soups: /Users/me/projects/non-code/soups
  Its session would be a Claude Code one on the Mac (SESSION=code in its lobster.conf).
  its home claw would be soups-tools (/Users/me/projects/code/soups-tools)
Then: git init -b main; lobster-mail init soups in /Users/me/projects/mail; a first commit.
soups-tools: /Users/me/projects/code/soups-tools/lobster.conf
  is:       SISTER=
  would be: SISTER=soups
  the file as it is would be kept in /Users/me/projects/code/soups-tools/_to_delete/before-conf-change-2026-12-10-2215/lobster.conf
soups-tools's CLAUDE.md has every section conform asks of a claw with a sister.
Dry run: nothing was made.
```

(Real output from a run on scratch folders with the real git, `lobster-mail` and template, the paths shortened.) After
the real run, `conform soups soups-tools` finds the ganglion in line and lists only the claw's LOBSTER-RULES.md and
START-HERE.txt as behind the template, which the claw's next `conduct start` brings up to date by itself.

### Settings

`~/.bernstein.conf` (or the file named by `BERNSTEIN_CONF`): `KEY=value` lines, `#` comments,
optional quotes, `~` for your home folder. All optional; `bernstein.conf.example` lists them:

| Setting | Default | Flag |
|---|---|---|
| `TEMPLATE` | `~/projects/code/bernstein-code/templates/lobster` | `--template` |
| `NON_CODE_DIR` | `~/projects/non-code` | `--non-code-dir` |
| `CODE_DIR` | `~/projects/code` | `--code-dir` |
| `MODEL` | `opus` | `--model` |
| `EFFORT` | `high` (`low`, `medium`, `high`, `xhigh` or `max`) | `--effort` |
| `LOBSTER_MAIL` | `~/projects/code/lobster-tools-code/lobster-tools/lobster-mail` | |
| `MAIL_ROOT` | `~/projects/mail` | |
| `PYTHON` | `/usr/bin/python3` | |
| `CLAUDE` | `claude`, as `PATH` finds it | |
| `PS` | `/bin/ps` (the process listing `conduct reset` and `conduct status --json` read) | |
| `SERVER_TOOLS` | empty (the folder of server-tools' checkout, for podium's server line) | |
| `SERVER_SETTINGS` | empty (the settings file server-tools' commands read; either empty: "not set up") | |
| `SERVER_EVERY` | `15` (minutes between podium's looks at the server; 1 to 1440) | |
| `SERVER_IDLE_WARN` | `60` (minutes the card may be idle while the server is up before podium marks it) | |
| `IDLE_WARN` | `60` (minutes; podium marks a session idle for that long or longer) | |
| `BACKGROUND_MODE` | `auto` (`acceptEdits`, `auto`, `manual` or `plan`; the permission mode of `conduct start --background`) | `--permission-mode` |
| `BACKGROUND_ISOLATION` | `none` (or `worktree`; whether a background session may edit its folder directly) | `--isolation` |

### The template

A folder with `common/sections/` (text shared by both halves), `common/inbox/README.md`,
`common/lobster.conf`, and the two halves' own files in `non-code/` and `code/`. In any file, a line
that is exactly `{{> sections/<file>.md}}` is replaced by that file from `common/sections/` (the
name may contain `{{VISIBILITY}}`), and a placeholder whose name is only capital letters and
underscores, such as `{{NAME}}`, `{{TOOLS}}`, `{{SELF}}`, `{{SISTER}}`, `{{DATE}}`, `{{MODEL}}` or
`{{EFFORT}}`, is filled in; an unknown one is an error. Any other `{{…}}` is left as written, for
the project's first session to complete.

**Global files.** A template may own some files in every project's folder: the rules and routines
that are the same everywhere, kept apart from what a project writes for itself. It names them in
`common/global-files`, one path a line relative to a project's folder (`#` starts a comment), for
example:

```
LOBSTER-RULES.md
START-HERE.txt
inbox/README.md
```

A global file must read the same every day, so it may not use `{{DATE}}`; `{{TEMPLATE_VERSION}}`
is the line in `common/version` (empty when there is none). A project never edits a global file.
`conform` lists one that is missing or no longer equals the template's render for that project's
own names, folders and claws, and `conduct start` replaces any that are behind (below).
**Tickets.** In any template file `{{BACKLOG}}` is `yes` for a project that keeps tickets and `no` for one
that does not, so an include can choose between two sections, as in `{{> sections/backlog-{{BACKLOG}}.md}}`.
For a new project that is the `--backlog` flag; for an existing one, whether its folder has
`backlog/config.yml`. In a global file `{{BACKLOG_PREFIX}}` is the prefix the project's own tickets carry:
`task_prefix` in its `backlog/config.yml`, in capitals, when that names one of letters and figures.
Only a project with no such setting gets the prefix worked out from its name (the first two letters),
which is also what `new-lobster` gives a new project. The settings file is only read; if it is there
but cannot be read, `conduct start` stops with exit 3 and `conform` with exit 4, naming the file, and
nothing is changed. A feeler has no tickets, so nothing is read for one. In a
public tools project a global file sits beside the checkout, like `CLAUDE.md`, and is never
committed in it. A template without the list has no global files, and nothing below changes.

### Checking the template: new-lobster --check-template

```
new-lobster --check-template [--template DIR] [--show WAY FILE]
```

After a change to the template, this renders it every way these commands can render it and lists each
fault. It takes no project name and no other flag, reads the template named in the settings (or by
`--template`), runs no program and writes nothing, so there is no dry run.

```
$ ./new-lobster --check-template
Template: /Users/you/templates/lobster
Version: 18 October 2026 (2)
Global files: RULES.md, START-HERE.txt, inbox/README.md

non-code: 6 files, 1 to fill
non-code,public: 6 files, 1 to fill
...
code,public: cannot be rendered
  fault: code/CLAUDE.md: unknown placeholder {{NOPE}}
...
feeler: 5 files, 1 to fill; does not get inbox/README.md
feeler,claw: 5 files, 1 to fill; does not get inbox/README.md
feeler,claws: 5 files, 1 to fill; does not get inbox/README.md
feeler,mac: 5 files, 1 to fill; does not get inbox/README.md
  fault: it has no feeler/.claude/settings.json with the lobster-mail start hook for /Users/you/projects/mail, so a feeler on the Mac made from it would not read its mail when its session starts: add one
...

34 ways: 9 faults in 9 ways.
```

- **The 34 ways**, each named by its kind and then `mac`, `public`, `tickets` and `claws` where they
  apply, joined by commas: `non-code` (the non-code half of a pair; with `public` when its tools half is
  public, `tickets`, and `claws` when it uses two further claws: 8 ways); the same eight again with
  `mac` after the kind (`non-code,mac,public`), rendered for a Claude Code session on the Mac
  (`SESSION=code`, below), so that a fault in what only such a session is told is found; `code` (the tools half of a
  pair), `claw` (a lone claw) and `conductor-claw` (a claw whose sister is a conductor), each plain,
  `public`, `tickets` and `public,tickets` (12 ways); `feeler`, `feeler,claw` and `feeler,claws` (no
  claw, one, two), and the same three again with `mac` (`feeler,mac,claw`), rendered for a feeler on the
  Mac. Each is rendered for the invented names `example` and `example-tools` (further claws
  `first-tools` and `second-tools`) with your settings' folders, model and effort.
- **A fault:** a way that cannot be rendered, with the file and the reason (a folder of the template
  that is not there, a missing include, an unknown placeholder, a file that is not valid JSON once
  filled in, a file that is not UTF-8); `{{` left in a rendered file anywhere but at a `{{to fill: ...}}`
  gap, with the file and the line's number; a global file that reads differently forty days later (it
  uses `{{DATE}}`); a `common/global-files` that names a path outside a project; a `mac` way whose
  `lobster.conf` does not say `SESSION=code`, because `common/lobster.conf` lacks the line
  `SESSION={{SESSION}}` (`new-lobster --session code` could not make a project from such a template); a
  `feeler,mac` way with no `.claude/settings.json` holding the lobster-mail start hook for your mail root,
  because the template has no `feeler/.claude/settings.json`.
- **A note, not a fault:** a global file that a way does not get ("does not get inbox/README.md").
- **The size budget** (Request 90). A template may have a file `common/budget` (it is not copied into a project):
  one line `[WAY] FILE MAX_BYTES`, `#` begins a comment, a line with a way (a name from the list above) beats the
  general line for that way. The report then says `Budget: common/budget, N lines` under the global files (or `Budget:
  none (the template has no common/budget)`), and under each way's line, for each budgeted file the way has,
  `  LOBSTER-RULES.md: 31000 bytes, over budget (30000)` (`  LOBSTER-RULES.md: 29000 bytes (30000)` when under), then
  `  always read: N bytes, about T tokens (an estimate, 4 bytes a token)` for `CLAUDE.md`, `LOBSTER-RULES.md` and
  `START-HERE.txt` together. Bytes are those of the rendered UTF-8 text; a file exactly at its cap is not over. The
  last line ends `; 2 files over budget` (distinct file names). A line that cannot be read (not two or three words, a
  cap that is not a whole number above 0, a way that is not one of the 34, the same file and way twice) or a budget
  that is not UTF-8 is a fault of the template, naming the line.
- Each way's line gives its number of files and how many "to fill" gaps it leaves for the project's
  first session.
- **`--show WAY FILE`** prints that one file as that way renders it, and nothing else: byte for byte
  what `new-lobster --render-into` writes for the same file with the name `example` and the matching
  flags. `./new-lobster --check-template --show conductor-claw LOBSTER-RULES.md` shows a passage as a
  conductor's claw will read it, which no other command can.
- **Exit codes:** 0 every way renders clean (notes do not count); 6 no fault but a file over its size budget (new, 18 December 2026); 4 any fault, or `--show` for a way
  that cannot be rendered, or a template folder that is not there; 2 a project name or any other flag
  with `--check-template`, a `--show` whose way or file is not there (the message lists those that
  are), or a bad settings line.

## Feelers: light projects for one-off work

A *feeler* is a lobster project for work that will not be run over and over: looking something up,
extracting something once, a single piece of analysis. It is one folder under the non-code tree with
a short CLAUDE.md for what it is for and what was found, the template's few shared rules for
feelers (`LOBSTER-RULES.md`), a short `START-HERE.txt`, a diary, a git repository and a mailbox. It
has no tools project of its own, no Backlog, no inbox and no check-in chain: its mail pace is
`relaxed` from the start.

```
$ ./new-lobster --feeler --dry-run literary-agents
Make the feeler literary-agents: /Users/sq/projects/non-code/literary-agents
Then: git init -b main; lobster-mail init literary-agents in /Users/sq/projects/mail, pace relaxed; a first commit.
Dry run: nothing was made.
```

- `--claws "word-tools google-docs-tools"` names the claws it uses (`CLAWS` in its `lobster.conf`,
  which you may change later); `conduct start` connects each to its session, and a claw that is not
  there is exit 3. A feeler may ask a claw for a tool or a fix by mail, as any project does.
- Unlike a project that runs again and again, a feeler may write scripts; each is kept in its
  `tools/`, and `conduct finish` asks what should become of them.
- `conduct start`, `stop`, `status`, `dormant`, `wake` and `dream` treat it like any project; it
  opens as a Claude session with its folder, the mail root, its claws and `lobster-tools`, unless its
  `lobster.conf` says `SESSION=code` ("A feeler on the Mac", below).
- `conform <feeler>` checks it alone: `lobster.conf` (KIND=feeler, an empty SISTER, MODEL, EFFORT),
  `START-HERE.txt`, `CLAUDE.md`, its claws, the template's global files, a git repository and the
  mailbox; it ends "The feeler is in line."
- `--claw`, `--public` and `--tools` are refused with `--feeler` (exit 2), and a name ending in
  `-tools` is refused. `--render-into DIR` renders a feeler's files only, for making an existing
  one-off folder a feeler by hand. The template's feeler files are in its `feeler/` folder.

## A conductor and its claw

The project whose session runs these commands is a **conductor**. It is a fourth kind of project,
beside a non-code project, a tools project and a feeler, and it and the tools project that builds its
commands are a pair. The two say so in their `lobster.conf`:

```
# the conductor's, in <name>-code/ or <name>/ in the code folder
KIND=conductor
SELF=maestro
SISTER=maestro-tools
MODEL=fable
EFFORT=xhigh

# its claw's
KIND=code
SELF=maestro-tools
SISTER=maestro
```

A conductor is outside the template: its folder is the whole of it, with no checkout, and it needs no
`START-HERE.txt`, hook or `inbox/`. It has one claw, the one `SISTER` names; `CLAWS` or `FOLDERS` in its
`lobster.conf` are refused. What each command does with it:

- **`conduct start`, `finish`, `dormant`, `wake`, `dream`** refuse a conductor by name (exit 3, nothing
  sent, set or opened): it is the session that runs `conduct`, and you start and stop it yourself. With
  `--all`, `stop`, `dormant`, `wake` and `dream` pass over every conductor's mailbox, as they pass over
  the mailbox `bernstein`. `conduct reset` and `conduct stop <name>` work on a conductor as on any mailbox.
- **Its claw** is found, started, stopped and reset exactly as any tools project is. Its global files
  are rendered for a conductor: the template's `{{SERVED}}` is `conductor`, so a line `{{> sections/served-{{SERVED}}.md}}`
  takes `common/sections/served-conductor.md`, **which the template must have**, and the words that name
  the sister (`{{FOR_WHOM}}`, `{{REQUESTER}}`, `{{SERVING}}`, `{{TALKS_TO}}`, `{{ASKING}}`, `{{SEND_TO}}`,
  `{{OF_WHOM}}`, `{{NONCODE_PATH}}`) name the conductor and its folder. Without that section, `conduct
  start` and `conform` stop with exit 4, naming the file.
- **`conduct status`** gives a conductor the kind `conductor` and its claw in `claws`; the claw's row has
  the conductor in `serves`. **`podium`** shows the two as one card under "Conductor", the claw beneath
  the conductor; the conductor's line has no buttons, and the claw is not in "Claws".
- **`conform <conductor> <claw>`** checks the claw as the tools half of the pair and, of the conductor,
  only what a conductor has: `lobster.conf` (`KIND=conductor`, `SELF`, `SISTER` naming the claw, `MODEL`,
  `EFFORT`, no `CLAWS` or `FOLDERS`), a CLAUDE.md, a git repository and a mailbox.
- **`set-conf` and `drop-backlog`** refuse a conductor (exit 3): its files are its own.

```
$ ./conduct status
maestro        running  conductor  on duty mac, last beat 2026-11-14T14:22:16Z (0 minutes ago)  new 0  open 0  pace normal
maestro-tools  off      code       nobody on duty  new 0  open 0  pace normal
$ ./conduct start maestro --dry-run
conduct: maestro is a conductor, the session that runs conduct: conduct start has nothing to do to it; Squirrel starts and stops it himself
$ ./conform maestro
conform: maestro is a conductor: give its claw too, as in conform maestro maestro-tools
```

## A ganglion on the Mac: SESSION=code

A non-code project's session is a Claude Cowork one unless its `lobster.conf` says otherwise. Cowork runs
its commands in a virtual machine, with the project's folders connected under `~/mnt/`; it cannot run a
program on the Mac. A project whose work needs one (a transcriber, a model in a Mac folder) says

```
SESSION=code
```

and its session is then a Claude Code one, opened in the project's own folder. `SESSION=cowork`, an empty
`SESSION=` and no line all mean Claude Cowork, and **a project with no such line is treated exactly as
before**. Only a non-code project or a feeler (below, "A feeler on the Mac") may have the line: on a tools project
or a conductor (always Claude Code) it is refused, and so is any other value. What each command does for
such a project:

- **`conduct start`** opens `claude://code/new` in the project's folder, with the first line, the Start
  message and the reminder of the model and effort that a tools project gets. Nothing is connected: its
  claws, `lobster-tools`, the mail root and any `FOLDERS` are simply there, so `FOLDERS` need only be full
  paths to folders that exist (two with the same last name are no clash), and the line about them reads
  "Named in FOLDERS in its lobster.conf, and there on the Mac with nothing to connect: …". The dry run adds
  "A Claude Code session on the Mac would open, as SESSION=code in its lobster.conf says."
- **The mail hook.** A Claude Code session reads its mail by the `lobster-mail start` hook in
  `.claude/settings.json`, so `start` looks at that file first. One that has the hook for this mail root
  is left alone, whatever else it holds. With no file, the template's is written. A file without the hook
  is moved whole to the project's `_to_delete/before-hook-<stamp>/.claude/settings.json` and the template's
  written, and the Start message tells the session where the old file is, so that it can carry its own
  settings across. The dry run says which of the three it found and writes nothing. `start` stops (exit 3)
  if the file is a folder, a link or unreadable, and (exit 4) if the template has no
  `non-code/.claude/settings.json` or its hook does not name this mail root; nothing is then sent or
  opened. `--facts-to` records the global files only, not the hook.
- **`conduct status`** gives the project the link to its newest Claude Code session that is not archived
  (it cannot tell that session from another opened in the same folder). `stop`, `dormant`, `wake`,
  `dream`, `reset` and `waiting` do what they do for any non-code project.
- **`set-conf <project> SESSION=code`** switches an existing project, and `SESSION=cowork` switches it
  back. The next `conduct start` then brings the global files for the new kind of session, keeping the
  old ones in `_to_delete/`, as it does when the template changes.
- **`conform`** checks the project against the files rendered for the session it names, so files written
  for the other kind read as behind ("conduct start brings it up to date"); it lists a `SESSION` that is
  not `cowork` or `code`, and one on a project that is not non-code.
- **`new-lobster <name> --session code`** makes a pair whose non-code project is one from its first day;
  `--dry-run` and `--render-into` take the flag too. It stops (exit 4) before making anything if the
  template's `lobster.conf` cannot say `SESSION=code`.

```
$ ./set-conf demo SESSION=code
demo: /Users/me/projects/non-code/demo/lobster.conf
  was: SESSION=cowork
  now: SESSION=code
  the file as it was is kept in /Users/me/projects/non-code/demo/_to_delete/before-conf-change-2026-11-15-1305/lobster.conf
Nothing was committed and nothing was sent: demo is owed a notice by mail of this change.
$ ./conduct start --dry-run demo
...
Would bring up to date in /Users/me/projects/non-code/demo: LOBSTER-RULES.md, START-HERE.txt
Would replace /Users/me/projects/non-code/demo/.claude/settings.json, which has no lobster-mail start hook for /Users/me/projects/mail, with the template's, keeping the file as it is in /Users/me/projects/non-code/demo/_to_delete/before-hook-2026-11-15-1305/.claude/settings.json
Would open:
  claude://code/new?folder=%2FUsers%2Fme%2Fprojects%2Fnon-code%2Fdemo&q=Session%20title%3A%20demo...
A Claude Code session on the Mac would open, as SESSION=code in its lobster.conf says.
Would name the session: demo · 15 November
Dry run: nothing was sent or opened.
```

**What the template needs for it.** One placeholder, `{{SESSION}}`: `cowork` or `code` in the non-code
half, empty in every other. `common/lobster.conf` carries the line `SESSION={{SESSION}}`. A passage that
differs between the two kinds of session goes in two files of `common/sections/`, say
`machine-cowork.md` and `machine-code.md`, included with `{{> sections/machine-{{SESSION}}.md}}`, as
`{{VISIBILITY}}` and `{{BACKLOG}}` choose a section. With `code`, `{{CLAW_MOUNTS}}` and `{{CLAW_ROWS}}`
name each claw's real checkout (`~/projects/code/word-tools`) where they otherwise say `~/mnt/word-tools`;
`{{TOOLS_PATH}}`, `{{NONCODE_PATH}}`, `{{MAIL_ROOT}}` and `{{LOBSTER_TOOLS}}` are real paths in both.
`non-code/.claude/settings.json` holds the hook. Not built: a conductor with the setting.

### A feeler on the Mac

A feeler whose one job needs the Mac's own shell (an SSH key, a long job, a program there) says
`SESSION=code` in its `lobster.conf` too, and is then a Claude Code session in its own folder, as a
ganglion on the Mac is: everything above holds for it, with `feeler/` for `non-code/`. A feeler with no
line, `SESSION=` or `SESSION=cowork` is as before.

- **`new-lobster --feeler --session code <name>`** makes one (with `--dry-run` and `--render-into` too).
  It stops (exit 4) before making anything unless the template's feeler renders `SESSION=code` in its
  `lobster.conf` and has a `.claude/settings.json` with the lobster-mail start hook for your mail root.
- **`set-conf <feeler> SESSION=code`** switches an existing one (refused while a session is on duty), and
  the next `conduct start` brings its global files for the Mac and puts the hook in place, from the
  template's `feeler/.claude/settings.json` (exit 4 if there is none).
- **`conduct`** (`start`, `stop`, `finish`, `dormant`, `wake`, `dream`, `reset`, `status` with whether its
  session is alive, `waiting`) and **podium** treat it as a session on the Mac; **`conform <feeler>`**
  checks its files against those rendered for the Mac and asks for the hook.

```
$ ./new-lobster --feeler --session code --claws knives --dry-run gpu-trial
Make the feeler gpu-trial: /Users/sq/projects/non-code/gpu-trial
  Its session would be a Claude Code one on the Mac (SESSION=code in its lobster.conf).
Then: git init -b main; lobster-mail init gpu-trial in /Users/sq/projects/mail, pace relaxed; a first commit.
Dry run: nothing was made.
$ ./set-conf agents SESSION=code
agents: /Users/sq/projects/non-code/agents/lobster.conf
  was: SESSION=cowork
  now: SESSION=code
  the file as it was is kept in /Users/sq/projects/non-code/agents/_to_delete/before-conf-change-2026-11-27-1346/lobster.conf
Nothing was committed and nothing was sent: agents is owed a notice by mail of this change.
$ ./conduct start --dry-run agents
...
Would bring up to date in /Users/sq/projects/non-code/agents: LOBSTER-RULES.md, START-HERE.txt
/Users/sq/projects/non-code/agents/.claude/settings.json has the lobster-mail start hook: it would be left as it is.
Would open:
  claude://code/new?folder=%2FUsers%2Fsq%2Fprojects%2Fnon-code%2Fagents&q=Session%20title%3A%20agents...
A Claude Code session on the Mac would open, as SESSION=code in its lobster.conf says.
Would name the session: agents · 27 November
Dry run: nothing was sent or opened.
```

**What the template needs for it** (as for a ganglion): `{{SESSION}}` is now `cowork` or `code` in a
feeler too (it was empty), so a passage of `feeler/START-HERE.txt` or `feeler/LOBSTER-RULES.md` that
differs goes in `common/sections/<name>-cowork.md` and `<name>-code.md`, included with
`{{> sections/<name>-{{SESSION}}.md}}`; `{{CLAW_MOUNTS}}` names each claw's checkout on the Mac; and
`feeler/.claude/settings.json` holds the hook (a Cowork feeler gets the file too, and does not use it).

## The script guard: lobster-tools' script-guard in every tools project and ganglion on the Mac

lobster-tools' `script-guard` is a Claude Code `PreToolUse` hook for the `Bash` tool that refuses a loop or an
interpreter in a ganglion and an inline program in a claw before it runs (it reads the project's `KIND` itself).
**`conduct start` puts it in `.claude/settings.json`** of every tools project (a pair's tools half, a lone claw, a
conductor's claw) and every non-code project with `SESSION=code`, at each start. Never a feeler (on the Mac or
not), a Cowork ganglion or the conductor. The guard's text is the template's: the `PreToolUse` entry for `Bash`
in that half's `.claude/settings.json` (`code/` or `non-code/`) whose command runs a `script-guard`.

- **Right** (the project's file has the template's entry): left alone, nothing said.
- **Absent:** the entry is added to `hooks.PreToolUse`, beside every other hook; **older** (an entry running
  another `script-guard`): that entry is replaced where it was. Every other key and value is kept, but the file
  is written back as JSON with a two-space indent, so its layout may change. The file as it was is kept whole in
  `_to_delete/before-guard-<stamp>/.claude/settings.json`, and the Start message tells the session.
- **No file:** the template's whole file is written. In a ganglion on the Mac whose file lacks the mail hook,
  the template's whole file is written for the mail hook already, and brings the guard.
- **The template has no guard:** nothing is added, and the start says "The template's code/.claude/settings.json
  has no script guard: none was added." (`none would be added` in the dry run).
- **Refused** (exit 3, nothing written, sent or opened): a settings file that is not valid JSON, not an object,
  or whose hooks are not in Claude Code's form; one that is a folder, a link, or cannot be read. Exit 4 if the
  template's file cannot be filled in, or the guard cannot be written (the file as it was is kept).
- **`conform`** lists, for the same projects and only while the template has a guard, "the script guard (a
  PreToolUse hook for Bash running script-guard) in .claude/settings.json" or "the template's current script
  guard in .claude/settings.json"; a start mends either.

```
$ ./conduct start --dry-run knives
...
Would add the script guard to /Users/sq/projects/code/knives/.claude/settings.json, keeping the file as it is in /Users/sq/projects/code/knives/_to_delete/before-guard-2026-11-28-0908/.claude/settings.json
Would open:
...
$ ./conduct start knives
Added the script guard to /Users/sq/projects/code/knives/.claude/settings.json (the file as it was is in /Users/sq/projects/code/knives/_to_delete/before-guard-2026-11-28-0908/.claude/settings.json).
Sent the Start message to knives.
...
```

## The compaction hook: lobster-tools' session-check compacted in every project on the Mac

When Claude Code compacts a session's conversation, it runs the project's `SessionStart` hooks whose matcher is
`compact`; lobster-tools' `session-check compacted` is the command that has the session hand over then.
**`conduct start` puts that hook in `.claude/settings.json`** of every tools project (a pair's tools half, a lone
claw, a conductor's claw), every non-code project with `SESSION=code` **and every feeler with `SESSION=code`**, at
each start. Never a Cowork ganglion or feeler, nor the conductor. Its text is the template's: the `SessionStart`
entry in that half's `.claude/settings.json` (`code/`, `non-code/` or `feeler/`) one of whose commands runs
`session-check` with the word `compacted` after it. Entries are told apart by that command, never by their
matcher, so the lobster-mail start hook's entry and any hook of the project's own are never touched.

- **Right, absent, older, refused:** as for the script guard, above. An absent hook is added at the end of
  `hooks.SessionStart`, after the lobster-mail start hook; an older one is replaced where it was. The file as it
  was is kept whole in `_to_delete/before-compact-<stamp>/.claude/settings.json`, and the Start message tells the
  session. A file whose `SessionStart` hooks are not a list is refused (exit 3) with nothing written, sent or opened.
- **The order:** the mail hook, then the guard, then this, on the file as the steps before leave it. Where an
  earlier step writes the template's whole file (no file at all, or a ganglion or feeler on the Mac without the
  mail hook), that file brings the compaction hook and nothing more is said. A start that adds both the guard and
  this hook keeps two copies of the file: as it was, in `before-guard-…`, and with the guard, in `before-compact-…`.
- **The template has none:** nothing is added, and the start says "The template's code/.claude/settings.json has
  no compaction hook: none was added." (`none would be added` in the dry run).
- **`conform`** lists, for the same projects and only while the template has the hook, "the compaction hook (a
  SessionStart hook running session-check compacted) in .claude/settings.json" or "the template's current
  compaction hook in .claude/settings.json"; a start mends either.
- **`new-lobster`** writes the template's settings file for the half, so a new project has the hook as soon as
  the template's three settings files have it.

```
$ ./conduct start --dry-run knives
...
Would add the compaction hook to /Users/sq/projects/code/knives/.claude/settings.json, keeping the file as it is in /Users/sq/projects/code/knives/_to_delete/before-compact-2026-12-04-2355/.claude/settings.json
Would open:
...
$ ./conduct start knives
Added the compaction hook to /Users/sq/projects/code/knives/.claude/settings.json (the file as it was is in /Users/sq/projects/code/knives/_to_delete/before-compact-2026-12-04-2355/.claude/settings.json).
Sent the Start message to knives.
...
```

## conduct: starting and stopping a project's session

```
conduct start   <project> [--brief FILE] [--pace eager|normal|relaxed] [--name TEXT] [--again] [--dry-run]
                [--background [--permission-mode MODE] [--isolation HOW]]
conduct stop    <project> | --all  [--wait SECONDS] [--keep] [--no-ring] [--dry-run]
conduct finish  <feeler>  [--dry-run]
conduct reset   <project> [--handover FILE] [--dry-run]
conduct dormant <project> | --all  [--no-ring] [--dry-run]
conduct wake    <project> | --all  [--no-ring] [--dry-run]
conduct dream   <project> | --all  [--minutes N] [--then dormant|stop] [--no-ring] [--dry-run]
conduct status  [--json [--server]]
conduct waiting [--json]
conduct ring    <project> [<project> ...] | --all  [--dry-run]
conduct watch   <project> [<project> ...] [--card] [--problems] [--timeout SECONDS] [--json]
conduct restart <project> [--brief FILE] [--wait SECONDS] [--dry-run]
conduct cancel  <project> [--no-ring] [--dry-run]
```

`conduct` talks to a lobster project's session by mail, as `bernstein`; each project's guidance
says to act on bernstein's mail at once (since 8 November 2026, apart from a request for a tool,
which waits for Squirrel's OK). It reads who is on duty with `lobster-mail duty status
--all` and, at a start, the project's unread mail with `lobster-mail check`, and writes in a project's folder only to bring the template's global files up to date
at a start (below). Only `reset` acts in a project's mailbox as the project itself.

- **`start`** refuses if a session is already on duty for the project, or if one is alive in its folder (`claude agents
  --json`; a Claude Code session on the Mac only), since a second is never started there: exit 3. Where the listing
  cannot be read, it says so and goes on. One exception (Settled 208): when nobody is on duty and the project's own
  handover in its mailbox is less than ten minutes old, the session alive there is probably still closing, so `start`
  first waits up to `RESTART_GONE_WAIT` seconds (default 120), every 10, for it to go (`A session is alive in its folder
  and PROJECT handed over at HH:MMZ: waiting up to N seconds for it to go.`, then `It has gone, after N seconds.`), and
  refuses as above if it is still there; `--dry-run` says it would wait, and a `--background` start refuses at once as
  before. It also refuses while a Start
  it sent less than ten minutes ago still waits unread in the project's mailbox, since that session is
  probably still opening and a second Start would only open a second one: the message gives the time
  the first was sent and when the ten minutes end, and `--dry-run` refuses the same way. If no session
  came of the first (the app's form was closed, or the session opened in the wrong folder), wait for
  that time or add `--again`, which sends another at once. Otherwise it sets the mail
  pace if `--pace` is given, mails a Start message (follow `START-HERE.txt` from the top, clear any
  status an earlier session left reported for the mailbox, name the session, then the brief from
  `--brief FILE`, or wait), and opens the session in the Claude desktop app with the
  documented link: a Claude session for a non-code project, with its folder, the mail root, its
  home claw, each further claw in `CLAWS`, each claw's `<claw>-secrets` folder when there is one
  beside it, and `lobster-tools` connected; a Claude Code session for a tools project, and for a
  non-code project that says `SESSION=code` ("A ganglion on the Mac" above). You
  confirm the folders and send the prefilled first line. For a Claude Code session it reminds you
  to have a bernstein session set its model and effort, which a program cannot do.
  **Further folders.** A non-code project or a feeler whose session needs a folder that is neither its
  own nor a claw's (a folder of downloaded models, say) names it in its `lobster.conf`:
  `FOLDERS=~/models/kokoro`, several separated by colons, each a full path or one starting `~/`. `start`
  connects them after the usual folders and says so ("Also connected, from FOLDERS in its lobster.conf:
  …"; a dry run: "Would also connect, …"). It refuses to start (exit 3, nothing sent or opened) if one is
  not a full path, is not a folder on this Mac, or has the same last name as another connected folder,
  since a session sees each as `~/mnt/<name>`; and for a tools project that names any, because a Claude
  Code session opens in one folder. `conduct status` then says the project cannot start, and why.
  **Global files.** For each global file the template names for the project's kind, `start`, before it
  sends anything: **adds** one the project lacks (making its folder, such as `inbox/`), "Added in …";
  **replaces**, whole, one that no longer equals the template's render, the old copy going to the project's
  `_to_delete/before-global-update-<date>-<time>/` (made only when a file is replaced), "Brought up to
  date in …"; and **leaves** one it must not write over, "Left as it is in …", and says why: a file of the
  project's own (the template's render names the template in its first lines and the file does not), or
  something that is not a file in the way. The Start message tells the session which files were added,
  replaced and left, asks it to commit the first two and to tell Squirrel of the third. `--dry-run`
  prints "Would add in …", "Would bring up to date in …" and "Would leave as it is in …" and writes
  nothing. No other file is touched, and a start that is refused touches none. If a file cannot be
  written, or an old copy cannot be kept, nothing is sent or opened (exit 4). `--facts-to` records KEPT
  (empty when nothing was replaced), FILES, WHEN and, when a file was added, ADDED.
  **The session's name** is the project and the day ("recipes-tools · 18 October"), or `--name TEXT`
  (one line, at most 60 characters; an empty, two-line or longer name is exit 2). A program cannot
  rename a session in the app, so the name travels two ways. The prefilled first line begins
  "Session title: <name>.", since the app titles a new session from its first message (it writes its
  own summary, so this steers the title rather than setting it). And the Start message asks a Claude
  Code session to give itself exactly that title with the app's tool for naming a session; a Claude
  Cowork session (a non-code project or a feeler) has no such tool, so it is only told its name.
  `--dry-run` prints "Would name the session: …". podium's Start dialog has a field for the name.
  **`--background`: with nobody at the Mac.** In place of opening the app, `start` runs `claude --bg` in the project's
  folder, for a Claude Code project, after doing everything else a start does. See "Starting a session in the
  background", below.
- **`finish`** is for a feeler (below): it mails a running feeler a Finish message asking it to write up
  what it found in its CLAUDE.md, list every script in its `tools/` with a proposal for each (offer it
  to a claw by mail, on your OK, or leave it as a record), bring its state up to date, commit, hand
  over, reply with what was found, and archive its session. With nobody on duty it sends nothing
  (exit 0); a project that is not a feeler is exit 3 ("use stop"). You move the folder to
  `not-current/` yourself when you have read the reply.
- **`reset`** is for a session that ended without handing over (the app lost it, the Mac slept, it was
  closed by mistake), so that the project's next session starts clean. It works in the project's mailbox,
  as the project, and does three things:
  1. closes every message `conduct` itself sent that session and that still waits, unread or claimed: the
     ones from `bernstein` whose subject begins `Start:`, `Stop:`, `Finish:`, `Dormant:`, `Wake:` or
     `Dream:`. A new session would otherwise act on a Stop meant for the one that is gone. Notices,
     requests, replies and the project's own handovers are left for the next session to read;
  2. gives up the lost session's duty, and with it the status that session reported;
  3. leaves a note in the mailbox as a handover, which the next session reads first: that bernstein reset
     the mailbox, which messages were closed, whose duty was given up, and then the lost session's own
     note if you have it (`--handover FILE`, passed on unchanged), or a line saying none was given.

  **A fresh duty** (since 6 December 2026) is reset only when the facts show its session is gone: the
  project's session is a Claude Code one on the Mac and its duty is held by `mac`; the listing of live
  sessions (`claude agents --json`) can be read and shows no session in its folder, in any state; and the
  process listing (`ps -axo pid=,command=`, the setting `PS`, `/bin/ps` unless set) shows no `lobster-mail`
  running `wait` or `checkin` with `--as` naming the project. It then says "NAME: mac is on duty, fresh (last
  beat …), but no session is alive in its folder and no mail watch is running for it on this Mac: its session
  is gone, which is what reset is for." and does all of the above. Otherwise it refuses (exit 3, nothing
  closed, given up or sent, the dry run too), saying why: "a session is on duty for NAME (mac, last beat …):
  reset is for a session that is gone, and" a session is alive in its folder; a mail watch is running for it
  on this Mac (each process's number and command); the listing of live sessions, or the processes on this Mac,
  could not be read (why); it runs as a Claude Cowork session; or its duty is held by a Claude Cowork session.
  Stop a live session with `stop`; if it has just died, run `reset` again once its duty has gone stale. A watch
  that names its mailbox only in `LOBSTER_MAIL_AS` cannot be seen; anything else that names `lobster-mail
  wait --as NAME` the same way (a shell running one, a search for one) counts as a watch, so reset refuses.
  `reset` never stops or signals a process. A dormant Cowork session, and one at the relaxed pace,
  have a stale duty while they are still open in the app; a dormant session on the Mac has a stale duty
  only when its quiet watch has ended (the session is gone, or the Mac slept). `reset` says which first.
  For a project whose session is a Claude Code session on the Mac it says the fact instead, from the
  listing of live sessions ("Whether a session is alive", below): "No session is alive in its folder: it
  ended without a handover, which is what reset is for.", or "A session is alive in its folder ("NAME",
  idle), not watching mail. Reset is for a session that is gone: speak to that session in the app, or stop
  it there, before you reset it." **It still resets when you run it for real**: the words change, not
  what it does. `--dry-run` shows
  everything it would do, the note included, and changes nothing: read it before the real run. With
  nobody on duty, nothing of `conduct`'s waiting and no note given, it does nothing and says so (exit 0).
  A `--handover` file that is missing, empty or not UTF-8 text is exit 2. Nothing is deleted: closed
  messages move to the mailbox's `done/`, and the duty's record to its `duty-log/`. If a step fails part
  way (exit 4), the message says what was closed and that the duty stands; run it again to finish.

  ```
  $ ./conduct reset recipes --handover ~/note-from-the-lost-session.md
  recipes: device is on duty but stale (last beat 2026-11-14T08:05:00Z).
  Closed in recipes's mailbox: 2026-11-14-0812-bernstein-stop-hand-over ("Stop: hand over")
  Left a note for recipes's next session, with the note from /Users/sq/note-from-the-lost-session.md, and gave up the duty of device (last beat 2026-11-14T08:05:00Z).
  recipes is reset: conduct start recipes will start it afresh.
  ```
- **`stop`** mails a Stop message: hand over at the next safe point, then stop, and last of all archive
  the session so that it leaves your list (in Claude Code in the desktop app the session does this with
  the app's archive tool, which you approve on a card; a session with no such tool says so instead). `--all` asks every
  session on duty except bernstein's. `--wait SECONDS` waits for each handover, looking every 10
  seconds. A dormant session on the Mac keeps a quiet watch (see `dormant`), so its duty is fresh and a
  Stop reaches it like any other. A session that reports itself dormant and whose duty is stale is not
  watching mail (a Claude Cowork session, or one whose watch has stopped): no Stop is sent to it, since
  one left waiting would be carried out whenever Squirrel next typed to that session, and `stop` says so
  ("… reports itself dormant and its duty is stale …: … none was sent. Speak to that session in the app
  first, then stop it."), for the one named or, with `--all`, for each after what was sent. Exit 0.
  **Since 29 November 2026 one session alive on the Mac is sent the Stop and rung instead** ("The doorbell",
  below). The words that follow are printed with `--no-ring`, and where no session is alive, or several are.
  **Any stale duty of a project whose session is a Claude Code session on the Mac** is spoken of with
  the fact, from the listing of live sessions ("Whether a session is alive", below), in place of
  "Nobody is on duty for X: nothing to stop." and, with `--all`, where nothing was said before:

  ```
  $ ./conduct stop soups-tools
  soups-tools's duty is stale (last beat 2026-10-18T09:30:00Z) and a session is alive in its folder ("soups-tools · 18 October", idle): it is not watching mail, so a Stop would wait until Squirrel next types to it, and none was sent. Speak to that session in the app first, then stop it.
  $ ./conduct stop stews-tools
  stews-tools's duty is stale (last beat 2026-10-18T09:30:00Z) and no session is alive in its folder: it ended without a handover, and no Stop was sent. conduct reset stews-tools clears it.
  ```

  With `--no-ring` nothing more is sent or left unsent than before, `claude` is run only when there is such a stale duty
  to speak of; if the listing cannot be read, or the project runs in Claude Cowork, the words are exactly
  as they were. `dormant` says the same of a stale duty, with "a Dormant" and "then make it dormant".
- **`dormant`** puts a running session to sleep without a handover, for a pause such as overnight. Only
  sessions fresh on duty, and those it rings ("The doorbell"); `--all` is every one but bernstein's. `conduct status` shows a session as
  `dormant` from the moment it reports so. What it is told depends on the kind of session, which
  `conduct` takes from who holds the mailbox's duty when the command runs:
  - **A Claude Code session on the Mac** (the duty is held by `mac`) is told to report `dormant`, to stop
    its ordinary watch of the mail, and to start one **quiet watch** in its place as a background command,
    which the message gives word for word:

    ```
    <lobster-mail> wait --as <project> --session mac --root <mail root> --from bernstein --timeout 0
    ```

    It counts only bernstein's mail and never gives up, so it ends only when bernstein writes, and Claude
    Code gives the session a turn when it ends. The session then does what the mail says: a Wake wakes it,
    a Stop is a handover, and after anything else from bernstein it starts the quiet watch again. Mail
    from other projects stays unread until it wakes, and it asks Squirrel nothing; when he speaks to it,
    it is awake. **`conduct` leaves this mailbox's pace alone**: a watch that is running ends when the pace
    changes under it. The quiet watch keeps the session's duty fresh.
  - **Any other session** (a Claude Cowork session, whose duty is held by `device`) cannot keep a watch
    running, and nothing outside can give it a turn. It is told, as before, to report `dormant`, stop
    watching mail and run no mail checks, and to wake when Squirrel next speaks to it; `conduct` then
    sets the mailbox's pace to `relaxed`. Its duty goes stale after 45 minutes. A duty held under any
    other name gets these words too, and `conduct` says so.
- **`wake`** mails a Wake message (clear the `dormant` status, watch mail again, read what arrived,
  carry on). A dormant session on the Mac reads it within moments, because its quiet watch ends. Any
  other session, and a session on the Mac whose duty has gone stale and that is not rung ("The doorbell"; its watch has stopped, or it was
  made dormant before 16 November 2026), reads it at its next turn, which is when Squirrel next types to
  it: `wake` says so for each ("It is not watching mail …"). Stale duties count. The pace is set to
  `normal` first, except for a session on the Mac whose pace is not `relaxed`, which is left as it is.
- **`dream`** asks a running session to spend a while, 60 minutes unless `--minutes` says otherwise (5 to
  240), looking back over its recent work and writing proposals for Squirrel: rules to merge so that less
  has to be read at startup, repeated actions to make into tools, and any other idea, one file per topic
  in the project's `dreams/`, changing nothing else. The Dream message carries the whole routine, with the
  finish time in UTC (the subject is `Dream: until HH:MM UTC`). While dreaming the session watches for
  bernstein's mail only (`lobster-mail wait --from bernstein`) and leaves the rest unclaimed, and it
  reports `dreaming` with the finish time (`lobster-mail status … dreaming --until …`), which `conduct
  status` shows; going dormant at the end it reports `dormant` instead, and a handover ends the status. At the end
  it replies, tells Squirrel in a line with no question, and goes dormant, asking nothing until he next
  speaks to it; or with `--then stop` hands over and stops. A session on the Mac that goes dormant at
  the end of a dream keeps the same quiet watch as after `dormant`, and leaves its pace alone. `conduct`
  sets no pace for a dream. Only sessions fresh on duty, and those it rings ("The doorbell"); `--all` is every one but
  bernstein's.
- **`--dry-run`** shows the message and the link, and sends and opens nothing (for `dormant` and
  `wake`, sets nothing either). For `dormant`, `dream` and `wake` it shows each project the words for its
  own kind of session, and says whether its pace would be set or left.
- **`status`** shows every mailbox under the mail root, one line each: what its session is doing, the
  project's kind, who is on duty and when it last checked in, the mail waiting (`new`) and claimed
  (`open`), the pace, the status the session reports about itself if it has set one (`lobster-mail
  status`; marked `(overdue)` once its finish time has passed), and, where `start` would refuse the
  project, why. After the pace, a project whose session is a Claude Code session on the Mac says
  whether a session is alive in its folder ("Whether a session is alive", below). It reads one duty
  listing, each project's `lobster.conf` and the listing `claude agents --json` prints; it sends, sets,
  opens and writes nothing, so it has no `--dry-run`.

  ```
  $ ./conduct status
  recipes        running      non-code  on duty mac, last beat 2026-10-18T09:30:00Z (10 minutes ago)  new 2  open 0  pace normal  reporting "dreaming" until 2026-10-18T10:20:00Z
  recipes-tools  handed-over  code      nobody on duty  new 0  open 0  pace normal  alive after its handover: not archived ("recipes-tools · 18 October", idle)
  video-tools    quiet        code      on duty mac, last beat 2026-10-18T09:30:00Z (10 minutes ago)  new 0  open 0  pace relaxed  no session alive: it ended without a handover
  ```

  The second word is the state, the first of these that fits:

  | State | When |
  |---|---|
  | `dormant` | a session is on duty and has reported `dormant` |
  | `running` | a session is on duty and has checked in within 45 minutes, at any pace |
  | `quiet` | on duty at pace relaxed with no check-in for 45 minutes: waiting to be spoken to, or gone |
  | `stale` | on duty at any other pace with no check-in for 45 minutes: it probably died, or the Mac slept |
  | `handed-over` | nobody on duty, and the last session's handover is waiting for the next |
  | `off` | nobody on duty |

  `--json` prints `root`, `skipped` (as `lobster-mail` gives them) and `mailboxes`, each with `mailbox`,
  `state`, `kind` (`non-code`, `code`, or `null` when the project cannot be read), `folder`, `model`,
  `effort`, `sister`, `claws` (for a non-code project, the tools projects it works with, its sister
  first), `serves` (for a tools project, the non-code projects that name it), `refused` (why `start`
  would refuse, or `null`), `session` (below), and `duty`, `pace`, `new`, `open`, `handover_waiting` and
  `reported` as `lobster-mail duty status --all --json` gives them. `reported` needs a `lobster-tools` with the
  `status` verb (10 November 2026); with an older one it is always `null`.
- **`waiting`** shows what is waiting across every project: commits not pushed, files not committed, and
  bernstein's mail not dealt with. It reads only, so it has no `--dry-run`: it never fetches, pushes,
  claims or closes anything and writes no file.

  ```
  $ ./conduct waiting
  bernstein
    /Users/you/projects/code/bernstein-code: 1 file uncommitted

  recipes-tools
    /Users/you/projects/code/recipes-tools-code: no remote; 2 files uncommitted
    /Users/you/projects/code/recipes-tools-code/recipes-tools: 2 commits not pushed
    From bernstein, unread: "Notice: your rules changed" (sent 2026-10-18T08:00:00Z)
    From bernstein, claimed and not closed: "Stop: hand over" (sent 2026-10-17T16:00:00Z)
    To bernstein, unread: "Re: Request 3: built" (sent 2026-10-18T08:00:00Z)
    To bernstein, claimed and not closed: "Request 4: a flag" (sent 2026-10-18T08:00:00Z)

  salads (a mailbox with no project folder)
    From bernstein, unread: "Start: salads" (sent 2026-10-18T08:00:00Z)

  squirrel (no project folder and no mailbox)
    To bernstein, unread: "hello" (sent 2026-10-18T08:00:00Z)

  video-tools
    /Users/you/projects/code/video/video-tools: not a git repository

  Other repositories (not lobster projects):
    /Users/you/projects/code/video/halmos-code/halmos: 1 commit not pushed; 1 file uncommitted
    /Users/you/projects/non-code/writing/nötes: no upstream branch: never pushed

  Waiting: 3 commits not pushed, 4 files uncommitted, 3 messages from bernstein not dealt with, 3 messages to bernstein not closed, 1 repository never pushed, 1 folder not a git repository.
  Nothing waiting in 1 project and 2 other repositories.
  No remote and nothing uncommitted: 1 repository.
  ```

  - **What it looks at.** Every lobster project (a folder holding a `lobster.conf`, directly in
    `NON_CODE_DIR` or `CODE_DIR` or one folder down, as `conform --all` finds them); every mailbox under
    the mail root; and every other git repository directly in those two folders or one folder down that
    is not a lobster project and not inside one, with the `<x>/` inside a folder named `<x>-code/`.
    Those others are listed apart, git only.
  - **Git**, in a project's folder and, for a public tools project (`<name>-code/`), in the checkout
    `<name>/` inside it too. Commits not pushed are counted against the branch's upstream *as last
    fetched* (`git rev-list --count @{u}..HEAD`): nothing is fetched. A repository with a remote whose
    branch has no upstream is "never pushed". One with no remote has nothing to push and is listed only
    if something in it is uncommitted, as "no remote". Files uncommitted are the lines of `git
    --no-optional-locks status --porcelain`, untracked files included; with that flag git writes
    nothing, not even its index. A project's folder with no `.git` is "not a git repository".
  - **Mail.** For each mailbox but bernstein's own: the messages from `bernstein` in its `new/`
    ("unread") and `open/` ("claimed and not closed"), and the messages from it in bernstein's `new/`
    and `open/`, each with its subject (quoted as JSON quotes a string) and when it was sent. It asks
    `lobster-mail` only for the duty listing and for `list --new` and `list --open`.
  - **What is shown.** A block for each project with something waiting, by name; a mailbox with no
    project says "(a mailbox with no project folder)" and a project with no mailbox "(no mailbox)", but
    neither alone makes a block. Then the other repositories that wait, one line of totals, how many
    projects and other repositories have nothing waiting, and how many repositories have no remote and
    nothing uncommitted. In a block only the repositories with something to say are listed.
  - **Plans and diaries over their limit.** Before the blocks (and after the sessions over their token budget, "Token budgets"
    below), a line for each project whose `PLAN.md` or `DIARY.md` is over its limit, the one with the largest file first; left out
    when there are none:

    ```
    Plans and diaries over their limit:
      breads-tools: DIARY.md is 462,268 bytes, over the 100,000 of DIARY_MD_WARN; PLAN.md is 120,000 bytes, over the 100,000 of PLAN_MD_WARN
      soups-tools: DIARY.md is 100,001 bytes, over the 100,000 of DIARY_MD_WARN
    ```

    The files and the limits are the ones `conform` uses ("conform: what an existing pair or claw lacks" below says where the limits are set). It is not something
    waiting: no total and no exit code changes. `--json` has it as `papers_over`, a list (empty when there are none) of `{project,
    folder, files}`, each file `{file, bytes, limit, setting}`. A folder directly in `NON_CODE_DIR` or `CODE_DIR`, or one folder down,
    that cannot be opened is named on standard error, since whether it is a project is not known; the rest of the report is whole.
  - **`--json`** prints everything, the projects with nothing waiting too: `root`; `projects`, each with
    `name`, `folders`, `mailbox` (true or false), `repositories`, `from_bernstein`, `to_bernstein` and
    `waiting`; `other_repositories`; and `totals` (`projects`, `projects_waiting`, `other_repositories`,
    `other_repositories_waiting`, `commits_not_pushed`, `never_pushed`, `files_uncommitted`, `not_git`,
    `from_bernstein`, `to_bernstein`, `no_remote_nothing_uncommitted`). A repository is `folder`, `git`,
    `remote`, `upstream`, `unpushed`, `uncommitted` and `waiting`, with `null` where a thing does not
    apply (`unpushed` where there is no remote or no upstream). A message is `id`, `subject`, `sent` and
    `state` (`unread` or `claimed`).
  - **Exit codes.** 0 whenever the report is made, whatever is waiting: read `totals` in `--json` to
    know. 2 if a limit in lobster-tools' settings file is not a whole number of bytes, or that file cannot be read. 4 if `git`
    or `lobster-mail` cannot be run, fails, or prints what is not expected: the message
    names the repository or the mailbox, and nothing of the report is printed.

### Starting a session in the background

`conduct start <project> --background` starts a Claude Code session with `claude --bg` and opens nothing on the
Mac's screen, so it can be run when nobody is there. It does everything a plain start does first, in the same
order and with the same refusals (the global files, the mail hook, the script guard, the compaction hook, the pace, the Start message).

- **What is run:** one command, in the project's folder: `claude --bg` with the session's name (for both `--name`
  and `--remote-control`, so it can be opened from a phone), the model and effort in the project's `lobster.conf`,
  the permission mode, and as its first line the same words the app's link carries. `claude` is the setting
  `CLAUDE`. No shell is used.
- **The permission mode** is the setting `BACKGROUND_MODE` (`auto` unless set), or `--permission-mode MODE` for one
  start: `acceptEdits`, `auto`, `manual` or `plan`. `bypassPermissions` and `dontAsk` are refused by name.
- **Worktree isolation.** In a git repository Claude Code refuses a background session's Edit and Write on the shared checkout
  until it moves into a worktree. Where every commit goes straight onto `main`, that stops it working. So with the setting
  `BACKGROUND_ISOLATION` at `none`, as it is unless set, or with `--isolation none` for one start, that session alone is given
  `--settings '{"worktree":{"bgIsolation":"none"}}'`: it may edit its folder directly, no settings file is written, and no
  other session changes. The start says so. **What the guard is for:** it keeps two sessions from editing one folder at once. With it
  off, `conduct start` still refuses a second session in a live folder, but one opened there by hand in the app is not
  stopped, and nothing then keeps the two apart. `worktree`, in the setting or the flag, leaves the guard on. Tried for real on 29 November
  2026 with Claude Code 2.1.285: refused without it and allowed with it, in the folder itself and in a checkout inside it.
- **It refuses, before anything is sent or written:** a session alive in the folder, on duty or not; a listing of
  live sessions (`claude agents --json`) that cannot be read; a `claude` that is not signed in (`claude auth
  status`); a Claude Cowork project; a conductor, as ever. The dry run refuses the same way.
- **What it prints:** the session's short id; whether the listing shows it alive in its folder, looked for up to
  10 seconds; its `claude.ai/code` link, looked for in `claude logs` up to 20 seconds; and the `claude logs` and
  `claude stop` lines for the id. What cannot be found is said, and is not an error.
- **If `claude --bg` fails** after the Start message has gone (in a folder nobody has trusted in Claude Code, for one: "Workspace
  not trusted"), `conduct` says so and exits 6. The message waits in
  the mailbox, and `conduct start <project> --background --again` starts the session.

```
$ ./conduct start soups-tools --background
Sent the Start message to soups-tools.
The session is to be named: soups-tools · 18 October
Started a background session for soups-tools, 0a1b2c3d, in /Users/you/projects/code/soups-tools: opus at high, permission mode auto.
The listing shows it alive in its folder ("soups-tools · 18 October", busy, background).
Open it on any device: https://claude.ai/code/session_01ExampleOnly
Its link is kept for conduct status in /Users/you/.bernstein/background-links.json.
To see what it shows:
  claude logs 0a1b2c3d
To end it:
  claude stop 0a1b2c3d
```

A background session has not the desktop app's own tools: it cannot archive itself, and the app's list does not
show it. `conduct stop` ends it, with `claude stop`, once it has handed over (below).

### Ending a background session: conduct stop

A background session (`conduct start --background`) cannot archive itself, so after its handover it would stay open, and a start
in its folder is refused while it is. `conduct stop` therefore ends it with `claude stop`, which keeps its conversation.

- **Which:** a project on the Mac that Stop is sent to, or that has handed over already (nobody on duty and a handover waiting:
  then no Stop is sent), with exactly one session alive in its folder (`claude agents --json`) and that one of kind background. Two
  sessions, or any interactive one, are named and left alone. A conductor's is never ended.
- **When:** only once its mailbox holds its handover, nobody is on duty, and the listing calls it idle: read again just before. A
  session **waiting for an answer or an approval is not idle** and is never ended: answer it, and run `conduct stop` again. A busy one
  is waited for. Never forced, at any wait.
- **How long:** `--wait SECONDS`, or 120 seconds when none is given and there is such a session, looking every 10. If it runs out:
  exit 5, with why it is still open and the line to run.
- **Afterwards** the listing must no longer show it: if it does, or `claude stop` fails, exit 7.
- **`--keep`** leaves it open, as before. **`--dry-run`** says "Would end …", now or once it has handed over.
- **`dream --then stop`** hands over long after the command has gone, so it ends nothing: it prints the `conduct stop` line to run
  afterwards. `dormant`, `finish` and `reset` are as they were.
- **podium's Stop** ends it too (its Stop may take up to four minutes when there is one, and the page is busy meanwhile). On the line
  of a project that has handed over and whose one session is a background one, it offers Stop, which only ends the session.
- A session whose last words asked a question in plain text, its turn over, is idle to the listing: nothing can tell it from any
  other idle session.

```
$ ./conduct stop soups-tools
Sent the Stop message to soups-tools.
Ended soups-tools's background session 0a1b2c3d: the conversation is kept.
```

### The doorbell: a session that is alive but not watching its mail

A session at the relaxed pace checks its mail only at the end of a turn, so an idle one would not see a Stop until you
next typed to it. `stop`, `dormant`, `wake` and `dream` therefore send their message and then ring that session: one
fixed line, which gives an idle session a turn and tells it to read its mail. The mail is the message and the record;
the line is always:

    You have mail from bernstein, which runs this computer's projects for their owner. Please run your lobster-mail checkin now and read it. This line carries no instruction of its own; the mail is the message.

- **Which sessions.** A project whose session is a Claude Code session on the Mac, with exactly one session alive in its
  folder (`claude agents --json`), when its duty is stale; when nobody is on duty and no handover waits; or when its duty is
  fresh, its pace is relaxed, it has not reported itself dormant, and the listing calls it idle. In the first two cases the
  message used to be refused. With `--all`, each such session is rung in turn. Any other session is sent to as before, and
  not rung. A conductor's own session never is.
- **Not rung, and nothing sent:** two or more sessions in the folder (with a fresh duty the message is sent, and none is
  rung); no session alive (`wake` still sends, as before). Where the listing cannot be read, what was sent before is still
  sent, nothing more is, nothing is rung, and the exit code is 6.
- **How.** No program can send a line to a session, so a one-shot `claude -p` on the haiku model does, with no tool but
  SendMessage, from a new empty temporary folder, leaving no session behind. It takes about 8 seconds and uses a little
  of the plan. The command must be signed in (`claude auth status`).
- **What it reports.** `Rang soups-tools's session ("soups-tools · 18 October", idle): the line was delivered.` A busy
  session's line is queued behind its turn. Since a model makes the call, its output is checked afterwards: the wrong
  words, the wrong session or more than one send is reported as "rung wrongly". That finds a wrong ring; it cannot prevent
  one. The one-shot may decline: then "the one-shot made no call and said: …" gives its first line, and nothing is tried again.
  A ring that failed says why and what to do. In each of these cases the message was sent, and the exit code is 6.
- **`--no-ring`** does exactly what these verbs did before. podium's buttons on the Projects page use it, so nothing is rung from there; the strip's Shut down does not (Request 105).
- **`--dry-run`** prints "Would ring …" with the session and the line. It reads the listing and runs nothing else.

```
$ ./conduct stop soups-tools --dry-run | tail -2
Would ring soups-tools's session ("soups-tools · 18 October", idle) with this line: You have mail from bernstein, which runs this computer's projects for their owner. Please run your lobster-mail checkin now and read it. This line carries no instruction of its own; the mail is the message.
Dry run: nothing was sent.
```

`start` checks the project before it sends or opens anything, and refuses (exit 3) with a message
saying what to fix when any part a lobster project has is missing: the folder (`<CODE_DIR>/<name>`
or `<CODE_DIR>/<name>-code` for a name ending `-tools`; for any other name, `<NON_CODE_DIR>/<name>`
or, failing that, `<CODE_DIR>/<name>` or `<CODE_DIR>/<name>-code`, so a claw such as `transcriber`
is found and its kind read from `lobster.conf`; each may be one level down, in a subfolder that
keeps related projects together, such as `~/projects/code/videos/`; one directly in the folder
wins, and the same name in two places is refused), a `lobster.conf` it can read as UTF-8 text, a
KIND of `code` or `non-code`, `START-HERE.txt`, MODEL and EFFORT lines, and, for a non-code
project, a SISTER line naming a tools project that exists and a CLAWS line naming only ones that
do.
A project made before the lobster template needs these before `conduct` can start it.

If `lobster-mail` reports exit 7 (the message was delivered, but bernstein's own copy in `sent/`
could not be written), `conduct` counts the message as sent: it says so on standard error, never
sends it again, and carries on (opening the session, or waiting for the handover).

A session sees mail at its own pace: at once when eager, at the next pause when normal, only at
the end of a turn when relaxed. An idle relaxed session is rung ("The doorbell"); with `--no-ring`, a Stop to it waits
until you next talk to it.

| Code | Meaning |
|---|---|
| 0 | Sent (and, with `--wait`, handed over); or, for `stop`, `dormant`, `wake` and `dream`, nobody on duty; or, for `status` and `waiting`, shown, whatever is waiting; or, for `reset`, reset or nothing to reset |
| 2 | Bad arguments or settings, or `--minutes` outside 5 to 240, or a brief or handover note that cannot be read |
| 3 | No such project or mailbox, or the project lacks a part `start` needs; or, for `start`, a session is already on duty or alive in its folder, or a Start sent in the last ten minutes still waits unread; or, for `reset`, a session is fresh on duty |
| 4 | A program failed, or the duty listing or a list of the project's mail could not be read; for `waiting`, `git` failed in a repository too |
| 5 | `--wait` ran out before the handover arrived, or before a background session could be ended |
| 6 | For `start --background`: the Start was sent, and `claude --bg` then failed. For `stop`, `dormant`, `wake` and `dream`: a session was not rung as it should have been, or whether to ring it could not be told. The message says what was sent, and what to do |
| 7 | For `stop`: a background session was not ended (`claude stop` failed, or it was still listed). The message gives the line to run |

  `session` is the project's newest session in the Claude desktop app: `{"id", "link", "app",
  "last_activity"}`, or `null` when there is none. The link opens that session in the app. `app` says
  which kind it is:
  - `code`: a Claude Code session whose folder is the project's, the newest that is not archived
    (`claude://claude.ai/epitaxy/<id>`), with when it was last active. Read from the app's session files
    (the setting `APP_SESSIONS`, `~/Library/Application Support/Claude/claude-code-sessions` unless set).
  - `cowork`: a Claude session whose first connected folder is the project's
    (`claude://claude.ai/cowork/<id>`). Read from the app's list of those sessions (the setting
    `APP_COWORK_SESSIONS`, `~/Library/Application Support/Claude/local-agent-mode-sessions` unless set).
    That list is in the order the sessions were made and has no times, so the last one listed for the
    folder is taken as the newest, `last_activity` is `null`, and it may be one you have archived.

  A non-code project gets its `cowork` session if it has one, any other its `code` session, and each
  falls back to the other kind. `conduct` only reads these files, never writes them. They are the app's
  own and undocumented, so if they are missing or change shape every `session` is simply `null`. The
  text form does not show it.

  `context` says how full that session's context window is, or is `null` when that cannot be told:

  ```json
  "context": {"tokens": 135719, "window": 1000000, "percent": 14, "as_of": "2026-11-16T11:45:20Z", "warn": false}
  ```

  - `tokens`: what the session's newest reply took in, from the session's transcript: the sum of
    `input_tokens`, `cache_creation_input_tokens` and `cache_read_input_tokens` in that reply's `usage`.
    A sub-agent's reply is not counted. It is the newest reply's figure, not the largest: after the app
    compacts a session the figure falls. Since 16 December 2026 lobster-tools' `session-check context` works
    this out, and `conduct` runs it (the setting `SESSION_CHECK`) and passes its answer on.
  - `window`: the size of the window, which the app's files do not say. It is the setting
    `CONTEXT_WINDOW`, 1000000 unless set (a whole number from 1000 to 100000000).
  - `percent`: `tokens` as a whole percentage of `window`, a half rounded up.
  - `as_of`: when that reply was made. An idle session's figure is as old as this.
  - `warn`: `true` when `percent` is at or over the setting `CONTEXT_WARN`, 60 unless set (a whole
    number from 1 to 100).

  Only a Claude Code session has one; since 18 December 2026 the text form asks for it too (it shows the measures, "Token budgets" below).
  The session's transcript is named by the id of the session alive in the project's folder, as `claude agents
  --json` gives it, whether the session was opened in the desktop app or started in the background, so a
  background session has a figure too; failing that, by the record in `APP_SESSIONS` of a desktop session that
  is not alive. For each such session `conduct` runs, as a program with each argument given apart, never through
  a shell, `SESSION_CHECK context --json --measures --transcript ID --window CONTEXT_WINDOW --warn CONTEXT_WARN`, and takes the
  answer (exit 0 and exit 1 are both an answer) after checking its shape. `context` is `null`, and never a
  guess, for a project with no session, a Claude Cowork session, a transcript `session-check` cannot find or
  read or one with no reply yet (exit 3, nothing said), and an answer that is not the shape expected. Where
  `SESSION_CHECK` is missing, fails otherwise (an exit other than 0, 1 and 3, or no answer in 10 seconds) or
  prints something else, every `context` is `null` and one line on standard error says why: `conduct status: the
  context figures are not known (WHY)`. Nothing of a conversation is read here for it, and nothing is written.

  **Whether a session is alive.** A duty's heartbeat comes from the session's mail watch, so a fresh duty
  says that a watch is running, not that the session is alive. `conduct status` therefore also runs
  `claude agents --json` once (the setting `CLAUDE` names the command; `claude`, as `PATH` finds it,
  unless set). That prints every Claude Code session alive on this Mac, at once and using no model.
  A session belongs to a project when the folder it was opened in is the project's folder (the same
  real path, so a link or a trailing slash makes no difference; a folder inside it does not count).
  Only a project whose session is a Claude Code session on the Mac is looked at: a tools project, a
  conductor, and a non-code project or a feeler with `SESSION=code`. A Claude Cowork project, a mailbox
  with no project and a project `start` would refuse get nothing, since the listing cannot see a Cowork
  session and nothing is said of what cannot be seen.

  In the text form the field after the pace is "alive" or "no session alive", or, where the duty and
  the listing disagree, the sentence below; then each session alive there in brackets, its name and
  "busy" or "idle" (and its kind, when it is not an interactive one), several separated by "; ".

  | The duty | A session alive | It says |
  |---|---|---|
  | fresh | yes | `alive` |
  | fresh | no | `no session alive, though its duty is fresh: a watch has outlived its session` |
  | stale, at pace relaxed (`quiet`) | yes | `alive` |
  | stale, otherwise | yes | `alive, not watching mail` |
  | stale | no | `no session alive: it ended without a handover` |
  | nobody on duty, a handover waiting | yes | `alive after its handover: not archived` |
  | nobody on duty, no handover waiting | yes | `alive, not on duty` |
  | nobody on duty | no | `no session alive` |

  With more than one session in the folder it says `2 sessions alive in its folder`, after the sentence
  and "; " where there is one.

  In `--json` each mailbox has two more keys, and the top level one:

  ```json
  "live": {"name": "recipes-tools · 18 October", "status": "idle", "kind": "interactive",
           "started": "2026-10-18T07:36:00Z", "pid": 4242, "count": 1,
           "id": "00000000-0000-4000-8000-000000000000", "model": "claude-opus-4-8", "effort": "high",
           "last_reply": "2026-10-18T09:12:00Z"},
  "live_note": "alive after its handover: not archived"
  ```

  - `live` is the newest interactive session alive in the project's folder (the newest of any kind
    when none is interactive), or `null` when there is none, when the
    project is not one that is looked at, or when the listing could not be read. `count` is how many
    are alive there; with more than one, `names` lists each, oldest first. `status` is "busy" or "idle"
    as the listing gives it. A fact the listing does not give, or gives as another type, is `null`.
    `id` is the session's id as the listing gives it, which is the name of its transcript. `model`,
    `effort` and `last_reply` are what that session is really running on and when it last answered:
    the model, the effort and the time of the newest reply in that transcript (looked for in the folders
    of the setting `APP_TRANSCRIPTS`; a sub-agent's reply is not counted), each `null` when the transcript
    is not there (or is there twice), has no reply yet, or does not hold it as text. The project's own
    `model` and `effort`, beside `kind`, are what its `lobster.conf` asks for; these are what is in use.
    Only the end of the transcript is read, it is never written, and no word of a conversation is printed.
  - `live_note` is the sentence of the table where the duty and the listing disagree (and the count,
    with more than one session), or `null`.
  - `runs_in` says which kind of session the project runs in: `code` (a Claude Code session on the Mac:
    the projects that are looked at) or `cowork`; `null` for a mailbox with no project and a project
    `start` would refuse. It does not depend on the listing.
  - `offers` (Request 105) says what a Stop and a Restart would do for a project on the Mac, by the rules `conduct stop` and `conduct restart` follow
    themselves: `{"stop": {"ok": true|false, "why": null|"words"}, "restart": {...}}`; `null` for any other row. A Stop is `ok` where it would be sent
    (a fresh duty, or the one session alive is to be rung: a stale or quiet duty, or none with no handover waiting) or would end the one background
    session that has handed over; not where two or more are alive and the duty is stale, none is alive, the listing could not be read (a fresh duty
    is sent all the same), or for bernstein's own and a conductor's. A Restart is `ok` where its Stop is, and not for a feeler, a dormant session or a
    project with nobody on duty and no session alive. podium draws the strip's symbols from it.
  - `live_listing`, beside `root`: `{"read": true, "why": null}`, or `false` with the reason.
  - `live_elsewhere`, beside `root`: the sessions alive in a folder that is no listed mailbox's folder,
    oldest first, each `{"folder", "name", "status", "kind", "started", "pid"}`; `[]` when there is none,
    `null` when the listing could not be read. A session opened in the wrong folder shows here. The text
    form does not show it, nor the model, effort or reply.
  - `server_waits` (since 10 December 2026; `--json` only): what the project waits on, on the rented server, from
    the Mac's own process listing (`PS -axo pid=,ppid=,etime=,command=`, one run): a list, `[]` when nothing,
    each `{"what": "card" or "server", "job", "tool", "pid", "since"}`; `null` when the listing could not be
    read. "card" is server-tools' `server-card run`, `server-card wait N` (job N), `server-card reserve … --wait`
    and `after-job … --card-job N` (job N); "server" is `after-job` otherwise, `server-run` and `server-copy`. A
    wait is the project's when it descends from a session alive in its folder, or names it with `--who`; a
    wait inside another (a shell running one) counts once. Nothing of server-tools is ever run.
  - `server_waits_listing`, beside `root`: `{"read": true, "why": null}`, or `false` with the reason.
  - **With `--server`** (since 10 December 2026; with `--json` only, else exit 2): `server`, beside `root`, says what
    is known of the rented server with no AWS key: `{"set_up", "asked", "up", "up_why", "state", "state_why", "queue",
    "queue_why"}`. `up` is what server-tools' `SERVER_TOOLS/server-up --json` printed (20 seconds at most); `state`, the
    file `aws-server-state-NAME.json` that `aws-server` keeps beside `SERVER_SETTINGS`; `queue`, only while `up` says
    "up", from `SERVER_TOOLS/server-card status --json` (45 seconds at most): `{"running", "waiting", "reservation",
    "idle_since"}`. Each part that cannot be read is null with its `_why`. Each row gains `card_places`, `[{"job",
    "place"}]` (0 on the card, 1, 2, … waiting), null when the queue was not read. With `SERVER_TOOLS` or
    `SERVER_SETTINGS` empty, `set_up` is false and nothing is run. Both commands are given `SERVER_TOOLS_SETTINGS`;
    nothing else of server-tools is ever run, and nothing is written.

  **If the listing cannot be read** (`claude` is not found or cannot be run, it fails, it gives no
  answer in five seconds, or it prints anything but a JSON array), `conduct status` prints exactly what
  it printed before this was built, with no such field on any line and every `live` and `live_note`
  `null`, exits 0 as ever, and says so in one line on standard error:

  ```
  conduct status: the listing of live sessions could not be read (claude was not found): nothing is said of which sessions are alive.
  ```

  `conduct` runs `claude` with `agents --json` and nothing else. It never stops, archives, opens or
  writes to a session.

### conduct ring: the doorbell after any message

`conduct ring <project> [<project> ...]`, or `--all` (every project but bernstein's own and a conductor's), is for after
bernstein has sent a message, by `lobster-mail send` or `notice`: it rings the session alive in each project's folder with
the doorbell's line, so that it reads its mail now, **busy, idle or waiting for an answer, at any pace** (a busy one's
line is queued behind its turn; one at a question or an approval reads it once that is answered). It sends nothing itself,
and rings each session at most once. `notice … --ring` does the same for each project it
has just sent a notice to. Run it with `--dry-run` first: it says "Would ring NAME's session (…) with this line: …", and
rings no one.

A project is passed over, in a line that says why ("Passed over: NAME: …"), when nothing from bernstein waits unread in
its mailbox (not with `notice --ring`, where the notice is what waits); when it is bernstein's own or a conductor's
mailbox; when its project cannot be read or runs as a Claude Cowork session (only the Mac's Claude Code sessions can be
rung); or when no session, or more than one, is alive in its folder.

```
$ ./conduct ring soups-tools stews-tools
Rang soups-tools's session ("soups-tools · 10 December", busy): the line is queued behind its turn.
Passed over: stews-tools: nothing from bernstein waits unread for it.
```

Exit 0; 2 for no project and no `--all`, both, or a project named twice; 3 for a project with no mailbox, before anything
is rung; 6 when a ring failed (not signed in, the one-shot failed or did something else) or the listing of live sessions
could not be read, said at the end, the others rung all the same.

**The login the doorbell uses** (18 December 2026, Request 89). The one-shot `claude -p` uses the `claude` command's own login, apart
from the desktop app's, and that login has a fixed end date (about four weeks after `claude auth login`). So:
- **`conduct ring --check`** says whether `claude` is signed in and when its login ends, from `claude auth status` alone (no model is
  called, no one is rung): `claude is signed in; its login ends 2027-01-15T06:56Z (in 27 d 3 h).` Exit 6, with the reason and the fix
  (`claude auth login`), when it is not signed in; 2 if a project or `--all` is given with it.
- A login that `claude auth status` says is not there (`loggedIn` false) now stops a ring even when the command exits 0, which it
  does for a lapsed login; the message is the same as for a command that fails, with that reason. A relaxed-pace session is then not
  rung and will not see the message until it is spoken to: the failure still says "Speak to that session in the app".
- A login ending within **`LOGIN_WARN`** days (3; 1 to 60) is said once at the start of any run that rings (`stop`, `dormant`, `wake`,
  `dream`, `restart`, `ring`), with the fix. A dry run asks nothing and says nothing of it.

**A session whose mail watch has ended is rung too** (21 December 2026, Request 116). `conduct stop`, `dormant`, `wake`, `dream` (and so
`restart`) used to ring only a session that was not on duty, or one at the relaxed pace; a session with a **fresh duty at the normal pace** was
taken to be watching, and was not. On 20 December a session read its mail, ended its turn and never started another `lobster-mail wait`: its
duty stayed fresh, the Stop was sent and not rung, and nobody saw it. Now such a session (on the Mac, not dormant, **alone in its folder and idle**)
is rung when **no `lobster-mail wait` or `checkin` for its mailbox is running** in the process listing (`ps`, read once for the whole run). One with a
watch running, a busy one (it will end its turn and start one), one of several sessions, a dormant one and one held by Cowork are not rung, as
before. If the processes cannot be listed, the session is rung all the same, and the dry run says so ("The processes on this Mac could not be
listed, so whether NAME is watching its mail is not known: it would be rung all the same."). `conduct status --json`'s `offers` are unchanged
(a fresh duty is still sent the Stop). **One effect to know:** a session whose watch is a `lobster-mail wait` that names its mailbox only in
`LOBSTER_MAIL_AS`, not with `--as`, cannot be seen, so it is rung once more than it need be (one fixed line, no instruction).

### conduct restart: a fresh session that carries on

`conduct restart <project> [--brief FILE] [--wait SECONDS] [--dry-run]` restarts a project's session, when its context window
is high or it has got stuck, in three steps, each with a line and the time:

1. **Stop** it exactly as `conduct stop` does (the doorbell too), and wait up to `--wait` seconds (default 600) for its
   handover. If the handover does not come: exit 5, the Stop left as sent, and nothing started.
2. **Start** the next exactly as `conduct start` does (global files, the Start message, the app's form with the first line
   for Squirrel to send), with a brief that begins "Written by bernstein's conduct restart at Squirrel's word." and "This
   session follows a restart. Carry on from your handover: do its next step without waiting to be told, unless it needs
   Squirrel's word, and ask him if it does.", then the text of `--brief FILE`, if given. The old session, which has handed
   over and may still be open waiting for its archive card, does not stop the start; but since the app may not show the
   new form while it closes a session in the same folder, the restart first waits up to `RESTART_GONE_WAIT` seconds
   (default 120), every 10, for the old session to leave the folder (`Waiting up to N seconds for its old session to leave
   its folder before opening the link.`, then `Its old session has left its folder, after N seconds.`). Still alive at
   the limit: `Its old session is still alive after N seconds: opening the link anyway.`; the listing unreadable: a line
   saying so, and it goes on. An old session gone with its handover is not waited for or mentioned (Settled 208).
3. **Wait for Squirrel to open it**: up to `RESTART_OPEN_WAIT` seconds (default 900), every 10, for a session that was not
   alive before the Start: in the project's folder, `Started, in the right folder: "NAME".` and exit 0; in another folder,
   a line saying so, and the wait goes on. If no new session is alive anywhere `RESTART_REOPEN_WAIT` seconds (default 60)
   after the link was opened, it opens the same link once more, only once and never with a second Start: `No new session
   is alive N seconds after the link was opened: opened the same link once more (no second Start).` (not where the
   listing cannot be read, nor after a session has appeared in another folder). None: exit 8, with the link to open it
   again, `RESTART_OPEN_WAIT` counted from the first opening. A project that runs in Claude Cowork ends at step 2: its new
   session cannot be seen from the Mac.

It refuses (exit 3, nothing sent) a conductor, a feeler (finished with `conduct finish`, not restarted), a dormant session
(speak to it first), and a project with nobody on duty and no session alive in its folder (that is a plain `conduct
start`); exit 2 for a `--wait` under 1 or a brief that cannot be read. `--dry-run` says what each step would do, sends
nothing and opens nothing.

### conduct cancel: take back a Stop or a Restart that was not wanted

`conduct cancel <project> [--no-ring] [--dry-run]` (Request 116) is for a Shut down or a Restart pressed by mistake, from podium's strip or from
Terminal. It does three things, in this order, and each only if it applies:

1. **Ends** a `conduct stop` or `conduct restart` still running for the project: found in the process listing as a program called `conduct`,
   then `stop` or `restart`, then the project's name as a word of its own (another project's name, a longer or shorter one, `conduct start`,
   `conduct status`, a watch and any other process are never touched). It sends SIGTERM and looks once a second for three seconds; one that is
   still there, or that cannot be signalled, is said (exit 5) and **nothing is sent**.
2. **Sends** the project's mailbox, as `bernstein`, **"Stop withdrawn: carry on"**: "The Stop of 09:12Z (ID) is withdrawn at Squirrel's word: do
   not hand over because of it; carry on as before it came; close both with `done`; keep your timer and your mail watch." (the Stop is the
   newest message from `bernstein` in its mailbox, unread or claimed, beginning "Stop: hand over", sent in the last hour; a Restart's Stop is
   one). **Not twice:** a Stop that a notice of this kind already takes back (sent at or after it) is said to be withdrawn already, and
   nothing more is sent (a process still running is still ended).
3. **Rings** the session as `conduct stop` does (`--no-ring` sends and rings no one; see "the doorbell" and, since Request 116, a session
   whose mail watch has ended).

It refuses, exit 3 and nothing done: bernstein's own session and a conductor's; a mailbox that is not there; **a session that has handed over
already** (a Stop cannot be taken back then: "A Start is the way on"); and a project to which no Stop or Restart was sent in the last hour and
for which none runs. With a process running but no Stop sent, the process is ended and no withdrawal is sent (exit 0). A process listing that
cannot be read is said, the withdrawal is still sent, and the exit is 4 (nothing was ended: end it yourself). A ring that failed is exit 6 after
the withdrawal was sent. Exit 2 for a bad form (no project, `--all`, a second project, a shortened flag). `--dry-run` says each process it would
end, the notice it would send (whole) and whether it would ring, and does none of it. A real run, by hand, against scratch folders:

```
$ conduct stop cancel-tools --wait 60 --no-ring &       # a Stop is sent and the wait begins
$ conduct cancel --dry-run cancel-tools
Would end conduct stop cancel-tools (process 36200).
Would send to cancel-tools, as bernstein, subject "Stop withdrawn: carry on":

The Stop of 20:45Z (2026-12-21-2045-bernstein-stop-hand-over) is withdrawn at Squirrel's word: do not hand over because of it; carry on as before it came; close both with `done`; keep your timer and your mail watch.

Dry run: nothing was ended, sent or rung.
$ conduct cancel cancel-tools
Ended conduct stop cancel-tools (process 36200).
Sent the withdrawal of the Stop of 20:45Z (2026-12-21-2045-bernstein-stop-hand-over) to cancel-tools.
```

**On podium's strip** (see "podium"): while a Shut down or a Restart that podium sent is under way, and until the session has handed over, its
entry has a **Cancel** button (no question: it takes back what was just pressed). It runs `conduct cancel NAME` (with the ring) in a thread of
its own, the entry says "cancelling, telling its session", and when `conduct stop` or `conduct restart` ends by the signal the entry says
**"cancelled"** and so does the log: `(cancelled)` where it said `(exit -15)`, **whoever sent the signal** (a `conduct cancel` from Terminal
too). A refusal by `conduct cancel` is said on the entry as a failure in its own words ("cancel failed (exit 3): ... handed over already ...").
Once a restart's words are "handed over, starting the next" there is no Cancel.

### conduct tokens: a project's token use and estimated cost over a period

`conduct tokens PROJECT [PROJECT ...] | --all [--from TIME] [--to TIME] [--json]` adds up what the replies of a project's
Claude Code sessions used over a period, from their transcripts in `APP_TRANSCRIPTS`, by kind of token, with an estimate in
dollars. It reads only: the transcripts, the prices file and, for `--all`, the duty listing. It writes and sends nothing,
so it has no dry run. Whoever asks works out the period (when a piece of work began, say); the command does not.

- **The period** is from `--from` up to, not including, `--to`: each a time in UTC, `YYYY-MM-DDTHH:MMZ` (seconds allowed)
  or `YYYY-MM-DD` (midnight). No `--from`: from the first reply; no `--to`: up to now.
- **Which transcripts:** every session started in the project's folder or a folder inside it (its checkout, say),
  restarts and background sessions included, and their helper agents (`<session>/subagents/`). A session is matched by
  the working folder its transcript records, so `soups` never takes `soups-tools`' sessions.
- **Each reply is counted once:** Claude Code writes a reply as one line for each of its parts, each repeating its figures,
  and a resumed session may copy earlier replies; so a reply is counted by its message id, across all the project's
  transcripts.
- **What it says:** a first line with the period and the prices; then for each project `PROJECT: N replies in N sessions
  and N helper agents; input N, cache read N, cache write 5m N, 1h N, output N; about $N; earliest reply TIME` (the
  earliest reply found at all, so a period that reaches back past what Claude Code has kept shows); `all: …` for several.
  `--json` gives the same figures, and per model.
- **Dollars, estimated:** from the file `TOKEN_PRICES` names (default `~/.bernstein/token-prices.conf`): a line
  `DATE=YYYY-MM-DD` (when the prices were read) and one line a model, in dollars per million tokens:

      DATE=2026-12-13
      claude-opus-5-5 input=5 output=25 cache_read=0.5 cache_write_5m=6.25 cache_write_1h=10

  (example figures only). A model with no line is named and left out of the dollars, never guessed. No file: tokens
  only, and the first line says so. What a plan is billed is not this estimate.
- **Said, not hidden:** a project that runs in Claude Cowork (its files hold no token figures), one with no transcripts,
  a mailbox with no project (`--all`), and lines that could not be read or replies not the shape expected (not added in).

Exit 0; 2 for a bad argument or a prices file that cannot be read or is wrong (the line is named); 3 for an unknown
project; 4 when `APP_TRANSCRIPTS` cannot be read.

### conduct usage: the weekly allowance, its burn rate, and the strip on podium

The weekly allowance's percent and reset time exist only in the app's usage tool, which no program can call. So a session that
has the tool hands each reading over, and everything between readings is worked out from dollars, which come from the transcripts
on disk (as `conduct tokens` counts them) and cost nothing against the allowance.

```
conduct usage record --weekly PERCENT --resets TIME [--fable PERCENT] [--spent AMOUNT] [--cap AMOUNT] [--credits AMOUNT]
                     [--currency GBP] [--source TEXT] [--dry-run]
conduct usage [--json]
```

- **`record`** appends one line to `USAGE_READINGS` (default `~/.bernstein/usage-readings.jsonl`; the folder is made), with the time
  from the clock. `--weekly` and `--fable` are whole numbers from 0 to 100; `--resets` is `YYYY-MM-DDTHH:MMZ` (or a date) and must
  be after now; amounts are plain numbers of 0 or more; `--currency` is three letters; `--source` is free text, one line of at most 80
  characters, saying who recorded it (kept with the reading, used in no sum). `--dry-run` says the line and writes nothing, not even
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
  transcripts) says "no figures", never zero. A line of the file that cannot be read is named and left alone. `--json` gives the
  same as fields, with `file` and `prices`.
- **The strip on podium** is a line under the time, from `conduct usage --json`, asked at most every `USAGE_CACHE` minutes (5; 0 asks
  at every refresh; a new reading shows within that time) and kept between; a failure of `conduct usage` is said on the strip and
  is not kept; the rest of the page goes on. With no reading it says "no usage reading yet: bernstein records one when it reads
  the usage tool". It never records a reading and has no button that does.
- **The Fuel block on podium's strip** (Requests 109 and 110, said in less and in a bigger font by 112 and 114): the first thing on the strip, above every
  group and above the page's own small link, always (no session open, `conduct status` failing, a question open on an entry), and it scrolls with the strip.
  From the same `conduct usage --json`, one under another: (1) **the per cent left**, the largest thing in the block ("77%" at 32 px, bold, with a smaller
  "left"), and beside it one state: **"under budget"** (more left than an even week would have), **"on budget"** (within 5 points of it) or **"over budget"**
  (less); where the state does not fit beside the figure it goes on a line of its own, and nothing is made smaller; at 100% used it says "Used up" instead,
  with "Credits: £43 left" (or "Using credits"); (2) **a gauge** with a mark where an even week would be; (3) **"$24/hr · $316/day"** (the last 3 hours; the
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
  (a number over 0, default 1.33), `USAGE_CACHE` (minutes, 0 to 60, default 5).

Exit 0; 2 for a bad argument, a reading not right, or a prices file wrong; 3 for an unknown project; 4 for transcripts, the duty
listing or the readings file that cannot be read, or written. The percent only comes from the app's tool: until a session records it,
the figures between readings are estimates, and a reading of a past week gets no projection.

### Token budgets: what a session reads (Request 90, parts C and D)

What a session reads is the factory's main cost: its start-up reading, and every reply after it, which reads the whole
conversation again. `conduct` asks lobster-tools' `session-check context --json --measures` for each session it looks at and
passes on five more whole numbers in the figure (`conduct status --json`'s `context`), from the main conversation only:

- `requests`: how many requests the session has made, each counted once.
- `startup`: the size of the first request that ended its turn (input, cache creation and cache read tokens, the app's fixed
  part included): the end of the start-up routine, or an early question. `null` until one has.
- `latest`: the same total for the newest request. `growth`: `latest` less `startup`; negative after a compaction, shown as
  it is; `null` when `startup` is. `read`: every request's total added up, the tokens the session has read in all.

A session whose figure cannot be told, or has no measures, has none of this and is never marked.

**The budgets** are two settings, `STARTUP_BUDGET` (90000 tokens) and `REQUEST_BUDGET` (250000), each a whole number from
1,000 to 100,000,000. A start-up above `STARTUP_BUDGET` is *over*, and from a fifth more (108,000 at the default) *over by
20%*; a latest request above `REQUEST_BUDGET` is over; exactly at a budget is not over. Nothing is stopped or sent to a project: it
is said to bernstein, and by bernstein to Squirrel.

- **`conduct status`** (text and `--json`; the text form now asks `session-check` too, once for each live session) adds to a
  session's line `  tokens: start-up 143,727, latest 308,744, growth +165,017, read 30,706,507 in 141 requests` and, in capitals,
  `  START-UP OVER BUDGET: 143,727 of 90,000 tokens, OVER BY 20%` and `  REQUEST OVER BUDGET: 308,744 of 250,000 tokens`.
  `--json` gives the five measures in `context` and, with them, `budget`: `{"startup": 90000, "request": 250000,
  "startup_over": true, "startup_over_by_20": true, "request_over": true}`.
- **`conduct waiting`** reads `claude agents --json` and `session-check` too, and lists the sessions that are over first:
  `Sessions over their token budget:` and a line for each project, then a blank line. `--json` has `over_budget`, a list (empty when
  none) of `{project, session, startup, latest, marks}`. A listing of live sessions that cannot be read is said on standard error
  and the rest of the report is whole.
- **podium** shows, beside a session's context bar, `95,000 start-up · 120,000 latest`; a session over a budget is red, with a
  border, and says `START-UP OVER BUDGET`, `OVER BY 20%` or `REQUEST OVER BUDGET` in capitals, so it is not marked by colour alone.
- **`conduct watch`** (in `--problems` mode too) says, as a new line the first time, `its session "NAME": START-UP OVER BUDGET:
  95,000 of 90,000 tokens`, again if the start-up goes over by 20% (`..., OVER BY 20%`), and `REQUEST OVER BUDGET: ...` for a
  request, which is said again if a compaction brings it back within the budget and it goes over a second time. `--json` gives the
  kind `budget`.

`new-lobster --check-template` and `conform` hold the template's own files to a size budget: see "Checking the template".

### conduct watch: return the moment a task's path needs attention

`conduct watch <project> [<project> ...] [--card] [--problems] [--timeout SECONDS] [--json]` is for running as a background command
while a task is under way across several projects: it looks every `WATCH_EVERY` seconds (default 10) and returns the
moment something on that path needs attention, so that the session that runs it is woken only then. It reads only. For
each project named, these are the events, each said in one line, `PROJECT: what (since TIME)`:

- **waiting**: a session alive in its folder is listed by `claude agents --json` as waiting for Squirrel, at a question,
  a plan to accept or an approval (the transcript says which, and since when).
- **asked**: a session alive there is idle, and its last reply ends with a question mark. None of its words are printed.
- **mail**: a message from it waits in bernstein's new mail (read with `lobster-mail check --as bernstein --json`,
  which reads only).
- **not-watching**: its session is alive but not watching mail: its duty is stale (not at the relaxed pace, where that is
  normal, nor dormant). Once for each spell.
- **unread**: a message has waited unread in its own mailbox (`lobster-mail check --as PROJECT --json`, which only
  reads) for more than `MAIL_UNREAD_WARN` minutes (default 10) by its Date, at the normal pace; half that at eager; never
  at relaxed: `mail waits unread for N minutes: "SUBJECT" from SENDER`. Once for each message.
- **context**: a session alive there has reached a level of its context window, from `session-check context` as `conduct
  status` gets it (one program run for each live session at each look; if it cannot be run, one line says so, once, and
  nothing is said of the figure): `its session "NAME" is at N% of its context window`, once at `CONTEXT_WARN` (60) and once at each 10
  more below 100 (70, 80, 90), at the highest level reached. A new session starts afresh; after a compaction the levels
  are said again as it climbs. `--json` gives `percent` too.
- **budget** (Request 90): a session alive there is over `STARTUP_BUDGET` or `REQUEST_BUDGET` (from the same run of `session-check`, so
  no further program is run): `its session "NAME": START-UP OVER BUDGET: 95,000 of 90,000 tokens` (with `, OVER BY 20%` when the start-up
  is a fifth over, said once more when it gets there) or `REQUEST OVER BUDGET: 300,000 of 250,000 tokens`. Said in `--problems` mode too.
  Nothing is said of a session whose measures are not known.
- with **`--card`**, asked every `WATCH_CARD_EVERY` minutes (default 2), only while `server-up` says the server is up,
  only the waits that are obstacles: a short job of the project (short as the card says in its `status --json`; from an
  older card that does not say, its size at most `CARD_SHORT` minutes, default 30, said once on standard error; a
  `CARD_SHORT` line left in the settings while the card says is named once as ignored)
  waiting more than `CARD_WAIT` minutes (default 10) behind a running
  long job that can be stopped, outside the long-jobs window, which card should have stopped for it; and, as `card:`,
  nothing running for more than `CARD_WAIT` minutes while jobs wait that are not held for the window. A long job waiting
  its turn, or a job behind one that cannot be stopped, is never said.

```
$ ./conduct watch soups-tools --timeout 3
conduct watch: nothing needed attention in 3 seconds (soups-tools)
$ ./conduct watch soups-tools --timeout 3
soups-tools: mail to bernstein: "Re: Request 1: done" (since 2026-12-12T09:28:25Z)
```

**`--problems`** says only what is wrong: `unread`, `not-watching`, the card's lines, sources that cannot be read,
`context` only from `PROBLEM_CONTEXT` (80) and 90, and two kinds of its own: `question-waiting`, a session at a question,
a plan or an approval, or idle on a question, for more than `QUESTION_WAIT` minutes (60), said once a wait with how long
(`its session "NAME" has waited 61 minutes for Squirrel at a question`); and, with `--card`, `card job over its limit`, a
job still running more than a minute past its limit, which card should have ended itself. Left out: younger questions,
mail to bernstein, and the lines about Cowork projects. Without it nothing changes.

Each event is said once. What has been said is kept in `WATCH_STATE` (default `~/.bernstein/watch-state.json`), the one
file it writes, so a watch run again after an event says only what is new, and a state that goes and comes back (a
question answered, then another asked) is said again. A state already true when a watch starts is said at once, unless an
earlier watch said it. `--json` prints `{"events": [{"project", "kind", "what", "since"}], "unread": [{"source", "why"}],
"timed_out"}` in place of the lines.

A source that cannot be read (the duty listing, the listing of live sessions, bernstein's new mail, the card) is said on
standard error once, "conduct watch: SOURCE cannot be read (WHY): going on with the rest", and the watch goes on. A
project whose session runs in Claude Cowork is said at the start: only its mail (and the card) can be watched from the
Mac. It never sends, rings, sets a status or pace, takes a duty, or stops or requeues a job; it has no dry run.

Exit 0 when something needs attention; 5 when `--timeout` (default 2700 seconds, 0 for never) ran out first; 2 for no
project, a negative timeout, or `--card` without `SERVER_TOOLS` and `SERVER_SETTINGS`; 3 for a project it cannot find,
before anything is read.

## podium: a page showing every session, with buttons

```
podium [--port N] [--no-open]
```

**Four pages (since 19 December 2026, Request 94).** podium is four pages that link to each other under the same four words at
the top, each link carrying the token: **Now** (the front page, `/`), **Projects** (`/projects`), **Fuel and server** (`/fuel`) and
**Activity** (`/activity`). Nothing it showed before is gone; it has moved. What the rest of this section says of the one page is
now the **Projects** page, but for the usage strip and the server line, which are on **Fuel and server** with each live session's
context window and token budgets, and the runs of podium's own commands, which are on **Activity**. Each page makes itself again every 15
seconds (from `/view?page=now`, `projects`, `fuel` or `activity`; `/view` alone is the one whole view as it was), keeping your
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
nothing (two sessions alive with a stale duty, none alive, bernstein's own, a conductor's), no Restart on a feeler or a dormant session. Where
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
  "What is running under it is not known."), then **Shut down**/**Restart** and **Cancel**. The words are text, never markup. The page
  makes the question again at every refresh and keeps only which project and verb is open, so the refresh neither closes it nor moves it to
  another entry, and the focus stays on the same button. If the session has gone by then, a line at the top says "NAME: its session has
  gone: nothing was sent." Nothing is refused because something is running: it is your choice.
- **Sent at `POST /strip`** (the token in the body, as `/run`): `{"action": {"verb": "stop" | "restart", "project": NAME}}`, answered at
  once with 202 (`{"started", "project", "command"}`), 400 for what podium will not send (bernstein, a conductor, a feeler's restart, a
  name not in the last listing, any other key), 409 when podium is already working on that project. `/run` is as it was, and refuses
  `restart` ("podium sends a restart from the strip only").
- **At the same time.** The action runs in a thread of its own, `conduct` started with its output read a line at a time, and holds no lock
  of the page's: the other entries, the Stop and Start buttons on Projects and a second restart of *another* project all work meanwhile.
  The one rule: a project has **one action at a time**, whether it came from the strip or from Projects; a second is 409 ("podium is
  already working on NAME (restart): wait for it to finish"), and an action on everything waits for none to be running. `conduct` is
  stopped, and the entry says so, after 5 minutes (Shut down) or an hour (Restart).
- **What happened is said on the entry,** under its link: Shut down: "shutting down", "shut down"; Restart: "stopping, waiting for the
  handover", "handed over, starting the next", "waiting for you to send the form", "restarted"; a failure: "restart failed (exit 5): " and
  conduct's last line (cut at 140 characters; the whole output is in **Activity** and the log). A success stays for 10 minutes, a failure
  for 60 or until the next action on that project. While one is under way the entry has no symbols. **An action whose entry has gone**
  (the usual end of a Shut down) is said in a section "Just now" at the foot of the strip, with the project's name ("NAME: shut down. Its
  session has gone."), so a failure's words are never lost with the entry. These words are in memory only: a podium that is stopped
  in the middle of a restart forgets them, but the `conduct restart` it started carries on by itself; look in the project.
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
  last real reply ends in a question; or it is idle and its status waits for the user. The longest wait is first.
- **Waiting on a project:** idle, and its status names projects (lobster-tools' Request 95: `waiting_for` in `lobster-mail`'s
  `reported`); empty until a session reports one. A session that waits on you and on projects is shown once, under Needs you, with the
  projects it also waits for.
- **Working:** the listing says busy (a wait it also reports is said small beneath).
- **Idle:** how long since its last real reply, and, when it runs a job of its own (a download, a build: not its mail watch), that
  and for how long.

Each session has **Open** (the app's own link). A session that waits for a project is **one sentence**: `waiting for stews-tools: the new
spoon · 40 min` (under Needs you: `which spoon · also waiting for stews-tools · 40 min`), each project's name a small link: it opens that
project's session where one is alive, is a Start (the same dialog as on Projects) where none is, and is plain text where the project has no
mailbox, cannot be started or has no link to open. A project waited for is never a line of its own. A timer's "Keep-warm check" turns are looked past: they neither hide a question nor make a
session look newly active. The foot says how many projects have no session open, whether the server is up and the week's
allowance, and one short line, linking to Projects, when something is wrong there (a session ended without a handover, a listing that
could not be read). A listing that cannot be read is said, never shown as "nobody". No word of a transcript is on the page: only a status
a session reported itself.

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
  your Terminal: Ctrl-C or closing the window stops it. Nothing starts at login and nothing is left
  running.
- Every address needs the token in the link, which is new each run, so no other page in your browser
  and no other program can read it without the link. Without the token the answer is 403.
- It only ever runs `conduct` (the one beside it): `conduct status --json` each time the page is made,
  and the verb you sent, as a list of arguments, never through a shell. It never runs
  `lobster-mail` itself, so every refusal and every message is `conduct`'s own.
- It writes only two things: the log, added to and never written over, and a brief you typed, as a
  temporary file while `conduct` reads it, removed straight afterwards.
- It acts only on a mailbox in the listing it last showed, only with the verbs and options above, only
  one action at a time (a second while one runs is told "busy").
- `--port N` (or the setting `PODIUM_PORT`, 8417 unless set; 0 for any free port) says where to serve.
  If that port is in use, a free one is used and podium says so.
- `--no-open` prints the link without opening the browser. If the browser cannot be opened, podium
  says so and serves all the same.
- If `conduct status` fails, the page shows its message in place of the cards and tries again at the
  next refresh; if podium itself has stopped, the page says so.
- Addresses: `/` the page, `/view` the part that is made again, `/status` what `conduct status --json`
  printed (502 with the reason when it failed), each answering GET with `?t=<token>`. The buttons POST
  JSON to `/run` (`{"t": token, "action": {…}}`), which runs the action; there is no `/preview`.

| Code | Meaning |
|---|---|
| 0 | Stopped (Ctrl-C), having served |
| 2 | Bad arguments or settings |
| 4 | It could not start serving (the message says why) |

## conform: what an existing pair or claw lacks

```
conform <non-code> <home claw>
conform <lone claw>
conform <conductor> <its claw>
conform --all [--json] [--sizes]
conform <non-code> <home claw> --sizes
```

`conform` reads an existing pair and lists, half by half, what it lacks against the template; it
changes nothing.
**What a session loads at its start** is noted for every checked project, in bytes and never a word of content: its
`CLAUDE.md`, the shared rules it loads (`LOBSTER-RULES.md` and `START-HERE.txt`) and its Claude Code auto-memory (every
file under `APP_TRANSCRIPTS/<the folder's path, each character that is not a letter or a digit as ->/memory/`; absent
is 0). A `CLAUDE.md` over `CLAUDE_MD_WARN` bytes (default 40,000) or a memory over `MEMORY_WARN` (default 20,000) is flagged
under the project with `  large: CLAUDE.md is 41,000 bytes, over the 40,000 of CLAUDE_MD_WARN`: a note, never a gap,
so it changes no exit code. A global file the template's `common/budget` caps (a file in its `common/global-files`; only the budget's general lines count) and that is over the cap is flagged the same way, `  large: LOBSTER-RULES.md is 31,000 bytes, over the 30,000 of the template's budget (common/budget)`. `--sizes` adds under each project `  start-up: CLAUDE.md N, rules N, memory N, total N bytes`,
and with `--all` a table of every project, largest total first, before the last line; `--json` gives each half a
`large` list (when there is something to flag) and, with `--sizes`, a `startup` object with the four figures.
**The plan and the diary** are flagged the same way when they are over their limits, `  large: DIARY.md is 462,268 bytes, over
the 100,000 of DIARY_MD_WARN`: a note, never a gap. They are the `PLAN.md` and `DIARY.md` in the project's own folder (for a
public tools project the outer folder, never the checkout). `--sizes` adds a line for those that are there, `  plan and diary:
PLAN.md 120,000, DIARY.md 462,268 bytes (read in parts: not in the start-up total)`, and with `--json` a `papers` object
(`plan_md`, `diary_md`, `null` for one that is not there); neither counts in the start-up total or marks its table "(large)".
The limits are lobster-tools' own, so that there is one figure: `PLAN_MD_WARN` and `DIARY_MD_WARN` in its settings file, which
`LOBSTER_TOOLS_CONF` in `~/.bernstein.conf` names (default `~/.lobster-tools.conf`). Each is a whole number of bytes, commas or
underscores allowed, 100,000 where there is no file or no such line; a file exactly at its limit is not over. No other line of that
file is read. Anything else there is exit 2 before anything is checked: `conform: /Users/you/.lobster-tools.conf: DIARY_MD_WARN is
"lots": give a whole number of bytes, such as 100000`. With one name it checks a lone claw alone, as a code half with an empty SISTER,
and ends "The claw is in line." In a pair's check, a home claw whose `lobster.conf` has an empty
SISTER is a lone claw serving this project among others, and is checked as one. A conductor and its
claw are checked as "A conductor and its claw" above says; either of the two named alone is exit 2,
saying to name both. It finds each half
where `conduct` looks (one subfolder down included), then checks: `lobster.conf` (readable, with the right KIND, SELF and SISTER and a MODEL
and EFFORT), for a non-code project every claw in CLAWS present in the code folder, `START-HERE.txt`,
`.claude/settings.json` with the `lobster-mail start` hook passing this mail root to `--root` (and, for a
tools project or a ganglion on the Mac, the template's script guard: "The script guard" below; and for those and a
feeler on the Mac, the template's compaction hook: "The compaction hook" below),
`inbox/README.md`, CLAUDE.md having each section the template's CLAUDE.md for that half takes from
`common/sections/` and each heading naming the pair, the Inbox and Mail sections in the template's
exact wording (blank lines aside), every folder named in FOLDERS present (and none named by a tools
project), a `SESSION` that is `cowork` or `code` and only on a non-code project (which is then checked
against the files rendered for that kind of session), a git repository, the mailbox, and, for a public tools
project, none of the outer files (CLAUDE.md, PLAN.md, DIARY.md, START-HERE.txt, `lobster.conf`,
`inbox/`, `.claude/`, and the template's global files) inside the checkout. When the template names
global files, each must be in the project's folder and equal the template's render for that project:
one that is absent is `<file>, a global file the project lacks (conduct start adds it)`, one in other
words is `the template's current <file> (a global file: conduct start brings it up to date)`, a file of
the project's own where the template has a global file (the render names the template and the file
does not) is `<file>, a file of the project's own …` and something that is not a file in its way is
`<file>, where something that is not a file is in the way …`. The
render uses the ticket prefix in the project's own `backlog/config.yml` when it has one. A
template whose global file would read differently on another day is exit 4. For example, for a
pair brought into line:

```
$ ./conform training-video training-video-tools
training-video (non-code): /Users/sq/projects/non-code/videos/training-video
  in line
training-video-tools (code): /Users/sq/projects/code/videos/training-video-tools-code
  in line
Both halves are in line.
```

A gap is a line `missing: …`; a half that cannot be found, or is in two places, says so. Exit codes:
0 nothing missing, 1 something missing, 2 bad arguments or settings, 4 the template, or a project's `backlog/config.yml`, cannot be read.
Use it with `new-lobster --render-into` to bring an older pair into line.

### conform --all: every project in one run

`conform --all` finds every lobster project the settings can find and checks each once, in the form
that fits it. A project is a folder holding a `lobster.conf`, directly in the non-code or the code folder
or one folder down; hidden folders are left out, and a folder that is a project is not searched for
more. The blocks come in this order: each non-code project with the home claw its `SISTER` names; each
conductor with its claw; each feeler; then every tools project not yet checked, alone if its `SISTER` is
empty, otherwise as the tools half of the pair its `SISTER` names. A half checked in an earlier block
(a lone claw that is home to two projects) says "see above" the second time.

Each gap is one of two kinds, and the last line counts them apart:

- **`a start mends:`** a global file that is missing or behind the template, in any project: the
  project's next `conduct start` adds or replaces it, so nobody need act.
- **`missing:`** everything else, which nothing mends by itself. That includes a global file that is a
  file of the project's own, or has something else in its way: `conduct start` leaves it as it is.

```
$ ./conform --all
menus (non-code): /Users/me/projects/non-code/menus
  in line
menus-tools (code): /Users/me/projects/code/menus-tools
  in line

recipes (non-code): /Users/me/projects/non-code/eat/recipes
  a start mends: the template's current RULES.md (a global file: conduct start brings it up to date)
recipes-tools (code): /Users/me/projects/code/eat/recipes-tools-code
  a start mends: the template's current RULES.md (a global file: conduct start brings it up to date)

word-tools (code): /Users/me/projects/code/word-tools
  a start mends: START-HERE.txt, a global file the project lacks (conduct start adds it)
  missing: the mailbox word-tools in /Users/me/projects/mail

odd: cannot be checked
  /Users/me/projects/non-code/odd/lobster.conf is not plain UTF-8 text: save it again as UTF-8

bernstein: a mailbox in /Users/me/projects/mail with no lobster project
6 projects: 1 thing to bring into line, 3 more that a conduct start mends, 1 project that could not be checked.
```

A project that cannot be checked is listed with the reason and the run goes on: a name in two places,
a `lobster.conf` that cannot be read or is not UTF-8, an unknown `KIND`, a non-code project or conductor
that names no `SISTER`, a tools project that names a feeler as its sister, a project whose own Backlog
settings cannot be read. A half listed that way further down says "see below" where a pair names it. A
template that cannot be used still stops the run (exit 4). A folder in the mail root that is no found
project's mailbox is said in a line and counted nowhere.

`--json` prints the same as data: `blocks`, each a list of halves (`name`, `kind`, `folder`, `state`:
`checked`, `not found`, `cannot be checked`, `see above` or `see below`; `why`; `gaps`, each with
`missing` and `start_mends`), `mailboxes_without_a_project`, and `totals` (`projects`,
`nothing_mends`, `a_start_mends`, `cannot_be_checked`).

Exit codes with `--all`: 0 when nothing is of the second kind and everything could be checked (gaps a
start mends do not count); 1 otherwise; 2 `--all` with a project named, or `--json` without `--all`; 4
the template cannot be used. It reads only, and runs no other program.

## drop-backlog: take Backlog out of a project that never used it

```
drop-backlog [--dry-run] PROJECT [PROJECT ...]
```

Backlog used to be set up in every project. For one that has never held a ticket, `drop-backlog` moves
the whole `backlog/` folder into that project's `_to_delete/backlog-removed-<date>-<time>/`, so nothing
is lost and it can be put back by moving it back. It changes nothing else in the project and commits
nothing: the project's next session commits the removal, and its shared rules say "no tickets" from its
next `conduct start`. Run it with `--dry-run` first.

Everything is checked before anything moves, and one refusal stops the whole run (exit 3):

- a Backlog that holds any file besides its `config.yml` (a ticket, a draft, a decision, a document) is
  in use and is left alone; the message counts the files and names the first three;
- a project with anyone on duty, fresh or stale, is not changed under its session: stop it with
  `conduct stop`, or `conduct reset` if it is gone;
- a project that cannot be found, or is in two places, or whose `backlog` is a link.

A project with no `backlog/` already is passed over with a line. A project with no mailbox has nobody
on duty and is done like any other.

```
$ ./drop-backlog --dry-run recipes recipes-tools
recipes: would move /Users/me/projects/non-code/recipes/backlog to /Users/me/projects/non-code/recipes/_to_delete/backlog-removed-2026-11-14-1210/backlog
recipes-tools: would move /Users/me/projects/code/recipes-tools/backlog to /Users/me/projects/code/recipes-tools/_to_delete/backlog-removed-2026-11-14-1210/backlog
Dry run: nothing was moved.
```

Exit codes: 0 moved, would move, or nothing to remove; 2 bad arguments or settings; 3 refused, nothing
moved; 4 the duty listing could not be had, or a move failed (the message says which were moved).

## set-conf: set one line in a project's lobster.conf

```
set-conf [--dry-run] PROJECT KEY=VALUE
```

A project's `lobster.conf` says which tools projects and further folders its session is connected to
and which model and effort it must run on. `set-conf` changes one of those settings in one project:
`SISTER`, `CLAWS`, `FOLDERS`, `MODEL`, `EFFORT` or `SESSION` (a non-code project's kind of session,
`cowork` or `code`: "A ganglion on the Mac" above). It never changes `KIND` or `SELF`, which say what the
project is, and it knows no other key. Run it with `--dry-run` first.

```
$ ./set-conf --dry-run demo FOLDERS=/Users/me/models/voices
demo: /Users/me/projects/non-code/demo/lobster.conf
  is:       (no FOLDERS line)
  would be: FOLDERS=/Users/me/models/voices (added as the last line)
  the file as it is would be kept in /Users/me/projects/non-code/demo/_to_delete/before-conf-change-2026-11-14-1354/lobster.conf
Dry run: nothing was changed. After the real run demo is owed a notice by mail of the change.
$ ./set-conf demo FOLDERS=/Users/me/models/voices
demo: /Users/me/projects/non-code/demo/lobster.conf
  was: (no FOLDERS line)
  now: FOLDERS=/Users/me/models/voices (added as the last line)
  the file as it was is kept in /Users/me/projects/non-code/demo/_to_delete/before-conf-change-2026-11-14-1354/lobster.conf
Nothing was committed and nothing was sent: demo is owed a notice by mail of this change.
$ ./set-conf demo MODEL=fable
demo: /Users/me/projects/non-code/demo/lobster.conf
  was: MODEL=opus
  now: MODEL=fable
  the file as it was is kept in /Users/me/projects/non-code/demo/_to_delete/before-conf-change-2026-11-14-1354-2/lobster.conf
Nothing was committed and nothing was sent: demo is owed a notice by mail of this change.
```

What it changes, and what it leaves:

- **One line.** If the file has a line for the setting, the value on that line is replaced: everything
  up to and including the `=` stays, and so does the line's ending. If the setting is written on several
  lines, the last is changed, since that is the one `conduct` reads, and the output says so. If the file
  has no such line, `KEY=VALUE` is added as its last line. Every other byte stays as it was: comments, the
  order, CRLF line endings. (When a line is added to a file whose last line has no ending, that line
  gains one.)
- **The whole rest of the line is the value**, as `conduct` reads it: there are no comments after a
  value. Spaces at either end of VALUE are dropped. An empty value is allowed (`CLAWS=`).
- **Nothing to change** is said in a line, with exit 0, when the setting already reads as that value.
- **The file as it was** is copied first to `_to_delete/before-conf-change-<date>-<time>/lobster.conf` in
  the project's own folder (`-2`, `-3` for more in the same minute; never over an earlier copy). The new
  file is written beside the old one as `lobster.conf.set-conf-new` and renamed into place, so
  `lobster.conf` is never half-written. To undo a change, copy the kept file back.
- **Nothing else.** It commits nothing, sends no mail and writes nowhere else. Its last line reminds you
  that the project should be told by mail.

It refuses, changing nothing and leaving nothing behind (exit 3), each in a line of its own words:

- `KIND` or `SELF`, a setting it does not know, or a value with a line break in it;
- a project that cannot be found or is in two places; a folder with no `lobster.conf`; a `lobster.conf`
  that is a link, cannot be read or is not UTF-8;
- a value that would stop the project from starting: the file as it would be must pass everything
  `conduct start` checks (a `FOLDERS` entry that is not a folder or not a full path, `FOLDERS` for a
  tools project, a claw or sister that cannot be found, an empty `MODEL` or `EFFORT`), and `MODEL` must be
  one word and `EFFORT` one of `low`, `medium`, `high`, `xhigh`, `max`. Only the file as it would be is
  judged, so a setting that is wrong now can be put right;
- a project with anyone on duty, fresh or stale: stop it with `conduct stop`, or `conduct reset` if it
  is gone;
- a file already at `lobster.conf.set-conf-new`: look at it and move it away.

Exit codes: 0 changed, would change, or nothing to change; 2 bad arguments or settings; 3 refused,
nothing changed; 4 the duty listing could not be had, or the write failed (`lobster.conf` is as it was,
and what the run had made is taken away again, or named if it could not be).

## rename-lobster: rename a claw or a ganglion

```
rename-lobster OLD NEW [--github] [--facts-to FILE] [--dry-run]
```

It renames a lone claw (`SISTER` empty) or a ganglion, never one half of a pair (`NAME` and `NAME-tools`), a feeler or a
conductor. Every check comes first, and nothing is changed if any fails: NEW a good name and free as a folder, a mailbox
and a project; OLD with a mailbox; nobody on duty for it, nor for any project whose `lobster.conf` would change; no session
alive in its folder. Then, in order:

1. with `--github`, its repository on GitHub, by its name alone (`PATCH repos/OWNER/OLD`), with `GITHUB_TOKEN` from
   lobster-tools' `secrets run github --need GITHUB_TOKEN -- …`, so that nothing on the Mac moves if GitHub refuses;
2. its folder (for `OLD-code/OLD`, both levels);
3. its mailbox, moved whole, every message where it was;
3b. Claude Code's history for its folder (its transcripts and auto-memory under `APP_TRANSCRIPTS`), moved, never copied, to the
   new path's name when there is one (one already there for the new name is exit 3);
4. `SELF=` in its `lobster.conf`, the file as it was kept in its `_to_delete/before-rename-<time>/`;
5. every other project's `SISTER`, `CLAWS` and `FOLDERS` line that names it, each file kept the same way in that project;
6. with `--github`, its checkout's `origin` set to `git@github.com:OWNER/NEW.git`. Without it the remote is left, and
   the output says what to do once the repository is renamed.

What only its own session should change is listed, not touched: the files at the top of its folder that name OLD (with
how many lines), its package and `OLD.conf.example`, its users' `~/.OLD.conf`, and its `.venv`, which holds the old
folder's path and must be made again. Its global files come up to date at the next `conduct start`. Nothing is committed
or sent anywhere, and old mail is left as it is. `--dry-run` says each step and line as it would be; `--facts-to` writes a
block for it and each project changed, for `notice`.

```
$ ./rename-lobster soups-tools stocks-tools --dry-run
Would rename the folder: …/code/soups-tools -> …/code/stocks-tools
Would move the mailbox: …/mail/soups-tools -> …/mail/stocks-tools
Would change stocks-tools: SELF=soups-tools -> SELF=stocks-tools in …/code/stocks-tools/lobster.conf
Would change film: CLAWS=soups-tools other-tools -> CLAWS=stocks-tools other-tools in …/non-code/film/lobster.conf
Left for stocks-tools's own session:
  …/code/stocks-tools/CLAUDE.md names soups-tools on 1 line
  …/code/stocks-tools/soups-tools.conf.example
  its global files (LOBSTER-RULES.md, START-HERE.txt): the next conduct start brings them up to date
Dry run: nothing was changed.
```

Exit 0 done; 2 a bad name, flag, settings line or token (or `--github` with no origin naming OLD); 3 a project, kind or
name it will not rename, NEW taken (on the Mac or on GitHub), or a session on duty or alive; 4 the listing of live
sessions could not be read, or a step failed part way (it says what was done and what is left); 5 a program failed
(lobster-mail, git, curl) or GitHub would not rename it.

## promote-lobster: turn a feeler into a ganglion with a sister claw

```
promote-lobster [--public] [--facts-to FILE] [--dry-run] FEELER NEW-NAME
```

It turns any feeler that runs in a Claude Code session on the Mac (`SESSION=code`) into a ganglion (a non-code project) whose home claw
is a new tools project `NEW-NAME-tools`, **in place**: the feeler's folder, git history, files and results stay where they are. It
refuses anything but a feeler, a Cowork feeler, a feeler with uncommitted changes in git (commit first) or no mailbox, a name taken
as a folder, a mailbox, a project or Claude Code history (for NEW-NAME and for NEW-NAME-tools), nobody-on-duty and no-session-alive
failures (for the feeler and for any project whose `lobster.conf` would change), and a claw its `CLAWS` names that is not there. Every
check comes first, and nothing is changed if any fails. Then, in order:

1. **the claw** `NEW-NAME-tools`, as `new-lobster` makes the claw half of a pair: its folder (`CODE_DIR/NEW-NAME-tools`, or with
   `--public` `NEW-NAME-tools-code/` with the checkout inside), the template's code half with `SISTER=NEW-NAME`, `git init`, its
   mailbox, a first commit and its `.venv`;
2. **the folder**, renamed beside where it was (`NEW-NAME`); 3. **the mailbox**, moved whole;
4. **Claude Code's history** for the folder (its transcripts and auto-memory, under `APP_TRANSCRIPTS`), moved, never copied, to the
   new path's name, so a session there still has its memory and can be resumed;
5. **its `lobster.conf`**: `SELF`, `KIND=non-code` and `SISTER=NEW-NAME-tools`; every other line (SESSION, CLAWS, FOLDERS, MODEL,
   EFFORT) as it was; the old file kept in its `_to_delete/before-promote-<time>/`;
6. **every other project's `CLAWS` and `FOLDERS` line** that names the feeler, each file kept the same way.

Never touched: its CLAUDE.md, DIARY.md, `.gitignore`, `answered-questions.md`, its work and its results (carried with the folder,
never listed or read). **Its global files and hooks are brought by its next `conduct start`**, which adds `inbox/README.md`, brings
START-HERE.txt and LOBSTER-RULES.md to the ganglion's and puts the script guard in `.claude/settings.json`: the dry run says which
files, and `conduct start NEW-NAME --dry-run` shows it. The dry run also says what is left for its own session: the sections its
CLAUDE.md lacks as a ganglion's, the template's `.gitignore` lines it lacks, the files that name the feeler, and that Claude Code
will ask to trust the folder again. Nothing is committed or sent. **No `--github`** (the request names it): give the ganglion and
its claw their repositories afterwards with `new-lobster --github-only NEW-NAME` (private).

**Under its own name: `promote-lobster FEELER FEELER`** (NEW-NAME the same as FEELER) promotes the feeler **in place**, keeping its name,
for a feeler that has become a standing project and whose folder is named by things that cannot be changed (scheduled tasks, other
projects' readings). It makes the claw `FEELER-tools` (steps 1 and 5 above) and changes its `lobster.conf` to `KIND=non-code` and
`SISTER=FEELER-tools` (`SELF` and every other line as it was; the old file kept in `_to_delete/before-promote-<time>/`). **Not done:** no
folder rename, no mailbox move, no move of Claude Code's history (steps 2 to 4), no change to another project's `lobster.conf` (the dry
run says so: "No other project's lobster.conf needs to change: the name is the same."), and no list of files that name the feeler or
note about trusting the folder again (the path is the same). The checks are the same, and a feeler only (a ganglion, a tools project or a
conductor `gamma gamma` is refused, exit 3); the claw's name `FEELER-tools` must be free as a folder, a mailbox, a project **and as Claude
Code history** (the last is checked only in this form). The feeler's own folder, mailbox and history are of course not "taken". With a
different NEW-NAME nothing changes from what is described above.

**The dry run says when the real run would refuse** for a session alive or on duty, for both forms: the message then begins "would
refuse: " (`promote-lobster: would refuse: mac is on duty for quartermaster (last beat …): stop it with conduct stop first; nothing was
changed.`), exit 3. The real run's message is the same without those words. Other refusals read as before.

```
$ ./promote-lobster --dry-run driftwood driftwood
Make the claw driftwood-tools: …/code/driftwood-tools
Then: git init -b main; lobster-mail init driftwood-tools in …/mail; a first commit; the .venv.
Would change driftwood: KIND=feeler -> KIND=non-code in …/non-code/driftwood/lobster.conf
Would change driftwood: SISTER= -> SISTER=driftwood-tools in …/non-code/driftwood/lobster.conf
Would keep the file as it is now in …/non-code/driftwood/_to_delete/before-promote-2026-12-21-1949/lobster.conf
No other project's lobster.conf needs to change: the name is the same.
Left for driftwood's own session:
  its next conduct start (dry run it first) will: add inbox/README.md; bring LOBSTER-RULES.md, START-HERE.txt up to date; put in …
  .gitignore lacks, for its own session to add: ~$*, backlog/.locks/, inbox/*, !inbox/README.md, dreams/, …
Dry run: nothing was changed.
```

```
$ ./promote-lobster --dry-run driftwood qiang
Make the claw qiang-tools: …/code/qiang-tools
Then: git init -b main; lobster-mail init qiang-tools in …/mail; a first commit; the .venv.
Would rename the folder: …/non-code/driftwood -> …/non-code/qiang
Would move the mailbox: …/mail/driftwood -> …/mail/qiang
Would move Claude Code's history: …/.claude/projects/-…-driftwood -> …/.claude/projects/-…-qiang
Would change qiang: SELF=driftwood -> SELF=qiang in …/non-code/qiang/lobster.conf
Would change qiang: KIND=feeler -> KIND=non-code in …/non-code/qiang/lobster.conf
Would change qiang: SISTER= -> SISTER=qiang-tools in …/non-code/qiang/lobster.conf
Would keep the file as it is now in …/non-code/qiang/_to_delete/before-promote-2026-12-16-0236/lobster.conf
Left for qiang's own session:
  its next conduct start (dry run it first) will: add inbox/README.md; bring LOBSTER-RULES.md, START-HERE.txt up to date; put in …
  .gitignore lacks, for its own session to add: inbox/*, dreams/, …
  …/non-code/qiang/CLAUDE.md names driftwood on 1 line
  Claude Code keeps the trust of a folder by its path: it will ask again at the first session
Dry run: nothing was changed.
```

Exit 0 done; 2 a bad name, flag or settings line (a shortened flag is refused); 3 a project, kind or state it will not promote, a name
taken, uncommitted changes, a session on duty or alive; 4 the template cannot be used, the listing of live sessions could not be read,
or a step failed part way (it says what was done and what is left); 5 a program failed (git, lobster-mail, the duty listing).

## notice: one notice to several projects, each with its own facts

```
notice [--dry-run] --subject TEXT --body FILE [--facts FILE] [--keep DIR] [--ring] PROJECT [PROJECT ...]
```

When something is changed in several projects, each is told by mail what was changed, when, and where
the old copy is. `notice` sends that message to each project named, as `bernstein` (the mailbox
`conduct` sends from), with each project's own facts filled into the same body. Run it with `--dry-run`
first: it prints every notice whole, exactly as it would be sent, and sends nothing.

**The body** is a text file. A place to fill is written `{{NAME}}`, in capitals and underscores;
anything else in double braces is left as written. `{{PROJECT}}` is the project's name and `{{FOLDER}}`
its folder; every other name comes from the facts file. A value is put in once and is never itself
filled. The subject is sent as given.

**The facts file** (`--facts`) is JSON, one block a project, a name in capitals for each fact, each
value text:

```
{
 "demo": {
  "KEPT": "/Users/me/projects/non-code/demo/_to_delete/before-conf-change-2026-11-14-1555/lobster.conf",
  "KEY": "EFFORT",
  "WAS": "EFFORT=high",
  "NOW": "EFFORT=max",
  "WHEN": "14 November 2026, 15:55Z"
 }
}
```

Nobody need type one: `drop-backlog`, `set-conf` and `conduct start` each take **`--facts-to FILE`** and
write there what they did, so that what the notice says is what the command did. The file is made if
it is not there; otherwise the project's block is added or replaced and the others are kept. A dry run
writes nothing there. `drop-backlog` gives `KEPT` and `WHEN` for each project it moved; `set-conf` gives
`KEPT`, `KEY`, `WAS`, `NOW` and `WHEN` when it changed the file; `conduct start` gives `KEPT`, `FILES` and
`WHEN` when it replaced global files. A file there that is not a facts file, or a folder that is not
there, is exit 2 before the command does anything.

```
$ ./set-conf --facts-to facts.json demo EFFORT=max
$ ./notice --dry-run --subject "Notice: a trial of notice" --body body.md --facts facts.json demo
Would send to demo, as bernstein, subject "Notice: a trial of notice":

To demo, a trial.

In /Users/me/projects/non-code/demo the line EFFORT=high became EFFORT=max on 14 November 2026, 15:55Z.
The file as it was: /Users/me/projects/non-code/demo/_to_delete/before-conf-change-2026-11-14-1555/lobster.conf

Dry run: nothing was sent.
$ ./notice --subject "Notice: a trial of notice" --body body.md --facts facts.json --keep kept demo
Sent to demo: 2026-11-14-1555-bernstein-notice-a-trial-of-notice (kept as kept/2026-11-14-1555-bernstein-notice-a-trial-of-notice.md)
Sent 1 notice as bernstein, subject "Notice: a trial of notice".
$ ./notice --subject "Notice: a trial of notice" --body body.md --facts facts.json demo
demo already has this notice unread (2026-11-14-1555-bernstein-notice-a-trial-of-notice): it is passed over.
Nothing was sent: every project named already has this notice unread.
```

Everything is checked before anything is sent, and one fault means nothing is sent to anyone:

- exit 2: a subject of more than one line; a body or facts file that cannot be read or is not what it
  should be; `--keep` naming something that is not a folder; a project named twice;
- exit 3: an empty subject or body; a facts block for a project that is not named; a project with no
  mailbox; a place in the body with no fact for some project (the message names the place and the
  project; `{{FOLDER}}` for a project with no folder is one).

**Never twice.** A project that already has this very notice unread (a message from `bernstein` in its
`new/` with the same subject and the same body, by its `Body-SHA-256`) is passed over with a line, in a
dry run too. One it has already claimed or closed does not count.

**`--keep DIR`** writes each notice as it was sent to `DIR/<id>.md` (`From`, `To`, `Subject` and `Id`
lines, a blank line, the body), never over a file.

If a send fails, the run stops there with exit 4, naming those already sent, with their ids, and those
not attempted; nothing is retried. Run it again naming only those that did not get it. A message that
`lobster-mail` delivered without keeping bernstein's own copy (its exit 7) counts as sent and is said on
standard error. Exit codes: 0 sent, would send, or everyone already had it; 2 bad arguments or
settings; 3 refused, nothing sent; 4 a listing could not be had, or a send or a kept copy failed.

## manifest: prove what a run changed, and that it changed nothing else

```
manifest save FILE PROJECT [PROJECT ...]
manifest compare FILE [--expect-only PATTERN]...
```

Before a command that writes in projects, `manifest save` records every file of each project; after it,
`manifest compare` reads them again and prints exactly what differs. It reads the projects and writes only
the one FILE. It runs no other program, so there is no dry run.

```
$ ./manifest save ~/before.json recipes recipes-tools
recipes: 7 files in /Users/you/projects/non-code/recipes
recipes-tools: 5 files in /Users/you/projects/code/recipes-tools-code
Saved to /Users/you/before.json. Nothing else was written.
$ ./manifest compare ~/before.json
recipes: 2 differences
  moved:   backlog/config.yml -> _to_delete/backlog-removed-2026-10-18/backlog/config.yml
  moved:   backlog/tasks/re-001.md -> _to_delete/backlog-removed-2026-10-18/backlog/tasks/re-001.md
recipes-tools: 4 differences
  changed: DIARY.md
  changed: START-HERE.txt
  added:   recipes-tools/new.py
  gone:    recipes-tools/code.py
6 differences in 2 of 2 projects since 2026-10-18T09:40:00Z.
```

- **`save`** finds each PROJECT's folder as `conduct` does, so a public tools project's record is the
  folder around its checkout, with the checkout inside it. Every file under the folder is recorded by its
  path inside it: a regular file with its size and SHA-256 (read a mebibyte at a time, however large); a
  symbolic link as a link, with where it points, and never followed; a pipe or socket as "special".
  **Left out, at any depth:** folders named `.git`, `.venv`, `__pycache__`, `.pytest_cache` and
  `.ruff_cache`, and files named `.DS_Store` or `.git`. Everything else is in, `_to_delete/` and `inbox/`
  too. If anything is wrong, **no FILE is written**, so a record that is there is always a whole one: a
  project named twice, a FILE that is there already (it never writes over a file) or whose folder is
  not, or a FILE inside one of the projects (exit 2); a project that cannot be found or is in two places
  (exit 3); a file or folder that cannot be read (exit 4).
- **`compare`** reads the folders the record names (it needs no settings) and prints one line for a
  project with no difference, or a line for each difference: `changed:` (other bytes, or a file that
  became a link), `moved:` (gone from one path and at another with the same size and checksum, shown as
  `from -> to`), `added:` and `gone:`. Files of the same bytes are paired by the same file name first,
  then in order of path; an empty file is never a move. A file whose time changed and whose bytes did
  not is no difference. It writes nothing.
- **`--expect-only PATTERN`** makes the answer a plain yes or no. Every difference must be at a path
  inside its project that matches a pattern, and a move must match at both ends. A pattern is a shell
  pattern in which `*` also matches `/`, so `_to_delete/*` is everything under `_to_delete/`; give the
  flag once for each pattern, in quotes. For `drop-backlog`:

  ```
  $ ./manifest compare ~/before.json --expect-only '_to_delete/*' --expect-only 'backlog/*'
  recipes: 3 differences
    changed: CLAUDE.md
    moved:   backlog/config.yml -> _to_delete/backlog-removed/backlog/config.yml
    moved:   backlog/tasks/re-001.md -> _to_delete/backlog-removed/backlog/tasks/re-001.md
  3 differences in 1 of 1 project since 2026-10-18T09:40:00Z.
  Not expected (outside _to_delete/*, backlog/*):
    recipes: changed: CLAUDE.md
  ```

  When every difference is expected the last line is "Every difference is at an expected path (...)."
  and the exit code is 0.
- The FILE is JSON: `{"manifest": 1, "saved", "left_out", "projects": [{"name", "folder", "files":
  {"<path>": {"size", "sha256"} | {"link"} | {"special": true}}}]}`. It holds the names, sizes and
  checksums of a project's files, so keep it where the project's own files may be named.

| Code | Meaning |
|---|---|
| 0 | `save`: saved. `compare`: no difference, or with `--expect-only` only expected ones |
| 1 | `compare`: differences (with `--expect-only`, ones that were not expected) |
| 2 | Bad arguments or settings; `save`: FILE is there already, is inside a project, or cannot be written; `compare`: FILE cannot be read or is not a record `manifest save` wrote |
| 3 | A project cannot be found or is in two places; `compare`: its folder has gone |
| 4 | A file or folder in a project cannot be read: the message names it |

## local-history: a history for the folder around a public checkout

```
local-history [--dry-run] FOLDER [FOLDER ...]
```

A public tools project keeps its rules, plan and diary in the folder around the checkout, so that they
are not in the public history. That leaves them in no history at all. `local-history` makes a git
repository in that outer folder, with no remote, and commits what is there once, so that a file
emptied or written over by mistake comes back with `git checkout -- <file>`. The repository is on the
same disk as the files: it is not a backup.

It creates `.git` in each folder and changes no file that exists (it writes no `.gitignore`: what is
left out goes in the new `.git/info/exclude`). It never adds a remote and never pushes. Left out of
the history: every git repository inside the folder, by its path (the checkout); `.venv/`,
`_to_delete/`, `__pycache__/` and `.DS_Store` wherever they are; and the top-level `inbox/`.

Run it with `--dry-run` first. It checks every folder and says what would be committed and left out,
running no git:

```
$ ./local-history --dry-run ~/projects/code/demo-tool-code
Would start a local history in /Users/sq/projects/code/demo-tool-code: 4 files, 93 bytes, no remote.
  Largest: lobster.conf (56 bytes), DIARY.md (29 bytes), CLAUDE.md (6 bytes)
  Left out: demo-tool/ (a git repository), .venv/, _to_delete/, inbox/, tools/__pycache__/
  Duty: nobody is on duty for demo-tool.
Dry run: nothing was made.
```

The count is by this command's own rules; a `.gitignore` already in the folder may leave out more.
Without `--dry-run` the same lines begin "Started a local history in", and afterwards `git status
--short` in the folder prints nothing and `git remote` prints nothing.

It refuses, making nothing in any of the folders named, when one of them: is not there or is a file
(exit 2); is named twice (2); already has a `.git` (3); is inside a git repository (3); has no git
repository inside it, so is not the folder around a checkout (3); holds nothing of its own to keep
(3); has a folder inside whose name contains a line break (3); or belongs to a project whose session
is on duty, fresh or stale (3): the project is the one its `lobster.conf` names in `SELF`, and a
folder with no `lobster.conf` is not checked ("Duty: not checked"). If `git` or `lobster-mail` fails or
cannot be run, it stops with exit 5 and that program's own words, and says which `.git` folders it had
already made; those are left as they are.

Afterwards, commit in the outer folder whenever its files are worth keeping (`git add -A && git
commit -m "..."`, run in the outer folder, not the checkout).

## Errors and exit codes

Every failure is one line on standard error starting `new-lobster:`, saying what happened. (`conduct`,
`conform`, `drop-backlog`, `set-conf`, `notice`, `manifest` and `local-history` give their own codes in their sections above.)

| Code | Meaning | What to do |
|---|---|---|
| 0 | Done, or a dry run | |
| 2 | A bad name, flag or settings line; with `--github-only` or `--github`, no `GITHUB_TOKEN`, one GitHub refuses (expired or revoked) or one of another account, not a lobster project, or its visibility not clear | The message names the rule or the line; `--help` shows the form |
| 3 | A folder or a mailbox it would make already exists; with `--github-only` or `--github`, an `origin` already there, no `main` with a commit or another branch, or the repository already on GitHub | Choose another name, or move the existing one yourself |
| 4 | The template cannot be used (missing, a missing include, an unknown placeholder) | Fix the template; nothing was written |
| 5 | A program it runs failed (`git`, `lobster-mail`, Python, `curl`, or `backlog` with `--backlog`), or GitHub answered otherwise than expected | The message says what failed and lists what was already made, which is left as it is |

## Testing

```bash
/usr/bin/python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest            # all tests, with coverage
.venv/bin/ruff check .      # lint
```

`tests/tier1/` tests the pure parts (names, settings, rendering) against small invented templates;
`tests/tier2/` runs `new-lobster` end to end against stubs of `git`, `backlog`, `lobster-mail` and
Python placed on `PATH`, `local-history` against the stubs of `git` and `lobster-mail`, `drop-backlog`, `set-conf` and `notice` against invented projects and the stub of `lobster-mail`, `conduct` against stubs of `lobster-mail` and `open` (and, for `conduct waiting`, of `git`, which prints what each invented repository is given to say), `podium` against a stub of `conduct` (its request
handling as a plain function; a few tests fetch the page from a real socket on `127.0.0.1`, which is this
machine and not the network), and `conform` against invented pairs, with no network. Coverage is 99%: the two uncovered lines handle a folder
that appears while `new-lobster` is running, a race the tests cannot stage.
How full a context window is, is worked out by lobster-tools' `session-check context`, which tests its own reading; here a
stand-in `session-check` gives each answer and failure (`tests/tier1/test_session_check.py`,
`tests/tier2/test_conduct_context.py`). The reading of a transcript's newest reply, which stays here (a session's model,
effort and whether it ends in a question), is tested on invented transcripts only (`tests/tier1/test_newest_reply.py`,
`tests/tier1/test_context.py`): nothing from a real conversation is in a fixture.

The stubs are one shell script, `tests/tier2/stub.sh`, which acts by the name it is called as; each test
links to it under each program's name in a folder of its own and never writes to it (a test that needs a
different stub removes its link and writes its own file). It is one shared file because macOS takes about
a sixth of a second over the first run of a script it has not seen: with a new script for every test the
suite took 72 seconds, with links to one it takes about 25.

Manual check of `local-history` against the real git (Tier 3): make a scratch folder with a file or two
and a small git repository inside it, run `./local-history --dry-run` on it and then without the flag, and
look: `git ls-files` lists the folder's own files and not the checkout's, `git status --short` and `git
remote` print nothing, and a file emptied on purpose comes back with `git checkout -- <file>`.

Manual check of `set-conf` against the real `lobster-mail` (Tier 3), only ever on scratch folders: with
`BERNSTEIN_CONF` naming a settings file whose `NON_CODE_DIR`, `CODE_DIR` and `MAIL_ROOT` are scratch
folders, make a project there by hand (a `lobster.conf` and a `START-HERE.txt`) and its mailbox with
`lobster-mail init`; run `./set-conf --dry-run <name> FOLDERS=<a real folder>` and compare the file
with a copy (`cmp`); run it for real and compare the kept copy with that same copy; run it again to see
"nothing to change"; take the duty with `lobster-mail duty take` and see the refusal; then `./conduct
start --dry-run <name>` names the folder under "Would also connect".

Manual check of `notice` against the real `lobster-mail` (Tier 3), only ever on a scratch mail root: with
`MAIL_ROOT` a scratch folder, make there the mailboxes of two scratch projects and one named `bernstein`
(`lobster-mail init`); write facts with `./set-conf --facts-to`; run `./notice --dry-run`, then for real
with `--keep`, and read the mailboxes with `lobster-mail list`; run it again to see both passed over.

`new-lobster --github-only` and `--github` are tested against the stub of `curl`, which answers as GitHub would
from files each test writes, and records what it was given on standard input, so that the tests can see the token
only there. Manual check (Tier 3), only ever on scratch folders and never against GitHub: make small invented
projects there with the real git (private, public, one with a second branch, one with an `origin`), put an invented
`curl` that answers as GitHub would first on `PATH`, set an invented `GITHUB_TOKEN`, and run `./new-lobster
--github-only <name> --dry-run` on each; then hand the real `curl` the same configuration with `--config -`,
sending to `nc -l 127.0.0.1 <port>`, and read the headers and body it sent. A real run pushes to github.com, so it is
never tried by whoever builds the command.

`new-lobster --for-claw` is tried (Tier 3) only on scratch folders: render an invented lone claw with `--render-into
--claw`, give it git, a first commit and a mailbox on a scratch mail root, run `--for-claw` with `--dry-run` and then
for real, and read the claw's `lobster.conf`, its `_to_delete/`, `git status` there, the ganglion's files and log,
`conform <ganglion> <claw>` and `conduct start --dry-run <claw>`.

`conduct watch` is tried (Tier 3) only on scratch folders and a scratch mail root: an invented lone claw rendered with
`--render-into`, a mailbox for it and for bernstein, a watch with nothing to find, a message from the claw to bernstein,
the same watch again, `--json`, and a check that nothing but `WATCH_STATE` was written. The Mac's own `claude agents
--json` is read, and shows no session in a scratch folder.

`./new-lobster --check-template` only reads the template, so it is run on the real one as it is, with
scratch settings for everything else; `--show` likewise.

Manual check of `manifest` (Tier 3), only ever on scratch folders: make a scratch project with a few
files, a link, a `.git/` and a file of twenty megabytes; `./manifest save` it and compare the record's
checksum of the large file with `shasum -a 256`; `./manifest compare` (no difference); move a folder into
`_to_delete/`, change something in `.git/` and touch a file, and compare again with and without
`--expect-only`; then empty a file and see it listed under "Not expected".

Manual check against the real programs (Tier 3): point `BERNSTEIN_CONF` at a settings file whose
`NON_CODE_DIR`, `CODE_DIR` and `MAIL_ROOT` are scratch folders, then run `./new-lobster --dry-run
<name>` and `./new-lobster <name>`, and look at what was made.
`./conduct status` and `./conduct status --json` read only, so they are run against the real mail root
and projects as they are. So is `./podium`: open its link, look at the page at full and at phone width,
in light and dark, press Refresh, then stop it with Ctrl-C and press Refresh again to see the page say so.
`./conduct waiting` reads only too, but whoever builds it tries it only on scratch folders: make a few
small repositories there with the real git (level with a bare origin, ahead of it with a file changed and
one untracked, with no remote, with a remote and no upstream, and a `<x>-code/<x>`), run `./conduct waiting`
and `./conduct waiting --json`, and check that no file under the scratch folders is newer than the run and
that every `.git/index` is byte for byte as it was.
`conduct reset` is tried only on a scratch mail root (`MAIL_ROOT` in a scratch settings file): make a
mailbox there with the real `lobster-mail`, send it a Stop as `bernstein`, take its duty, give the duty's
`heartbeat` file an old time, then run `./conduct reset <name> --dry-run` and the real run, and read the
mailbox with `lobster-mail start`.
A ganglion on the Mac is tried only on scratch folders, with a settings file whose template, folders and
mail root are all scratch ones and a stand-in for `open` first on `PATH`, so that no session opens: make a
pair there from `./new-lobster --render-into`, switch it with `./set-conf <name> SESSION=code`, give its
`.claude/settings.json` other contents, run `./conform`, `./conduct start --dry-run` and `./conduct start`,
and look at the link the stand-in was given, the files brought, the copies in `_to_delete/` and the Start
message in the scratch mailbox.
Its buttons send at once (there is no preview since 15 November 2026), so whoever builds podium tries
them only against a stand-in for `conduct` or a scratch mail root, never the real one.
The quiet watch of a dormant session on the Mac is tried only on a scratch mail root: make there, with
the real `lobster-mail init`, the mailboxes `bernstein` and two more; take the duty of one as `mac` and of
the other as `device` (`lobster-mail duty take`); run `./conduct dormant --all`; start, in the background,
the watch exactly as the Dormant message in the first mailbox gives it; send that mailbox a message from
the other and see the watch still running; run `./conduct wake` on it and see the watch end within a few
seconds, with the pace as it was.
How full a context window is (`context` in `./conduct status --json`) is checked against the app itself:
in a Claude Code session, ask the app's usage tool for that session's tokens used, then run `./conduct
status --json` and compare `tokens` for that project (they were within about 1% of each other on 16
November 2026, the transcript's figure the smaller; since Request 80 `session-check` gives it, and bernstein's dry
check is that the same session gives the same `tokens`, `percent` and `as_of` as before); whoever builds it does the
trial on invented transcripts in a scratch home folder (`kept-scripts/2026-12-16-try-context-figure.sh`), never on the
real ones.

## Known limitations and non-goals

- The GitHub owner is fixed (`douglassquirrel`). Without `--github`, creating repositories is left to the user.
  `--github-only` and `--github` have been tried only against a stand-in for GitHub: a real run pushes to
  github.com, so the first real check is the user's own dry run.
- One pair at a time; no bulk or scheduled use; macOS only.
- The template is not shipped with this repository.
- A dormant session on the Mac depends on one background command that never gives up (`lobster-mail wait
  --timeout 0`). It has been tried for seconds, not for a night, and not across the Mac's sleep. If it
  ends, the session is as a dormant session was before: it wakes when you type to it, and its duty goes
  stale, which `conduct status` and `podium` show.
- How full a context window is comes from lobster-tools' `session-check context`, which reads the transcripts the app
  keeps, which are undocumented (and which Claude Code keeps for 30 days unless told otherwise). The
  tokens in use were within about 1% of the app's own figure when compared, not proved to be the same
  count. The size of the window is not in those files: it is one setting for every session
  (`CONTEXT_WINDOW`), so a session on a model with a smaller window shows a percentage that is too low
  until the setting says otherwise. Nothing is known of a Claude Cowork session's window.

## Notes for users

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



## Contributing

Dev tooling (pytest, pytest-cov, ruff) goes in a `.venv` from `requirements-dev.txt`. Changes are
made test-first, on `main`.
