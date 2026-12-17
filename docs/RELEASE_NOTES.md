# Spyrite 1.0: Tales of Xillia, PS3 to PC Remastered

Spyrite converts a decrypted PS3 save of *Tales of Xillia* (BLUS31006) into
save files for *Tales of Xillia Remastered* on PC (Steam). You copy the output
files into the PC save folder and load them in the game.

Spyrite is for Tales of Xillia only. Ports for other games are separate
programs in their own repositories (Tales of Graces f: Protos).

## Testers wanted

Spyrite is in **public testing**. Please convert your save, play it for a
while (menus, battles, area changes, quests), and then open an issue with the
**Save test report** template. Reports of saves that **work** are useful too.

## What the converter does

1. It reads your decrypted PS3 save folder (`SAVE`, `PARAM.SFO`, `ICON0.PNG`).
2. It converts each of the 34 PS3 blocks into the PC JSON block with the same
   name: byte order, units (positions, directions), and flag packing.
3. It takes the PC-only blocks (configuration, key bindings, battle BGM unlocks,
   DLC ownership) from one of your own PC saves.
4. It writes the save into the next free slot and adds the slot to `Bundle.data`.
5. It decodes all output files again and checks them before you install them.

## Level of reconstruction

| Level | Name | What is different between the platforms | What the converter must do |
|---|---|---|---|
| 1 | Byte swap | Nothing in the layout. Only byte order, checksum and encryption. | Swap each field with its correct width. |
| 2 | Translation | The same fields exist, but blocks are moved or resized. | Copy each block to its new place and swap it. |
| 3 | Reconstruction | The layout or the flag order is different. | Decode the meaning of the data and write the PC form. |

Where Xillia is on this chart:

| Part | Level | Notes |
|---|---|---|
| Game blocks | **2 to 3** | The PS3 has binary blocks; the PC has JSON blocks with the same names and fields. Each field is read at its PS3 offset and written to its PC field. Positions, directions and flag arrays change their form. |
| "Current side event" | small **3** rule | PS3 0 = none; PC $-1$ = none. |
| DLC use flags | small **3** rule | Cleared. The game gives your owned PC DLC items again. |
| Runtime map tables (gadget, terrain) | reset | They hold PS3 memory pointers. The game builds them again. |
| PC-only blocks | template | From your own PC save. They hold no game progress. |

Rule: **interpret, never reconstruct.** Every value of game progress comes from
your PS3 file.

## Tested with

| Save | Content | Result on PC |
|---|---|---|
| Author's PS3 slot 001 | Jude route, cleared, Lv 64, 32 h | Works: loads before the final boss, field, minimap, world map, menus, DLC items |
| Author's PS3 slot 002 | Milla route, cleared, Lv 99, 60 h | Works: same checks |

## Known limits

- Only cleared saves at the end of the game were tested. Saves at other story
  points need tests.
- Battles are not fully tested.
- `mViewBitFlag` (PC only, "event list viewed") is set from the opened event lists.

## Files

The release has the source zip. Build the exe yourself with `build_exe.bat`,
or use `Spyrite.exe` if the release has one (check its SHA-256 below).
