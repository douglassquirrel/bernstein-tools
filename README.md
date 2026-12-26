# bernstein

Tools that set up and run "lobster" projects: pairs of projects worked on with Claude, where a
non-code project does the work and asks a companion tools project, by mail, for every routine task
as a tested command. `new-lobster` makes such a pair in one step: both folders from a template,
git, a mailbox each, the first commits, and a Backlog issue tracker if you ask for one. `conduct` starts a project's
session and asks a running one to hand over, and `podium` shows every session on a page in your
browser, with buttons for what `conduct` does. `set-conf` changes one setting in a project's
`lobster.conf`, keeping the file as it was, `set-model` changes only a project's model or effort and tells it, `rename-lobster` renames a claw or a ganglion, and `promote-lobster` turns a feeler into a ganglion with a sister claw. `manifest` records every file of some projects before a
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
| `MODEL_IDS` | empty (the full id for each word for a model, `opus=claude-opus-5-6 sonnet=claude-sonnet-5-6`: "Starting a session in the background" below) | |
| `BACKGROUND_MODE` | `auto` (`acceptEdits`, `auto`, `manual` or `plan`; the permission mode of `conduct start --background`) | `--permission-mode` |
| `BACKGROUND_ISOLATION` | `none` (or `worktree`; whether a background session may edit its folder directly) | `--isolation` |
| `OPUS_ONLY` | empty (project names separated by spaces, or `none`: the projects `set-model` never lowers from opus; empty means `set-model` refuses every run) | |
| `AT_WORK` | `~/.bernstein/at-work.json` (the list of who is expected at work, kept by `conduct check` and the verbs that let a session go) | `--in`, `--out` |
| `FIGURES` | `~/.bernstein/figures.json` (the context figures `conduct status` keeps, each until its transcript changes) | |
| `STARTS` | `~/.bernstein/starts` (the folder of the locks by which `conduct start` and `restart` keep to one start of a project at a time, and of the notes that a Start was left to `start_session`) | |
| `RODS` | `~/.bernstein/rods.json` (that the rods are in, since when and whom `conduct rods in` set: written by `conduct rods`, read by `conduct check`) | |
| `CHECK_STATE` | `~/.bernstein/check-state.json` (what `conduct check` remembers from one look to the next, and its last look) | |
| `CHECK_LOG` | `~/.bernstein/check.log` (a line for each thing `conduct check` did) | |
| `CHECK_EVERY` | `0` (minutes between podium's runs of `conduct check`; 0 to 3; 0: podium does not run it) | |
| `PROJECT_ORDER` | empty (a file with a project's name a line, the most important first: the order in which podium names those not awake) | |
| `NEEDS_ORDER` | empty (a file with a mailbox's name a line, highest first: the order of podium's "Needs you"; its lines `== NAME` are the results of podium's page By result: see docs/PODIUM.md) | |
| `LOAD_WORD` | empty (a file that says whether to send more work, in one of four words, for podium's strip: see docs/PODIUM.md) | |
| `ACCOUNTS` | empty (the folders of further Claude accounts: see "A second Claude account" below) | |

**`BERNSTEIN_CONF`, once it is set, must name a file that is there and can be read** (since 25 December 2026). With one wrong letter in it, or set to nothing, every command
stops with exit 2 and nothing done: `BERNSTEIN_CONF names PATH, which cannot be read (No such file or directory): nothing was done. Name a settings file that is there, or unset
it to go by ~/.bernstein.conf`. Before, it went by the defaults, which are the real mail root and the real projects, so that a trial on scratch folders could be carried out on the
real ones. Only `~/.bernstein.conf` itself may be missing (then the defaults hold); one that is there and cannot be read stops every command too. `--help` is given all the same.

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
- **`conduct restart <conductor>`** is the one verb that opens a conductor's session, and only when the conductor's
  own session runs it as its last step after its handover: see "conduct restart for a conductor" below. Run by
  anyone else (Terminal, `podium`, another project's session) it refuses, exit 3.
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
  is copied whole to the project's `_to_delete/before-hook-<stamp>/.claude/settings.json` and the template's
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

## A second Claude account

Claude Code keeps each account in a folder of its own: `~/.claude` for the first, and for a further one the folder that `CLAUDE_CONFIG_DIR` named when you
signed in. Two lines tell these commands of it (since 26 December 2026, Request 155):

- in `~/.bernstein.conf`, `ACCOUNTS=second=~/.claude-second`: a name of your choice (a-z, 0-9 and -) and its folder, several separated by colons. The first
  account has no name;
- in the `lobster.conf` of a project that is to be on it, `ACCOUNT=second`, which `set-conf NAME ACCOUNT=second` writes (`ACCOUNT=` puts the project back).
  Only a project whose session is a Claude Code one on the Mac may have it, and no conductor.

**What only looks sees every account** (since 26 December 2026). `conduct status`, `waiting`, `watch` and `check` ask `claude agents` for the first account as
ever, and for each further one that some project's `lobster.conf` names, or that `ACCOUNTS` names and somebody has signed in to (`watch`: that a project it watches is
on), with `CLAUDE_CONFIG_DIR` set for that one call; where `ACCOUNTS` is set the first is
asked without that variable, whatever session you run the command from. A session's last reply, its question, its helpers and its context figure are read from
its own account's folder (`FOLDER/projects`).

- **An account is asked only when its folder is set up:** it is there and holds the `.claude.json` that Claude Code leaves when you sign in. (`claude agents` makes
  the folder it is pointed at, and writes `.claude.json` and `backups/` in it: seen with Claude Code 2.1.332.) To set one up:
  `CLAUDE_CONFIG_DIR=~/.claude-second claude auth login`.
- **"No session alive" is believed only of an account that is signed in,** since a signed-out one lists nobody either; `claude auth status` is asked when a
  project of that account has no session listed, and of the first account when it lists nobody at all while a further one is in use. The reason then ends with the
  whole line to type. **Type it whole:** `claude auth login` without the variable signs in the first account's folder, and every project on it.
- **What cannot be read of one account is not known of its own projects, and says nothing of the others'.** `status` says why on standard error; in its JSON
  the project's row has `live_unread` (why), and `accounts` lists each further account, `read` and `why`. `watch` says it once and goes on. `check` says it of
  each such project that is expected at work, and ends with 4.
- In `status --json` a session on a further account has `account`, in `live` and in `live_elsewhere`. **A session on another account than its project's** is said in
  `live_note`: `its session is on the first Claude account, and the project is on the Claude account second`. podium offers no verb there.
- podium names the account beside the project's name on Now and Projects; on the strip only the hover of a claude.ai link does.
- **`conduct check` rings a session on its project's own account,** whichever that is. One on another account than its project's it does not ring, and tells
  bernstein: `it was not rung: its session is on another Claude account than the project`.
- **`conduct tokens` counts each project from its own account's folder.** A project that has been moved leaves behind what it did on the last account, and gets
  a row for each: `NAME, on the Claude account second: ...` and `NAME, on the first Claude account: ...`. In `--json` a row of a further account has `account`, and
  `by_account` has the sum of each account besides `total`, the sum of all: each account has an allowance of its own. In the text the sums come last, `all on the
  first Claude account`, `all on the Claude account second` and `all`. `--session` finds a session on whichever account it is. **A further account's folder that
  cannot be read does not hide the rest:** with `--all` its projects say `NOT COUNTED: ...`, everything else is counted and printed, the last line is `all, but for
  what was not counted`, `total` and that account in `by_account` have `whole: false`, and the exit code is 4. For a project named, and for the first account's
  folder, nothing is counted, as ever.
- **`conduct startup` and `growth`** take the session that is alive, on whichever account, else the newest on the project's own; a row of a further account has
  `account`.
- **`conduct usage` counts the first account alone,** as the allowance readings it goes by are of that one.

**One project named is worked on its own account** (since 26 December 2026): `conduct start NAME --background`, `stop`, `finish`, `reset`, `dormant`, `wake`,
`dream`, `cancel` and `ring NAME ...` read the project's `ACCOUNT` and then do everything there, whatever account the session is on that runs them: `claude` is
run with that account's folder in `CLAUDE_CONFIG_DIR`, transcripts are read there, and each line that is printed to be typed begins with
`CLAUDE_CONFIG_DIR=FOLDER`, without which it would find nothing. Give the variable to none of them yourself: where `ACCOUNTS` is set it is not heeded.

- **Refused, and nothing done:** where `ACCOUNTS` does not name the account or its folder was never signed in to (exit 3); and `start` and `reset` where it is
  signed out, gives no answer in 5 seconds or cannot be looked at (exit 4, with the line that signs it in). **The verbs that send a message go on there,** a Stop
  above all, since mail needs no `claude`: they begin with `Beware: ...`, for the session may then be neither rung nor ended.
- **No session is opened in the app there,** since the app is on the first account: `conduct start NAME` without `--background` (and so with `--no-form` or
  `--beside`) and `conduct restart NAME` are refused (exit 3) with what to run in their place: `conduct stop NAME --wait 600`, and when that ends well
  `conduct start NAME --background`.
- `conduct ring` takes projects of one account at a time (exit 3 otherwise). `conduct ring --check` is of the first account.

**No session is started beside one on another account.** Where `ACCOUNTS` is set, `conduct start`, `restart` and `reset` look at every account it names, and at the
first, for a project of any account. A session of the project alive on another account than its own holds each of them back (exit 3), a dry run too, with the
account it is on and how to end it: `a session is alive in its folder ("NAME", idle, background, on the Claude account second): its session is on the Claude account
second, and the project is on the first Claude account. conduct works on the project's own account alone, so end it first, then run this again (...)`. **The line
`claude stop ID` that stands in it ends the session at once, with no handover:** it is for one that does nothing any more. An account that `ACCOUNTS` no longer
names is not looked at. `rename-lobster` and `promote-lobster` look, and refuse, in the same way.

- **Where another account cannot be looked at,** three times, a project that may have worked there before is held back too (exit 4), with what says so: there is a
  folder of its transcripts there, or a `lobster.conf` that `set-conf` kept in `_to_delete/` names that account (which counts for nothing where nobody ever signed
  in). For any other project it is only said, `Not looked at: whether a session of the Claude account second is alive in its folder (...)`, and the start goes on.
  An account given up for good is taken out of `ACCOUNTS`.
- **`conduct reset` is refused too where the project's own account could not be read** (exit 4), since a session may be at work there.
- **The verbs that only send a message do not refuse,** since mail reaches a session on any account: `stop`, `dormant`, `wake`, `dream`, `cancel`, `finish` and
  `ring` begin with a line `Beware: ...` that names the session they can neither ring nor end. `stop`, `dormant` and `dream` then send to it with a stale duty too,
  or with nobody on duty, which they else do only where they can ring. So does `--all`, for a session known to be there, and `conduct stop --all` names it at its end: `NOT ENDED, a session on another
  Claude account than its project's: NAME: see Beware above.`
- **A restart that has sent its Stop** and then cannot look at the other account ends with 5, says that the project has handed over, and gives the line to run.

**A project whose session was started there by hand, with no `ACCOUNT` line yet:** set `ACCOUNTS`; `conduct stop NAME` (which says `Beware: ...`) and wait for the
handover; `set-conf NAME ACCOUNT=second`; `conduct stop NAME` again, which now ends that session; `conduct start NAME --background`. **Do not type the `claude stop`
line of the first step while the session is at work.**

**`conduct stop --all` works on every account in one run** (since 26 December 2026). Every session on duty is sent its Stop first, whatever is wrong with its account,
since mail needs no `claude`; then each is rung, and ended after its handover, on its own account. Whoever has handed over before its ring is not rung.

- **A Stop that could not be sent keeps none from the others:** `NAME was sent no Stop: ...`, one for each, and the exit code is 4. A message is given 60 seconds.
- **Whoever is on duty and could not be looked for is named last,** with whether it was sent the Stop: `NOT SEEN, on a Claude account that is not known, not set up or
  could not be listed: NAME (sent a Stop), NAME (sent none): look at them by hand.` The exit code is then 6, unless something worse has one, and so it is where a
  session is on another account than its project's (`NOT ENDED, ...`): a Stop for everybody that ends with 0 has reached everybody.
- A stale duty is sent a Stop only where a session is seen to be alive; else it is said, with why, also with `--no-ring`.
- A folder in the code folder whose `lobster.conf` cannot be read and which has no `START-HERE.txt` may be a conductor's: it is told nothing, and the first line says so.

**So do `dormant`, `wake`, `dream` and `ring` with `--all`, `conduct rods`, the ring of a notice and that of `conduct check`.** The first three end with the line `NOT SEEN, ...`
too, and with 0. `conduct status --json` has `account` in the row of such a project (one on the first account has no such key), and `offers` a Stop as for any other, and
no Restart, since that opens a session in the app. It offers neither where a session is on another account than its project's (the row then has `astray`, true) or where
nothing can be done on the project's account (`account_unusable`, why). **Nobody is called gone in doubt:** where no session of a project is seen, and another account on
which it may have worked could not be looked at, `status` and `check` say that it is not known. podium has every button there but Start and Restart: run `conduct start NAME --background` in
Terminal.

**What does not work there yet:** `rename-lobster` and `promote-lobster` refuse such a project (exit 3), and `conduct usage` counts the first account alone.

**An account that cannot be read is not taken for the first** (where `ACCOUNTS` is set): with a `lobster.conf` that is no text or cannot be opened, or a name
in two places, each of these verbs refuses the project (exit 3); with `--all` it is sent the message if it is on duty, and named at the end. **`set-conf NAME ACCOUNT=...` refuses while a session of
the account that the project leaves is alive in its folder** (exit 3, with how to end it), on duty or not, since `conduct` could not end that
one afterwards; and where that account's listing or folder cannot be read (exit 4). An account that was never signed in to, or that `ACCOUNTS` does not name, is
not looked at, and the first line says so.

Nothing here signs in or makes an account's folder. What only looks runs `claude agents --json`, `claude auth status` and lobster-tools' `session-check context`
on a further account, and nothing else.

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
conduct start   <project> [--brief FILE] [--pace eager|normal|relaxed] [--name TEXT] [--again] [--beside [--keep-old WHY]] [--dry-run]
                [--no-form] [--background [--permission-mode MODE] [--isolation HOW]]
conduct stop    <project> | --all  [--wait SECONDS] [--keep] [--no-ring] [--dry-run]
conduct finish  <feeler>  [--dry-run]
conduct reset   <project> [--handover FILE] [--dry-run]
conduct dormant <project> | --all  [--no-ring] [--dry-run]
conduct wake    <project> | --all  [--no-ring] [--dry-run]
conduct dream   <project> | --all  [--minutes N] [--then dormant|stop] [--no-ring] [--dry-run]
conduct dream   <project> | --all  --until-work [--minutes N] [--no-ring] [--dry-run]
conduct status  [--json [--server]]
conduct waiting [--json]
conduct ring    <project> [<project> ...] | --all  [--dry-run]
conduct check   [--dry-run] [--json]
conduct check   --in <project> | --out <project>  [--dry-run]
conduct watch   <project> [<project> ...] [--card] [--problems] [--timeout SECONDS] [--json]
conduct restart <project> [--brief FILE] [--wait SECONDS] [--no-form] [--dry-run]
conduct restart <conductor> [--dry-run]      (only by the conductor's own session, after its handover)
conduct ask-restart <conductor> [--wait SECONDS] [--no-ring] [--dry-run]
conduct cancel  <project> [--no-ring] [--dry-run]
conduct startup [<project> ...] [--json]
conduct growth  [<project> ...] [--json]
```

`conduct` talks to a lobster project's session by mail, as `bernstein`; each project's guidance
says to act on bernstein's mail at once (since 8 November 2026, apart from a request for a tool,
which waits for Squirrel's OK). It reads who is on duty with `lobster-mail duty status
--all` and, at a start, the project's unread mail with `lobster-mail check`, and writes in a project's folder only to bring the template's global files up to date
at a start (below). Only `reset` acts in a project's mailbox as the project itself.

- **One start of a project at a time** (since 25 December 2026). From its first look until the form is opened or the new session is listed, `start` and `restart` (a conductor's own too)
  hold a lock for the project: an empty file `NAME.lock` in the folder `STARTS` names. A second one meanwhile, from a Terminal, podium or another session, is refused at once: exit 3,
  `another conduct is starting or restarting NAME at this moment: nothing was sent or opened`. Every other verb goes on as ever, `cancel` first of all. The system lets the lock go when the
  command ends, however it ends, so a file left there hinders nobody. A dry run takes none. Where the folder cannot be made or written: exit 4, nothing sent.
- **`start`** refuses if a session is already on duty for the project, or if one is alive in its folder (`claude agents
  --json`; a Claude Code session on the Mac only), since a second is never started there: exit 3. Where the listing
  cannot be read, it says so and goes on. One exception (Settled 208): when nobody is on duty and the project's own
  handover in its mailbox is less than ten minutes old, the session alive there is probably still closing, so `start`
  first waits up to `RESTART_GONE_WAIT` seconds (default 120), every 10, for it to go (`A session is alive in its folder
  and PROJECT handed over at HH:MMZ: waiting up to N seconds for it to go.`, then `It has gone, after N seconds.`), and
  refuses as above if it is still there; `--dry-run` says it would wait, and a `--background` start refuses at once as
  before.
  **`--beside`** (Request 139) does not wait for that session: where it has handed over and is idle, the next one's form is opened at once, beside
  it. It goes ahead only when nobody holds the duty, one session alone is alive in the folder, a handover of the project's own waits that was sent
  after that session started, and that session is idle with nothing of its own running or waits at its archive card. Everything else is exit 3 with
  the reason, nothing sent or opened: a duty held, fresh or stale; no such handover; a session that started after it (it is the new one), or whose
  start is not known; a busy one; two or more; a background one; a listing of sessions or processes that cannot be read; a conductor; Cowork;
  `--background`. Two reasons need a word: **a command, a mail watch or a helper agent of its own still running** wakes the old session when it
  ends, and **a card other than its archive card** sets it working again once it is answered: either would leave two sessions at work in one folder.
  The output and the Start message name the old session; the message tells the new one to read the handover first and then archive it. **The one
  risk left:** the old session does nothing unless somebody writes in it. While both are alive `conduct check` rings neither, since it cannot tell
  which to ring. With no session alive it is a plain start; the dry run decides the same.
  **`--keep-old WHY`** (Request 142), only with `--beside`: the Start message says that the old session stays open and is not to be archived or written
  to, whatever `START-HERE.txt` says, and why, in your words (one line of at most 300 characters; else exit 2). The output says it too (`… and the new
  one is told to leave it open: WHY`), and the dry run prints the whole message. It lets nothing by that `--beside` refuses. With no old session alive
  the start goes on and says so (`No old session is alive in its folder, so the Start message names none.`), and the message still says that an earlier
  session in Squirrel's list is to stay there.
  **A run that one of the app's scheduled tasks started** (a reminder, say) is no session of the project's, by the app's own record of it, busy or not:
  `start` neither counts nor waits for it, never names it as the old session, and says so: `Passed over in its folder: "Reminder: the pies", idle: a run
  that one of the app's scheduled tasks started, not a session of soups-tools's.` One with no record that can be read counts as an ordinary session.
  It also refuses while a Start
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
  **`--no-form`** (Request 149; `restart` too) is for a run by a Claude session in the app, which can start another with the app's own tool
  `start_session`, so that nobody need press Send. All is done as ever, the Start message sent, but no form is opened. After `No form was opened
  (--no-form).` come the form's link, for the case that the tool refuses, then `cwd`, `use_worktree`, `title`, `prompt`, `background`, `model`, `effort`
  and `permission_mode`, one to a line, each to be passed as it stands (the model is the id that `MODEL_IDS` has for the word of the `lobster.conf`; with none
  there it is the word, and a line says to pass the full id), and as
  the last line `NOT STARTED YET: call start_session now with the values above.` The tool also asks for `initiation`, which only its caller can say.
  Never use both the tool and the link: that is two sessions in one folder.
  **What is passed is the project's own, never the caller's:** `MODEL` and `EFFORT` of its `lobster.conf`, each exactly one of the known words, and the
  permission mode it runs in, from the app's records of its sessions. In a restart, and with `--beside`, that is the mode of the very session that is replaced
  (of several, the lowest); else that of the newest session in its folder titled `NAME · …`. **The form is opened as ever, and `--no-form: the form is
  opened all the same: WHY.` says so,** where one of the three is not known or is above the caller's own (the tool would start the session lower, and
  ignores a higher model without a word); where any other session in the folder, as new or newer, ran in a lower mode or one not known, or a record
  cannot be read (a background session has no such record: replaced, it means the form; as an older one beside a titled one, it is not seen); where the mode is `bypassPermissions`, which is never passed on; for a project in Claude Cowork; and for a run in no Claude
  session, a Terminal say. The exit code is 0 in both cases, so go by the last line. `--dry-run` says which it would be. Exit 2 with `--background`.
  **For ten minutes after it nobody is given the form,** since that session may just be beginning: a second `start` or `restart` is refused (exit 3) with
  words of its own and no link, and `start_waiting` of `conduct status --json` is null, so podium shows no "press send". After that, if the Start still
  waits unread, all is as for a form nobody sent. What tells the two apart is a note, `NAME.left`, in the folder `STARTS` names; if it cannot be written:
  exit 4, nothing sent.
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
  it there, before you reset it.", or, where the listing could not be read, "Whether a session is alive in its folder is not known (why): one may
  be at work there." **It still resets when you run it for real**: the words change, not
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
- **`dream --until-work`** is a dream for a session that only waits: it gives way to real work. The proposals, the files,
  the length and who gets it are as above; the Dream message (the same subject) differs in this:
  - The session keeps its ordinary mail watch, or its check-ins where it cannot run a background command, for every sender
    and at its own pace, and reports `dreaming` with the finish time.
  - Real work breaks the dream off at once: mail it would act on or report, a word from Squirrel in its chat, a command of
    its own coming back. It clears the status and does the work, so `conduct status` and `podium` then show it as working.
  - Idle again, it takes the dream up where it left off and reports `dreaming` again. The finish time does not move.
  - At the finish time it replies with the files and with the times it began, broke off, took up and ended (times only),
    and goes back to its ordinary work. It never goes dormant or hands over, so `--then` with this flag is exit 2.

  `conduct` prints `Sent the Dream message to demo-tools: until 12:58 UTC, breaking off for real work, then back to its ordinary
  work.` Whether the dreamer breaks off in time is the session's to do: `conduct` sends the message and watches nothing.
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
- **The model is asked for by its full id** (since 26 December 2026, Request 156): the one that the setting `MODEL_IDS` has for the word in the `lobster.conf`, as in
  `MODEL_IDS=opus=claude-opus-5-6 sonnet=claude-sonnet-5-6`. The `claude` command takes `opus` and `sonnet` for older models than the app does (seen in
  December 2026), so a word with no id there is passed as it is, and the start and its dry run say so. The dry run names what would be passed. **Change
  `MODEL_IDS` when a newer model comes:** nothing here notices that there is one.
- **The last line says which model the session runs on,** from the first reply in its transcript: `It runs on claude-opus-5-6, as asked.` Another version, another
  model or a lower one than was asked for ends the start with exit 10, and so does an error of `claude`'s own in place of the first reply, as an id that it does
  not know may bring: the session is then up, has its Start and is to be looked at or stopped. A word without an id is held only to its family. A start
  waits for this no longer than its looks at the listing and for the link may take, 30 seconds in all; with no reply by then the line says that it is not
  known, and the exit code is 0.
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
  not trusted"), or for an id that it refuses at once, `conduct` says so, with the model it asked for, and exits 6; it does not try the word instead. The message waits in
  the mailbox, and `conduct start <project> --background --again` starts the session.

```
$ ./conduct start soups-tools --background
Sent the Start message to soups-tools.
The session is to be named: soups-tools · 18 October
Started a background session for soups-tools, 0a1b2c3d, in /Users/you/projects/code/soups-tools: claude-opus-5-6 at high, permission mode auto.
Asked for the model claude-opus-5-6 (opus in MODEL_IDS).
The listing shows it alive in its folder ("soups-tools · 18 October", busy, background).
Open it on any device: https://claude.ai/code/session_01ExampleOnly
Its link is kept for conduct status in /Users/you/.bernstein/background-links.json.
To see what it shows:
  claude logs 0a1b2c3d
To end it:
  claude stop 0a1b2c3d
This background session may edit its folder directly (worktree isolation off): do not open another session there while it runs, for nothing then keeps the two from editing the same files.
It runs on claude-opus-5-6, as asked.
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
- **Never while work of its own still runs** (since 25 December 2026): a command it started in the background, however old, or a helper agent at work, since `claude stop`
  may end them with it. It is waited for like a busy one, and then left open: `… is still open: it has a command of its own running ("Render the film", for 12 minutes). To end it
  once that is over: conduct stop NAME; to end it now, with whatever it runs:` and the `claude stop` line (exit 5). Where the processes cannot be read it is left open too, and
  that is said. Its mail watch and `keep-warm` are no work. `--dry-run` says "only once this is over", and what. `conduct restart` of such a session starts nothing (exit 5).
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

**Where what it prints cannot be written** (its output goes to a file on a full disk, or whoever read it has gone), a verb that only reads, and a dry run,
stops with exit 4: `conduct: what it prints cannot be written (No space left on device): it stopped`. `start`, `stop`, `dormant`, `finish`, `restart`, `reset`, `rods` and `ring`
look once more just before the first thing they send or change: where a line could not be printed by then, they stop there in the same way, with `before
anything was sent or changed`. After that, and in every other verb, no line that cannot be printed ends the run, so a `restart` is never broken off
after its Stop: that is said once, at once, on standard error (`…: the run goes on, and keeps what it could not print until it can`), and the lines are
kept, and tried again before each later one and at the end, also where the run is broken off with Ctrl-C. What one stream does not take by then goes to the
other, under `conduct: what follows could not be printed on standard output (why):` (or `standard error`). **Exit 9** is a run that did all it was asked,
where not all it said could be printed anywhere; where it did not, its own exit code stands.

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
| 4 | A program failed, or the duty listing or a list of the project's mail could not be read; for `waiting`, `git` failed in a repository too; or what it prints could not be written, and it stopped: a run that reads at once, one that sends or changes something before it had done so (below) |
| 5 | `--wait` ran out before the handover arrived, or before a background session could be ended; or, for `restart`, it has handed over, and its old session is still at work or cannot be seen: nothing was opened, and the message has the line to run again |
| 6 | For `start --background`: the Start was sent, and `claude --bg` then failed. For `stop`, `dormant`, `wake` and `dream`: a session was not rung as it should have been, or whether to ring it could not be told (with nobody on duty too, where the listing of live sessions could not be read). The message says what was sent, and what to do |
| 7 | For `stop`: a background session was not ended (`claude stop` failed, or it was still listed). The message gives the line to run |
| 9 | It did all it was asked, and not all it said could be printed anywhere (below) |
| 10 | `start --background`: the session is up, and runs on another model than was asked for (Request 156) |

  `session` is the project's newest session in the Claude desktop app: `{"id", "link", "app",
  "last_activity"}`, or `null` when there is none. A run that one of the app's scheduled tasks started is never it. Of the
  others not archived in the folder it is the newest whose title begins with the project's name and ` · `, as `conduct start` names a session, and
  `titled` is `true`; with none so titled, the newest, `titled` is `false`, and the text form ends the project's line with `its session: the newest
  in its folder, since none there is titled "NAME · ..."`: it may be a chat of your own. `newer` is the newest of the sessions with
  another title where that was active later than the one titled so (`{"id", "link", "last_activity"}`), else `null`: a session that has just begun has not
  its name yet. The text form says `a newer session in its folder has another title` (neither beside a background session that is alive, unless the record is of
  that very session: since 26 December 2026), and podium's Projects page has a second link, "Open the newer one". The link opens that session in the app. `transcript`
  (since 26 December 2026, a `code` session's only) is the id by which `claude agents` lists it, or `null`: where it is not `live`'s `id`, the app's session is
  not the one that is alive, as when that one runs in the background. `app` says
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
  context figures are not known (WHY)`. Nothing of a conversation is read here for it.

  **A figure is kept until its transcript changes** (Request 144, 25 December 2026). `session-check` reads the whole transcript for its measures,
  up to some 70 MB, so `conduct status` keeps each figure in a file (the setting `FIGURES`, `~/.bernstein/figures.json`) and runs `session-check` again
  only for a session whose transcript has another size or time, whose process number has changed (a session restarted in the same folder), or where
  `CONTEXT_WINDOW` or `CONTEXT_WARN` has. Where the listing of live sessions could not be read, the process number is not known, and a kept figure holds
  while its transcript does. The file holds ids of transcripts, sizes, times, process numbers and the figures, no word of a conversation; it may be deleted
  at any time, and the next run asks for every figure again. That is also how to have the figures of a new version of `session-check` at once: an idle session's
  is otherwise the old version's until its next reply. When the file cannot be written, one line on standard error says why (`the context figures could not be
  kept in PATH (WHY)`) and the answer is as it would be. `conduct waiting` and `conduct watch` ask each time, as before.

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
    themselves: `{"stop": {"ok": true|false, "why": null|"words"}, "restart": {...}}`; `null` for any other row; a conductor's row has `ask_restart` besides (Request
    136): `ok` where one session of its is alive and no handover of its waits. A Stop is `ok` where it would be sent
    (a fresh duty, or the one session alive is to be rung: a stale or quiet duty, or none with no handover waiting) or would end the one background
    session that has handed over; not where two or more are alive and the duty is stale, none is alive, the listing could not be read (a fresh duty
    is sent all the same), or for bernstein's own and a conductor's. A Restart is `ok` where its Stop is, and not for a dormant session, a
    project with nobody on duty and no session alive, or a feeler that was asked to finish (`why` says when) or of which that is not known, its mailbox being
    unreadable: a feeler's lists of mail are read for this, and no other project's. podium draws the strip's symbols from it.
  - `live_listing`, beside `root`: `{"read": true, "why": null}`, or `false` with the reason.
  - `timed_runs`, beside `root` (Request 146): the sessions alive that one of the app's scheduled tasks started, wherever they run, each as
    `live_elsewhere` gives one; `null` when the listing cannot be read. They are in no mailbox's `live` and not in `live_elsewhere`.
  - `live_elsewhere`, beside `root`: the sessions alive in a folder that is no listed mailbox's folder,
    oldest first, each `{"folder", "name", "status", "kind", "started", "pid"}`; `[]` when there is none,
    `null` when the listing could not be read. A session opened in the wrong folder shows here. The text
    form does not show it, nor the model, effort or reply.
  - `start_waiting` (since 25 December 2026; `--json` only): `{"sent", "link"}` of the newest Start from bernstein still unread in the mailbox of
    a project with no session alive, the link being the one that opens its form; else `null`, as for ten minutes after a `--no-form` start too.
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

Exit 0; 2 for no project and no `--all`, both, or a project named twice; 4 where what it says before its first ring cannot be printed; 3 for a project with no mailbox, before anything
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

### conduct check: is everyone who should be at work awake

```
conduct check [--dry-run] [--json]
conduct check --in <project> | --out <project>  [--dry-run]
```

One look at every project expected at work, with no model asked: is a session alive in its folder, is it awake, is it reading its mail. It mends
the simple faults, and tells `bernstein` by one message what that did not mend. It never starts, stops or archives a session, and writes nothing in a
project's folder. It is made to be run about once a minute.

```
$ ./conduct check
2026-10-18T09:43Z: 3 expected at work, 1 awake.
soups-tools: ASLEEP since 09:41Z: idle, with no mail watch running
stews-tools: GONE since 09:39Z: no session is alive in its folder
pies-tools: awake (busy)
Rang soups-tools's session ("soups-tools · 18 October", idle).
Told bernstein that stews-tools is gone.
```

**Who is expected** is a list the command keeps by itself (`AT_WORK`). A project goes on it when a look sees its session alive and on duty. It comes
off when `conduct` sends its Stop, Finish or Dormant, or a Dream that ends in either; when its session says it is dormant; or when its handover says
"Carry on now: no". One that hands over with "Carry on now: yes", or says neither, or ends with no handover, is still expected, and so is one being
restarted. `--in` and `--out` change the list by hand; one taken off stays off until its next session. A project that runs in Claude Cowork is never on
it, since its session cannot be seen from the Mac.

**What is wrong, and what is done.** Nothing is done at the first look that sees a fault: it must have lasted 2 minutes, or 3 for `GONE`.

| It says | It means | What it does |
|---|---|---|
| `WRONG PACE` | its mail pace is `relaxed`, at which a session runs no mail watch | sets it to normal, and rings the session if it is asleep |
| `ASLEEP` | idle, with nothing of its own running that will wake it, and no `lobster-mail wait` of its own, or mail unread for over 5 minutes | rings it once; still asleep 5 minutes later: tells bernstein |
| `GONE` | no session is alive in its folder, or the one there has handed over | tells bernstein; not while a Start less than 10 minutes old waits unread |
| `HELD UP` | mail unread for over 20 minutes behind one turn, behind a question to Squirrel, or while something of its own runs | tells bernstein |
| `OUT OF SIGHT` | its project, its mail or its handover cannot be read | tells bernstein |
| (no word) `in a state that is not known (the app says "…")` | the app gives its session a state that this command has no name for, or none | nothing; it is **not counted as awake** and is listed by itself |

- **Where no session of two projects or more is in a state that is known,** the app's listing has changed: the check says `NOT SEEN: no session is in a state that is known
  (the app says "…"), so who is awake is not known`, tells bernstein once that it is blind, and ends with 4. A state that is known is busy, idle or waiting for an answer.
- **Something of its own running** is a command the session started in the background, for the first 60 minutes of that command, or a helper agent that
  is writing: its end wakes the session, so it is awake ("idle, with a command of its own running ("the whole suite", for 12 minutes)"). A
  `keep-warm` is not counted, since it always runs. A command is named by the description the session gave it, never by its command line.
- **Mail that a watch is gathering** (`lobster-mail wait --gather 10m`, which wakes the session once with all that came) is not mail left unread: until the time
  the watch gives (`gathering_until` in the duty listing) only a message marked urgent counts. After it, all of it does, from when each was sent.
- **A timed run** (a session one of the app's scheduled tasks started, by the app's own record of it) is not the project's session: it neither stops the
  project's session from being rung nor stands in for one that is gone.
- **`GONE` with the old session still open** and something of its own running says so and names it: the next session may have to wait for it.
- **The ring** is a fixed line that asks the session to read its mail and start its watch. Only one idle session, alone in its folder and not waiting
  for Squirrel's answer, is rung, and it is looked at again just before (where that second look cannot be read, it is not rung, and that is said: exit 4). A watch left running by an earlier session does not count as its own.
- **Limits:** one ring for each spell, and three rings, or three settings of the pace, in an hour. After that bernstein is told instead.
- **The message** comes from the mailbox `podium` (made once for `conduct ask-restart`), says each fault once for as long as it lasts, and puts all that is
  new at one look in one message. Of mail it says the sender and the subject, never the words. bernstein itself is on the list and is rung when it is
  asleep, but is never mailed about itself.
- **A session that started over a token budget** (Request 148) is told to bernstein once, in a mail of its own: with `FIXED_LOAD_BUDGET` or `STARTUP_BUDGET` set, each
  session of a project expected at work is judged once, at the first look after its start-up is over (see "conduct startup"), and never again, whatever the
  budgets become. The mail (`Started over budget: PROJECT`, or `3 sessions started over budget`) has both figures against their budgets and the three largest
  things the session read on the way; nothing is done to the session. The first look with a budget set judges everybody at work, in one mail. A session still in its
  start-up is looked at again at the next look; one that has handed over is not judged; a transcript that cannot be read is said (`PROJECT: its start-up
  is NOT SEEN: …`) and is no fault. With neither budget set no transcript is read. A mail that could not be sent is tried at the next look. It costs about 10
  milliseconds a look for each session not judged yet, and nothing for the others.
- **A session that grows too fast** (Request 150) is told to bernstein once for each spell, in a mail of its own, with `GROWTH_BUDGET` set: when a session of a project
  expected at work has gained more than that many tokens for each of its last `GROWTH_STRETCH` replies (see "conduct growth"). The mail (`Growing fast: PROJECT`, or
  `2 sessions are growing fast`) has the figures and the three largest things read in that stretch; nothing is done to the session. The spell is over when the
  growth is at the line or under it, and one that begins after that is told anew; with no figure, as after a compaction, a spell neither begins nor ends. While
  it lasts, and the session is alive, `conduct status` says `GROWING FAST since 09:40Z: 6,100 tokens a reply` in the project's line (`growing` in `context` with `--json`, `{"since", "rate"}` or
  null), and podium `GROWING FAST`. It costs about 50 milliseconds a look for each session that has replied since the last one, and nothing for the
  others: a transcript as large as when it was last read is not read again.
- **What it cannot read** (the duty listing, the live sessions, the processes, the list itself) it says (`NOT SEEN: …`), and tells bernstein. A project is
  never called gone, or awake, on a listing that could not be read.
- **After more than 5 minutes without a look** (the Mac slept, or nobody ran it) every wait begins again and old mail counts from that look on. So a
  single look by hand mends nothing: it takes a second one 2 to 5 minutes later.
- **`--dry-run`** says how everything is and what would be done, now or at what time, and writes, sets, rings and sends nothing. Its looks are not
  remembered.
- **`--json`** gives `looked`, `last_look`, `expected`, `awake`, `projects` (each with `project`, `awake`, `says`, `since`, `on_since` and `faults`), `not_expected`, `blind`,
  `done` and `dry_run`. The last look is kept in `CHECK_STATE` under `look`; what was done goes in `CHECK_LOG`, a line each.

**podium runs it for you, and shows it.** Set `CHECK_EVERY=1` in `~/.bernstein.conf` and restart podium: it then runs `conduct check` at once and a
minute after each look has ended (0 to 3 minutes, since looks over 5 minutes apart mend nothing; **0, the default, is off**). A look you
make by hand meanwhile is safe: two never look at once. Now and the strip show the last look that was kept, whoever made it:
- all well: one quiet line at the foot, "13 expected at work, all awake · looked 1 min ago";
- otherwise, at the top: "At work: 11 of 13 awake", and each that is not, with its fault, for how long and what was done (for bernstein itself: "nobody
  was told: this is yours to look at"). bernstein comes first, then
  the projects in the order of the file `PROJECT_ORDER` names (a project's name a line, the most important first; lines that begin with `#` are
  nothing), then the rest by name;
- a last look over 5 minutes old, or none at all, in red at the top: "The check of who is awake has stopped: it last looked 47 min ago."

When podium is not running nothing looks. `conduct check --dry-run` says when the last look was kept ("The last look was kept at 2026-10-18T09:40Z, 47
minutes ago."), so that a conductor's start can tell.

Exit 0 when the look was made, whatever it found; 2 for bad usage; 3 when another look is under way, or `--in` or `--out` is refused (no such mailbox, a
Cowork project, a dormant one); 4 when something could not be read, set or sent; 6 when a ring failed (bernstein is told).

### conduct rods: every project at the relaxed pace, on purpose

`conduct rods in [--dry-run]` and `conduct rods out [--dry-run]` (Settled 265) put the rods in, to save the allowance, and take them out again.

- **`in`** sets every project on the check's list (who is expected at work) to the relaxed mail pace, but no conductor, and keeps in the file `RODS` that the
  rods are in, since when, and whom it set. One that is relaxed already is left so and said. Run a second time it sets whoever has come since.
- **`out`** sets those that `in` set to normal again and leaves the rest: one whose pace was changed meanwhile, one that is dormant. One that was at the eager
  pace is made normal, and `in` says so. Where a pace cannot be set, or the file not written, the message says which, the rods go on counting as in, and
  `conduct rods out` again takes up those that are left.
- No mail is sent and nobody is rung. **A change of pace ends a running mail watch**, so each session with one is woken once and reads what its new pace asks.

**`conduct check` with the rods in**, for a project at the relaxed pace: the pace is left alone, a missing mail watch is no fault, an idle session is rung
for urgent mail and for a Start as ever and for other mail only after an hour (with a line that asks it to read and to keep no mail watch), and a busy one is
called held up only after an hour. `GONE` is said as ever. **A session whose turn broke off with work left is not found while the rods are in:** a missing mail
watch was its sign, and the check cannot tell it from one that rests. A project not at the
relaxed pace (one you woke with `conduct wake`, or that was not on the list when they went in) is judged as at any time; one restarted meanwhile stays relaxed. The look says `The rods are in since 14:05Z: a relaxed pace is left
alone (12 projects).`, `--json` has `rods_in` (the time; null when they are out, or when that is not known, which `blind` then says) and `relaxed` (how many), and podium says "Rods in since 14:05Z" where it says who is awake. Where the file cannot be read that is
said (`NOT SEEN: …`, exit 4), a relaxed project is left alone, and `conduct rods` sets nothing: move the file away, and the rods count as out.

**After `rods out`** the check goes back to its usual rules at its next looks: a relaxed project is set to normal, one that was relaxed before the rods went in
too, and an idle session with no mail watch is rung, which is what wakes the factory.

Exit 0; 2 for bad usage; 4 when the list, `RODS` or the duty listing cannot be read or its first words cannot be printed (nothing is set), or a pace could not be set (the others are).

### conduct restart: a fresh session that carries on

`conduct restart <project> [--brief FILE] [--wait SECONDS] [--no-form] [--dry-run]` restarts a project's session, when its context window
is high or it has got stuck, in three steps, each with a line and the time:

1. **Stop** it exactly as `conduct stop` does (the doorbell too), and wait up to `--wait` seconds (default 600) for its
   handover. If the handover does not come: exit 5, the Stop left as sent, and nothing started. **Where no Stop is sent** (a stale duty and more than one
   session alive, say) **and nobody has handed over, nothing is started either** (Request 146): `PROJECT: no Stop was sent and it has not handed over:
   nothing was started`, exit 5; the lines above it say why no Stop was sent, and `--dry-run` says the same.
   **Where the Stop's session was not rung as it should have been, but the handover came,** the failure is said (on standard error) and the restart
   goes on: `It has handed over all the same: going on.` Where it has handed over and the stop failed otherwise (a background session that could
   not be ended, say), nothing is started unless its old session is seen to be gone, and the last line says which: `it has handed over and nothing was
   opened: its old session is still open. …`, or `…: whether its old session is still open is not known (why). …`, with the line to run again; the exit
   code is the stop's.
2. **Start** the next exactly as `conduct start` does (global files, the Start message, the app's form with the first line
   for Squirrel to send), with a brief that begins "Written by bernstein's conduct restart at Squirrel's word." and "This
   session follows a restart. Carry on from your handover: do its next step without waiting to be told, unless it needs
   Squirrel's word, and ask him if it does.", then the text of `--brief FILE`, if given. The old session, which has handed
   over and may still be open waiting for its archive card, does not stop the start; but since the app may not show the
   new form while it closes a session in the same folder, the restart first waits up to `RESTART_GONE_WAIT` seconds
   (default 120), every 10, for the old session to leave the folder (`Waiting up to N seconds for its old session to leave
   its folder before opening the link.`, then `Its old session has left its folder, after N seconds.`). **Still alive at the
   limit, what it is doing decides** (Settled 264). Still at work, **nothing is sent or opened, exit 5**: it is busy, a command, mail watch or
   helper agent of its own runs, it waits at a card that is not its archive card, or which of these is so cannot be told. The message says which,
   and gives the line to run once it has finished: `conduct restart NAME` again (with the `--wait` and `--brief` that were given), which finds the
   handover and goes on from there, also where the old session has gone by then (below). Nobody is
   on duty for the project meanwhile. Only idle, or at its archive card: `Its old session is still alive after N seconds, and does nothing any more: opening
   the link beside it.`, and the Start message names it, for the new session to archive. **Where the listing of live sessions cannot be read**
   in this wait, the restart looks on until the wait has run out. No answer at the last look, asked for up to 3 times at once: nothing is sent or opened
   either, exit 5, `it has handed over and nothing was opened: whether its old session is still open is not known (why). …`, with the same line to run
   again, and `conduct start NAME` (with the `--brief` that was given) for where that cannot tell either; a plain start does not tell its session to carry
   on. The same where no old session was ever seen, since the listing gave no answer from the start on (Request 138 let that go on until 25 December
   2026). An old session gone with its handover is not waited for or mentioned (Settled 208).
3. **Wait for Squirrel to open it**: up to `RESTART_OPEN_WAIT` seconds (default 900), every 10, for a session that was not
   alive before the Start: in the project's folder, `Started, in the right folder: "NAME".` and exit 0; in another folder,
   a line saying so, and the wait goes on. If no new session is alive anywhere `RESTART_REOPEN_WAIT` seconds (default 60)
   after the link was opened, it opens the same link once more, only once and never with a second Start: `No new session
   is alive N seconds after the link was opened: opened the same link once more (no second Start).` (not where the
   listing cannot be read, nor after a session has appeared in another folder). None: exit 8, with the link to open it
   again, `RESTART_OPEN_WAIT` counted from the first opening. A project that runs in Claude Cowork ends at step 2: its new
   session cannot be seen from the Mac.
   **A run that one of the app's scheduled tasks started is never taken for the new session** (Request 142), nor waited for as the old one, nor said to be
   in the wrong folder. A new session of which the app has no record yet may be one just beginning: it is looked at once more, 10 seconds later, before it
   is said to have started.
   **A session that was alive before the form was opened is never taken for the new one** (Request 138). A listing that gives no answer is
   asked for up to 3 times at once, at the start and before the form is opened; the old sessions known at the start never count. Where it still
   cannot be read, a line says so (`The listing of live sessions could not be read before the form was opened (…): only a session that started
   after that is taken for the new one.`), and one that started earlier is passed over, in any folder. If one in the folder has no start
   time then, it cannot be told from an old one: the form is not opened again, and the end is exit 8 with its name and "look at it in the app
   before anything else". The same holds for a conductor's restart, whose own session never counts and which then never says "archive this one".

**With `--no-form`** (`conduct start` above says what it prints, and when the form is opened all the same) the restart ends with step 2, exit 0: `Step 3 of 3
is start_session's: its session is not waited for here. Once it is called, conduct status shows whether it is alive.` The lines that say `opening the
link` say `starting the next`, a line to run again keeps the flag, and the last line is `NOT STARTED YET: …`. Where the form had to be opened, step 3 waits as ever. A conductor's restart
refuses it (exit 2): once its session has ended, nobody is there to call the tool.

**A project that has handed over and gone:** with nobody on duty, no session alive in its folder and its handover waiting in its mailbox, there is no
Stop to send: `Restart of NAME: its old session has gone; opening the next from its handover of TIME.`, then steps 2 and 3, `--brief` included. Many
projects stand like that on purpose, so look at the time it names, in the dry run first: it opens a session for each project you name, however long ago
it handed over and whatever its handover says of carrying on. Not for a project in Claude Cowork, whose sessions cannot be seen.

**It never sends a second Start while one waits:** where the project has handed over already and a Start sent after that handover still waits unread,
however old it is, it stops with exit 3 and nothing is sent or opened, in the dry run too: its form may be open, after an exit 8 say. The message gives
that Start's time, the link that opens the form again, and `conduct start NAME --again` for where you know that there is no such form.

**A feeler** is restarted as any other project (since 26 December 2026, Request 153), on the Mac or in Claude Cowork, unless its job is ended: where the
newest of bernstein's Start and Finish messages in its mailbox, closed ones too, is a Finish, it is refused (exit 3): `NAME was asked to finish at TIME: start
it with conduct start if there is more to do: nothing was sent`. `conduct start` then opens its next session, and from that Start on it can be restarted
again. Where its mailbox cannot be read, nothing is sent (exit 4). Both are looked at once more just before the Start: a Finish that came while the restart
waited stops it there, `…: its session has handed over, and nothing was started`. `conduct finish` is still what ends a feeler's job.

It refuses (exit 3, nothing sent) a feeler that was asked to finish (above), a dormant session
(speak to it first), and a project with nobody on duty, no session alive in its folder and no handover waiting (that is a plain `conduct
start`); exit 2 for a `--wait` under 1 or a brief that cannot be read. `--dry-run` says what each step would do, sends
nothing and opens nothing. For a conductor it does another thing, which the next section describes.

### conduct restart for a conductor: its own session opens the next one

A conductor is the session that runs `conduct`, so nobody can stop it by mail and start the next: when it is told
"restart yourself", it hands over and archives itself, and until now nothing opened its next session.
`conduct restart <conductor> [--dry-run]` is the last step of the conductor's own session, after its handover. It sends
no message (no Stop, no Start: the conductor's own rules and its `SessionStart` hook do the start) and writes nothing
anywhere; all it does is open the app's form for the next session and wait to see that session alive.

**The order the conductor's session follows:**

1. Its end routine as ever: the diary, the commit, the push, `lobster-mail handover`; the mail watch and anything else
   in the background stopped.
2. Tell Squirrel in chat: "a form for my next session is about to open: set the model to Fable and the effort to High in
   it, check the folder it shows and press send" (the dry run names the two).
   **He must press send:** the app's link only fills the form in, and nothing can send it for him.
3. Run `conduct restart <conductor>` **as a background command** (it waits up to 15 minutes for the press, longer than
   a command in the foreground may run). The old session is alive all this while, so nothing has to outlive it.
4. When the command returns: exit 0, the next session is alive in the folder: archive this one, but where the last line
   says "lower than asked" tell Squirrel first. Exit 8, no session came:
   tell Squirrel, with the link the command printed; the handover still waits in the mailbox for whoever opens it.

**The model and effort.** The app's link can carry neither, so the form opens on the Mac's default model. The command takes
MODEL and EFFORT from the conductor's `lobster.conf` (opus and high where a line is missing) and names them where Squirrel
looks: the form's first line begins "Before you press send: set the model to Fable and the effort to High." Once the new
session is alive, it says what that session came up on, from the desktop app's own record of it (in `APP_SESSIONS`, only
read), looking every 10 seconds for up to 60:

- `Its model and effort, by the app's record: claude-fable-5-2, high (asked for: fable, high).`
- `Its model and effort, by the app's record: claude-opus-5-6, high: lower than asked (fable, high).`, and the last line is
  then `Its next session is up, lower than asked: tell Squirrel to set Fable at High effort in it, then archive this one.`
- `Its model and effort are not known: the app's record of it shows none after 60 seconds (asked for: fable, high).`

It is exit 0 each time: the session is up. A model whose name has none of haiku, sonnet, opus and fable in it is said and
never marked.

**What it checks first** (each a refusal, exit 3, nothing opened; the dry run makes the same checks):

- **The conductor's `lobster.conf` asks for a model and an effort there are:** MODEL is haiku, sonnet, opus or fable, and
  EFFORT low, medium, high, xhigh or max. Anything else, an empty value too, is refused with the line named.
- **It is the conductor's own session that runs it:** the run's `CLAUDE_CODE_SESSION_ID` must be the `sessionId` of a
  session that `claude agents --json` lists in the conductor's folder. Run in no Claude Code session (Terminal, `podium`),
  or by a session that is not alive there (another project's): refused. A project never restarts its conductor.
- **No other session is alive in the conductor's folder:** then the next one is already up, and another is never opened
  beside it.
- **A handover of this session waits in the conductor's mailbox:** a message from the conductor itself whose subject
  starts "Handover", in `new/`, sent at or after this session started. None: "hand over first". Only an older one: it is
  an earlier session's, and the line says when it was sent and when this session started.
- Where the listing of live sessions cannot be read, a line says that whose session this is and whether another is alive
  are not known, and it goes on; the newest handover waiting is then taken as this session's, and the line says so (as
  for a session listed with no start time).

**Then**, each step with a line and the time: it opens `claude://code/new` with the conductor's folder and a first line
of its own (a conductor has no `START-HERE.txt`): the model and effort to set, the session's title (`<conductor> · <day> <month>`), the folder it must
be in, that it follows a restart, and to start as its CLAUDE.md says and carry on from the handover. It waits up to
`RESTART_OPEN_WAIT` seconds (default 900), every 10, for a session that was not alive before: in the conductor's folder,
`Started, in the right folder: "NAME".`, what it runs on, `Its next session is up: archive this one now.` and exit 0; in another folder, a
line saying so, and the wait goes on. If no new session is alive anywhere `RESTART_REOPEN_WAIT` seconds (default 60) after
the link was opened, it opens the same link once more, only once. None by the end: exit 8, with the link.

```
$ ./conduct restart maestro --dry-run
Would restart maestro, as its own session's last step after its handover.
Its handover is waiting: 2026-12-24-0841-maestro-handover-2026-12-24-08-41z, sent 08:41Z, after this session started at 07:41Z.
Would open the form for its next session, "maestro · 24 December", in /Users/you/projects/code/maestro-code, for Squirrel to confirm its folder and press send:
  claude://code/new?folder=%2FUsers%2Fyou%2Fprojects%2Fcode%2Fmaestro-code&q=Before%20you%20press%20send%3A%20set%20the%20model%20to%20Fable%20and%20the%20effort%20to%20High.%20Session%20title%3A%20…
Would ask for Fable at High effort (MODEL and EFFORT in its lobster.conf; opus and high where a line is missing): the form's first line names them, and cannot set them: Squirrel must choose them before pressing send.
Would wait up to 900 seconds for the new session to be alive in its folder, and open the same link once more if none is alive anywhere after 60 seconds.
Dry run: nothing was opened.
$ ./conduct restart maestro
08:41Z Restart of maestro by its own session, step 1 of 3: its handover is waiting (2026-12-24-0841-maestro-handover-2026-12-24-08-41z, sent 08:41Z, after this session started at 07:41Z).
08:41Z Step 2 of 3: open the form for its next session, "maestro · 24 December", in /Users/you/projects/code/maestro-code, to run on Fable at High effort.
Opened the form for maestro's next session: Squirrel must set the model to Fable and the effort to High in it (the form cannot), confirm its folder and press send.
08:41Z Step 3 of 3: wait up to 900 seconds for the new session to be alive in its folder.
08:41Z Started, in the right folder: "maestro · next".
08:41Z Its model and effort, by the app's record: claude-fable-5-2, high (asked for: fable, high).
Its next session is up: archive this one now.
```

| Exit | Meaning |
|---|---|
| 0 | The new session is alive in the conductor's folder (or a dry run whose checks passed) |
| 2 | `--brief` or `--wait`, which are a project's: a conductor's next session reads its handover |
| 3 | Not run by the conductor's own session; another session alive in its folder; no handover of this session waiting; or the conductor's own `lobster.conf` would not do (a MODEL or EFFORT there is not, too) |
| 4 | The mailbox could not be listed, or `open` failed |
| 8 | The form was opened and no new session was alive in the folder in `RESTART_OPEN_WAIT` seconds: the line gives the link |

The first line the form carries, in full (the title and the folder are the conductor's):

> Before you press send: set the model to Fable and the effort to High. Session title: maestro · 24 December. This session must work in /Users/you/projects/code/maestro-code. If your working
> folder is anything else, say "the app opened me in the wrong folder" and stop. Otherwise: this session follows a restart
> of maestro's own session, which handed over and then ran conduct restart maestro to open this one. Start as CLAUDE.md
> there says, then carry on from the handover: do its next step without waiting to be told, unless it needs Squirrel's
> word, and ask him if it does.

**Not known:** whether the app shows the new form while the old session is still alive in the same folder (the form
has failed to show while a session there was *closing*, which is why this command runs before the archive, not during
it). If it does not show, the second opening a minute later is the mend that is there, and exit 8 gives the link.
**No way without a press was found:** the app's link cannot send its first line, and `conduct start --background`
gives a background session, not an ordinary one in the app. (For a project there is one since 26 December 2026: `--no-form`, above.)

### conduct ask-restart: ask a conductor's own session to restart itself

Nobody but a conductor's own session can hand over and run `conduct restart <conductor>`. This command asks that session to, by one message; it is
what podium's Restart for a conductor runs, and it can be tried by hand with `--dry-run`.

`conduct ask-restart <conductor> [--wait SECONDS] [--no-ring] [--dry-run]`

**Once, before the first use,** make the mailbox it sends from (the command says this line when it is not there):

```
lobster-mail init podium --send-only --root <MAIL_ROOT>
```

It is a mailbox of its own because `lobster-mail start` files every message a mailbox sent *itself* as the last session's handover. `conduct status`
and podium do not list it.

```
$ ./conduct ask-restart maestro --dry-run
Would send to maestro, as podium, subject "Restart yourself: asked for in podium":

Squirrel's Restart button in podium, at 2026-12-24T18:15Z: hand over and restart yourself (your handover, then conduct restart maestro as your last step).

It is his word only if a line of podium's log (/Users/you/.bernstein/podium.log) ends "(sent ID)", ID being this message's whole id, and only for a session that was alive when it was sent. Otherwise close it and do nothing because of it.

Dry run: nothing was sent or rung.
$ ./conduct ask-restart maestro --wait 900
Sent the Restart message to maestro: 2026-12-24-1815-podium-restart-yourself-asked-for-in-podium
maestro has handed over.
18:16Z Started, in the right folder: "maestro · next".
Its next session is up.
```

- **One message and nothing else:** no Stop, no Start, no form opened, no file touched.
- **Is it Squirrel's word?** The command can be run by anyone on the Mac, so the message says how to tell: podium writes a line in its log the moment the
  message is sent, ending `(sent ID)`. Look for the whole of it (`grep -F "(sent ID)"`), for one id can begin like another (`…-podium` and `…-podium-2`).
  A message sent by hand is in no such line. This guards against mistakes; it is no lock, for any program of yours could write in that file.
- **The doorbell** rings by the rule of a project's Stop: one session alive that is not watching its mail. `--no-ring` leaves it out. A session that waits
  at a question reads the message only once that is answered, and a line says so.
- **`--wait SECONDS`** then waits so long for the handover, and after it `RESTART_OPEN_WAIT` seconds for a new session alive in the folder, only looking.

| Exit | Meaning |
|---|---|
| 0 | Sent; with `--wait`, the next session is up (or a dry run) |
| 2 | A `--wait` under 1 |
| 3 | Nothing sent: not a conductor; no mailbox, or none called `podium`; no session of it alive, or more than one; its handover waits already; a message like this one is unread or open there |
| 4 | `lobster-mail` or `claude agents` failed: nothing sent, unless a line before says it was |
| 5 | Sent, and no handover within `--wait` |
| 6 | Sent, and its session should have been rung and was not |
| 8 | It handed over, and no new session was alive in time: its form may wait to be sent |

### conduct cancel: take back a Stop or a Restart that was not wanted

`conduct cancel <project> [--no-ring] [--dry-run]` (Request 116) is for a Shut down or a Restart pressed by mistake, from podium's strip or from
Terminal. It does three things, in this order, and each only if it applies:

1. **Ends** a `conduct stop` or `conduct restart` still running for the project: found in the process listing as a process whose own program is
   `conduct`, or Python running it, with `stop` or `restart` and the project as its argument. Never touched: another project's, a longer or shorter
   name, `conduct start`, `conduct status`, a watch, **the shell that runs the command, or one whose line names the project further on** (`conduct
   stop soups && conduct start stews` is a stop of soups alone; the shell goes on with what comes next). It sends SIGTERM and looks once a second for three seconds; one that is
   still there, or that cannot be signalled, is said (exit 5) and **nothing is sent**.
2. **Sends** the project's mailbox, as `bernstein`, **"Stop withdrawn: carry on"**: "The Stop of 09:12Z (ID) is withdrawn at Squirrel's word: do
   not hand over because of it; carry on as before it came; close both with `done`; keep your timer and your mail watch." (the Stop is the
   newest message from `bernstein` in its mailbox, unread, claimed or closed, beginning "Stop: hand over", sent in the last hour; a Restart's Stop is
   one; for a Stop that its session has closed already, and may be handing over for, the notice says so and asks it to close this one alone; one closed
   by a session that has handed over since is not counted). **Not twice:** a Stop that a notice of this kind already takes back (sent at or after it) is said to be withdrawn already, and
   nothing more is sent (a process still running is still ended).
3. **Rings** the session as `conduct stop` does (`--no-ring` sends and rings no one; see "the doorbell" and, since Request 116, a session
   whose mail watch has ended).

It refuses, exit 3 and nothing done: bernstein's own session and a conductor's; a mailbox that is not there; **a session that has handed over
already** (a Stop cannot be taken back then: "A Start is the way on"); and a project to which no Stop or Restart was sent in the last hour and
for which none runs. With a process running but no Stop sent, the process is ended and no withdrawal is sent (exit 0). A process listing that
cannot be read is said (in the dry run too), the withdrawal is still sent, and the exit is 4 (nothing was ended: end it yourself). A ring that failed is exit 6 after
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

### conduct usage: the weekly allowance, its burn rate, and the strip on podium

This section is in a file of its own: [`docs/USAGE.md`](docs/USAGE.md) (moved there whole on 26 December 2026).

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
- **budget** (Request 90): a session alive there is over `FIXED_LOAD_BUDGET`, `STARTUP_BUDGET` or `REQUEST_BUDGET` (from the same run of `session-check`, so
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

Each event is said once, and marked as said only once it is printed: one that could not be printed stops the watch (exit 4, and standard error says how many wait) and is said by the next one. What has been said is kept in `WATCH_STATE` (default `~/.bernstein/watch-state.json`), the one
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

This section is in a file of its own: [`docs/PODIUM.md`](docs/PODIUM.md) (moved there whole on 25 December 2026).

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
`SISTER`, `CLAWS`, `FOLDERS`, `MODEL`, `EFFORT`, `SESSION` (a non-code project's kind of session,
`cowork` or `code`: "A ganglion on the Mac" above) or `ACCOUNT` ("A second Claude account" above; a name that the setting `ACCOUNTS` does
not have is refused, and `ACCOUNT=` puts the project back on the first account). It never changes `KIND` or `SELF`, which say what the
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

## set-model: change a project's model or effort, and tell it

```
set-model [--dry-run] --as MAILBOX PROJECT MODEL=opus|sonnet|fable
set-model [--dry-run] --as MAILBOX PROJECT EFFORT=low|medium|high|xhigh|max
```

The narrow door beside `set-conf`, for whoever decides which projects run on which model (provisioner): it
changes `MODEL` or `EFFORT` in a project's `lobster.conf` and nothing else, then sends the project a notice,
as the mailbox given with `--as`, so that it needs no help from the conductor. The change is `set-conf`'s own
(one line, every other byte kept, the old file in the project's `_to_delete/`, `lobster.conf` never
half-written); what `set-model` adds is the narrower rules and the notice. **Needs a line in
`~/.bernstein.conf`: `OPUS_ONLY=` and the names of the projects that must stay on opus, separated by spaces,
or `none`.** With no such line `set-model` refuses every run: it does not guess which projects are the
complex ones. Run it with `--dry-run` first.

```
$ ./set-model --dry-run --as provisioner demo MODEL=sonnet
demo: /Users/me/projects/non-code/demo/lobster.conf
  is:       MODEL=opus
  would be: MODEL=sonnet
  the file as it is would be kept in /Users/me/projects/non-code/demo/_to_delete/before-conf-change-2026-12-22-1006/lobster.conf
Dry run: nothing was changed and nothing was sent. After the real run demo is sent this notice, as provisioner, subject "Notice: your MODEL is now sonnet":

To demo, from provisioner.

On 22 December 2026, 10:06Z your lobster.conf was changed with set-model: MODEL was opus and is now sonnet. The new setting counts from your next start; nothing else in your project changed. The file as it was is kept in /Users/me/projects/non-code/demo/_to_delete/before-conf-change-2026-12-22-1006/lobster.conf.
$ ./set-model --as provisioner demo MODEL=sonnet
demo: /Users/me/projects/non-code/demo/lobster.conf
  was: MODEL=opus
  now: MODEL=sonnet
  the file as it was is kept in /Users/me/projects/non-code/demo/_to_delete/before-conf-change-2026-12-22-1006/lobster.conf
Nothing was committed. The notice was sent to demo as provisioner: 2026-12-22-1006-provisioner-notice-your-model-is-now-sonnet
```

- **One setting a run**; a model and an effort are two runs, and two notices. A project already at the value
  is "nothing to change", exit 0, and nothing is sent.
- **The notice** is sent after the change (never in a dry run, which prints it whole), with `lobster-mail
  send --as MAILBOX --to PROJECT`. If the send fails, `lobster.conf` stays changed (the old file is kept);
  the run says so, gives the notice's text to send by hand, and exits 4. If the notice was delivered but the
  sender's own copy could not be kept, that is said on stderr and nothing is sent again (exit 0).
- **Nothing else.** It commits nothing and writes only what `set-conf` writes.

It refuses, changing and sending nothing (exit 3), each in a line of its own words:

- any setting but `MODEL` and `EFFORT` (`SISTER`, `CLAWS`, `FOLDERS`, `SESSION`, `KIND`, `SELF`, or one
  it does not know);
- a model other than `opus`, `sonnet` or `fable` (no `haiku` without Squirrel's special OK), and an effort
  that is not one of the five;
- while `OPUS_ONLY` is empty or missing; and `MODEL=sonnet` for a project `OPUS_ONLY` names, the one model
  lower than opus (its effort, `MODEL=fable`, and `MODEL=opus` again, are allowed);
- a conductor, and a project's own settings (`--as` the project itself);
- everything `set-conf` refuses: a project not found, a file that is not plain, a value `conduct start`
  would refuse, a session on duty (the change counts at the next start), a file in the way.

Bad arguments (a missing `--as`, a name that is not a project name, a shortened flag) and a bad line in
`~/.bernstein.conf` are exit 2. Exit codes: 0 changed, would change, or nothing to change; 2 bad arguments or
settings; 3 refused; 4 the duty listing could not be had, the write failed, or the notice could not be sent.

## rename-lobster: rename a claw or a ganglion

```
rename-lobster OLD NEW [--github] [--facts-to FILE] [--dry-run]
```

It renames a lone claw (`SISTER` empty) or a ganglion, never one half of a pair (`NAME` and `NAME-tools`), a feeler or a
conductor. Every check comes first, and nothing is changed if any fails: NEW a good name and free as a folder, a mailbox
and a project; OLD with a mailbox; every other project's `lobster.conf` readable (exit 4 where one that may name OLD is not); nobody on duty for it, nor for any project whose `lobster.conf` would change; no session
alive in its folder. Then, in order:

1. with `--github`, its repository on GitHub, by its name alone (`PATCH repos/OWNER/OLD`), with `GITHUB_TOKEN` from
   lobster-tools' `secrets run github --need GITHUB_TOKEN -- …`, so that nothing on the Mac moves if GitHub refuses. Where its
   answer does not come, whether it was renamed is not known, and the message says where to look and what to run then (exit 5);
2. its folder (for `OLD-code/OLD`, both levels; where the second cannot be renamed, the first gets its old name back);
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
a sixth of a second over the first run of a script it has not seen.

Most calls never start it. Where a command starts one of these links with `subprocess.run`, `tests/tier2/standin.py`
answers inside the test process what the script would have printed, logged and written, since some 9,600 starts
were about a third of the suite's processor time. The script is still started for a command run as a real program, for a link a
test has replaced, and for any call whose answer is not plain. `tests/tier2/test_standin.py` runs over a hundred
calls both ways, three times over, and holds the two to the same answers: change what a stand-in does in both files.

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

Notes from before 14 December 2026 are in [`docs/NOTES-FOR-USERS-to-2026-12-13.md`](docs/NOTES-FOR-USERS-to-2026-12-13.md) (moved there whole; this section keeps the newer ones).

Notes from before 19 December 2026 are in [`docs/NOTES-FOR-USERS-to-2026-12-18.md`](docs/NOTES-FOR-USERS-to-2026-12-18.md) (moved there whole; this section keeps the newer ones).

Notes from before 22 December 2026 are in [`docs/NOTES-FOR-USERS-to-2026-12-21.md`](docs/NOTES-FOR-USERS-to-2026-12-21.md) (moved there whole; this section keeps the newer ones).

Notes from before 24 December 2026 are in [`docs/NOTES-FOR-USERS-to-2026-12-23.md`](docs/NOTES-FOR-USERS-to-2026-12-23.md) (moved there whole; this section keeps the newer ones).

Notes of 24 December 2026 are in [`docs/NOTES-FOR-USERS-to-2026-12-24.md`](docs/NOTES-FOR-USERS-to-2026-12-24.md) (moved there whole; this section keeps the newer ones).

Notes of 25 December 2026 are in [`docs/NOTES-FOR-USERS-to-2026-12-25.md`](docs/NOTES-FOR-USERS-to-2026-12-25.md) (moved there whole; this section keeps the newer ones).

- 26 December 2026 (Request 156): **exit code 10 of `conduct start --background` is new: the session is up,** has its Start and runs on another model than was asked for; do not start it again. **The model is now asked for by its full id,** which the new setting `MODEL_IDS` gives for each word (`opus=claude-opus-5-6 sonnet=claude-sonnet-5-6`), since the `claude` command takes `opus` and `sonnet` for older models than the app does. Until it is set the word is passed as before, and a line says so. The last line now says which model the session came up on. A start may take up to 30 seconds as before, and now does so where the session has not replied sooner. `--no-form` prints the id.
- 26 December 2026 (Request 155, part 2, third piece): **every verb with `--all`, `conduct rods`, a notice's ring and `conduct check`'s work on every Claude account,** each project on its own, and podium has its buttons there, but Start and Restart (it needs one restart). `conduct status`, `waiting` and `check` look at every account that `ACCOUNTS` names and somebody has signed in to, though no project's line names it. `finish` goes to a session on another account with a stale duty too. Nothing is passed over for its account any more. With no `ACCOUNTS` in the settings nothing changes. See "A second Claude account".
- 26 December 2026 (Request 155, part 2, second piece): **`conduct stop --all` stops the sessions of every Claude account in one run,** and passes nobody over for the account: whoever is on duty is sent the Stop, though the account cannot be looked at. **All the Stops are sent before the first ring,** with one account too, so the lines `Rang ...` come after all the lines `Sent ...`: a ring takes up to a minute and a half, and nobody's Stop waits for another's. A Stop that cannot be sent keeps none from the others any more, with one account too: each is named and the exit code is 4. **Exit 0 now means that everybody was reached:** it is 6 where somebody on duty could not be looked for, or a stale duty was sent none because the listing could not be read. See "A second Claude account".
- 26 December 2026 (Request 155, part 2, first piece): **`conduct start --background`, `stop`, `finish`, `reset`, `dormant`, `wake`, `dream`, `cancel` and `ring` work on a project of a second Claude account, one named at a time,** on that account; `restart` and a start in the app refuse it with the lines to run in their place. **Where `ACCOUNTS` is set, `start`, `restart` and `reset` refuse a project, of whatever account, that has a session alive on another account** (exit 3), or that may have worked on one that cannot be looked at (exit 4); so do `rename-lobster` and `promote-lobster`. `reset` is refused there too where the project's own account cannot be read. `stop`, `dormant`, `wake` and `dream` send their message wherever such a session is, though they can neither ring nor end it. `CLAUDE_CONFIG_DIR=... conduct start` is no longer the way there: set `ACCOUNTS` and the project's `ACCOUNT` line, and leave the variable out. The lines `claude logs` and `claude stop` that a start and a stop print begin with that variable where the session needs it. `--all`, `rods`, a notice's ring and podium's buttons still pass such a project over; the `why` of `offers` is worded anew. With no `ACCOUNTS` in the settings nothing changes. See "A second Claude account".
- 26 December 2026 (Request 155, fourth piece): **`conduct tokens`, `startup` and `growth` go by the Claude account that a project is on,** and `tokens` gives each account's sum apart (`by_account` in `--json`), with the sum of all as `total`, as before. `conduct usage` is of the first account alone. With every project on the first account nothing that is printed changes. See "A second Claude account".
- 26 December 2026 (Request 155, third piece): **`conduct status`, `waiting`, `watch` and `check` see the sessions of a second Claude account,** for the projects whose `lobster.conf` names it; so does podium, which says the account beside the name. `conduct check` rings nobody there, and tells bernstein. `status --json` has new keys, only where a further account is in use: `accounts` at the top, `live_unread` in a row, `account` in `live` and `live_elsewhere`. With no `ACCOUNT` line anywhere `claude` is asked what it was, and nothing that is printed changes but one thing: beside a background session that is alive `conduct status` no longer speaks of an earlier session of the app as the project's. See "A second Claude account". podium needs one restart.
- 26 December 2026 (gardener's review of Request 155): **where a second Claude account is set up,** `conduct stop --all` ends with the projects it did not stop for their account; a project whose account cannot be read is refused, or passed over by `--all`, and not taken for one of the first; and `set-conf NAME ACCOUNT=...` refuses while a session of the first account is alive there. With no `ACCOUNTS` in the settings nothing changes.
- 26 December 2026 (Request 155, second piece): **a project can be said to be on a second Claude account:** the setting `ACCOUNTS`, and `ACCOUNT` in its `lobster.conf`, which `set-conf` writes. As yet every verb that acts on its session refuses it, and `--all` passes it over and says so. With no such line nothing changes, in what is printed too. See "A second Claude account".
- 26 December 2026 (Request 155, first piece): **podium opens a session that runs in the background,** on every page: its button says "Open on claude.ai" and opens a page beside podium's. Before, the Projects page had no such link, and wherever the app still kept an earlier session of the project podium opened that one, and took its unread reply or question for the background session's. Where the link is not known podium says so. `conduct status --json`: `session` has `transcript` besides. Needs one restart of podium.
- 26 December 2026 (Request 153): **`conduct restart` takes a feeler, and podium offers Restart on its entry,** as for any other project: the same checks, dry run, `--brief` and `--no-form`. Refused, and not offered, while a Finish stands: where bernstein's newest Start or Finish to it is a Finish. `conduct finish` is as it was. Needs one restart of podium.
- 26 December 2026 (Squirrel's yes): **podium's Fuel page shows the forecast as a table:** the verdict on top, then a row for each bar with the per cent used, at the target, when the per cent is reached and the cost a point, the bar nearer its limit first. It takes the place of the long sentence, and of the sentence on the Fable bar. Nothing is left out. Needs one restart of podium.
- 26 December 2026 (gardener's review of Request 152): **podium's Fuel page is right in every state of a target:** a bar at or over the target's per cent is "already used"; once the target's time has passed the time is that of the full bar; with the Fable bar named the main bar's figures follow; an assumed figure is called so. `conduct watch` that cannot print says how many events wait. Needs the same restart of podium.
- 26 December 2026 (Request 152): **podium's Fuel page no longer gives the main bar's time as the Fable bar's.** With the Fable bar named in the forecast, its time, per cent and dollars a point are that bar's own (the last two beyond what was asked, at `product-manager`'s yes). `allowance_why` is said beside a forecast too. A time that falls after the reset is said as "not reached before the reset", or "the bar lasts to the reset"; it was said by its weekday, as if it were this week's. Needs one restart of podium.
- 26 December 2026 (gardener's review): **`conduct watch` marks an event as said only once it is printed.** With nowhere to print it (a full disk) it now stops with exit 4 and the next watch says the event; before, it was marked first, and could be lost. **`conduct rods` and `conduct ring` change and ring nothing** where what they say first cannot be printed: exit 4, as `start` and `stop` do. Nothing else changes.
- 26 December 2026 (Request 149): **`conduct start` and `conduct restart` take `--no-form`: they open no form, and print what your session is to pass to the app's own `start_session`,** so that nobody need press Send. Where the project's own model, effort or usual permission mode is not known, or is above your session's own, the form is opened as ever and a line says why. Never use both the tool and the form's link. Without the flag nothing changes. The app's record of a session follows a change of its permission mode at once (tried on 26 December 2026), so the mode passed is the one the project runs in now. **It takes away a press that is Squirrel's:** since 26 December 2026, 02:09Z, he lets bernstein start so a project that has handed over with "Carry on now: yes", and nothing else; where the app refuses or shows a card, the press is his. **When the tool starts one, as seen that day:** on a turn begun by Squirrel's own words, typed at the Mac ("start NAME"). On a turn that a mail or a timer began it refuses (`Start sessions only on the user's own words to you here`; one start at 01:56Z went through, unexplained), and so it does while he works over Remote Control. So give the flag for a start that he asks for in the chat, and leave it out for a handover that comes by mail: the form is then opened at once. After a refusal, `conduct start NAME --again` opens the form.


## Contributing

Dev tooling (pytest, pytest-cov, ruff) goes in a `.venv` from `requirements-dev.txt`. Changes are
made test-first, on `main`.
