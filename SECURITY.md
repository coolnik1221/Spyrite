# Security and safety

## What Spyrite does on your computer

- It **reads** your decrypted PS3 save folders, your PC save folder and, when
  you click **Extract keys**, the game's `global-metadata.dat`.
- It **writes** only to its own folders: `local/` (your keys) and the output
  folder that you select.
- It writes into the PC save folder **only** when you click **Install**. Before
  it copies a file, it makes a zip backup of the whole save folder.
- It makes **no network connections**. It has no telemetry and no auto-update.
- It runs no downloaded code. The only optional dependency is `cryptography`
  (faster AES). Without it, a pure-Python AES in `spyrite/crypto.py` is used.

## What is not in this repository

- **No encryption keys.** The PC save password is read from your own install at
  run time and stored in `local/`, which `.gitignore` excludes. Do not commit or
  share `local/`.
- **No game code and no game files.** `spyrite/convert.py` contains only offsets,
  sizes and field names (facts about the save layout), not game data.
- **No save files.** `*.data`, `SAVE`, `*.SFO` and `*.PNG` are excluded.

## How to check a release yourself

1. Read `spyrite/core.py` (all file operations), `spyrite/keys.py` and `spyrite/crypto.py`.
2. Search the source for network use: `grep -rn "socket\|urllib\|http\|requests" spyrite`
   must find nothing.
3. Build the exe yourself with `build_exe.bat` instead of using a downloaded exe.
4. If a release has an exe, compare its SHA-256 with the value in the release notes.

## Report a problem

Open an issue. For a security problem, do not attach keys, and do not attach a
save that has personal data in it.
