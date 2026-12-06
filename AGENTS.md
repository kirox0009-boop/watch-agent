# AGENTS.md

Instructions for any coding agent that opens this repository.

1. **Read `HANDOFF.md` first.** It carries the state of the work so a new machine does not restart
   from zero. Update it at the end of a session instead of leaving context only in chat.
2. **Never commit secrets.** Keys belong in `~/.config/watch/.env`, which is git-ignored. Do not print
   key values, and do not move them into `.env` inside the repo.
3. **`skills/watch/` is upstream code** from claude-video (MIT, see `NOTICE.md`). Keep edits minimal;
   if you change an upstream file, say so in the commit message and note it in `NOTICE.md`.
4. **Verify before claiming done.** `python bootstrap.py` must exit 0, and
   `python skills/watch/scripts/setup.py --check` must exit 0. A real run:
   `python skills/watch/scripts/watch.py "<sample>" --engine local --detail transcript`.
5. **Stay cross-platform.** Scripts are standard-library Python that must run on Windows, macOS and
   Linux. No shell-only assumptions in `bootstrap.py`.
6. **Keep the README honest.** If a flag, variable or requirement changes, update `README.md` in the
   same commit.
