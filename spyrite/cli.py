"""Command line.  python -m spyrite.cli --help"""
import argparse, sys

from . import core, __version__


def main(argv=None):
    ap = argparse.ArgumentParser(prog="spyrite", description="Spyrite %s: Tales of Xillia PS3 save -> PC Remastered" % __version__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    k = sub.add_parser("extract-keys", help="read the save password from your own PC install")
    k.add_argument("--game-dir", default=core.guess_install(), help="folder with 'Tales of Xillia Remastered.exe'")
    k.add_argument("--save-dir", default=core.guess_save_dir(), help="PC save folder (has Bundle.data)")
    c = sub.add_parser("convert", help="convert decrypted PS3 save folders")
    c.add_argument("ps3", nargs="+", help="decrypted PS3 save folder(s): SAVE, PARAM.SFO, ICON0.PNG")
    c.add_argument("--save-dir", default=core.guess_save_dir(), help="PC save folder (has Bundle.data)")
    c.add_argument("--slot", type=int, action="append", help="target slot (2 and up; repeat for more saves)")
    c.add_argument("--out", default="output", help="output folder")
    c.add_argument("--install", action="store_true", help="also back up the save folder and copy the files in")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "extract-keys":
            core.extract_keys(a.game_dir, a.save_dir)
        else:
            files = core.convert(a.ps3, a.save_dir, a.out, a.slot)
            if a.install:
                core.install(a.out, a.save_dir, files)
    except RuntimeError as e:
        sys.exit("ERROR: %s" % e)


if __name__ == "__main__":
    main()
