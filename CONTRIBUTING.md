# Contributing

## Rules for the converter

1. **Interpret, never reconstruct.** Every value of game progress in the output
   must come from the source save.
2. **No save-specific overrides.** A fix must be a general rule that applies to
   every save.
3. **Evidence first.** A field mapping comes from the PC save classes (IL2CPP
   metadata) and is checked against known values in a PS3 save.
4. **Test in game.** A rule that changes a value (for example "0 means none")
   needs an in-game test.

## Repository layout

| Path | Content |
|---|---|
| `spyrite/core.py` | Jobs shared by the GUI and the CLI: keys, scan, convert, self-check, install with backup |
| `spyrite/gui.py`, `spyrite/cli.py` | Desktop app (tkinter) and command line |
| `spyrite/convert.py` | PS3 block reader and PC block writer, one function per block |
| `spyrite/keys.py` | Finds the save password in your install |
| `spyrite/pccodec.py`, `spyrite/crypto.py` | PC container, AES and PBKDF2 |
| `spyrite/sfo.py` | PARAM.SFO reader |
| `docs/` | Release notes and the Steam guide |

## How to find a bad field

The method that found the black-screen bug: make test saves that take one half
of the blocks from the converted save and the other half from a native PC save.
The half that keeps the fault holds the bad field. Divide again until one field
is left.
