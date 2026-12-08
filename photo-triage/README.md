# photo-triage

Cull a big folder of photos in chat. The assistant imports the folder, finds exact duplicates, blurry shots and near-identical groups, shows one group at a time with a contact sheet, and records what you keep or skip. Everything runs locally: no accounts, no uploads, and your original photos are never changed. The only network use is the one-time `pip install` of Pillow and numpy on first setup (offline machines need those packages cached).

## Install

```
/plugin marketplace add baruchiro/skills
/plugin install photo-triage@skills
```

## Requirements

* Python 3.11 or later with `venv` (on Debian/Ubuntu: `python3-venv`). Pillow 13 does not install on 3.10 or earlier.
* Pillow and numpy. The skill creates `~/.photocull-venv` and installs `requirements.txt` there on first use; set `PHOTOCULL_VENV` to use another location.
* Disk space for the state folder: it keeps one copy of every imported photo (about the size of the source folder).
* HEIC/RAW files are stored but cannot be reviewed (no codec); videos and other files are ignored.

## Use

Ask in chat, for example "help me cull my photos in ~/Downloads/trip". If you name no folder, the skill checks `~/Downloads`, `~/Pictures` and `~/Desktop`, uses the only one with photos, or asks you to choose. It then:

1. imports and analyzes the folder (counts only),
2. shows one group at a time and asks what to keep, skip or leave undecided,
3. resumes where you stopped (decisions are stored on disk), supports undo,
4. exports the kept photos to a new folder with a `manifest.json` and `upload-list.txt`.

Folders: state in `$PHOTOCULL_STATE` (default `~/photo-cull-state`), export in `~/photos-keep` unless you choose otherwise. `--project NAME` keeps separate reviews apart.

An optional month-by-month workflow built on this tool is in [docs/PROCESS.md](docs/PROCESS.md) (Hebrew). Defaults and design: [docs/DESIGN.md](docs/DESIGN.md).

## Command line

The tool can also be used without the assistant. Every command prints JSON. Run these from the plugin root (the folder that contains `requirements.txt` and `photocull/`; `${CLAUDE_PLUGIN_ROOT}` in Claude Code). All commands use the state folder from `$PHOTOCULL_STATE` (default `~/photo-cull-state`); pass `--state DIR` before the command name to every command if you want another one.

```
cd /path/to/photo-triage
PY=$(for c in python3.13 python3.12 python3.11 python3; do command -v "$c" >/dev/null && "$c" -c 'import sys; sys.exit(sys.version_info < (3, 11))' && { echo "$c"; break; }; done)
"$PY" -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m photocull ingest ~/Downloads/photos
.venv/bin/python -m photocull analyze
.venv/bin/python -m photocull next                          # one group + contact sheet image
.venv/bin/python -m photocull decide GROUP --keep 1,3 --skip 2 --undecided 4
.venv/bin/python -m photocull undo
.venv/bin/python -m photocull status
.venv/bin/python -m photocull export ~/photos-keep
.venv/bin/python -m photocull backup ~/backup/index.sqlite3
```

Tests (synthetic images only): `.venv/bin/python -m unittest discover -s tests`. To generate a sample folder: `.venv/bin/python tests/make_synthetic.py NEW_DIR` (refuses a non-empty directory).

## Safety

* The source folder is read-only for this tool: nothing is deleted, moved or rewritten (tested by hashing the whole tree before and after). The state folder may not be inside the source folder or vice versa.
* New bytes are copied once into the state folder (content-addressed, verified by sha256); all later work and export use those copies.
* Analysis only suggests groups. Decisions come only from `decide`.

## Known limits

* Thresholds (pHash distance 6, blur 50) were checked on synthetic images only; try them on a small sample of your own photos first and adjust with `analyze --phash-distance N --blur-threshold X`.
* Memory use of similarity grouping is bounded (blockwise comparison), but time still grows with the square of the number of photos.
* The contact sheet shows thumbnails, so blur is hard to judge on them.
* Never commit photos or state folders to a repository.

License: MIT, see the repository `LICENSE`. Ideas (EXIF/time, pHash) are inspired by g13n/photo-cull (MIT, Copyright 2026 Gopalarathnam Venkatesan); no code was copied. Its keeper-selection model, auto-reject and filename-based identity were deliberately not adopted.
