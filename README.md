# Music Tinder.

A small Python app for exploring artists and discovering related music through
the public Deezer API.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Run the prototype with:

```powershell
python main.py
```

Once installed as a package, the CLI is also available as `music-tinder`.

## Project layout

```text
music_tinder/
  cli.py       # command-line flow
  deezer.py    # Deezer API client
main.py        # compatibility entry point
tests/         # automated tests as they are added
```

The root-level `deezer.py` remains as a compatibility wrapper for existing
experiments and imports.
