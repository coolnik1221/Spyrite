"""Spyrite: convert a decrypted Tales of Xillia PS3 save into Tales of Xillia Remastered (PC) save files.

Layers:
  1. PS3 input  - decrypted save folder (SAVE, PARAM.SFO, ICON0.PNG). Decrypt with Apollo first.
  2. Converter  - convert.py reads each PS3 block (big-endian) and writes the PC JSON block.
  3. PC codec   - AES-128-CBC with a PBKDF2 key. The password is read from YOUR install (keys.py).
  4. Template   - a real PC save supplies the PC-only blocks (configuration, key bindings).
"""
__version__ = "1.0.0"
