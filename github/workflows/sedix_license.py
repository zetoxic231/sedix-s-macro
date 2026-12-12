"""
sedix_license.py - clés de licence signées pour Sedix Macro (aucune dépendance externe).

Principe : le FOURNISSEUR de clés (sedix_keygen.py) possède la clé PRIVÉE et signe chaque clé de licence.
L'application ne contient que la clé PUBLIQUE : elle peut vérifier qu'une clé est authentique, mais
personne ne peut en fabriquer une sans la clé privée.

Une clé contient : un nom (16 octets max), un niveau (trial / pro / vip), une date d'expiration
(ou « à vie »), un identifiant unique, et éventuellement l'identifiant d'un PC précis.

Limite à connaître : toute vérification faite dans un programme Python peut être contournée par quelqu'un
qui modifie le programme. Les signatures empêchent de FABRIQUER des clés, pas de retirer le contrôle.
Une protection forte demande une activation en ligne (serveur), ce que ce module ne fait pas.
"""

import base64
import hashlib
import os
import platform
import re
import struct
import uuid
from datetime import date, timedelta

PREFIX = "SDX1-"
MAGIC = b"SDXLIC1"
EPOCH = date(2025, 1, 1)
TIERS = {0: "trial", 1: "pro", 2: "vip"}
TIER_CODES = {v: k for k, v in TIERS.items()}
NAME_MAX = 16
HEADER = ">BBH6s6s"                      # version, niveau, jours d'expiration, id de clé, id machine
HEADER_LEN = struct.calcsize(HEADER)     # 16


class LicenseError(Exception):
    pass


# ----------------------------- Ed25519 (RFC 8032, Python pur) -----------------------------
_p = 2 ** 255 - 19
_q = 2 ** 252 + 27742317777372353535851937790883648493
_d = -121665 * pow(121666, _p - 2, _p) % _p
_sqrt_m1 = pow(2, (_p - 1) // 4, _p)


def _sha512(s):
    return hashlib.sha512(s).digest()


def _inv(x):
    return pow(x, _p - 2, _p)


def _add(P, Q):
    A = (P[1] - P[0]) * (Q[1] - Q[0]) % _p
    B = (P[1] + P[0]) * (Q[1] + Q[0]) % _p
    C = 2 * P[3] * Q[3] * _d % _p
    D = 2 * P[2] * Q[2] % _p
    E, F, G, H = B - A, D - C, D + C, B + A
    return (E * F % _p, G * H % _p, F * G % _p, E * H % _p)


def _mul(s, P):
    Q = (0, 1, 1, 0)
    while s > 0:
        if s & 1:
            Q = _add(Q, P)
        P = _add(P, P)
        s >>= 1
    return Q


def _equal(P, Q):
    if (P[0] * Q[2] - Q[0] * P[2]) % _p != 0:
        return False
    return (P[1] * Q[2] - Q[1] * P[2]) % _p == 0


def _recover_x(y, sign):
    if y >= _p:
        return None
    x2 = (y * y - 1) * _inv(_d * y * y + 1)
    if x2 == 0:
        return None if sign else 0
    x = pow(x2, (_p + 3) // 8, _p)
    if (x * x - x2) % _p != 0:
        x = x * _sqrt_m1 % _p
    if (x * x - x2) % _p != 0:
        return None
    if (x & 1) != sign:
        x = _p - x
    return x


_gy = 4 * _inv(5) % _p
_gx = _recover_x(_gy, 0)
_G = (_gx, _gy, 1, _gx * _gy % _p)


def _compress(P):
    zinv = _inv(P[2])
    x, y = P[0] * zinv % _p, P[1] * zinv % _p
    return int.to_bytes(y | ((x & 1) << 255), 32, "little")


def _decompress(s):
    if len(s) != 32:
        return None
    y = int.from_bytes(s, "little")
    sign = y >> 255
    y &= (1 << 255) - 1
    x = _recover_x(y, sign)
    return None if x is None else (x, y, 1, x * y % _p)


def _expand(secret):
    h = _sha512(secret)
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    return a, h[32:]


def secret_to_public(secret):
    a, _ = _expand(secret)
    return _compress(_mul(a, _G))


def sign(secret, msg):
    a, prefix = _expand(secret)
    A = _compress(_mul(a, _G))
    r = int.from_bytes(_sha512(prefix + msg), "little") % _q
    Rs = _compress(_mul(r, _G))
    h = int.from_bytes(_sha512(Rs + A + msg), "little") % _q
    s = (r + h * a) % _q
    return Rs + int.to_bytes(s, 32, "little")


def verify(public, msg, signature):
    if len(public) != 32 or len(signature) != 64:
        return False
    A = _decompress(public)
    R = _decompress(signature[:32])
    if A is None or R is None:
        return False
    s = int.from_bytes(signature[32:], "little")
    if s >= _q:
        return False
    h = int.from_bytes(_sha512(signature[:32] + public + msg), "little") % _q
    return _equal(_mul(s, _G), _add(R, _mul(h, A)))


# --------------------------------- format des clés ---------------------------------------
def _b64e(b):
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def _b64d(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def parse_public(text):
    h = re.sub(r"\s+", "", text or "")
    try:
        raw = bytes.fromhex(h)
    except ValueError:
        raise LicenseError("clé publique illisible")
    if len(raw) != 32:
        raise LicenseError("clé publique invalide (32 octets attendus)")
    return raw


def parse_secret(text):
    h = re.sub(r"\s+", "", text or "")
    try:
        raw = bytes.fromhex(h)
    except ValueError:
        raise LicenseError("clé privée illisible")
    if len(raw) != 32:
        raise LicenseError("clé privée invalide (32 octets attendus)")
    return raw


def machine_id():
    """Identifiant stable de ce PC (6 octets)."""
    parts = [str(uuid.getnode()), platform.system(), platform.machine()]
    try:
        if os.name == "nt":
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography", 0,
                                winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
                parts.append(str(winreg.QueryValueEx(k, "MachineGuid")[0]))
        else:
            for path in ("/etc/machine-id", "/var/lib/dbus/machine-id"):
                if os.path.exists(path):
                    parts.append(open(path, encoding="utf-8").read().strip())
                    break
    except Exception:
        pass
    return hashlib.sha256("|".join(parts).encode()).digest()[:6]


def format_hwid(raw):
    h = raw.hex().upper()
    return "-".join(h[i:i + 4] for i in range(0, 12, 4))


def parse_hwid(text):
    h = re.sub(r"[^0-9A-Fa-f]", "", text or "")
    if len(h) != 12:
        raise LicenseError("identifiant machine invalide (12 caractères hexadécimaux : AAAA-BBBB-CCCC)")
    return bytes.fromhex(h)


def issue_key(secret, name="", tier="pro", expires=None, hwid=None, key_id=None):
    """Crée une clé signée. expires = date (dernier jour valide) ou None = à vie."""
    if tier not in TIER_CODES:
        raise LicenseError(f"niveau inconnu : {tier} ({', '.join(TIER_CODES)})")
    if expires is None:
        days = 0
    else:
        days = (expires - EPOCH).days
        if not 1 <= days <= 65535:
            raise LicenseError("date d'expiration hors limites (2025-01-02 à 2204)")
    key_id = key_id or os.urandom(6)
    if len(key_id) != 6 or (hwid is not None and len(hwid) != 6):
        raise LicenseError("identifiants invalides")
    nb = (name or "").encode("utf-8")[:NAME_MAX].decode("utf-8", "ignore").encode("utf-8")
    payload = struct.pack(HEADER, 1, TIER_CODES[tier], days, key_id, hwid or bytes(6)) + nb
    return PREFIX + _b64e(payload + sign(secret, MAGIC + payload))


def decode_key(text, public):
    """Vérifie la signature et renvoie les infos de la clé (lève LicenseError sinon)."""
    t = re.sub(r"\s+", "", text or "")
    if not t.startswith(PREFIX):
        raise LicenseError("format de clé inconnu (elle doit commencer par SDX1-)")
    try:
        raw = _b64d(t[len(PREFIX):])
    except Exception:
        raise LicenseError("clé illisible (caractères manquants ?)")
    if len(raw) < HEADER_LEN + 64:
        raise LicenseError("clé trop courte (copiée en entier ?)")
    payload, sig = raw[:-64], raw[-64:]
    if not verify(public, MAGIC + payload, sig):
        raise LicenseError("signature invalide : clé fausse ou modifiée")
    ver, tier, days, kid, hw = struct.unpack(HEADER, payload[:HEADER_LEN])
    if ver != 1 or tier not in TIERS:
        raise LicenseError("version de clé non supportée : mets l'application à jour")
    return {"name": payload[HEADER_LEN:].decode("utf-8", "replace"), "tier": TIERS[tier],
            "expires": None if days == 0 else EPOCH + timedelta(days=days),
            "key_id": kid.hex(), "hwid": None if hw == bytes(6) else hw.hex()}


def validate(info, hwid, today, revoked=()):
    """Contrôles après signature : révocation, expiration, liaison à un PC."""
    if info["key_id"] in revoked:
        raise LicenseError("clé révoquée")
    if info["expires"] is not None and today > info["expires"]:
        raise LicenseError(f"clé expirée le {info['expires'].isoformat()}")
    if info["hwid"] is not None and info["hwid"] != hwid.hex():
        raise LicenseError("clé liée à un autre PC")
    return info
