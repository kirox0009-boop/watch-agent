#!/usr/bin/env python3
"""Cross-platform bootstrap for watch-agent.

Checks the interpreter and the base binaries, optionally scaffolds the user config
file from .env.example, and reports the exact next command to run.

  python bootstrap.py               # check everything, print next steps
  python bootstrap.py --init-config # also create ~/.config/watch/.env if missing
  python bootstrap.py --json        # machine-readable status

Standard library only. Never prints or stores key values.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

MIN_PYTHON = (3, 10)
ROOT = Path(__file__).resolve().parent
SETUP = ROOT / 'skills' / 'watch' / 'scripts' / 'setup.py'
WATCH = ROOT / 'skills' / 'watch' / 'scripts' / 'watch.py'
CONFIG_DIR = Path.home() / '.config' / 'watch'
CONFIG_FILE = CONFIG_DIR / '.env'
TEMPLATE = ROOT / '.env.example'
KEYS = ('GEMINI_API_KEY', 'GROQ_API_KEY', 'OPENAI_API_KEY')


def which(name: str) -> str | None:
    return shutil.which(name)


def config_keys(path: Path) -> dict[str, bool]:
    """Presence only -- values are never read out of the file beyond a non-empty test."""
    found = {key: False for key in KEYS}
    if not path.exists():
        return found
    try:
        text = path.read_text(encoding='utf-8-sig', errors='replace')
    except OSError:
        return found
    for line in text.splitlines():
        raw = line.strip()
        if not raw or raw.startswith('#') or '=' not in raw:
            continue
        key, value = raw.split('=', 1)
        key = key.strip()
        if key in found:
            found[key] = bool(value.strip().strip('"\'') or os.environ.get(key))
    for key in found:
        found[key] = found[key] or bool(os.environ.get(key, '').strip())
    return found


def init_config(force: bool = False) -> str:
    if CONFIG_FILE.exists() and not force:
        return 'exists'
    if not TEMPLATE.exists():
        return 'template-missing'
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(TEMPLATE.read_text(encoding='utf-8'), encoding='utf-8', newline='\n')
    try:
        os.chmod(CONFIG_FILE, 0o600)
    except OSError:
        pass  # Windows ACLs are not POSIX; the file is still outside the repo.
    return 'created'


def collect() -> dict:
    py_ok = sys.version_info >= MIN_PYTHON
    bins = {name: which(name) for name in ('ffmpeg', 'ffprobe', 'yt-dlp')}
    keys = config_keys(CONFIG_FILE)
    engine = 'gemini' if keys['GEMINI_API_KEY'] else 'local'
    binaries_ok = all(bins['ffmpeg'] and bins['ffprobe'])
    can_proceed = py_ok and (binaries_ok or keys['GEMINI_API_KEY'])
    backend = 'groq' if keys['GROQ_API_KEY'] else ('openai' if keys['OPENAI_API_KEY'] else 'none')
    return {
        'python': sys.version.split()[0],
        'python_ok': py_ok,
        'binaries': bins,
        'missing_binaries': [name for name, path in bins.items() if not path],
        'config_file': str(CONFIG_FILE),
        'config_exists': CONFIG_FILE.exists(),
        'keys': keys,
        'engine': engine,
        'speech_backend': backend,
        'can_proceed': can_proceed,
        'setup_present': SETUP.exists() and WATCH.exists(),
    }


def report(status: dict) -> None:
    print('watch-agent bootstrap')
    print('=' * 52)
    print(f"python           {status['python']} {'OK' if status['python_ok'] else 'NEEDS 3.10+'}")
    for name, path in status['binaries'].items():
        print(f"{name:<16} {path or 'MISSING'}")
    print(f"config file      {status['config_file']} {'(found)' if status['config_exists'] else '(missing)'}")
    for key, present in status['keys'].items():
        print(f"{key:<16} {'set' if present else '-'}")
    print(f"engine           {status['engine']}")
    print(f"speech backend   {status['speech_backend']}")
    print(f"skill scripts    {'OK' if status['setup_present'] else 'MISSING'}")
    print()

    if not status['python_ok']:
        print('Install Python 3.10+ from https://python.org/downloads and rerun.')
    if not status['config_exists']:
        print('Create the config file:  python bootstrap.py --init-config')
    if status['missing_binaries']:
        print('Install the missing binaries:')
        print('  Windows : winget install Gyan.FFmpeg && python -m pip install -U yt-dlp')
        print('  macOS   : brew install ffmpeg yt-dlp')
        print('  Linux   : sudo apt install ffmpeg && python3 -m pip install -U yt-dlp')
    if not any(status['keys'].values()):
        print('Add at least one key to the config file:')
        print('  GEMINI_API_KEY  https://aistudio.google.com/apikey   (video + audio)')
        print('  GROQ_API_KEY    https://console.groq.com/keys        (speech only)')
    print()
    if status['can_proceed']:
        engine = status['engine']
        backend = status['speech_backend']
        print('Ready. Finish setup, then watch something:')
        if engine == 'gemini':
            print(f'  python "{SETUP}" --engine gemini')
        else:
            print(f'  python "{SETUP}" --engine local --backend {backend} --detail balanced')
        print(f'  python "{WATCH}" "<url-or-path>" --question "What happens in this video?"')
    else:
        print('Not ready yet: fix the items marked above, then rerun this script.')


def main() -> int:
    parser = argparse.ArgumentParser(description='Check and scaffold watch-agent.')
    parser.add_argument('--init-config', action='store_true', help='create the user config file if missing')
    parser.add_argument('--force', action='store_true', help='overwrite an existing config file')
    parser.add_argument('--json', action='store_true', help='print JSON status')
    args = parser.parse_args()

    if args.init_config:
        result = init_config(force=args.force)
        if not args.json:
            messages = {
                'created': f'Created {CONFIG_FILE}',
                'exists': f'{CONFIG_FILE} already exists (use --force to overwrite)',
                'template-missing': f'{TEMPLATE} is missing; restore it from git',
            }
            print(messages.get(result, result))

    status = collect()
    status['config_init'] = 'skipped'

    if args.json:
        print(json.dumps(status, indent=2))
    else:
        report(status)
    return 0 if status['can_proceed'] else 1


if __name__ == '__main__':
    sys.exit(main())
