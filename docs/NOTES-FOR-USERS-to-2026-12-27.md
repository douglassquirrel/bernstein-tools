# Notes for users of 27 December 2026

The dated notes of the `README.md`, "Notes for users", of 27 December 2026, moved here whole and unchanged (newest first, as they were). Newer notes are in the README.

- 27 December 2026: `conduct check` looks at the window of an older session beside a newer one too, where the older one's own mail watch runs, and at both of two that began in the same second.
- 27 December 2026 (Request 160): **the Stop message asks for a shorter CLAUDE.md before the handover,** as does a Dream with `--then stop`; not of a feeler or a conductor. A restart's Stop is the
  same message. The handover may take a few minutes longer for it, so give `--wait` some room. The dry run of `stop --all` shows both wordings, each with the projects it goes to.
- 27 December 2026 (Request 159): **`set-conf` sets `KEEP_OUTPUT` (`yes` or `no`), and takes several projects in one run:** `set-conf KEEP_OUTPUT=yes PROJECT PROJECT ...`, for any setting it
  knows. One that is refused, as with somebody on duty, is passed over and named, the others are done, and the exit code is 3. `set-conf PROJECT KEY=VALUE` is as it was.
- 27 December 2026 (Request 158): **`conduct check` tells bernstein when a session's context window is filling:** at `CONTEXT_WARN` (60%) and each 10 above it, once for each level and
  session, and from 80% as an urgent mail every 30 minutes until the session has handed over or ended. It also tells once of a window that has not been known for 10 minutes. Each project's line
  now ends with the percentage (`soups-tools: awake (busy), 63%`, or `, window not known`), and its `--json` has `windows`. **bernstein is mailed about its own window too.** The first look
  tells at once of everybody at 60% or over. No setting to make, and podium, which runs the check, needs no restart.
