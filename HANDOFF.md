# HANDOFF

Read this first. It is the durable memory of the work, written so a **fresh machine with no chat
history** can continue instead of starting over.

- Last updated: **2026-12-06**
- Repo: `kirox0009-boop/watch-agent` (public, MIT)
- Local clone on the original machine: `C:\Users\Administrator\watch-agent`

---

## 1. What this repo is

A standalone package of the **watch** skill: give an agent a video (URL or local file) and it returns
timestamped frames plus a transcript, or — with a `GEMINI_API_KEY` — a full video-and-audio answer
from Google's video model.

The `skills/watch` code is upstream **claude-video** by Bradley Bonanno (MIT, skill v0.3.2). See
`NOTICE.md`. Everything else (`README.md`, `.env.example`, `bootstrap.py`) is local scaffolding so the
environment can be rebuilt on any machine.

## 2. Resume on a new machine (VPS)

```bash
git clone https://github.com/kirox0009-boop/watch-agent
cd watch-agent
python bootstrap.py --init-config     # creates ~/.config/watch/.env from .env.example
# add keys to that file (see section 4)
python bootstrap.py                   # prints exactly what is missing and the next command
python skills/watch/scripts/setup.py --engine gemini
python skills/watch/scripts/watch.py "<url-or-path>" --question "what happens in this video?"
```

Requirements: Python 3.10+, `ffmpeg` (and `ffprobe`), `yt-dlp`.

```bash
# Debian/Ubuntu VPS
sudo apt update && sudo apt install -y ffmpeg python3-pip
python3 -m pip install -U yt-dlp
```

If the new box has no display/browser, everything here still works — the skill only needs a shell.

## 3. Repo inventory

| Path | Purpose |
| --- | --- |
| `README.md` | install, API keys, usage, troubleshooting |
| `bootstrap.py` | dependency check, config scaffold, next-command hints (`--json` for machines) |
| `.env.example` | every supported key/variable, commented |
| `skills/watch/SKILL.md` | the skill contract an agent reads |
| `skills/watch/scripts/*.py` | upstream implementation (download → frames → transcript, Gemini, ASR) |
| `NOTICE.md` | upstream attribution (MIT requirement) |
| `LICENSE` | MIT |

## 4. Secrets

Keys are **never** in this repo. They live in `~/.config/watch/.env` (Windows:
`C:\Users\<you>\.config\watch\.env`).

Move them to the new machine with `scp`, not with git:

```bash
scp ~/.config/watch/.env user@new-vps:~/.config/watch/.env   # create the dir first
chmod 600 ~/.config/watch/.env
```

Or leave them and paste fresh ones after `bootstrap.py --init-config`.

| Key | Unlocks |
| --- | --- |
| `GEMINI_API_KEY` | visual + audio (whole video): https://aistudio.google.com/apikey |
| `GROQ_API_KEY` | cloud speech-to-text: https://console.groq.com/keys |
| `OPENAI_API_KEY` | cloud speech-to-text: https://platform.openai.com/api-keys |

No key needed for the offline path: `setup.py --engine local --backend whisperx` (~1.5 GB models).

## 5. Status

Done and verified on the original machine (2026-12-06):

- Repo created, 18 files pushed, default branch `main`, MIT license detected, topics set.
- `python bootstrap.py` → exit 0, detected python 3.12.7, ffmpeg/ffprobe/yt-dlp, engine `gemini`,
  speech backend `groq`.
- `python skills/watch/scripts/setup.py --check` → exit 0.
- Real run from this repo path on a 25 s 1032×1280 mp4 (`--engine local --detail transcript
  --whisper groq`) produced a valid report with a Groq transcript.

Open / not done:

- No CI, no tests copied (upstream has a pytest suite in its own repo; not included here).
- Gemini was **location-blocked** on the original machine (`HTTP 400 location is not supported`),
  so the `gemini` engine is wired but was only exercised through the local + Groq path. Retry on the
  new VPS — if it works there, update this section.
- `.env.example` is a template only; a first-run `.env` is not shipped on purpose.

## 6. Related work outside this repo

A second, separate project (MERIDIAN trading desk) was in flight on the same machine. Notes for
whoever continues both:

- Local path: `C:\meridian`, remote `https://github.com/kirox0009-boop/meridian`.
- Uncommitted at handoff: HUD rewrite (`frontend/src/App.tsx`, `frontend/src/main.tsx`,
  `frontend/src/components/Hud.tsx`, `frontend/src/styles/hud.css`) and the MT5 bridge backend
  (`backend/app/bridge.py`, `backend/app/main.py`), plus `mt5/` EA sources. `backend/tests/test_engines.py`
  shows as deleted — decide before committing.
- `lab/` (~330 MB: ffmpeg build + a claude-video clone + analysis output) is untracked and should be
  git-ignored or left out, never committed.
- Production assets there are built with esbuild into `frontend/dist` (they are git-ignored); `tsc`
  and `vite build` had been failing on that box because it ran out of memory.

## 7. Environment quirks seen so far

- **Gemini region block** — use a supported-region network or fall back to `--engine local`.
- **ffmpeg not on PATH** by default on the original Windows box (it sat in a local `tools/` folder);
  `bootstrap.py` reports this instead of failing silently.
- **5.2 GB RAM / low free disk** — keep an eye on `out/` work dirs; they are disposable.
- Windows git may rewrite LF → CRLF on checkout; the scripts run fine either way.
