"""Jobs shared by the GUI and the CLI: keys, scan, convert + self-check, install with backup."""
import datetime, glob, json, os, shutil, struct, sys, zipfile

from . import keys, pccodec
from .convert import convert as convert_save

if getattr(sys, "frozen", False):          # PyInstaller exe: work next to the exe
    ROOT = os.path.dirname(sys.executable)
else:
    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FIRST_SLOT = 2                              # SaveManager.DEFAULTSAVE_SLOTINDEX_START (0 auto, 1 quick)
SAVE_ROOT = os.path.join("%USERPROFILE%", "AppData", "LocalLow", "BANDAI NAMCO Entertainment",
                         "Tales of Xillia Remastered", "Save")
INSTALL_HINTS = [r"C:\Program Files (x86)\Steam\steamapps\common\Tales of Xillia Remastered"] + \
    [d + r":\SteamLibrary\steamapps\common\Tales of Xillia Remastered" for d in "CDEFGS"]


def expand(p):
    return os.path.expandvars(os.path.expanduser(p or ""))


def keys_path():
    return os.path.join(ROOT, "local", "keys.json")


def load_password():
    try:
        return json.load(open(keys_path()))["password"]
    except Exception:
        return None


def guess_install():
    return next((d for d in INSTALL_HINTS if os.path.isfile(os.path.join(d, keys.METADATA))), "")


def guess_save_dir():
    """The Steam account folder (has Bundle.data) under the game's Save folder."""
    found = sorted(glob.glob(os.path.join(expand(SAVE_ROOT), "*", "Bundle.data")))
    return os.path.dirname(found[0]) if found else ""


def pc_files(save_dir):
    return sorted(glob.glob(os.path.join(expand(save_dir), "SaveData*.data")),
                  key=lambda p: int("".join(c for c in os.path.basename(p) if c.isdigit()) or 0))


def extract_keys(game_dir, save_dir, log=print):
    files = pc_files(save_dir) + [os.path.join(expand(save_dir), "Bundle.data")]
    files = [f for f in files if os.path.isfile(f)]
    if not files:
        raise RuntimeError("No PC save in %s. Make one save in the PC game first." % save_dir)
    data = open(files[0], "rb").read()
    pw = keys.find_password(expand(game_dir), data)
    os.makedirs(os.path.dirname(keys_path()), exist_ok=True)
    json.dump({"game": "Tales of Xillia Remastered", "password": pw}, open(keys_path(), "w"))
    log("keys extracted from your install to %s" % keys_path())
    return keys_path()


def _need_password():
    pw = load_password()
    if not pw:
        raise RuntimeError("Extract keys first (step 1).")
    return pw


def scan(save_dir, log=print):
    """Return (bundle, template_json, template_name, free_slots, used_slots)."""
    pw = _need_password()
    save_dir = expand(save_dir)
    bpath = os.path.join(save_dir, "Bundle.data")
    if not os.path.isfile(bpath):
        raise RuntimeError("No Bundle.data in %s. Select the folder named after your Steam ID." % save_dir)
    bundle = pccodec.load_json(pw, bpath)
    names = bundle["PickUpSaveDataFileNames"]
    tpl = tname = None
    for p in pc_files(save_dir):
        try:
            j = pccodec.load_json(pw, p)
        except Exception:
            continue                       # not a PC save (for example a plaintext PS3 copy)
        if "mSaveBlockData" in j:
            tpl, tname = j, os.path.basename(p)
            break
    if tpl is None:
        raise RuntimeError("No PC save found to use as a template. Make one save in the PC game first.")
    used = [i for i, n in enumerate(names) if n]
    free = [i for i in range(FIRST_SLOT, len(names))
            if not names[i] and not os.path.exists(os.path.join(save_dir, "SaveData%d.data" % i))]
    return bundle, tpl, tname, free, used


def read_ps3_folder(folder):
    folder = expand(folder)

    def need(name):
        p = os.path.join(folder, name)
        if not os.path.isfile(p):
            raise RuntimeError("%s is missing in %s" % (name, folder))
        return p
    save = open(need("SAVE"), "rb").read()
    if len(save) < 16 or struct.unpack_from(">H", save, 0)[0] != 100 or \
            struct.unpack_from(">I", save, 4)[0] != len(save):
        raise RuntimeError("The SAVE file in %s is not a decrypted Tales of Xillia PS3 save. "
                           "Decrypt it first (for example with Apollo Save Tool)." % folder)
    return save, need("PARAM.SFO"), open(need("ICON0.PNG"), "rb").read()


def convert(ps3_dirs, save_dir, out_dir, slots=None, log=print):
    """Convert each PS3 folder into SaveDataN.data in out_dir, plus an updated Bundle.data.
    Returns the list of file names written to out_dir."""
    pw = _need_password()
    bundle, tpl, tname, free, used = scan(save_dir)
    log("template (PC-only blocks): %s" % tname)
    slots = list(slots) if slots else free[:len(ps3_dirs)]
    if len(slots) < len(ps3_dirs):
        raise RuntimeError("Not enough free save slots.")
    for s in slots:
        if s not in free:
            raise RuntimeError("Slot %d is not free." % s)
    out_dir = expand(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    names, files = bundle["PickUpSaveDataFileNames"], []
    for f, s in zip(ps3_dirs, slots):
        save, sfo_p, icon = read_ps3_folder(f)
        res, meta, leader = convert_save(save, sfo_p, icon, tpl)
        name = "SaveData%d.data" % s
        with open(os.path.join(out_dir, name), "wb") as fh:
            fh.write(pccodec.dump_json(pw, res))
        names[s] = name
        files.append(name)
        log("slot %d <- %s: %s Lv %d, %s, flag %d" % (
            s, os.path.basename(os.path.normpath(f)), leader["firstName"] if leader else "?",
            res["mLevel"], res["mMapID"], res["mSscenarioFlag"]))
    with open(os.path.join(out_dir, "Bundle.data"), "wb") as fh:
        fh.write(pccodec.dump_json(pw, bundle))
    files.append("Bundle.data")
    # self-check: every output file must decrypt, and every block must parse
    for n in files:
        j = pccodec.load_json(pw, os.path.join(out_dir, n))
        for b in j.get("mSaveBlockData", []):
            if b["Value"]:
                json.loads(b["Value"])
    log("self-check passed: %s" % ", ".join(files))
    return files


def install(out_dir, save_dir, names, log=print):
    """Back up the whole save folder to a zip next to it, then copy the named files in."""
    save_dir, out_dir = expand(save_dir), expand(out_dir)
    if not os.path.isdir(save_dir):
        raise RuntimeError("Save folder not found: %s" % save_dir)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    zpath = os.path.join(os.path.dirname(save_dir), "%s_backup_%s.zip" % (os.path.basename(save_dir), stamp))
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, fs in os.walk(save_dir):
            for f in fs:
                p = os.path.join(root, f)
                z.write(p, os.path.relpath(p, os.path.dirname(save_dir)))
    log("backup: %s" % zpath)
    for n in names:
        shutil.copy2(os.path.join(out_dir, n), os.path.join(save_dir, n))
        log("installed %s" % n)
    return zpath
