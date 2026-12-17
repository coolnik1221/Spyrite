"""PC save container: salt(16) + IV(16) + AES-128-CBC(PKCS7) of UTF-8 JSON.
Key = PBKDF2-HMAC-SHA1(password, salt, 1000 iterations, 16 bytes)."""
import hashlib, json, os

from .crypto import aes_cbc_decrypt, aes_cbc_encrypt


def _key(password, salt):
    return hashlib.pbkdf2_hmac("sha1", password.encode("ascii"), salt, 1000, 16)


def decrypt(password, data):
    return aes_cbc_decrypt(_key(password, data[:16]), data[16:32], data[32:])


def encrypt(password, plain):
    salt, iv = os.urandom(16), os.urandom(16)
    return salt + iv + aes_cbc_encrypt(_key(password, salt), iv, plain)


def load_json(password, path):
    return json.loads(decrypt(password, open(path, "rb").read()).decode("utf-8"))


def dump_json(password, obj):
    return encrypt(password, json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
