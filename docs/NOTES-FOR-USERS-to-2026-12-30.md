# Notes for users of 30 December 2026, to 07:30Z

The dated notes of bernstein's `README.md`, "Notes for users", from the morning of 30 December 2026, moved here whole and unchanged (newest first, as they were). Newer notes are in the README.

- 30 December 2026 (Request 131, point 2): **`conduct start` opens no form where it could not see whether a session of the project is alive:** where the listing of live sessions cannot be read in
  three looks it ends with 4, and nothing is sent or opened (until now it said so and went on). **New flag `--looked`:** you have looked in the app, no session of the project is open there, and the
  form is to be opened all the same. podium's Start says the same and has no such button. `restart` is as it was.
- 30 December 2026 (gardener's four points on the notes below): `conduct stop` now **ends with 6 where it passes over a session known not to have handed over** (an old one and one opened since in the
  same folder), no longer with 0, and with `--no-ring` names one opened since. In a wait, a look that fails does not make an old handover an answer, and a session closed without a handover is not said
  to have handed over (exit 5). `conduct restart` refused because another session was opened meanwhile says so, and gives no line that would stop that one; a form that cannot be opened a second time
  ends no wait.
- 30 December 2026 (Request 133, points 2 and 3): **`conduct restart` that fails once the project has handed over says so:** that nobody is on duty for it, and whether its Start was sent, may have been
  or was not, with the line to run or the form's link; the exit code is that of what failed. **`conduct cancel` ends the process first** and reads the duties and the mail after that, one second later:
  a Stop that went out in between is withdrawn. It names a `conduct stop --all` that still runs, which it does not end, and where the processes cannot be listed and no Stop is found it ends with 4,
  no longer with "there is nothing to cancel" (3).
- 30 December 2026 (Request 133, points 1 and 4): **`conduct check` reads the duty again just before each ring:** one that has handed over since the look began is not rung, nor is one of which that is
  not known (exit 4). It keeps each ring and each pace as it makes it, so that a look that podium ends does not make them again, and rings nobody once the look is five minutes old: "left for the
  next one".
- 30 December 2026 (Request 131, point 1): **a handover that waits is no longer taken for that of whoever is alive now.** Where a session was opened since the handover was sent, by hand say, and has
  not run `lobster-mail start` yet, nobody is on duty and the old handover still waits; that session has handed nothing over. `conduct stop` (`--all` too) now sends it the Stop and rings it, and
  waits for a handover of its own; `restart` does the same and opens nothing before that; a background one is not ended without it; `ring`, `dormant`, `wake` and `dream` reach it; `status` and
  podium say "alive, not on duty", no longer "not archived". An old session that the app has only started again counts by when its transcript began. No new flag and no new exit code.
- 30 December 2026 (Request 131, points 3 and 4): **`conduct stop --wait` goes on where one look at the duties fails,** and one that ends without an answer says who was still on duty when they were
  last read, and which background sessions are open (exit 5). No program that `conduct` runs for its answer is waited for longer than 60 seconds (exit 4: "gave no answer in 60 seconds"). A listing
  of live sessions in which no entry has a folder, as from a later Claude Code that calls it something else, is one that cannot be read, no longer "nobody is alive".
- 30 December 2026 (Request 162): **the form that `conduct start` and `conduct restart` open for a Claude Code session begins with the model and effort to set in it,**
  from the project's `lobster.conf`: `Before you press send: set the model to Sonnet and the effort to High. Session title: …`. The app's form keeps those picked last.
  The dry run has a new line under the link, `The form will say: …`. With `--no-form` the link has the sentence and `prompt` has not. podium needs no restart. Nothing else
  changed: a project with no MODEL or EFFORT line is refused (exit 3), as before.
