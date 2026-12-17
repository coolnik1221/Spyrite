# Spyrite: Tales of Xillia save converter, PS3 to PC Remastered

Spyrite converts a decrypted PS3 save into files that you can drop into the
PC port's save folder. Spyrite is for Tales of Xillia only. Each other game
port is a separate program in its own repository (Tales of Graces f:
[Protos](https://github.com/coolnik1221/Protos)).

| Game | Status |
|---|---|
| Tales of Xillia (PS3, BLUS31006) to Tales of Xillia Remastered (PC) | **Works.** Tested in game with two cleared saves (Jude and Milla routes): load before the final boss, field, minimap, world map, menus, items, DLC items. Battles and other story points are not fully tested yet. |

## Testers wanted

Spyrite is in **public testing**. Every save is different. Each report helps to
find the fields that a save at another story point uses.

Please convert your save, play it for a while (menus, battles, area changes,
quests), and then open an issue with the **Save test report** template. Reports
of saves that **work** are useful too.

## 1. Quick start (Windows)

**Option A, standalone program (no Python needed to run it).** Start
`Spyrite.exe` from the release. If the release has no exe, double-click
`build_exe.bat` once. It uses your Python 3.7+ only to build `dist\Spyrite.exe`
(PyInstaller, about a minute). Spyrite writes `local\` (your keys) and
`output\` next to itself.

**Option B, from source.** Double-click `run_gui.bat`. It picks one Python 3.7+
with tkinter (the `py` launcher first) and prints which one. `cryptography` is
optional: without it a built-in AES is used (about 4 s per save).

In the window:
   1. **PC save folder**: found automatically
      (`%USERPROFILE%\AppData\LocalLow\BANDAI NAMCO Entertainment\Tales of Xillia Remastered\Save\<Steam ID>`).
      Make at least one save on PC first. It is used as the template for the
      PC-only data.
   2. **PC game folder**, then **Extract keys**. The save password is read from
      your own install. It is not included with the tool.
   3. **PS3 save folders**: add one or more *decrypted* save folders (for example
      from Apollo Save Tool). The tool refuses encrypted files.
   4. **Convert**. Each save goes into the next free slot (slot 2 and up). The
      files go to the output folder, and the tool decodes them again to check
      them.
   5. Optional: **Install**. This makes a zip backup of the whole save folder
      first, then copies the files in. Close the game before you install.

Turn Steam Cloud off for the game while you test. Otherwise Steam can put the
old files back.

Command line equivalent:
```
python -m spyrite.cli extract-keys --game-dir "<PC install>" --save-dir "<Save\Steam ID>"
python -m spyrite.cli convert <decrypted PS3 save> [<more>] --save-dir "<Save\Steam ID>" --out output [--slot 4] [--install]
```

## 2. Rule: interpret, never reconstruct

Every value of game progress in the output comes from **your PS3 file**. The
converter reads each PS3 field and writes it in the PC form. It never types in
a game value.

| Output part | Source |
|---|---|
| Game blocks (party, items, story, map state) | Your PS3 `SAVE`. Each block is converted by `spyrite/convert.py`. |
| Slot list data (level, play time, map, story flag, route, clear mark) | Read back from the converted data |
| Slot list header and picture | Your PS3 `PARAM.SFO` and `ICON0.PNG` |
| PC-only blocks (configuration, key bindings, battle BGM unlocks, DLC ownership) | Your own PC template save |

## 3. How the Xillia map was built

1. **Decompiled loader**: the PC game is Unity 2022.3 IL2CPP. The save classes
   (field names, types, array sizes) come from the IL2CPP metadata.
2. **PS3 layout**: the PS3 `SAVE` has 34 named blocks. The block names are the
   same as the PC JSON keys. Offsets inside each block were matched to the PC
   fields and checked against known values (level, play time, gald, black
   feather counts).
3. **In-game tests** for the fields where the PS3 and PC use different values
   for the same meaning.

Rules learned from the bugs (the last two were found in game):

| Symptom | Cause | General fix |
|---|---|---|
| Wrong leader in the slot list | The first party member was used | Use the route hero (Jude or Milla) |
| Old map files referenced | PS3 gadget and terrain tables hold PS3 string pointers | Reset these runtime tables |
| "Lv. Up +5/+10 ... not found" DLC popup | PS3 DLC use flags use PS3 DLC numbers | Clear the DLC use flags. The game gives your owned PC DLC items again at load |
| Black screen at load (menu clears it), offset minimap, world map with placeholder text | "Current side event": PS3 writes 0 for "none", the PC needs $-1$ | Map 0 to $-1$ |

## 4. Facts: Tales of Xillia

| Item | Value |
|---|---|
| PC save folder | `%USERPROFILE%\AppData\LocalLow\BANDAI NAMCO Entertainment\Tales of Xillia Remastered\Save\<Steam ID>` |
| Files | `Bundle.data` (settings and the slot list `PickUpSaveDataFileNames[]`), `SaveDataN.data` (slot N; 0 = autosave, 1 = quicksave, 2 and up = manual) |
| Cipher | salt(16) + IV(16) + AES-128-CBC (PKCS7). Key = PBKDF2-HMAC-SHA1(password, salt, 1000, 16 B) |
| Plaintext | UTF-8 JSON. `mSaveBlockData[]` holds `{Key, Value}`; each Value is a JSON string |
| PS3 SAVE | Big-endian, 453,760 B. Header `00 64 00 22` (version 100, 34 blocks), then a table of {name, offset, size} |
| Play time | Frames at 60 fps on both platforms |
| Position | $\vec{p}_{PC} = \left(-\tfrac{x}{100},\ \tfrac{y}{100},\ -\tfrac{z}{100}\right)$ (the game's own `translateVectorUnity`) |
| Direction | PS3 radians, PC degrees, $+180^{\circ}$ for the X/Z flip |
| Story flag | `high * 1000 + low`. A cleared save is at $620020$ (before the final boss) |
| Flag arrays | PS3 8 flags per byte; PC `Char[]` 16 flags per char, `Int32[]` 32 per int |

## 5. Layout

```
spyrite/
  core.py      jobs shared by CLI and GUI (keys, scan, convert + self-check, install with backup)
  gui.py       desktop app (tkinter)
  cli.py       command line
  convert.py   PS3 block reader and PC block writer (all field offsets)
  keys.py      finds the save password in your install's global-metadata.dat
  pccodec.py   PC container (AES + PBKDF2, JSON)
  crypto.py    AES (cryptography, or built-in pure Python)
  sfo.py       PARAM.SFO reader
local/         keys extracted from YOUR install (never shipped)
```
