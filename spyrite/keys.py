"""Find the PC save password in YOUR install. Nothing is shipped with the tool.

The password is a string literal in the IL2CPP metadata
(<game>/Tales of Xillia Remastered_Data/il2cpp_data/Metadata/global-metadata.dat).
Each short lowercase literal is tried as the PBKDF2 password on one of your own PC
saves. The literal that decrypts the first block to JSON is the password.
"""
import hashlib, os, re, struct

from .crypto import aes_cbc_decrypt

METADATA = os.path.join("Tales of Xillia Remastered_Data", "il2cpp_data", "Metadata", "global-metadata.dat")
ITERATIONS = 1000


def metadata_path(game_dir):
    p = os.path.join(game_dir, METADATA)
    if not os.path.isfile(p):
        raise RuntimeError("global-metadata.dat not found. Select the folder that holds "
                           "'Tales of Xillia Remastered.exe'.\n(looked for %s)" % p)
    return p


def string_literals(md):
    sanity, ver = struct.unpack_from("<Ii", md, 0)
    if sanity != 0xFAB11BAF:
        raise RuntimeError("not an IL2CPP global-metadata.dat")
    lo, ls, do, ds = struct.unpack_from("<4i", md, 8)
    for i in range(ls // 8):
        n, idx = struct.unpack_from("<Ii", md, lo + 8 * i)
        yield md[do + idx:do + idx + n]


def opens(password, pc_file_bytes):
    salt, iv, ct = pc_file_bytes[:16], pc_file_bytes[16:32], pc_file_bytes[32:48]
    key = hashlib.pbkdf2_hmac("sha1", password, salt, ITERATIONS, 16)
    return aes_cbc_decrypt(key, iv, ct, pkcs7=False)[:2] == b'{"'


def find_password(game_dir, pc_file_bytes):
    md = open(metadata_path(game_dir), "rb").read()
    cands = sorted({s for s in string_literals(md) if re.fullmatch(rb"[a-z]{8,32}", s)})
    for c in cands:
        if opens(c, pc_file_bytes):
            return c.decode("ascii")
    raise RuntimeError("No password found in this install for this PC save "
                       "(%d candidates tried). Is the game folder correct?" % len(cands))
