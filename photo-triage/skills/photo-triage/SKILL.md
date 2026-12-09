---
name: photo-triage
description: "Use when the user wants to cull, sort or clean up a folder of photos in chat. Imports a folder read-only, groups duplicates, blurry and similar shots, shows one group at a time, records keep/skip decisions and exports the keepers."
---

# photo-triage

Conversational photo culling with the local `photocull` tool. Everything runs on this machine: no accounts, no uploads, the source folder is never modified, and the only network use is the one-time `pip install` in Setup. Every `photocull` command prints JSON. Reply in the user's language.

## Setup (once per machine)

1. `PLUGIN` = two directories above this `SKILL.md` (`${CLAUDE_PLUGIN_ROOT}` in Claude Code). It contains `photocull/` and `requirements.txt`.
2. Python environment: `VENV` = `$PHOTOCULL_VENV`, default `~/.photocull-venv`. The environment is usable only if `"$VENV/bin/python" -c "import PIL, numpy"` succeeds. If it does not, remove `$VENV` when it contains a `pyvenv.cfg` (an incomplete earlier install), pick the first of `python3.13`, `python3.12`, `python3.11`, `python3` that reports version 3.11 or later (Pillow 13 requires it), then run `<that interpreter> -m venv "$VENV" && "$VENV/bin/pip" install -r "$PLUGIN/requirements.txt"`. If none is 3.11 or later, or the install fails, remove the new `$VENV` again, report the exact error and stop; do not fall back to another interpreter.
3. Run every command as `PYTHONPATH="$PLUGIN" "$VENV/bin/python" -m photocull --state "$STATE" <command>`. Below this is written `photocull <command>`.

## Decide the folders before touching anything

Never start with an unnamed or open-ended folder. Resolve all three, tell the user the result in one line, and ask only where marked.

- **Source folder (the photos to review).**
  - The user named a folder: use it.
  - Otherwise check only `~/Downloads`, `~/Pictures` and `~/Desktop` (no disk-wide search) and count image files (`jpg jpeg png webp gif bmp tif tiff heic`), including subfolders.
  - Exactly one of them has images: use it and say so.
  - Several have images: ask one question listing them with their counts.
  - None: ask for the path.
  - Nobody to ask: stop and report that no folder was chosen. Do not guess.
- **State folder (index and copies of imported photos).** `$PHOTOCULL_STATE`, else `~/photo-cull-state`. Do not ask. It must not be inside the source folder, nor the source inside it. Mention that it needs roughly the size of the source in disk space.
- **Export folder (the keepers).** Needed only at export time. Use the one the user named, else propose `~/photos-keep` and confirm. Never inside the source or state folder.

Use `--project NAME` to keep separate reviews apart (a month, a trip). The default project is `default`; decisions are per project.

## Flow

1. **Import:** `photocull ingest SOURCE`, then `photocull analyze`. Report counts only: new photos, exact duplicates, unreadable files, unsupported formats (HEIC/RAW are stored but not reviewable), non-image files ignored.
2. **Each round:** `photocull next` (optionally `--kind similar|blurry|sequence`). Send the `contact_sheet` image with a short caption: why this group (`why`), the numbered items, and the suggested keeper if any (`suggested`, said to be only a suggestion). Ask one question, e.g. "Which do you keep? (keep 1,3 / skip 2 / undecided 4)".
3. **Record the answer:** map it to positions and run `photocull decide GROUP --keep 1,3 --skip 2 --undecided 4 [--rest keep|skip|undecided]`. Positions not mentioned stay unreviewed unless `--rest` is given. Confirm in one line, then `photocull next`.
4. **Undo:** `photocull undo` reverts the last `decide` call as a corrective event (`--count N` for more).
5. **Resume:** after any pause or in a new session run `photocull status`, then `photocull next` (it re-offers the open group). Never rely on chat history for state.
6. **Export:** `photocull export EXPORT_DIR` copies only the `keep` decisions plus `manifest.json` and `upload-list.txt`. Uploading anywhere is up to the user; never claim an online album exists.
7. **Backup:** `photocull backup DEST_FILE` writes a copy of the index (the live index files themselves are refused as a destination).

## Rules

- Suggestions (similar, blurry, keeper) are never decisions. Only the user's words create decisions.
- If `decide` returns "group changed", run `next` again and re-ask; do not reuse the old answer.
- "Undecided" is a real answer (reviewed, no verdict); do not nag about it.
- Never delete, move or edit source photos. Never send photos to another service.
- Re-running `ingest` on the same folder is safe: unchanged files are skipped and decisions are kept.
- On `{"error": ...}`, explain it in plain words and fix the input; do not retry blindly.

## More

Install, requirements and commands: `README.md` in the plugin root. Defaults and design: `docs/DESIGN.md`. An optional month-by-month workflow on top of this tool is in `docs/PROCESS.md`; the skill works without it.
