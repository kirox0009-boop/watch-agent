# watch-agent

Give an AI agent **eyes and ears**: point it at a video (local file or URL) and it comes back with
timestamped frames plus a transcript — or, with a Gemini key, a full video-and-audio answer from
Google's video model.

Two engines, one command:

| Engine | Sees video | Hears audio | Needs |
| --- | --- | --- | --- |
| `gemini` | ✅ whole video | ✅ | `GEMINI_API_KEY` (free tier) |
| `local` | ✅ sampled frames | ✅ via captions / Groq / OpenAI / WhisperX | `ffmpeg` + `yt-dlp` |

Native captions always win. A cloud or local ASR backend is only the fallback for videos without them.

```bash
python skills/watch/scripts/watch.py "C:/videos/demo.mp4" --question "What is on screen at 0:12?" --engine gemini
```

---

## 1. Requirements

- **Python 3.10+** (`python --version`)
- **ffmpeg** on `PATH` — needed for frame extraction and audio in the local engine
- **yt-dlp** on `PATH` — needed for URLs (`--engine gemini` works on YouTube without it)

```bash
# Windows
winget install Gyan.FFmpeg
python -m pip install -U yt-dlp

# macOS
brew install ffmpeg yt-dlp

# Debian/Ubuntu
sudo apt install ffmpeg && python3 -m pip install -U yt-dlp
```

## 2. API keys

Keys live in one file outside the repo (never committed):

```
~/.config/watch/.env          # macOS / Linux
C:\Users\<you>\.config\watch\.env   # Windows
```

Create it from the template:

```bash
python bootstrap.py --init-config
# or copy .env.example to the path above and fill it in
```

Then add whichever keys you have:

| Key | Used for | Get it |
| --- | --- | --- |
| `GEMINI_API_KEY` | visual + audio understanding (whole video) | https://aistudio.google.com/apikey |
| `GROQ_API_KEY` | fast cloud speech-to-text fallback | https://console.groq.com/keys |
| `OPENAI_API_KEY` | cloud speech-to-text fallback | https://platform.openai.com/api-keys |

Only one key is enough to start: Gemini alone gives you video **and** audio. Groq alone gives you
frames + speech without Google.

Key lookup order: process environment → `~/.config/watch/.env` → `.env` in the current directory.

## 3. Setup

```bash
python bootstrap.py                 # checks python, ffmpeg, yt-dlp, config; prints what is missing
python skills/watch/scripts/setup.py --json
```

Pick an engine and optional speech backend:

```bash
python skills/watch/scripts/setup.py --engine gemini            # key required first
python skills/watch/scripts/setup.py --engine local --backend groq --detail balanced
python skills/watch/scripts/setup.py --engine local --backend whisperx   # offline, ~1.5 GB models
python skills/watch/scripts/setup.py --check                    # fast preflight, exit 0 = ready
```

`--backend whisperx` installs a managed `uv` + Python 3.12 environment in `~/.cache/watch/whisperx-venv`
and warm-loads the model, so audio never leaves the machine. Needs ~3 GB disk and 8 GB RAM.

## 4. Usage

```bash
SRC="skills/watch/scripts/watch.py"

python "$SRC" <url-or-path> --question "<what you want to know>"
python "$SRC" <url-or-path> --engine gemini --question "Summarise the dashboard at 0:20"
python "$SRC" <url-or-path> --detail balanced --resolution 1024 --out-dir out
python "$SRC" <url-or-path> --start 1:10 --end 2:30 --question "What changed?"
python "$SRC" <url-or-path> --timestamps 4:32,7:10 --detail transcript
python "$SRC" <url-or-path> --whisper groq --sub-lang auto
```

Useful flags: `--engine auto|gemini|local`, `--detail transcript|efficient|balanced|token-burner`,
`--max-frames N`, `--fps F`, `--no-dedup`, `--no-whisper`, `--cookies-from-browser BROWSER`,
`--out-dir DIR`.

Output: a Markdown report with a work directory of timestamped JPEG frames, the transcript, and
(if captions/ASR are unavailable) an explicit note about the missing evidence.

## 5. Environment reference

| Variable | Default | Meaning |
| --- | --- | --- |
| `GEMINI_API_KEY` | – | enables the `gemini` engine |
| `GROQ_API_KEY` | – | Groq transcription |
| `OPENAI_API_KEY` | – | OpenAI transcription |
| `WATCH_ENGINE` | `auto` | `auto` uses Gemini when a key resolves |
| `WATCH_DETAIL` | `balanced` | frame sampling density |
| `WATCH_WHISPER_BACKEND` | `auto` | `auto`, `groq`, `openai`, `whisperx`, `none` |
| `WATCH_GEMINI_MODEL` | `gemini-3.7-flash` | Gemini model id |
| `WATCH_GEMINI_TIMEOUT` | `600` | seconds |
| `WATCH_SUB_LANG` | `auto` | caption language |
| `WATCH_COOKIES_FILE` / `WATCH_COOKIES_FROM_BROWSER` | – | private / logged-in sources |
| `WATCH_WHISPERX_MODEL` | `small` | `tiny`…`large-v3` |
| `WATCH_WHISPERX_DEVICE` | `cpu` | `cpu` or `cuda` |
| `WATCH_WHISPERX_COMPUTE_TYPE` | `int8` | ctranslate2 compute type |
| `WATCH_WHISPERX_BATCH_SIZE` | `8` | inference batch |
| `WATCH_WHISPERX_LANGUAGE` | – | spoken-language hint |
| `WATCH_WHISPERX_TIMEOUT` | – | seconds, no deadline by default |
| `WATCH_WHISPERX_BIN` | – | explicit whisperx executable |

## 6. Troubleshooting

**`Gemini location not supported` / HTTP 400** — the Gemini API blocks some regions. Use a
supported-region network, or run `--engine local` with `--whisper groq`.

**`ffmpeg: command not found`** — install it and restart the shell (`winget install Gyan.FFmpeg`).

**Download fails with 403** — update yt-dlp (`python -m pip install -U yt-dlp`) and retry once.
Private or logged-in videos need `--cookies-from-browser chrome` (opt-in; watch never reads browser
sessions on its own).

**Transcript is nonsense** — set `WATCH_WHISPERX_LANGUAGE=<code>` or switch to
`WATCH_WHISPERX_MODEL=large-v3`, then rerun the installer.

**Frames are too low-res for text** — add `--resolution 1024` (or `1280`).

## 7. Layout

```
bootstrap.py                     # env check + config scaffold, no dependencies
.env.example                     # every supported key/variable, commented
skills/watch/SKILL.md            # the skill contract an agent reads
skills/watch/scripts/
  watch.py                       # entry point: download → frames → transcript
  download.py  frames.py         # yt-dlp wrapper, ffmpeg frame extraction
  transcribe.py  whisper.py      # captions + cloud ASR fallback
  local_whisperx.py              # offline ASR in its own managed venv
  gemini.py                      # full-video understanding
  config.py  runtime.py  setup.py
```

## 8. Credits & license

The `skills/watch` implementation comes from **claude-video** by Bradley Bonanno
(https://github.com/bradautomates/claude-video, MIT, skill version 0.3.2) — see `NOTICE.md`.
This repository repackages it with a standalone bootstrap and setup documentation.
Licensed under the MIT License; see `LICENSE`.
