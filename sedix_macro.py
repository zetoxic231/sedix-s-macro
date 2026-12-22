"""
SEDIX MACRO - macro PvP Blox Fruits (Python, interface bleu néon)

Installation :
    pip install pynput pillow   (tkinter est fourni avec Python)
    Pillow est optionnel : sans lui, le fond utilise assets/background_blur.png.

Lancement :
    python sedix_macro.py
    python sedix_macro.py ma_macro.ahk autre.tgm   (import de combos)

Pages (barre latérale) :
    Macros       liste de macros : déclencheur clavier/souris (Capture), mode Hold
                 ou Toggle, durée mini, sortie clavier/souris, vitesse en
                 pressions/s (curseur + presets), armer/désarmer, Start/Stop All
    Recorder     enregistre tes touches/clics, rejoue, sauvegarde en combo
    Combos       combos intégrés + imports .json .txt .tgm .ahk (dossier macros/)
    Mouse Jitter petit tremblement de souris tant que le déclencheur est tenu
    Keybinds     change les raccourcis globaux ET tes touches de jeu (Z X C V F, emplacements
                 1-6) : les combos et builds s'adaptent à tes réglages Roblox
    Tools        Stay on top, intensité du verre dépoli (Frosted), journal

Thèmes : « neon » (bleu néon) et « xmas » (Noël : neige, guirlande, sapin, chapeau de Père Noël), au choix
dans Tools ; Noël s'active tout seul du 1er décembre au 6 janvier. La neige se coupe séparément (Tools > SNOW).

Langues : English, Français, Română, हिन्दी (hindi), العربية (arabe) : menu « EN ▾ » dans la barre du haut
(choix mémorisé ; au premier lancement, la langue du système est utilisée si elle fait partie de la liste).

Licence : si assets/license_public.key existe, une clé valide est exigée (page License) ;
sinon l'appli est libre. Les clés sont créées avec sedix_keygen.py (voir LISEZMOI-licences.md).

Fenêtre / overlay : page Tools -> Window (Normal, Semi-full, Fullscreen) et Opacity ; Échap quitte le
plein écran ; le raccourci « Toggle overlay » (F2) masque / affiche la fenêtre par-dessus le jeu,
« Window size » (F3) change de taille. Le redimensionnement demande Pillow.

Raccourcis globaux par défaut (modifiables dans la page Keybinds, même avec Roblox au premier plan) :
    F6 boucle combo · F7 combo une fois · F8 combo suivant · F9 spam M1
    F10 recharger les combos · F11 enregistrer (Recorder) · F12 STOP
    Ctrl+S (fenêtre active) : sauvegarde immédiate de sedix_config.json

Fond d'écran : assets/background.jpg (ou .png), légèrement flouté (BLUR_RADIUS).

Sécurité : les fichiers importés sont lus comme des DONNÉES (jamais exécutés).
Import .ahk : seules Send / SendInput / Sleep / Click sont converties.
Ce script ne simule que des touches et des clics : il ne lit ni ne modifie
la mémoire du jeu.
"""

import json
import math
import os
import queue
import random
import re
import shutil
import subprocess
import sys
import textwrap
import threading
import time
import tkinter as tk
from collections import deque
from datetime import date
from types import SimpleNamespace
from pathlib import Path
from tkinter import filedialog

from pynput import keyboard, mouse
from pynput.keyboard import Key

import sedix_i18n as i18n
import sedix_license as lic
from sedix_i18n import tr

try:
    from PIL import Image, ImageEnhance, ImageFilter, ImageOps, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

APP_NAME = "Sedix Macro"

# ----------------------------- CONFIG ---------------------------------

TOOL_SWITCH_DELAY = 0.12
STEP_DELAY = 0.08
LOOP_DELAY = 0.25
M1_INTERVAL = 0.06

BLUR_RADIUS = 3            # flou du fond (0 = net)
BG_BRIGHTNESS = 0.7        # assombrissement du fond (1 = original)

# Version « .exe » (PyInstaller) : tes fichiers (macros/, assets/, sedix_config.json)
# vivent à côté de l'exécutable ; les fichiers de base sont embarqués dans l'exe.
FROZEN = getattr(sys, "frozen", False)
BASE_DIR = Path(sys.executable).resolve().parent if FROZEN else Path(__file__).resolve().parent
RES_DIR = Path(getattr(sys, "_MEIPASS", BASE_DIR))
MACROS_DIR = BASE_DIR / "macros"
ASSETS_DIR = BASE_DIR / "assets"


def user_config_dir():
    """Dossier stable par utilisateur : la config ne dépend plus de l'endroit où est l'exe."""
    if os.name == "nt":
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "SedixMacro"


def writable_dir(path):
    try:
        path.mkdir(parents=True, exist_ok=True)
        probe = path / ".write_test"
        probe.write_text("ok")
        probe.unlink()
        return True
    except OSError:
        return False


CONFIG_DIR = user_config_dir()
CONFIG_PATH = CONFIG_DIR / "sedix_config.json"
LICENSE_PATH = CONFIG_DIR / "license.key"
LEGACY_CONFIG = BASE_DIR / "sedix_config.json"      # ancien emplacement (repris une fois)


def find_asset(name):
    for d in (ASSETS_DIR, RES_DIR / "assets"):
        if (d / name).exists():
            return d / name
    return None


def seed_user_files():
    """Au 1er lancement de l'exe : copie macros/ et assets/ embarqués à côté de l'exe
    (sans jamais écraser un fichier existant)."""
    if RES_DIR == BASE_DIR:
        return
    for name in ("macros", "assets"):
        src, dst = RES_DIR / name, (MACROS_DIR if name == "macros" else ASSETS_DIR)
        if not src.is_dir():
            continue
        try:
            dst.mkdir(exist_ok=True)
            for f in src.iterdir():
                if f.is_file() and not (dst / f.name).exists():
                    shutil.copy2(f, dst / f.name)
        except OSError:
            pass
SUPPORTED = (".json", ".txt", ".tgm", ".ahk")
MAX_STEPS = 500
MAX_DURATION = 10.0
MAX_FILE_SIZE = 1_000_000

BUILTIN_COMBOS = {
    "Fruit > Epee > Combat": [
        ("tool", "2"), ("key", "z", 0.1), ("key", "x", 0.1), ("key", "c", 0.1),
        ("tool", "3"), ("key", "z", 0.1), ("key", "x", 0.1),
        ("tool", "1"), ("key", "z", 0.1), ("key", "x", 0.1), ("key", "c", 0.1),
        ("click", 0.05), ("click", 0.05), ("click", 0.05),
    ],
    "Epee burst": [
        ("tool", "3"), ("key", "z", 0.1), ("key", "x", 0.1), ("key", "c", 0.1),
        ("key", "v", 0.1), ("wait", 0.15),
        ("click", 0.05), ("click", 0.05),
    ],
    "Fruit hold": [
        ("tool", "2"), ("key", "z", 0.1), ("hold", "x", 0.8),
        ("key", "c", 0.1), ("key", "v", 0.1), ("key", "f", 0.1),
    ],
}

# ------------------------------ LOG -----------------------------------

UI_Q = queue.Queue()


def log(msg, **kw):
    """Message du journal : texte anglais + variables, traduit dans la langue choisie."""
    UI_Q.put(("log", tr(msg, **kw)))


# ------------------------- IMPORT / VALIDATION -------------------------

SPECIAL_KEYS = {
    n: getattr(Key, n)
    for n in ("space", "shift", "ctrl", "alt", "enter", "tab", "up", "down", "left", "right")
          + tuple(f"f{i}" for i in range(1, 21))
    if hasattr(Key, n)
}
AHK_ALIASES = {
    "space": "space", "enter": "enter", "return": "enter", "tab": "tab",
    "shift": "shift", "lshift": "shift", "rshift": "shift",
    "ctrl": "ctrl", "control": "ctrl", "lctrl": "ctrl", "rctrl": "ctrl",
    "lcontrol": "ctrl", "rcontrol": "ctrl",
}


def resolve_key(name):
    return SPECIAL_KEYS.get(name, name)


def to_duration(value, default):
    if value is None:
        return default
    try:
        d = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"durée invalide : {value!r}")
    if d < 0 or d > MAX_DURATION:
        raise ValueError(f"durée hors limites (0-{MAX_DURATION}) : {d}")
    return d


def check_key(k):
    k = str(k).lower()
    if k in SPECIAL_KEYS or (len(k) == 1 and k.isalnum()):
        return k
    raise ValueError(f"touche non autorisée : {k!r}")


def parse_step(raw):
    if not isinstance(raw, (list, tuple)) or not raw:
        raise ValueError(f"étape invalide : {raw!r}")
    kind = str(raw[0]).lower()
    args = list(raw[1:])

    if kind == "tool":
        if len(args) != 1:
            raise ValueError("tool attend 1 argument (slot)")
        slot = str(args[0])
        if len(slot) != 1 or not slot.isdigit():
            raise ValueError(f"slot invalide : {slot!r}")
        return ("tool", slot)
    if kind in ("key", "hold"):
        if not args:
            raise ValueError(f"{kind} attend une touche")
        default = 0.1 if kind == "key" else 0.5
        dur = to_duration(args[1] if len(args) > 1 else None, default)
        return (kind, check_key(args[0]), dur)
    if kind == "click":
        return ("click", to_duration(args[0] if args else None, 0.05))
    if kind == "wait":
        if not args:
            raise ValueError("wait attend une durée")
        return ("wait", to_duration(args[0], 0.1))
    raise ValueError(f"type d'étape inconnu : {kind!r}")


def parse_steps(raw_steps):
    if not isinstance(raw_steps, list) or not raw_steps:
        raise ValueError("liste d'étapes vide ou invalide")
    if len(raw_steps) > MAX_STEPS:
        raise ValueError(f"trop d'étapes (max {MAX_STEPS})")
    return [parse_step(s) for s in raw_steps]


def read_text(path):
    if path.stat().st_size > MAX_FILE_SIZE:
        raise ValueError("fichier trop gros (> 1 Mo)")
    data = path.read_bytes()
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):          # UTF-16 (fréquent en .ahk)
        return data.decode("utf-16", errors="replace")
    if b"\x00" in data:
        raise ValueError("format binaire non supporté")
    return data.decode("utf-8-sig", errors="replace")


# ---- JSON ----

def json_to_macros(data, stem):
    found = {}

    def add(name, steps):
        found[str(name)] = parse_steps(steps)

    if isinstance(data, dict) and "steps" in data:
        add(data.get("name", stem), data["steps"])
    elif isinstance(data, dict) and "macros" in data:
        for i, m in enumerate(data["macros"], 1):
            add(m.get("name", f"{stem} #{i}"), m["steps"])
    elif isinstance(data, dict):
        for name, steps in data.items():
            add(name, steps)
    elif isinstance(data, list) and data and all(isinstance(m, dict) for m in data):
        for i, m in enumerate(data, 1):
            add(m.get("name", f"{stem} #{i}"), m["steps"])
    elif isinstance(data, list):
        add(stem, data)
    else:
        raise ValueError("format JSON non reconnu")
    return found


# ---- TXT ----

def txt_to_macros(text, stem):
    name, steps = stem, []
    for n, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        if line.startswith("#"):
            body = line.lstrip("#").strip()
            if body.lower().startswith("name:"):
                name = body[5:].strip() or name
            continue
        try:
            steps.append(parse_step(line.split()))
        except ValueError as e:
            raise ValueError(f"ligne {n} : {e}")
    return {name: parse_steps(steps)}


# ---- AutoHotkey (.ahk) ----

RE_SEND = re.compile(r"^send(?:input|event|play|raw)?\b\s*,?\s*(.*)$", re.I)
RE_SLEEP = re.compile(r"^sleep\b\s*,?\s*(\d+(?:\.\d+)?)", re.I)
RE_CLICK = re.compile(r"^click\b(.*)$", re.I)


def ahk_tokens(arg):
    """Renvoie des (nom, mode) avec mode = press | down | up."""
    i = 0
    while i < len(arg):
        c = arg[i]
        if c == "{":
            j = arg.find("}", i + 1)
            if j == -1:
                return
            parts = arg[i + 1:j].strip().lower().split()
            i = j + 1
            if parts:
                mode = parts[1] if len(parts) > 1 and parts[1] in ("down", "up") else "press"
                yield parts[0], mode
        else:
            i += 1
            if c.isalnum():
                yield c.lower(), "press"


def ahk_to_macros(text, stem):
    steps, pending, ignored = [], {}, 0

    def add_wait(sec):
        sec = min(sec, MAX_DURATION)
        if pending:                       # attente entre down et up -> durée du maintien
            for k in pending:
                pending[k] += sec
        else:
            steps.append(("wait", sec))

    def emit(key, mode):
        is_click = key == "__click__"
        if mode == "down":
            pending[key] = 0.0
            return
        dur = pending.pop(key, None) if mode == "up" else None
        if is_click:
            steps.append(("click", max(dur, 0.05) if dur is not None else 0.05))
        elif dur is not None:
            steps.append(("hold", key, max(dur, 0.05)))
        else:
            steps.append(("key", key, 0.1))

    def norm(name):
        if name in ("click", "lbutton"):
            return "__click__"
        if name in AHK_ALIASES:
            return AHK_ALIASES[name]
        if len(name) == 1 and name.isalnum():
            return name
        return None

    for raw in text.splitlines():
        line = re.split(r"\s;", raw.strip())[0].strip()
        if not line or line.startswith(";"):
            continue
        m = RE_SEND.match(line)
        if m:
            for name, mode in ahk_tokens(m.group(1)):
                key = norm(name)
                if key is None:
                    ignored += 1
                else:
                    emit(key, mode)
            continue
        m = RE_SLEEP.match(line)
        if m:
            add_wait(float(m.group(1)) / 1000.0)
            continue
        m = RE_CLICK.match(line)
        if m:
            rest = m.group(1).lower()
            emit("__click__", "down" if "down" in rest else "up" if "up" in rest else "press")
            continue
        ignored += 1

    for k in list(pending):               # touche jamais relâchée dans le script
        emit(k, "up")

    if len(steps) > MAX_STEPS:
        log("[import] {stem}.ahk : truncated to {n} steps", stem=stem, n=MAX_STEPS)
        steps = steps[:MAX_STEPS]
    if ignored:
        log("[import] {stem}.ahk : {n} unsupported AutoHotkey line(s)/element(s) ignored", stem=stem, n=ignored)
    return {stem: parse_steps(steps)}


# ---- Dispatcher ----

def load_file(path):
    path = Path(path)
    suffix = path.suffix.lower()
    text = read_text(path)
    stem = path.stem

    if suffix == ".json":
        return json_to_macros(json.loads(text), stem)
    if suffix == ".txt":
        return txt_to_macros(text, stem)
    if suffix == ".ahk":
        return ahk_to_macros(text, stem)
    if suffix == ".tgm":                   # détection du contenu (format non standardisé)
        head = text.lstrip()[:1]
        if head in ("{", "["):
            return json_to_macros(json.loads(text), stem)
        if re.search(r"^\s*(send\w*|sleep|click)\b", text, re.I | re.M):
            return ahk_to_macros(text, stem)
        return txt_to_macros(text, stem)
    raise ValueError(f"extension non supportée ({', '.join(SUPPORTED)})")


def import_paths(paths):
    result = {}
    for p in paths:
        try:
            loaded = load_file(p)
        except Exception as e:
            log("[import] {name} ignored -> {err}", name=Path(p).name, err=e)
            continue
        for name, steps in loaded.items():
            base, k = name, 2
            while name in result:
                name = f"{base} ({k})"
                k += 1
            result[name] = steps
        log("[import] {name} : {n} macro(s)", name=Path(p).name, n=len(loaded))
    return result


def scan_macros_dir():
    if not MACROS_DIR.is_dir():
        return []
    return sorted(p for p in MACROS_DIR.iterdir() if p.suffix.lower() in SUPPORTED)


# ------------------------------ ÉTAT ----------------------------------

kb = None
ms = None
extra_paths = []
COMBOS = {}
combo_names = []
state = {"index": 0, "loop": False, "m1": False, "running": True,
         "busy": False, "abort": False, "focused": False}
lock = threading.Lock()

PENDING = {}                 # (kind, nom) -> heures des évènements que NOUS venons d'envoyer (et qui vont revenir)
LAST_INJ = {"key": None, "mouse": None}   # Windows : dernier évènement reçu était-il « injecté » (envoyé par un programme) ?
VK_MOUSE = {"left": 0x01, "right": 0x02, "middle": 0x04, "x1": 0x05, "x2": 0x06}
VK_KEYS = {"shift": 0x10, "ctrl": 0x11, "alt": 0x12, "enter": 0x0D, "tab": 0x09, "space": 0x20,
           "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28}
PHYS_HOOK = None             # pour les tests : remplace la lecture de l'état réel des touches


def expect_echo(token, n=2):
    """On va envoyer un appui + un relâchement : on les reconnaîtra quand ils reviendront dans l'écoute."""
    q = PENDING.setdefault(token, deque())
    now = time.time()
    q.extend([now] * n)


def echo(token, injected):
    """Vrai si l'évènement est l'écho d'un input envoyé par nous.
    injected=False : vrai évènement matériel (jamais un écho) ; True/None : on compare à ce qu'on a envoyé."""
    if injected is False:
        return False
    q = PENDING.get(token)
    now = time.time()
    while q and now - q[0] > 0.3:
        q.popleft()
    if q:
        q.popleft()
        return True
    return False


def phys_down(token):
    """État RÉEL de la touche / du bouton (Windows) : True / False, ou None si on ne peut pas savoir."""
    if PHYS_HOOK is not None:
        return PHYS_HOOK(token)
    if os.name != "nt":
        return None
    kind, name = token
    if kind == "mouse":
        vk = VK_MOUSE.get(name)
    elif name in VK_KEYS:
        vk = VK_KEYS[name]
    elif len(name) == 1:
        vk = ord(name.upper())
    elif name.startswith("f") and name[1:].isdigit():
        vk = 0x70 + int(name[1:]) - 1
    else:
        vk = None
    if vk is None:
        return None
    try:
        import ctypes
        return bool(ctypes.windll.user32.GetAsyncKeyState(vk) & 0x8000)
    except Exception:
        return None
HELD = set()                 # touches/boutons actuellement enfoncés (vrais inputs)
CAPTURE = {"active": False}
REC = {"on": False, "t0": 0.0, "events": [], "mute": 0.0}

MOUSE_NAMES = ("left", "right", "middle", "x1", "x2")
MOUSE_LABEL = {"left": "Left", "right": "Right", "middle": "Middle",
               "x1": "Button 4", "x2": "Button 5"}
NAMED_KEYS = {"space", "shift", "ctrl", "alt", "enter", "tab", "up", "down", "left", "right"} | \
    {f"f{i}" for i in range(1, 21)}


LICENSE = {"enabled": False, "valid": True, "info": None, "reason": "", "key": "",
           "public": None, "revoked": set(), "hwid": None, "warned": 0.0}


def licensed():
    """Vrai si l'appli peut agir : système de licence désactivé, ou clé valide."""
    return (not LICENSE["enabled"]) or LICENSE["valid"]


def require_license():
    if licensed():
        return True
    now = time.time()
    if now - LICENSE["warned"] > 5:
        LICENSE["warned"] = now
        log("License required : enter your key in the License page")
    return False


def check_license_text(text):
    try:
        info = lic.decode_key(text, LICENSE["public"])
        lic.validate(info, LICENSE["hwid"], date.today(), LICENSE["revoked"])
    except lic.LicenseError as e:
        return False, (getattr(e, "key", None) or str(e), dict(getattr(e, "data", {}))), None
    return True, "ok", info


def rtext(reason):
    """Texte d'une raison de refus (clé anglaise + variables) dans la langue choisie."""
    return tr(reason[0], **reason[1]) if isinstance(reason, tuple) else str(reason)


def check_stored_license():
    try:
        key = LICENSE_PATH.read_text(encoding="utf-8").strip()
    except OSError:
        key = ""
    if not key:
        LICENSE.update(valid=False, info=None, key="", reason=("no key saved", {}))
        return
    ok, msg, info = check_license_text(key)
    LICENSE.update(valid=ok, info=info, key=key, reason="" if ok else msg)


def save_license(text):
    LICENSE_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = LICENSE_PATH.with_name(LICENSE_PATH.name + ".tmp")
    tmp.write_text(re.sub(r"\s+", "", text) + "\n", encoding="utf-8")
    os.replace(tmp, LICENSE_PATH)


def remove_license():
    try:
        LICENSE_PATH.unlink()
    except FileNotFoundError:
        pass


def init_license():
    """Active le contrôle de licence seulement si une clé publique est embarquée (assets/license_public.key)."""
    LICENSE["hwid"] = lic.machine_id()
    LICENSE["public"] = None
    LICENSE["revoked"] = set()
    pub = find_asset("license_public.key")
    if pub:
        try:
            LICENSE["public"] = lic.parse_public(pub.read_text(encoding="utf-8"))
        except (OSError, lic.LicenseError) as e:
            log("Public key unreadable : {err}", err=e)
    rev = find_asset("revoked.txt")
    if rev:
        try:
            LICENSE["revoked"] = {l.strip().lower() for l in rev.read_text(encoding="utf-8").splitlines()
                                  if l.strip() and not l.startswith("#")}
        except OSError:
            pass
    LICENSE["enabled"] = LICENSE["public"] is not None
    if not LICENSE["enabled"]:
        LICENSE.update(valid=True, info=None, reason="")
        log("License system disabled (no public key in assets/)")
        return
    check_stored_license()
    if LICENSE["valid"]:
        log("License valid")
    else:
        log("License required : {reason}", reason=rtext(LICENSE["reason"]))


DEFAULT_HOTKEYS = {"loop": "f6", "combo": "f7", "next": "f8", "m1": "f9",
                   "reload": "f10", "record": "f11", "stop": "f12", "overlay": "f2", "window": "f3"}
HK_ACTIONS = [("loop", "Loop combo"), ("combo", "Run combo once"), ("next", "Next combo"),
              ("m1", "Spam M1"), ("reload", "Reload combos"), ("record", "Record on / off"),
              ("stop", "STOP everything"), ("overlay", "Toggle overlay"), ("window", "Window size")]
HOTKEYS = dict(DEFAULT_HOTKEYS)
GAME_KEYS = {k: k for k in "zxcvf"}                     # touche « logique » -> touche réellement pressée
SLOT_KEYS = {str(i): str(i) for i in range(1, 7)}       # emplacement logique -> touche réellement pressée
HK_LOOKUP = {}
HELD_HK = set()


def rebuild_hotkeys():
    HK_LOOKUP.clear()
    HK_LOOKUP.update({v: k for k, v in HOTKEYS.items()})


rebuild_hotkeys()


def hk_label(action):
    return HOTKEYS[action].upper()


def set_hotkey(action, name):
    if not valid_token("key", name):
        return False
    old = HOTKEYS[action]
    for other, k in HOTKEYS.items():
        if other != action and k == name:
            HOTKEYS[other] = old
            log("{key} was already used : the two hotkeys are swapped", key=name.upper())
    HOTKEYS[action] = name
    rebuild_hotkeys()
    return True


def set_game_key(table, logical, name):
    if not valid_token("key", name):
        return False
    table[logical] = name
    return True


def rebuild_combos():
    imported = import_paths(scan_macros_dir() + extra_paths)
    current = combo_names[state["index"]] if combo_names else None

    COMBOS.clear()
    COMBOS.update(BUILTIN_COMBOS)
    for name, steps in imported.items():
        base, k = name, 2
        while name in COMBOS:
            name = f"{base} ({k})"
            k += 1
        COMBOS[name] = steps

    combo_names[:] = list(COMBOS.keys())
    state["index"] = combo_names.index(current) if current in COMBOS else 0
    log("{n} combo(s) available", n=len(combo_names))


# --------------------------- MOTEUR COMBOS -----------------------------

def press_key(k, duration=0.08):
    key = resolve_key(k)
    expect_echo(("key", k))
    kb.press(key)
    time.sleep(duration)
    kb.release(key)


def run_step(step):
    kind = step[0]
    if kind == "tool":
        press_key(SLOT_KEYS.get(step[1], step[1]), 0.04)
        time.sleep(TOOL_SWITCH_DELAY)
    elif kind in ("key", "hold"):
        press_key(GAME_KEYS.get(step[1], step[1]), step[2])
        time.sleep(STEP_DELAY)
    elif kind == "click":
        expect_echo(("mouse", "left"))
        ms.press(mouse.Button.left)
        time.sleep(step[1])
        ms.release(mouse.Button.left)
        time.sleep(STEP_DELAY)
    elif kind == "wait":
        time.sleep(step[1])


def run_steps(steps):
    if not require_license():
        return
    with lock:
        if state["busy"]:
            return
        state["busy"] = True
        state["abort"] = False
    try:
        for step in steps:
            if not state["running"] or state["abort"]:
                return
            run_step(step)
    finally:
        state["busy"] = False


def combo_once():
    if combo_names:
        run_steps(COMBOS[combo_names[state["index"]]])


def loop_worker():
    while state["running"]:
        if state["loop"]:
            combo_once()
            time.sleep(LOOP_DELAY)
        else:
            time.sleep(0.05)


def m1_worker():
    while state["running"]:
        if state["m1"]:
            expect_echo(("mouse", "left"))
            ms.click(mouse.Button.left)
            time.sleep(M1_INTERVAL)
        else:
            time.sleep(0.05)


# ----------------------- MACROS DÉCLENCHÉES (spam) ----------------------

def clamp(v, lo, hi, default):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, v))


def valid_token(kind, name):
    if kind == "key":
        return name in NAMED_KEYS or (len(name) == 1 and name.isalnum())
    if kind == "mouse":
        return name in MOUSE_NAMES
    return False


def onoff(v):
    return tr("ON") if v else tr("OFF")


def label_of(d):
    name = d["key"]
    if d["kind"] == "mouse":
        return tr(MOUSE_LABEL.get(name, name))
    return name.upper() if len(name) == 1 else name.capitalize()


def describe(d):
    return (tr("Mouse") if d["kind"] == "mouse" else tr("Keyboard")) + " · " + label_of(d)


def macro_summary(m):
    return f"{describe(m['trigger'])} → {label_of(m['output'])}"


def new_macro(n):
    return {"name": f"Macro {n}", "trigger": {"kind": "mouse", "key": "x1"},
            "mode": "hold", "min_hold": 0, "output": {"kind": "key", "key": "e"},
            "pps": 20, "armed": False}


def sanitize_macro(d, idx=1):
    if not isinstance(d, dict):
        raise ValueError("macro invalide")

    def pick(x, default):
        if isinstance(x, dict):
            kind, key = x.get("kind"), str(x.get("key", "")).lower()
            if valid_token(kind, key):
                return {"kind": kind, "key": key}
        return dict(default)

    base = new_macro(idx)
    return {
        "name": (str(d.get("name", base["name"]))[:40].strip() or base["name"]),
        "trigger": pick(d.get("trigger"), base["trigger"]),
        "mode": d.get("mode") if d.get("mode") in ("hold", "toggle") else "hold",
        "min_hold": int(clamp(d.get("min_hold", 0), 0, 2000, 0)),
        "output": pick(d.get("output"), base["output"]),
        "pps": int(clamp(d.get("pps", 20), 1, 100, 20)),
        "armed": bool(d.get("armed", False)),
    }


def plain(m):
    """Copie sans les champs internes (préfixe _) ni les threads."""
    out = {}
    for k, v in m.items():
        if k.startswith("_"):
            continue
        out[k] = dict(v) if isinstance(v, dict) else v
    return out


MACROS = []
JITTER = {"name": "Mouse Jitter", "trigger": {"kind": "mouse", "key": "x2"},
          "mode": "hold", "min_hold": 0, "armed": False, "amp": 6, "interval": 20,
          "_jitter": True}
SETTINGS = {"topmost": False, "frosted": 62, "start_delay": 0,      # start_delay : secondes, 0 = immédiat
            "window": "normal", "opacity": 100, "lang": "en", "theme": "neon", "snow": True}             # window : normal | semi | full


def output_tap(out, hold):
    kind, name = out["kind"], out["key"]
    expect_echo((kind, name))
    if kind == "mouse":
        btn = getattr(mouse.Button, name, None)
        if btn is None:
            return
        ms.press(btn)
        time.sleep(hold)
        ms.release(btn)
    else:
        key = resolve_key(name)
        kb.press(key)
        time.sleep(hold)
        kb.release(key)


class Runner:
    """Répète la sortie d'une macro (ou le tremblement de souris) dans un thread.

    - une « génération » invalide immédiatement l'ancien thread : arrêt puis redémarrage rapides = un seul thread ;
    - en mode Hold, un garde-fou compare l'état RÉEL du déclencheur (Windows) et s'arrête s'il est relâché
      même si l'évènement de relâchement n'a jamais été reçu."""

    def __init__(self, m):
        self.m = m
        self.active = False
        self.gen = 0
        self.by_trigger = False
        self._lock = threading.Lock()

    def start(self, by_trigger=False):
        if not require_license():
            return
        with self._lock:
            if self.active:
                return
            self.active = True
            self.gen += 1
            gen = self.gen
            self.by_trigger = by_trigger
        threading.Thread(target=self._loop, args=(gen,), daemon=True).start()
        UI_Q.put(("refresh", None))

    def stop(self):
        with self._lock:
            was = self.active
            self.active = False
            self.gen += 1
        if was:
            UI_Q.put(("refresh", None))

    def toggle(self):
        if self.active:
            self.stop()
        else:
            self.start()
        return self.active

    def _alive(self, gen):
        return self.active and self.gen == gen and state["running"]

    def _held_ok(self):
        """Faux seulement si on SAIT que le déclencheur n'est plus enfoncé (mode Hold, lancé par le déclencheur)."""
        m = self.m
        if not self.by_trigger or m.get("mode") != "hold":
            return True
        trig = (m["trigger"]["kind"], m["trigger"]["key"])
        if not m.get("_jitter") and trig == (m["output"]["kind"], m["output"]["key"]):
            return True                      # même touche en entrée et en sortie : l'état réel est brouillé par nos clics
        return phys_down(trig) is not False

    def _loop(self, gen):
        if self.m.get("_jitter"):
            self._jitter_loop(gen)
        else:
            self._spam_loop(gen)

    def _spam_loop(self, gen):
        m = self.m
        nxt = last_check = time.perf_counter()
        while self._alive(gen):
            interval = 1.0 / max(1, m["pps"])
            output_tap(m["output"], min(0.03, interval * 0.5))
            nxt += interval
            now = time.perf_counter()
            if now - last_check > 0.15:
                last_check = now
                if not self._held_ok():
                    self.stop()
                    return
            delay = nxt - now
            if delay > 0:
                time.sleep(delay)
            else:
                nxt = time.perf_counter()

    def _jitter_loop(self, gen):
        m = self.m
        last_check = time.perf_counter()
        while self._alive(gen):
            amp = int(m["amp"])
            dx, dy = random.randint(-amp, amp), random.randint(-amp, amp)
            half = max(0.002, m["interval"] / 2000.0)
            ms.move(dx, dy)
            time.sleep(half)
            ms.move(-dx, -dy)
            time.sleep(half)
            now = time.perf_counter()
            if now - last_check > 0.15:
                last_check = now
                if not self._held_ok():
                    self.stop()
                    return


def runner_of(m):
    r = m.get("_runner")
    if r is None:
        r = m["_runner"] = Runner(m)
    return r


def stop_runner(m):
    t = m.pop("_timer", None)
    if t:
        t.cancel()
    r = m.get("_runner")
    if r:
        r.stop()


def stop_all_runners():
    for m in MACROS + [JITTER]:
        stop_runner(m)


def _fire(m, r):
    """Le déclencheur est « validé » (appui assez long) : Toggle bascule, Hold démarre."""
    if m["mode"] == "toggle":
        log("{name} : {state}", name=m["name"], state=onoff(r.toggle()))
    else:
        r.start(by_trigger=True)


def macro_trigger(m, pressed, token):
    """Hold : actif tant que le déclencheur est tenu. Toggle : un appui démarre, le suivant arrête.
    Dans les deux modes, « Min hold » = durée minimale d'appui avant que la macro réagisse (0 = simple appui)."""
    r = runner_of(m)
    if pressed:
        old = m.pop("_timer", None)
        if old:
            old.cancel()
        delay = m.get("min_hold", 0) / 1000.0
        if delay <= 0:
            _fire(m, r)
        else:
            t = threading.Timer(delay, lambda: _fire(m, r) if token in HELD else None)
            t.daemon = True
            m["_timer"] = t
            t.start()
    else:
        t = m.pop("_timer", None)
        if t:
            t.cancel()
        if m["mode"] != "toggle":              # Toggle : le relâchement ne fait rien
            r.stop()


def handle_input(kind, name, pressed, injected=None):
    token = (kind, name)
    if echo(token, injected):                  # écho d'un input envoyé par nous : on ignore
        return
    if pressed:
        if token in HELD:                      # répétition automatique du clavier
            if phys_down(token) is False:      # ...sauf si un relâchement a été manqué (état périmé)
                HELD.discard(token)
            else:
                return
        HELD.add(token)
    else:
        HELD.discard(token)

    if CAPTURE["active"]:
        if pressed:
            CAPTURE["active"] = False
            UI_Q.put(("captured", token))
        return
    if REC["on"]:
        if time.perf_counter() >= REC["mute"]:          # ignore le clic sur le bouton qui a lancé l'enregistrement
            REC["events"].append((time.perf_counter() - REC["t0"], kind, name, pressed))
        return
    if pressed and state["focused"]:           # on ne déclenche rien en tapant dans Sedix (mais un relâchement arrête toujours)
        return
    for m in MACROS + [JITTER]:
        if m["armed"] and m["trigger"]["kind"] == kind and m["trigger"]["key"] == name:
            macro_trigger(m, pressed, token)


def key_to_name(key):
    ch = getattr(key, "char", None)
    if ch:
        ch = ch.lower()
        return ch if len(ch) == 1 and ch.isalnum() else None
    name = getattr(key, "name", None)
    if name:
        if name.endswith(("_l", "_r")):
            name = name[:-2]
        if name in NAMED_KEYS:
            return name
    return None


# ----------------------------- ENREGISTREUR -----------------------------

def events_to_steps(events):
    """Événements (t, kind, name, pressed) -> étapes de combo séquentielles."""
    steps, down, last_end, skipped = [], {}, 0.0, 0
    for t, kind, name, pressed in sorted(events, key=lambda e: e[0]):
        tok = (kind, name)
        if pressed:
            down[tok] = t
            continue
        if tok not in down:
            continue
        t0 = down.pop(tok)
        dur = round(max(0.03, min(t - t0, MAX_DURATION)), 3)
        if kind == "mouse" and name != "left":
            skipped += 1
            continue
        gap = t0 - last_end - STEP_DELAY
        if gap > 0.02 and steps:               # pas d'attente avant la 1re action
            steps.append(("wait", round(min(gap, MAX_DURATION), 3)))
        if kind == "mouse":
            steps.append(("click", dur))
        else:
            steps.append(("hold" if dur > 0.25 else "key", name, dur))
        last_end = t
    return steps[:MAX_STEPS], skipped


# ----------------------------- CONFIGURATION ----------------------------

UI_STATE = {"page": "macros", "macro": 0, "combo": None}


def save_config(announce=False):
    data = {"macros": [plain(m) for m in MACROS], "jitter": plain(JITTER),
            "settings": dict(SETTINGS), "ui": dict(UI_STATE),
            "keys": {"hotkeys": dict(HOTKEYS), "moves": dict(GAME_KEYS), "slots": dict(SLOT_KEYS)}}
    try:
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        tmp = CONFIG_PATH.with_name(CONFIG_PATH.name + ".tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, CONFIG_PATH)                  # écriture atomique : jamais de fichier à moitié écrit
        if announce:
            log("Configuration saved : {path}", path=CONFIG_PATH)
        return True
    except OSError as e:
        log("Cannot save ({path}) : {err}", path=CONFIG_PATH, err=e)
        return False


def load_config():
    MACROS.clear()
    data, source = {}, None
    for path in (CONFIG_PATH, LEGACY_CONFIG):
        if not path.exists():
            continue
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data, source = loaded, path
                break
        except Exception as e:
            backup = path.with_name(path.name + ".bak")
            try:
                shutil.copy2(path, backup)
                log("Configuration unreadable ({err}) : backup copy {name}", err=e, name=backup.name)
            except OSError:
                log("Configuration unreadable ({err})", err=e)

    raw = data.get("macros", [])
    for i, d in enumerate(raw if isinstance(raw, list) else [], 1):
        try:
            MACROS.append(sanitize_macro(d, i))
        except ValueError as e:
            log("Macro {i} ignored : {err}", i=i, err=e)
    if not MACROS:
        m1, m2 = new_macro(1), new_macro(2)
        m2["trigger"]["key"] = "x2"
        m2["output"]["key"] = "q"
        MACROS.extend([m1, m2])

    j = data.get("jitter")
    if isinstance(j, dict):
        try:
            base = sanitize_macro(j, 1)
            JITTER["trigger"] = base["trigger"]
            JITTER["mode"] = base["mode"]
            JITTER["armed"] = base["armed"]
        except ValueError:
            pass
        JITTER["amp"] = int(clamp(j.get("amp", 6), 1, 40, 6))
        JITTER["interval"] = int(clamp(j.get("interval", 20), 5, 100, 20))

    s = data.get("settings")
    if isinstance(s, dict):
        SETTINGS["topmost"] = bool(s.get("topmost", False))
        SETTINGS["frosted"] = int(clamp(s.get("frosted", 62), 20, 100, 62))
        SETTINGS["start_delay"] = int(clamp(s.get("start_delay", 0), 0, 10, 0))
        SETTINGS["window"] = s.get("window") if s.get("window") in ("normal", "semi", "full") else "normal"
        SETTINGS["opacity"] = int(clamp(s.get("opacity", 100), 30, 100, 100))
    lang = s.get("lang") if isinstance(s, dict) else None
    SETTINGS["lang"] = lang if lang in i18n.CODES else i18n.detect_language()
    i18n.set_language(SETTINGS["lang"])
    theme = s.get("theme") if isinstance(s, dict) else None
    SETTINGS["theme"] = theme if theme in THEMES else default_theme()
    SETTINGS["snow"] = bool(s.get("snow", True)) if isinstance(s, dict) else True
    apply_theme(SETTINGS["theme"])

    keys = data.get("keys")
    if isinstance(keys, dict):
        hk = keys.get("hotkeys") if isinstance(keys.get("hotkeys"), dict) else {}
        cand, missing = {}, []
        for a in DEFAULT_HOTKEYS:
            v = str(hk.get(a, "")).lower()
            if valid_token("key", v):
                cand[a] = v
            else:
                missing.append(a)
        if len(set(cand.values())) != len(cand):        # doublon : on revient aux valeurs par défaut
            cand, missing = {}, list(DEFAULT_HOTKEYS)
        for a in missing:                               # nouvelle action : sa touche par défaut, ou une touche libre
            d = DEFAULT_HOTKEYS[a]
            if d in cand.values():
                d = next(f"f{i}" for i in range(1, 21) if f"f{i}" not in cand.values())
            cand[a] = d
        HOTKEYS.clear()
        HOTKEYS.update(cand)
        rebuild_hotkeys()
        for table, name in ((GAME_KEYS, "moves"), (SLOT_KEYS, "slots")):
            src = keys.get(name) if isinstance(keys.get(name), dict) else {}
            for k in list(table):
                v = str(src.get(k, "")).lower()
                table[k] = v if valid_token("key", v) else k

    ui = data.get("ui")
    if isinstance(ui, dict):
        if ui.get("page") in PAGES:
            UI_STATE["page"] = ui["page"]
        UI_STATE["macro"] = int(clamp(ui.get("macro", 0), 0, max(0, len(MACROS) - 1), 0))
        UI_STATE["combo"] = ui["combo"] if isinstance(ui.get("combo"), str) else None

    if source is None:
        log("No configuration found : default values ({path})", path=CONFIG_PATH)
    elif source == LEGACY_CONFIG and source != CONFIG_PATH:
        log("Old configuration imported from {path}", path=source)
    else:
        log("Configuration loaded : {n} macro(s) · {path}", n=len(MACROS), path=source)


def shorten(text, n=92):
    return text if len(text) <= n else "…" + text[-(n - 1):]


def open_folder(path):
    try:
        path.mkdir(parents=True, exist_ok=True)
        if os.name == "nt":
            os.startfile(str(path))
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(path)])
        else:
            subprocess.Popen(["xdg-open", str(path)])
    except Exception as e:
        log("Cannot open the folder : {err}", err=e)


# ------------------------------ HOTKEYS --------------------------------

def stop_all():
    state.update(loop=False, m1=False, abort=True)
    stop_all_runners()
    UI_Q.put(("refresh", None))
    log("STOP : loop, M1 spam and macros stopped")


def toggle_loop():
    if not state["loop"] and not require_license():
        return
    state["loop"] = not state["loop"]
    UI_Q.put(("refresh", None))
    log("Loop : {state}", state=onoff(state["loop"]))


def toggle_m1():
    if not state["m1"] and not require_license():
        return
    state["m1"] = not state["m1"]
    UI_Q.put(("refresh", None))
    log("M1 spam : {state}", state=onoff(state["m1"]))


def next_combo():
    if combo_names:
        state["index"] = (state["index"] + 1) % len(combo_names)
        UI_Q.put(("refresh", None))
        log("Active combo : {name}", name=combo_names[state["index"]])


def run_hotkey(action):
    if action == "loop":
        toggle_loop()
    elif action == "combo":
        threading.Thread(target=combo_once, daemon=True).start()
    elif action == "next":
        next_combo()
    elif action == "m1":
        toggle_m1()
    elif action == "reload":
        UI_Q.put(("reload", None))
    elif action == "record":
        UI_Q.put(("rec_toggle", None))
    elif action == "overlay":
        UI_Q.put(("overlay", None))
    elif action == "window":
        UI_Q.put(("window", None))
    elif action == "stop":
        stop_all()


def win_key_filter(msg, data):
    LAST_INJ["key"] = bool(data.flags & 0x10)        # LLKHF_INJECTED
    return True


def win_mouse_filter(msg, data):
    LAST_INJ["mouse"] = bool(data.flags & 0x01)      # LLMHF_INJECTED
    return True


def on_press(key):
    name = key_to_name(key)
    inj = LAST_INJ["key"]
    if name and echo(("key", name), inj):
        return
    if CAPTURE["active"]:                      # en capture, toute touche est à capturer (même un raccourci)
        if key == Key.esc:
            CAPTURE["active"] = False
            UI_Q.put(("captured", None))
        elif name:
            handle_input("key", name, True, inj)
        else:
            log("Unsupported key (letters, digits, F1-F20, arrows, space, shift, ctrl, alt...)")
        return
    if name is None:
        return
    action = HK_LOOKUP.get(name)
    if action:
        if name not in HELD_HK:                # ignore la répétition automatique quand on maintient
            HELD_HK.add(name)
            run_hotkey(action)
        return
    handle_input("key", name, True, inj)


def on_release(key):
    name = key_to_name(key)
    if not name:
        return
    inj = LAST_INJ["key"]
    if echo(("key", name), inj):
        return
    HELD_HK.discard(name)
    HELD.discard(("key", name))
    if name not in HK_LOOKUP:
        handle_input("key", name, False, inj)


def on_click(_x, _y, button, pressed):
    name = getattr(button, "name", None)
    if name in MOUSE_NAMES:
        handle_input("mouse", name, pressed, LAST_INJ["mouse"])


# ------------------------------- GUI ----------------------------------

W, H = 920, 660
THEMES = {
    "neon": {"BG": "#03050d", "PANEL": "#071226", "FIELD": "#050d1b", "HOVER_FILL": "#0d2f52",
             "NEON": "#00e5ff", "NEON2": "#1f8fff", "NEON_DIM": "#0a4a78", "TEXT": "#bfeaff", "TEXT_DIM": "#4f87a6",
             "ON_FILL": "#00e5ff", "ERR": "#ff5c8a", "NAV_ON": "#0b3a5e", "HOVER_BAR": "#0b2a46",
             "PILL_OFF": "#123a5c", "SWEEP": "#a8f6ff", "BRIGHT": "#e6fbff",
             "PULSE": ["#00b8d9", "#00d4ff", "#33e8ff", "#7df3ff", "#33e8ff", "#00d4ff"],
             "GLASS_TINT": (4, 10, 28), "BG_TINT": None},
    "xmas": {"BG": "#0b0408", "PANEL": "#1b0a10", "FIELD": "#12070b", "HOVER_FILL": "#3a1520",
             "NEON": "#ff5468", "NEON2": "#ffd166", "NEON_DIM": "#74202c", "TEXT": "#fff1f3", "TEXT_DIM": "#c79aa2",
             "ON_FILL": "#34d27b", "ERR": "#ffb347", "NAV_ON": "#5a1624", "HOVER_BAR": "#33121c",
             "PILL_OFF": "#4a1a24", "SWEEP": "#ffe9a8", "BRIGHT": "#fff7f0",
             "PULSE": ["#ffb703", "#ffc933", "#ffe08a", "#fff1b8", "#ffe08a", "#ffc933"],
             "GLASS_TINT": (26, 4, 10), "BG_TINT": (110, 14, 34)},
}
# valeurs par défaut (thème « neon ») ; apply_theme() les remplace
BG = "#03050d"
PANEL = "#071226"
FIELD = "#050d1b"
HOVER_FILL = "#0d2f52"
NEON = "#00e5ff"
NEON2 = "#1f8fff"
NEON_DIM = "#0a4a78"
TEXT = "#bfeaff"
TEXT_DIM = "#4f87a6"
ON_FILL = "#00e5ff"
ERR = "#ff5c8a"
NAV_ON = "#0b3a5e"
HOVER_BAR = "#0b2a46"
PILL_OFF = "#123a5c"
SWEEP = "#a8f6ff"
BRIGHT = "#e6fbff"
PULSE = ["#00b8d9", "#00d4ff", "#33e8ff", "#7df3ff", "#33e8ff", "#00d4ff"]
GLASS_TINT = (4, 10, 28)
BG_TINT = None
THEME_NAME = "neon"


def apply_theme(name):
    """Change les couleurs de toute l'interface (reconstruire la fenêtre ensuite)."""
    global THEME_NAME
    name = name if name in THEMES else "neon"
    globals().update(THEMES[name])
    THEME_NAME = name


def default_theme():
    """Noël du 1er décembre au 6 janvier, thème néon le reste de l'année."""
    d = date.today()
    return "xmas" if d.month == 12 or (d.month == 1 and d.day <= 6) else "neon"


def snow_cap(x0, x1, y0):
    """Contour d'un bandeau de neige festonné posé sur le bord haut d'un panneau."""
    n = max(2, int((x1 - x0) / 15))
    pts = [x0 - 2, y0 - 3, x1 + 2, y0 - 3]
    for i in range(n, -1, -1):
        pts += [x0 + (x1 - x0) * i / n, y0 + (2 if i % 2 else 6)]
    return pts


def star_points(cx, cy, r_out, r_in):
    pts = []
    for i in range(10):
        r = r_out if i % 2 == 0 else r_in
        ang = -math.pi / 2 + i * math.pi / 5
        pts += [cx + r * math.cos(ang), cy + r * math.sin(ang)]
    return pts

FONT = ("Consolas", 11)
FONT_B = ("Consolas", 10, "bold")
FONT_S = ("Consolas", 9)
FONT_XS = ("Consolas", 8)
FONT_SEC = ("Consolas", 9, "bold")

PAGES = ("macros", "recorder", "combos", "mouse", "keys", "tools", "license")
PAGE_LABEL = {"macros": "Macros", "recorder": "Recorder", "combos": "Combos",
              "mouse": "Mouse Jitter", "keys": "Keybinds", "tools": "Tools",
              "license": "License"}
PAGE_TITLE = {"macros": "Macro Control", "recorder": "Recorder", "combos": "Combos",
              "mouse": "Mouse Jitter", "keys": "Keybinds", "tools": "Tools",
              "license": "License"}
FROST_STEPS = (100, 80, 62, 40, 20)


def hex_to_rgb(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def mix(c1, c2, t):
    t = max(0.0, min(1.0, t))
    a, b = hex_to_rgb(c1), hex_to_rgb(c2)
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class ScaledCanvas:
    """Canvas qui dessine l'interface logique (920x660) à l'échelle k, avec décalage (ox, oy).

    Tout le code de l'interface garde ses coordonnées d'origine : les positions, polices, épaisseurs
    et événements souris sont convertis ici. Une coordonnée négative = élément « rangé » hors écran."""

    def __init__(self, master, width, height, k=1.0, ox=0.0, oy=0.0, **kw):
        self.raw = tk.Canvas(master, width=width, height=height, **kw)
        self.k, self.ox, self.oy = k, ox, oy

    def _v(self, i, v):
        if v < 0:
            return -5000.0
        return (self.ox if i % 2 == 0 else self.oy) + v * self.k

    def _pts(self, vals):
        return [self._v(i, v) for i, v in enumerate(vals)]

    def font(self, f):
        if isinstance(f, tuple) and len(f) >= 2 and isinstance(f[1], int):
            return (i18n.map_font(f[0]), max(6, int(round(f[1] * self.k)))) + tuple(f[2:])
        return f

    def _kw(self, kw):
        kw = dict(kw)
        if "font" in kw:
            kw["font"] = self.font(kw["font"])
        if isinstance(kw.get("text"), str):
            kw["text"] = i18n.display(kw["text"])             # arabe : lettres liées + ordre visuel
        for name in ("width", "height"):
            if name in kw:
                kw[name] = max(1, int(round(kw[name] * self.k)))
        return kw

    def create_text(self, x, y, **kw):
        return self.raw.create_text(self._v(0, x), self._v(1, y), **self._kw(kw))

    def create_rectangle(self, *c, **kw):
        return self.raw.create_rectangle(*self._pts(c), **self._kw(kw))

    def create_line(self, *c, **kw):
        return self.raw.create_line(*self._pts(c), **self._kw(kw))

    def create_oval(self, *c, **kw):
        return self.raw.create_oval(*self._pts(c), **self._kw(kw))

    def create_polygon(self, *c, **kw):
        return self.raw.create_polygon(*self._pts(c), **self._kw(kw))

    def create_image(self, x, y, **kw):
        return self.raw.create_image(self._v(0, x), self._v(1, y), **kw)

    def create_window(self, x, y, **kw):
        return self.raw.create_window(self._v(0, x), self._v(1, y), **self._kw(kw))

    def coords(self, item, *c):
        return self.raw.coords(item, *self._pts(c)) if c else self.raw.coords(item)

    def move(self, tag, dx, dy):
        self.raw.move(tag, dx * self.k, dy * self.k)

    def itemconfig(self, item, **kw):
        self.raw.itemconfig(item, **self._kw(kw))

    itemconfigure = itemconfig

    def bind(self, seq, fn):
        def handler(e):
            ev = SimpleNamespace(x=(e.x - self.ox) / self.k, y=(e.y - self.oy) / self.k,
                                 delta=getattr(e, "delta", 0))
            return fn(ev)
        self.raw.bind(seq, handler)

    def configure(self, **kw):
        self.raw.configure(**kw)

    def focus_set(self):
        self.raw.focus_set()

    def pack(self, **kw):
        self.raw.pack(**kw)

    def destroy(self):
        self.raw.destroy()


class Background:
    """Fond flouté (Pillow) + panneaux « verre » à l'échelle de la fenêtre ; repli sur un PNG pré-flouté."""

    def __init__(self, k=1.0, ox=0.0, oy=0.0, cw=W, ch=H):
        self.k, self.ox, self.oy = k, ox, oy
        self.pil = None
        self.photo = None
        if HAS_PIL:
            for name in ("background.jpg", "background.jpeg", "background.png"):
                p = find_asset(name)
                if p is None:
                    continue
                try:
                    img = Image.open(p).convert("RGB")
                    img = ImageOps.fit(img, (int(cw), int(ch)), centering=(0.62, 0.25))
                    if BLUR_RADIUS > 0:
                        img = img.filter(ImageFilter.GaussianBlur(BLUR_RADIUS * k))
                    img = ImageEnhance.Brightness(img).enhance(BG_BRIGHTNESS)
                    if BG_TINT:                                    # thème de Noël : photo légèrement teintée de rouge
                        img = Image.blend(img, Image.new("RGB", img.size, BG_TINT), 0.30)
                    self.pil = img
                    self.photo = ImageTk.PhotoImage(img)
                    break
                except Exception as e:
                    log("Background ignored ({name}) : {err}", name=name, err=e)
        if self.photo is None and k == 1.0 and (cw, ch) == (W, H):
            fallback = find_asset("background_blur.png")
            if fallback:
                try:
                    self.photo = tk.PhotoImage(file=str(fallback))
                except tk.TclError as e:
                    log("Fallback background unreadable : {err}", err=e)

    def glass(self, box, alpha, tint=None):
        if self.pil is None:
            return None
        x0, y0, x1, y1 = (int(round(self.ox + box[0] * self.k)), int(round(self.oy + box[1] * self.k)),
                          int(round(self.ox + box[2] * self.k)), int(round(self.oy + box[3] * self.k)))
        crop = self.pil.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(3 * self.k))
        return ImageTk.PhotoImage(Image.blend(crop, Image.new("RGB", crop.size, tint or GLASS_TINT), alpha))


class GlassPanel:
    """Panneau translucide : bordure qui « respire », coins HUD, reflet qui balaie le bord."""

    def __init__(self, app, box, tag, phase):
        self.app, self.cv, self.box, self.phase = app, app.cv, box, phase
        x0, y0, x1, y1 = box
        self.photo = app.bg.glass(box, app.alpha())
        if self.photo:
            self.img = self.cv.create_image(x0, y0, image=self.photo, anchor="nw", tags=(tag,))
        else:
            self.img = self.cv.create_rectangle(x0, y0, x1, y1, fill=PANEL, outline="", tags=(tag,))
        self.glow = self.cv.create_rectangle(x0 - 2, y0 - 2, x1 + 2, y1 + 2, outline=NEON_DIM,
                                             tags=(tag,))
        self.border = self.cv.create_rectangle(x0, y0, x1, y1, outline=NEON_DIM, tags=(tag,))
        for cx, cy, dx, dy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
            self.cv.create_line(cx, cy, cx + dx * 14, cy, fill=NEON, width=2, tags=(tag,))
            self.cv.create_line(cx, cy, cx, cy + dy * 14, fill=NEON, width=2, tags=(tag,))
        if THEME_NAME == "xmas":
            self.cap = self.cv.create_polygon(*snow_cap(x0, x1, y0), fill="#f4f8ff", outline="", smooth=True,
                                              tags=(tag,))
        self.sweep = self.cv.create_line(-10, -10, -10, -10, fill=SWEEP, width=2, tags=(tag,))
        self.tag = tag

    def set_alpha(self):
        photo = self.app.bg.glass(self.box, self.app.alpha())
        if photo:
            self.photo = photo
            self.cv.itemconfig(self.img, image=photo)

    def tick(self, t, locked):
        if self.app.page_of(self.tag) not in ("*", self.app.page):
            return
        k = (math.sin(t * 1.6 + self.phase) + 1) / 2
        self.cv.itemconfig(self.border, outline=mix(NEON_DIM, NEON, 0.25 + 0.55 * k))
        self.cv.itemconfig(self.glow, outline=mix(BG, NEON_DIM, 0.35 + 0.45 * k))
        if locked:
            return
        x0, y0, x1, _ = self.box
        length = 80
        p = ((t * 0.30 + self.phase / 6.28) % 1.0) * ((x1 - x0) + length) - length
        a, b = x0 + max(0, p), x0 + min(x1 - x0, p + length)
        if b - a < 2:
            self.cv.coords(self.sweep, -10, -10, -10, -10)
        else:
            self.cv.coords(self.sweep, a, y0, b, y0)


class NeonButton:
    """Bouton dessiné sur le canvas : survol, appui (flash) et état actif animés."""

    def __init__(self, app, box, text, cmd, tag, page="*", left=False,
                 on_fill=None, on_text=None, font=FONT_B):
        self.app, self.cv, self.box, self.cmd, self.page = app, app.cv, box, cmd, page
        text = tr(text)
        self.on_fill, self.on_text = on_fill or ON_FILL, on_text or BG
        x0, y0, x1, y1 = box
        self.rect = self.cv.create_rectangle(x0, y0, x1, y1, fill=PANEL, outline=NEON_DIM,
                                             tags=(tag,))
        self.accent = None
        if left:
            self.accent = self.cv.create_rectangle(x0, y0, x0 + 3, y1, fill=PANEL, outline="",
                                                   tags=(tag,))
            self.label = self.cv.create_text(x0 + 16, (y0 + y1) // 2, text=text, anchor="w",
                                             fill=NEON, font=font, tags=(tag,))
        else:
            self.label = self.cv.create_text((x0 + x1) // 2, (y0 + y1) // 2, text=text,
                                             fill=NEON, font=font, tags=(tag,))
        self.hover = self.on = self.flash = 0.0
        self.hovering = self.active = False
        app.buttons.append(self)

    def visible(self):
        if self.page == "langmenu":
            return self.app.lang_open
        return self.page == "*" or self.page == self.app.page

    def contains(self, x, y):
        x0, y0, x1, y1 = self.box
        return self.visible() and x0 <= x <= x1 and y0 <= y <= y1

    def set_text(self, text):
        self.cv.itemconfig(self.label, text=tr(text))

    def tick(self):
        if not self.visible():
            return
        self.hover += ((1.0 if self.hovering else 0.0) - self.hover) * 0.25
        self.on += ((1.0 if self.active else 0.0) - self.on) * 0.25
        self.flash *= 0.8
        fill = mix(PANEL, self.on_fill, self.on)
        fill = mix(fill, HOVER_FILL, self.hover * (1 - self.on) * 0.9)
        fill = mix(fill, "#ffffff", self.flash * 0.5)
        self.cv.itemconfig(self.rect, fill=fill,
                           outline=mix(NEON_DIM, NEON, max(self.hover, self.on)))
        self.cv.itemconfig(self.label, fill=mix(NEON, self.on_text, self.on))
        if self.accent:
            self.cv.itemconfig(self.accent, fill=mix(PANEL, NEON, self.on))


class Slider:
    """Curseur horizontal dessiné sur le canvas (glisser ou cliquer)."""

    def __init__(self, app, x0, x1, y, lo, hi, tag, page, on_change, on_release=None):
        self.app, self.cv = app, app.cv
        self.x0, self.x1, self.y, self.lo, self.hi = x0, x1, y, lo, hi
        self.page, self.on_change, self.on_release = page, on_change, on_release
        self.value = lo
        self.track = self.cv.create_line(x0, y, x1, y, fill=NEON_DIM, width=4, capstyle="round",
                                         tags=(tag,))
        self.fill = self.cv.create_line(x0, y, x0, y, fill=NEON, width=4, capstyle="round",
                                        tags=(tag,))
        self.knob = self.cv.create_oval(x0 - 8, y - 8, x0 + 8, y + 8, fill=BG, outline=NEON,
                                        width=2, tags=(tag,))
        app.sliders.append(self)
        self.place()

    def visible(self):
        return self.page == self.app.page

    def hit(self, x, y):
        return self.visible() and self.x0 - 10 <= x <= self.x1 + 10 and abs(y - self.y) <= 12

    def place(self):
        frac = (self.value - self.lo) / float(self.hi - self.lo)
        x = self.x0 + frac * (self.x1 - self.x0)
        self.cv.coords(self.fill, self.x0, self.y, x, self.y)
        self.cv.coords(self.knob, x - 8, self.y - 8, x + 8, self.y + 8)

    def set(self, v):
        v = int(max(self.lo, min(self.hi, round(v))))
        if v != self.value:
            self.value = v
            self.place()

    def drag_to(self, x):
        frac = (x - self.x0) / float(self.x1 - self.x0)
        v = int(max(self.lo, min(self.hi, round(self.lo + frac * (self.hi - self.lo)))))
        self.value = v
        self.place()
        self.on_change(v)

    def tick(self, locked):
        if self.visible() and not locked:
            self.place()


class TextLines:
    """Zone de texte à lignes fixes (les plus anciennes s'estompent)."""

    def __init__(self, app, x, y, n, lh, tag):
        self.cv, self.n = app.cv, n
        self.items = [app.cv.create_text(x, y + i * lh, anchor="nw", text="", fill=TEXT,
                                         font=FONT_S, tags=(tag,)) for i in range(n)]

    def set(self, lines):
        lines = list(lines)[-self.n:]
        padded = [""] * (self.n - len(lines)) + lines
        for i, (tid, txt) in enumerate(zip(self.items, padded)):
            self.cv.itemconfig(tid, text=txt, fill=mix(TEXT_DIM, BRIGHT, (i + 1) / self.n))


class KeyPicker:
    """Type (clavier/souris) + touche + bouton Capture, lié à un dict {kind, key}."""

    def __init__(self, app, x, y, tag, page, target_fn):
        self.app, self.cv, self.target_fn = app, app.cv, target_fn
        self.capturing = False
        self.kind_btn = NeonButton(app, (x, y, x + 120, y + 28), "Keyboard ▾", self.cycle_kind,
                                   tag, page)
        kx = x + 128
        self.cv.create_rectangle(kx, y, kx + 138, y + 28, fill=FIELD, outline=NEON_DIM, tags=(tag,))
        self.val = self.cv.create_text(kx + 69, y + 14, text="", fill=NEON, font=FONT_B,
                                       tags=(tag,))
        self.cap_btn = NeonButton(app, (kx + 146, y, kx + 242, y + 28), "✎ Capture", self.capture,
                                  tag, page)

    def cycle_kind(self):
        d = self.target_fn()
        if not d:
            return
        d["kind"] = "mouse" if d["kind"] == "key" else "key"
        if not valid_token(d["kind"], d["key"]):
            d["key"] = "x1" if d["kind"] == "mouse" else "e"
        self.app.changed()

    def capture(self):
        self.app.start_capture(self)

    def apply(self, token):
        d = self.target_fn()
        if d:
            d["kind"], d["key"] = token
        self.app.changed()

    def refresh(self):
        d = self.target_fn()
        if not d:
            return
        self.kind_btn.set_text(tr("Mouse" if d["kind"] == "mouse" else "Keyboard") + " ▾")
        self.cv.itemconfig(self.val, text=tr("press a key…") if self.capturing else label_of(d))


class BindPicker:
    """Case « touche » + bouton Capture, liée à un getter/setter (clavier uniquement)."""

    def __init__(self, app, x, y, tag, page, get, set_):
        self.app, self.cv, self.get, self.set_ = app, app.cv, get, set_
        self.capturing = False
        self.cv.create_rectangle(x, y, x + 70, y + 28, fill=FIELD, outline=NEON_DIM, tags=(tag,))
        self.val = self.cv.create_text(x + 35, y + 14, text="", fill=NEON, font=FONT_B, tags=(tag,))
        NeonButton(app, (x + 78, y, x + 168, y + 28), "✎ Capture",
                   lambda: app.start_capture(self), tag, page)
        app.binders.append(self)

    def apply(self, token):
        kind, name = token
        if kind != "key":
            log("Keyboard only for this key")
        else:
            self.set_(name)
        self.app.changed()

    def refresh(self):
        self.cv.itemconfig(self.val, text="…" if self.capturing else self.get().upper())


class Stepper:
    """− valeur + (pas fixe)."""

    def __init__(self, app, x, y, tag, page, get, set_, step, lo, hi):
        self.cv, self.get, self.set_, self.step, self.lo, self.hi = app.cv, get, set_, step, lo, hi
        NeonButton(app, (x, y, x + 24, y + 28), "−", lambda: self.bump(-1), tag, page)
        self.val = self.cv.create_text(x + 50, y + 14, text="0", fill=NEON, font=FONT_B,
                                       tags=(tag,))
        NeonButton(app, (x + 76, y, x + 100, y + 28), "+", lambda: self.bump(1), tag, page)

    def bump(self, d):
        self.set_(max(self.lo, min(self.hi, self.get() + d * self.step)))

    def refresh(self):
        self.cv.itemconfig(self.val, text=str(self.get()))


class RowList:
    """Liste à lignes fixes : défilement, survol, sélection qui glisse."""

    def __init__(self, app, x0, x1, top, row_h, rows, tag, page):
        self.app, self.cv, self.page = app, app.cv, page
        self.x0, self.x1, self.top, self.row_h, self.rows = x0, x1, top, row_h, rows
        self.scroll, self.hover, self.sel_y, self.sel_target = 0, None, None, -100
        self.hover_bar = self.cv.create_rectangle(-100, -100, -100, -100, fill=HOVER_BAR,
                                                  outline="", tags=(tag,))
        self.sel_bar = self.cv.create_rectangle(-100, -100, -100, -100, fill="", outline=NEON,
                                                width=2, tags=(tag,))
        self.thumb = self.cv.create_rectangle(-10, -10, -10, -10, fill=NEON_DIM, outline="",
                                              tags=(tag,))

    # à fournir par les sous-classes : count(), selected(), select(i), draw_rows()
    def visible(self):
        return self.app.page == self.page

    def row_at(self, x, y):
        if self.visible() and self.x0 <= x <= self.x1 and \
                self.top <= y < self.top + self.rows * self.row_h:
            i = int((y - self.top) // self.row_h) + self.scroll
            if 0 <= i < self.count():
                return i
        return None

    def layout(self):
        n = self.count()
        self.scroll = max(0, min(self.scroll, max(0, n - self.rows)))
        sel = self.selected()
        vis = sel >= 0 and self.scroll <= sel < self.scroll + self.rows
        self.sel_target = self.top + (sel - self.scroll) * self.row_h if vis else -100
        self.draw_rows()

    def refresh(self):
        sel = self.selected()
        if sel >= 0:
            if sel < self.scroll:
                self.scroll = sel
            elif sel >= self.scroll + self.rows:
                self.scroll = sel - self.rows + 1
        self.layout()

    def wheel(self, d):
        if self.count() > self.rows:
            self.scroll += d
            self.layout()

    def tick(self, locked):
        if not self.visible() or locked:
            return
        if self.sel_y is None:
            self.sel_y = self.sel_target
        self.sel_y += (self.sel_target - self.sel_y) * 0.35
        y = self.sel_y
        self.cv.coords(self.sel_bar, self.x0, y + 1, self.x1, y + self.row_h - 2)
        hr = self.hover
        ok = hr is not None and hr != self.selected() and self.scroll <= hr < self.scroll + self.rows
        hy = self.top + (hr - self.scroll) * self.row_h if ok else -100
        self.cv.coords(self.hover_bar, self.x0, hy + 1, self.x1, hy + self.row_h - 2)
        n = self.count()
        if n > self.rows:
            total = self.rows * self.row_h
            h = max(20, total * self.rows // n)
            ty = self.top + (total - h) * self.scroll // (n - self.rows)
            self.cv.coords(self.thumb, self.x1 - 3, ty, self.x1 - 1, ty + h)
        else:
            self.cv.coords(self.thumb, -10, -10, -10, -10)


class MacroList(RowList):
    """Cartes de macros : nom, déclencheur → sortie, interrupteur « armé » animé."""

    def __init__(self, app, tag):
        super().__init__(app, 224, 466, 146, 70, 6, tag, "macros")
        cv = app.cv
        self.view, self.query = [], ""
        self.names, self.subs, self.tracks, self.knobs = [], [], [], []
        for i in range(self.rows):
            ry = self.top + i * self.row_h
            self.names.append(cv.create_text(self.x0 + 12, ry + 24, anchor="w", text="",
                                             fill=TEXT, font=("Consolas", 11, "bold"), tags=(tag,)))
            self.subs.append(cv.create_text(self.x0 + 12, ry + 46, anchor="w", text="",
                                            fill=TEXT_DIM, font=FONT_XS, tags=(tag,)))
            cy = ry + self.row_h // 2
            self.tracks.append(cv.create_line(self.x1 - 52, cy, self.x1 - 26, cy, width=16,
                                              capstyle="round", fill="", tags=(tag,)))
            self.knobs.append(cv.create_oval(0, 0, 0, 0, fill="", outline="", tags=(tag,)))

    def rebuild_view(self):
        q = self.query.strip().lower()
        self.view = [m for m in MACROS if q in m["name"].lower()]

    def count(self):
        return len(self.view)

    def selected(self):
        try:
            return self.view.index(self.app.cur)
        except ValueError:
            return -1

    def select(self, i):
        self.app.cur = self.view[i]

    def pill_hit(self, x):
        return x >= self.x1 - 64

    def draw_rows(self):
        cv = self.cv
        for i in range(self.rows):
            idx = self.scroll + i
            if idx < len(self.view):
                m = self.view[idx]
                running = m.get("_runner") is not None and m["_runner"].active
                cv.itemconfig(self.names[i], text=m["name"][:22],
                              fill="#ffffff" if idx == self.selected() else TEXT)
                cv.itemconfig(self.subs[i], text=macro_summary(m)[:34],
                              fill=NEON if running else TEXT_DIM)
            else:
                cv.itemconfig(self.names[i], text="")
                cv.itemconfig(self.subs[i], text="")
                cv.itemconfig(self.tracks[i], fill="")
                cv.itemconfig(self.knobs[i], fill="", outline="")

    def tick(self, locked):
        super().tick(locked)
        if not self.visible() or locked:
            return
        for i in range(self.rows):
            idx = self.scroll + i
            if idx >= len(self.view):
                continue
            m = self.view[idx]
            target = 1.0 if m["armed"] else 0.0
            pos = m.get("_pos", target)
            pos += (target - pos) * 0.3
            m["_pos"] = pos
            cy = self.top + i * self.row_h + self.row_h // 2
            kx = self.x1 - 52 + pos * 26
            self.cv.itemconfig(self.tracks[i], fill=mix(PILL_OFF, ON_FILL, pos))
            self.cv.coords(self.knobs[i], kx - 6, cy - 6, kx + 6, cy + 6)
            self.cv.itemconfig(self.knobs[i], fill=mix(TEXT, BG, pos), outline="")


class ComboList(RowList):
    def __init__(self, app, tag):
        super().__init__(app, 224, 548, 104, 28, 18, tag, "combos")
        self.items = [app.T(236, self.top + i * self.row_h + 14, "", tag, TEXT, FONT)
                      for i in range(self.rows)]

    def count(self):
        return len(combo_names)

    def selected(self):
        return state["index"] if combo_names else -1

    def select(self, i):
        state["index"] = i

    def draw_rows(self):
        for i, tid in enumerate(self.items):
            idx = self.scroll + i
            if idx < len(combo_names):
                name = combo_names[idx]
                name = name if len(name) <= 36 else name[:35] + "…"
                self.cv.itemconfig(tid, text=name,
                                   fill="#ffffff" if idx == state["index"] else TEXT)
            else:
                self.cv.itemconfig(tid, text="")


class SedixApp:
    def __init__(self, root):
        self.root = root
        self.t = 0.0
        self.settled = False
        self.slide_until = 0.0
        self.gen, self.off = {}, {}
        self.page = UI_STATE["page"] if UI_STATE["page"] in PAGES else "macros"
        if not licensed():
            self.page = "license"                 # sans clé valide, on arrive directement sur l'activation
        elif self.page == "license":
            self.page = "macros"
        self.buttons, self.sliders, self.panels = [], [], []
        self.nav = {}
        self.binders = []
        self.entries = []
        self.hidden = False
        self.lang_open = False
        self.menu_buttons = []
        self.flakes, self.sparks, self._n = [], [], 0
        self.drag = None
        self.capture_picker = None
        self.query = ""
        self.cur = MACROS[min(max(int(UI_STATE['macro']), 0), len(MACROS) - 1)] if MACROS else None
        self.log_buf = deque(maxlen=300)
        self.toast_t = -99.0
        self._save_pending = False
        self._rec_key = None
        self._lic_t = 0.0
        self._page_tags = {}

        root.title(APP_NAME)
        root.resizable(False, False)
        root.configure(bg=BG)
        root.attributes("-topmost", SETTINGS["topmost"])
        self.apply_window()
        self.build_all()

        root.bind("<Control-s>", lambda e: save_config(True))
        root.bind("<Escape>", self.on_escape)
        root.bind("<FocusIn>", lambda e: state.update(focused=True))
        root.bind("<FocusOut>", lambda e: state.update(focused=False))
        root.protocol("WM_DELETE_WINDOW", self.close)

        self.refresh()
        self.intro()
        self.tick()
        self.poll()

    # ------------------------- fenêtre : normal / semi plein écran / plein écran -------------------------
    def layout(self):
        """Renvoie (k, ox, oy, largeur, hauteur, mode) : échelle de l'interface et taille du canvas."""
        mode = SETTINGS["window"] if HAS_PIL else "normal"      # le redimensionnement demande Pillow
        if mode == "normal":
            return 1.0, 0.0, 0.0, W, H, "normal"
        self.sw, self.sh = int(self.root.winfo_screenwidth()), int(self.root.winfo_screenheight())
        if mode == "semi":
            k = max(1.0, round(min(self.sw * 0.85 / W, self.sh * 0.85 / H), 2))
            return k, 0.0, 0.0, int(W * k), int(H * k), "semi"
        k = min(self.sw / W, self.sh / H)
        return k, (self.sw - W * k) / 2, (self.sh - H * k) / 2, self.sw, self.sh, "full"

    def apply_window(self):
        r = self.root
        self.k, self.ox, self.oy, self.cw, self.ch, mode = self.layout()
        try:
            r.attributes("-fullscreen", mode == "full")
        except tk.TclError:
            pass
        if mode == "normal":
            r.geometry(f"{W}x{H}")
        elif mode == "semi":
            r.geometry(f"{self.cw}x{self.ch}+{(self.sw - self.cw) // 2}+{max(0, (self.sh - self.ch) // 3)}")
        try:
            r.attributes("-alpha", SETTINGS["opacity"] / 100.0)
        except tk.TclError:
            pass

    def build_all(self):
        self.cv = ScaledCanvas(self.root, self.cw, self.ch, self.k, self.ox, self.oy,
                               bg=BG, highlightthickness=0, bd=0)
        self.cv.pack()
        self.bg = Background(self.k, self.ox, self.oy, self.cw, self.ch)
        if self.bg.photo:
            self.cv.raw.create_image(0, 0, image=self.bg.photo, anchor="nw")

        self.build_sidebar()
        self.build_topbar()
        self.build_macros()
        self.build_recorder()
        self.build_combos()
        self.build_mouse()
        self.build_keys()
        self.build_tools()
        self.build_license()
        self.toast = self.cv.create_text(558, 651, text="", fill=TEXT_DIM, font=FONT_XS)
        self.build_decor()
        self.build_snow()
        self.build_langmenu()
        for p in PAGES:
            if p != self.page:
                self.cv.itemconfigure(f"pg_{p}", state="hidden")

        c = self.cv
        c.bind("<Motion>", self.on_motion)
        c.bind("<Leave>", self.on_leave)
        c.bind("<Button-1>", self.on_click)
        c.bind("<B1-Motion>", self.on_drag)
        c.bind("<ButtonRelease-1>", self.on_release)
        c.bind("<MouseWheel>", lambda e: self.on_wheel(-1 if e.delta > 0 else 1))
        c.bind("<Button-4>", lambda e: self.on_wheel(-1))
        c.bind("<Button-5>", lambda e: self.on_wheel(1))

    def build_decor(self):
        """Décor de Noël (thème « xmas ») : guirlande lumineuse, sapin décoré, cadeaux, chapeau de Père Noël."""
        self.sparks = []
        if THEME_NAME != "xmas":
            return
        cv = self.cv

        def wy(x):                                   # le fil s'affaisse entre des points d'attache espacés de 92 px
            seg = 92.0
            return 4 + 4 * math.sin(math.pi * ((x - 14) % seg) / seg)
        pts, x = [], 14.0
        while x <= 906:
            pts += [x, wy(x)]
            x += 6
        cv.create_line(*pts, fill="#2f6b45", width=2, smooth=True, tags=("garland",))
        cols = ["#ff4d5e", "#ffd166", "#34d27b", "#5ab0ff"]
        for i in range(40):
            bx = 20 + i * 22.4
            by = wy(bx) + 3
            c = cols[i % 4]
            self.sparks.append((cv.create_oval(bx - 3, by - 2, bx + 3, by + 6, fill=c, outline="",
                                               tags=("garland",)), c, i * 0.9))
        # chapeau de Père Noël sur le X du logo
        cv.create_polygon(91, 40, 109, 40, 104, 25, 99, 24, fill="#d62839", outline="", tags=("side",))
        cv.create_rectangle(88, 39, 112, 44, fill="#ffffff", outline="", tags=("side",))
        cv.create_oval(98, 19, 106, 27, fill="#ffffff", outline="", tags=("side",))
        # sapin
        self.T(106, 466, "❄ " + tr("Merry Christmas !") + " ❄", "side", NEON2, ("Segoe UI", 10, "bold"), "center")
        for poly, col in (([106, 534, 70, 584, 142, 584], "#1d6b3f"), ([106, 508, 78, 552, 134, 552], "#25894f"),
                          ([106, 488, 86, 524, 126, 524], "#2fa860")):
            cv.create_polygon(*poly, fill=col, outline="#0e3b22", tags=("side",))
        cv.create_rectangle(100, 584, 112, 596, fill="#6b4226", outline="", tags=("side",))
        star = cv.create_polygon(*star_points(106, 482, 8, 3.5), fill="#ffd166", outline="", tags=("side",))
        self.sparks.append((star, "#ffd166", 0.0))
        balls = [(97, 521, "#ff4d5e"), (115, 527, "#ffd166"), (91, 547, "#5ab0ff"), (107, 552, "#ff4d5e"),
                 (123, 559, "#ffd166"), (84, 574, "#ffd166"), (100, 577, "#5ab0ff"), (118, 578, "#ff4d5e"),
                 (133, 574, "#5ab0ff")]
        for i, (bx, by, c) in enumerate(balls):
            self.sparks.append((cv.create_oval(bx - 3, by - 3, bx + 3, by + 3, fill=c, outline="", tags=("side",)),
                                c, 1.3 * i))
        # cadeaux
        cv.create_rectangle(58, 578, 80, 596, fill="#d62839", outline="#7a1020", tags=("side",))
        cv.create_rectangle(67, 578, 71, 596, fill="#ffd166", outline="", tags=("side",))
        cv.create_rectangle(58, 585, 80, 589, fill="#ffd166", outline="", tags=("side",))
        cv.create_rectangle(132, 582, 154, 596, fill="#1f9d55", outline="#0e5a30", tags=("side",))
        cv.create_rectangle(141, 582, 145, 596, fill="#ff4d5e", outline="", tags=("side",))

    def build_snow(self):
        """Flocons dessinés par-dessus toute la fenêtre (en pixels réels : ils couvrent aussi le plein écran)."""
        self.flakes = []
        if not SETTINGS["snow"]:
            return
        rnd = random.Random(1225)
        n = min(220, int(90 * (self.cw * self.ch) / float(W * H)))
        for _ in range(n):
            size = rnd.choice((1.0, 1.3, 1.7, 2.1, 2.6, 3.2))
            r = size * max(1.0, self.k) ** 0.6
            x, y = rnd.uniform(0, self.cw), rnd.uniform(0, self.ch)
            col = "#9fb0cc" if size < 1.5 else "#d7e2f5" if size < 2.3 else "#ffffff"
            it = self.cv.raw.create_oval(x - r, y - r, x + r, y + r, fill=col, outline="", tags=("snow",))
            self.flakes.append([it, x, y, r, (0.45 + size * 0.42) * self.k ** 0.8,
                                rnd.uniform(-0.15, 0.15) * self.k, rnd.uniform(0, 6.28)])

    def tick_decor(self, t):
        self._n += 1
        raw = self.cv.raw
        for f in self.flakes:                         # f = [objet, x, y, rayon, vitesse, dérive, phase]
            f[2] += f[4]
            f[1] += math.sin(t * 0.9 + f[6]) * 0.35 * self.k + f[5]
            if f[2] > self.ch + 6:
                f[2], f[1] = -6.0, random.uniform(0, self.cw)
            if f[1] < -6:
                f[1] = self.cw + 6.0
            elif f[1] > self.cw + 6:
                f[1] = -6.0
            r = f[3]
            raw.coords(f[0], f[1] - r, f[2] - r, f[1] + r, f[2] + r)
        if self.sparks and self._n % 3 == 0:          # guirlande, boules et étoile qui scintillent
            for it, col, ph in self.sparks:
                k = 0.5 + 0.5 * math.sin(t * 3.2 + ph)
                self.cv.itemconfig(it, fill=mix(mix(col, BG, 0.55), mix(col, "#ffffff", 0.25), k))

    def build_langmenu(self):
        """Menu déroulant des langues (dessiné au-dessus de tout, caché tant qu'il n'est pas ouvert)."""
        tag = "langmenu"
        n = len(i18n.LANGS)
        x0, y0, x1, y1 = 436, 58, 604, 58 + n * 30 + 8
        self.cv.create_rectangle(x0, y0, x1, y1, fill=PANEL, outline=NEON, tags=(tag,))
        self.menu_buttons = []
        for i, (code, name) in enumerate(i18n.LANGS):
            y = y0 + 4 + i * 30
            b = NeonButton(self, (x0 + 4, y, x1 - 4, y + 26),
                           f"{code.upper()}   {i18n.native_label(name, code)}",
                           lambda c=code: self.select_language(c), tag, "langmenu", left=True,
                           on_fill=NAV_ON, on_text="#ffffff",
                           font=(i18n.FONT_FOR[code], 10, "bold") if code in i18n.FONT_FOR else FONT_B)
            b.code = code
            self.menu_buttons.append(b)
        self.lang_open = False
        self.cv.itemconfigure(tag, state="hidden")

    def toggle_lang_menu(self):
        self.lang_open = not self.lang_open
        self.cv.itemconfigure("langmenu", state="normal" if self.lang_open else "hidden")

    def close_lang_menu(self):
        if self.lang_open:
            self.toggle_lang_menu()

    def select_language(self, code):
        self.close_lang_menu()
        if code == SETTINGS["lang"] or code not in i18n.CODES:
            return
        SETTINGS["lang"] = code
        i18n.set_language(code)
        log("Language : {name}", name=dict(i18n.LANGS)[code])
        self.root.after(20, self._after_window_change)       # reconstruit l'interface dans la nouvelle langue

    def on_escape(self, _e=None):
        if self.lang_open:
            self.close_lang_menu()
        elif SETTINGS["window"] == "full":
            self.set_window_mode("normal")

    def rebuild(self):
        """Reconstruit toute l'interface (changement de taille de fenêtre) en gardant l'état."""
        for e in self.entries:
            e.destroy()
        self.entries = []
        self.cv.destroy()
        self.buttons, self.sliders, self.panels = [], [], []
        self.nav, self.binders = {}, []
        self.gen, self.off = {}, {}
        self.drag = None
        self.capture_picker = None
        CAPTURE["active"] = False
        self.apply_window()
        self.root.configure(bg=BG)
        self.build_all()
        self.journal.set(self.log_buf)
        self.search.insert(0, self.query)
        self.slide_until = 0.0
        self.refresh()

    def set_window_mode(self, mode):
        if mode == SETTINGS["window"]:
            return
        if mode != "normal" and not HAS_PIL:
            log("Pillow is required to enlarge the window : pip install pillow")
            return
        SETTINGS["window"] = mode
        log({"normal": "Window : normal size", "semi": "Window : semi fullscreen",
             "full": "Window : fullscreen (Esc to go back)"}[mode])
        self.root.after(20, self._after_window_change)       # on laisse finir le clic avant de reconstruire

    def _after_window_change(self):
        self.rebuild()
        self.changed()

    def set_theme(self, name):
        if name == SETTINGS["theme"]:
            return
        SETTINGS["theme"] = name
        apply_theme(name)
        self.root.after(20, self._after_window_change)

    def toggle_snow(self):
        SETTINGS["snow"] = not SETTINGS["snow"]
        self.root.after(20, self._after_window_change)

    def cycle_window(self):
        order = ("normal", "semi", "full")
        self.set_window_mode(order[(order.index(SETTINGS["window"]) + 1) % 3])

    def set_opacity(self, v):
        SETTINGS["opacity"] = int(v)
        try:
            self.root.attributes("-alpha", SETTINGS["opacity"] / 100.0)
        except tk.TclError:
            pass
        self.cv.itemconfig(self.opacity_txt, text=f"{int(v)} %")

    def toggle_overlay(self):
        """Affiche / masque la fenêtre (raccourci global) pour s'en servir comme overlay par-dessus le jeu."""
        if self.hidden:
            self.root.deiconify()
            self.root.lift()
            self.hidden = False
        else:
            self.root.withdraw()
            self.hidden = True

    # --------------------------- helpers de dessin ---------------------------
    def alpha(self):
        return SETTINGS["frosted"] / 100.0 * 0.85

    def sync_ui_state(self):
        UI_STATE["page"] = self.page
        UI_STATE["macro"] = MACROS.index(self.cur) if self.cur in MACROS else 0
        UI_STATE["combo"] = combo_names[state["index"]] if combo_names else None

    def page_of(self, tag):
        return tag[3:] if tag.startswith("pg_") else "*"

    def T(self, x, y, text, tag, fill=None, font=FONT_S, anchor="w"):
        return self.cv.create_text(x, y, text=tr(text), fill=fill or TEXT, font=font, anchor=anchor,
                                   tags=(tag,))

    def card(self, box, title, sub, tag):
        x0, y0, x1, y1 = box
        self.cv.create_rectangle(x0, y0, x1, y1, outline=NEON_DIM, tags=(tag,))
        self.cv.create_rectangle(x0, y0, x0 + 3, y1, fill=NEON, outline="", tags=(tag,))
        self.T(x0 + 16, y0 + 14, title, tag, NEON2, FONT_SEC)
        self.T(x0 + 16, y0 + 30, sub, tag, TEXT_DIM, FONT_XS)

    def entry(self, geom, tag):
        x, y, w, h = geom
        e = tk.Entry(self.root, bg=FIELD, fg=TEXT, insertbackground=NEON, relief="flat", bd=0,
                     highlightthickness=1, highlightbackground=NEON_DIM, highlightcolor=NEON,
                     font=self.cv.font(FONT), selectbackground=NEON_DIM)
        self.cv.create_window(x, y, window=e, anchor="nw", width=w, height=h, tags=(tag,))
        self.entries.append(e)
        return e

    def panel(self, box, tag, phase):
        self.panels.append(GlassPanel(self, box, tag, phase))

    # ------------------------------ construction -------------------------------
    def build_sidebar(self):
        tag = "side"
        self.panel((16, 16, 196, 644), tag, 0.0)
        self.logo = self.T(34, 50, "SEDIX", tag, NEON, ("Segoe UI", 20, "bold"))
        self.logo_sub = self.T(34, 74, "MACRO  ·  v1.0", tag, NEON2, ("Consolas", 8, "bold"))
        for i, p in enumerate(PAGES):
            y = 104 + i * 44
            self.nav[p] = NeonButton(self, (28, y, 184, y + 36), PAGE_LABEL[p],
                                     lambda p=p: self.show_page(p), tag, "*", left=True,
                                     on_fill=NAV_ON, on_text="#ffffff")
        self.T(30, 610, "engine armed globally", tag, TEXT_DIM, FONT_XS)
        self.T(30, 624, "Ctrl+S quick save", tag, TEXT_DIM, FONT_XS)

    def build_topbar(self):
        tag = "top"
        self.panel((212, 16, 904, 60), tag, 1.3)
        self.title = self.T(232, 38, "◆  Macro Control", tag, "#ffffff", ("Segoe UI", 13, "bold"))
        self.cv.create_rectangle(520, 24, 614, 52, outline=NEON_DIM, tags=(tag,))
        self.armed_txt = self.T(567, 38, "● 0 ARMED", tag, NEON, FONT_B, "center")
        self.b_top = NeonButton(self, (624, 24, 764, 52), "Stay on Top: OFF", self.toggle_top, tag)
        self.b_frost = NeonButton(self, (772, 24, 896, 52), "Frosted: 62%", self.cycle_frost, tag)
        self.b_lang = NeonButton(self, (436, 24, 512, 52), "EN ▾", self.toggle_lang_menu, tag)

    def build_macros(self):
        tag, pg = "pg_macros", "macros"
        self.panel((212, 76, 476, 644), tag, 0.7)
        self.panel((488, 76, 904, 644), tag, 2.2)
        self.T(228, 94, "MACROS", tag, NEON2, FONT_SEC)
        NeonButton(self, (396, 82, 466, 106), "+ New", self.new_macro_clicked, tag, pg)
        self.search = self.entry((224, 112, 242, 24), tag)
        self.search.bind("<KeyRelease>", lambda e: self.on_search())
        self.mlist = MacroList(self, tag)
        NeonButton(self, (224, 584, 342, 620), "▶ Start All", self.start_all, tag, pg)
        NeonButton(self, (350, 584, 466, 620), "■ Stop All", self.stop_all_macros, tag, pg)

        self.name_entry = self.entry((500, 86, 160, 26), tag)
        self.name_entry.bind("<KeyRelease>", lambda e: self.on_rename())
        self.summary = self.T(894, 99, "", tag, NEON, FONT_XS, "e")
        NeonButton(self, (500, 122, 590, 150), "Duplicate", self.duplicate_macro, tag, pg)
        NeonButton(self, (598, 122, 676, 150), "Delete", self.delete_macro, tag, pg)
        NeonButton(self, (770, 122, 832, 150), "Start", self.start_current, tag, pg)
        NeonButton(self, (840, 122, 896, 150), "Stop", self.stop_current, tag, pg)

        self.card((498, 160, 894, 300), "TRIGGER", "what starts this macro", tag)
        self.trig_picker = KeyPicker(self, 514, 204, tag, pg,
                                     lambda: self.cur["trigger"] if self.cur else None)
        self.T(514, 258, "Mode", tag, TEXT)
        self.b_mode = NeonButton(self, (560, 244, 650, 272), "Hold ▾", self.cycle_mode, tag, pg)
        self.T(666, 258, "Min hold (ms)", tag, TEXT)
        self.hold_step = Stepper(self, 770, 244, tag, pg,
                                 lambda: self.cur["min_hold"] if self.cur else 0,
                                 self.set_min_hold, 25, 0, 2000)
        self.T(514, 288, "0 = any tap  ·  Toggle: press once to start, again to stop", tag,
               TEXT_DIM, FONT_XS)

        self.card((498, 310, 894, 420), "OUTPUT", "what the macro performs", tag)
        self.out_picker = KeyPicker(self, 514, 352, tag, pg,
                                    lambda: self.cur["output"] if self.cur else None)

        self.card((498, 430, 894, 560), "SPEED", "how fast the output repeats", tag)
        self.pps_slider = Slider(self, 514, 760, 490, 1, 100, tag, pg, self.set_pps_drag,
                                 on_release=self.changed)
        self.pps_txt = self.T(776, 490, "", tag, NEON, FONT_B)
        self.chips = []
        for i, v in enumerate((10, 20, 30, 50, 100)):
            b = NeonButton(self, (514 + i * 62, 512, 570 + i * 62, 540), str(v),
                           lambda v=v: self.set_pps(v), tag, pg)
            b.value = v
            self.chips.append(b)
        self.T(514, 396, "The output is tapped again and again at the speed set below.", tag,
               TEXT_DIM, FONT_XS)
        self.T(498, 580, "Start / Stop test the selected macro.", tag, TEXT_DIM, FONT_XS)
        self.T(498, 596, "Fires only while armed and Sedix is not focused.", tag, TEXT_DIM, FONT_XS)

    def build_recorder(self):
        tag, pg = "pg_recorder", "recorder"
        self.panel((212, 76, 904, 236), tag, 0.4)
        self.panel((212, 248, 904, 644), tag, 1.9)
        self.T(228, 94, "RECORDER", tag, NEON2, FONT_SEC)
        self.T(228, 112, "Record your keys and left clicks with their timings, replay them or save them as a combo.",
               tag, TEXT_DIM, FONT_XS)
        self.b_rec = NeonButton(self, (228, 128, 388, 164), "● RECORD", self.click_rec, tag, pg)
        self.b_play = NeonButton(self, (396, 128, 556, 164), "PLAY  ▶", self.rec_play, tag, pg)
        NeonButton(self, (564, 128, 724, 164), "CLEAR", self.rec_clear, tag, pg)
        self.T(228, 196, "Name", tag, TEXT)
        self.rec_name = self.entry((276, 182, 224, 28), tag)
        NeonButton(self, (516, 182, 676, 210), "SAVE AS COMBO", self.rec_save, tag, pg)
        self.rec_status = self.T(228, 224, "", tag, NEON, FONT_S)
        self.T(228, 262, "EVENTS", tag, NEON2, FONT_SEC)
        self.rec_lines = TextLines(self, 228, 284, 19, 18, tag)

    def build_combos(self):
        tag, pg = "pg_combos", "combos"
        self.panel((212, 76, 560, 644), tag, 0.9)
        self.panel((572, 76, 904, 644), tag, 2.6)
        self.T(228, 92, "COMBOS", tag, NEON2, FONT_SEC)
        self.clist = ComboList(self, tag)
        x0, x1 = 588, 888
        NeonButton(self, (x0, 92, x1, 128), "IMPORT  .json .txt .tgm .ahk", self.do_import, tag, pg)
        self.b_reload_c = NeonButton(self, (x0, 136, x1, 172), "RELOAD", self.reload, tag, pg)
        self.b_run_c = NeonButton(self, (x0, 196, x1, 232), "RUN  ▶", self.click_run, tag, pg)
        self.b_loop = NeonButton(self, (x0, 240, x1, 276), "LOOP : OFF  (F6)", self.click_loop, tag, pg)
        self.b_m1 = NeonButton(self, (x0, 284, x1, 320), "SPAM M1 : OFF  (F9)", self.click_m1, tag, pg)
        self.b_stop_c = NeonButton(self, (x0, 328, x1, 364), "STOP  ■", stop_all, tag, pg)
        self.hint_next = self.T(588, 392, "", tag, TEXT_DIM, FONT_XS)
        self.hint_delay = self.T(588, 408, "", tag, TEXT_DIM, FONT_XS)
        self.T(588, 424, "Files: macros/ (.json .txt .tgm .ahk)", tag,
               TEXT_DIM, FONT_XS)

    def build_mouse(self):
        tag, pg = "pg_mouse", "mouse"
        self.panel((212, 76, 904, 420), tag, 0.2)
        self.panel((212, 432, 904, 644), tag, 1.1)
        self.T(228, 94, "MOUSE JITTER", tag, NEON2, FONT_SEC)
        self.T(228, 112, "Shakes the cursor by a few pixels while the trigger is held (or toggled).",
               tag, TEXT_DIM, FONT_XS)
        self.b_jit = NeonButton(self, (228, 128, 388, 164), "JITTER : OFF", self.toggle_jitter, tag, pg)
        self.T(228, 190, "TRIGGER", tag, NEON2, FONT_SEC)
        self.jit_picker = KeyPicker(self, 228, 202, tag, pg, lambda: JITTER["trigger"])
        self.T(228, 262, "Mode", tag, TEXT)
        self.b_jmode = NeonButton(self, (276, 248, 366, 276), "Hold ▾", self.cycle_jmode, tag, pg)
        self.T(228, 310, "Amplitude (px)", tag, TEXT)
        self.amp_slider = Slider(self, 360, 640, 310, 1, 40, tag, pg, self.set_amp,
                                 on_release=self.changed)
        self.amp_txt = self.T(660, 310, "", tag, NEON, FONT_B)
        self.T(228, 354, "Interval (ms)", tag, TEXT)
        self.int_slider = Slider(self, 360, 640, 354, 5, 100, tag, pg, self.set_interval,
                                 on_release=self.changed)
        self.int_txt = self.T(660, 354, "", tag, NEON, FONT_B)
        for i, line in enumerate((
                "How it works",
                "Each step moves the mouse by a random offset in [-amplitude, +amplitude]",
                "then moves it back, so the cursor never drifts away.",
                "Arm it with the switch above; it only fires while Sedix is not focused.",
                "Stop everything at any time with the STOP hotkey (Keybinds page).")):
            self.T(228, 452 + i * 20, line, tag, NEON2 if i == 0 else TEXT_DIM,
                   FONT_SEC if i == 0 else FONT_XS)

    def build_keys(self):
        tag, pg = "pg_keys", "keys"
        self.panel((212, 76, 556, 644), tag, 0.6)
        self.panel((568, 76, 904, 644), tag, 2.0)
        self.T(228, 94, "HOTKEYS", tag, NEON2, FONT_SEC)
        self.T(228, 112, "global shortcuts : work while Roblox is focused", tag, TEXT_DIM, FONT_XS)
        for i, (action, label) in enumerate(HK_ACTIONS):
            y = 138 + i * 42
            self.T(232, y + 14, label, tag, TEXT, FONT)
            BindPicker(self, 380, y, tag, pg, lambda a=action: HOTKEYS[a],
                       lambda n, a=action: set_hotkey(a, n))
        NeonButton(self, (228, 520, 548, 552), "RESET HOTKEYS", self.reset_hotkeys, tag, pg)
        self.T(228, 574, "Letters, digits, F1-F20, arrows,", tag, TEXT_DIM, FONT_XS)
        self.T(228, 590, "space, shift, ctrl, alt, enter, tab.", tag, TEXT_DIM, FONT_XS)
        self.T(228, 606, "A key already in use is swapped.", tag, TEXT_DIM, FONT_XS)

        self.T(584, 94, "GAME KEYS", tag, NEON2, FONT_SEC)
        self.T(584, 112, "your Roblox keybinds : combos and builds", tag, TEXT_DIM, FONT_XS)
        self.T(584, 126, "use Z X C V F and slots 1-6 and adapt to them", tag, TEXT_DIM, FONT_XS)
        rows = [(tr("Move {k}", k=k.upper()), GAME_KEYS, k) for k in "zxcvf"] + \
               [(tr("Slot {n}", n=n), SLOT_KEYS, n) for n in sorted(SLOT_KEYS)]
        for i, (label, table, logical) in enumerate(rows):
            y = 150 + i * 38
            self.T(584, y + 14, label, tag, TEXT, FONT)
            BindPicker(self, 692, y, tag, pg, lambda t=table, k=logical: t[k],
                       lambda n, t=table, k=logical: set_game_key(t, k, n))
        NeonButton(self, (584, 584, 888, 616), "RESET GAME KEYS", self.reset_game_keys, tag, pg)

    def build_license(self):
        tag, pg = "pg_license", "license"
        self.panel((212, 76, 904, 300), tag, 0.3)
        self.panel((212, 312, 904, 644), tag, 1.5)
        self.T(228, 94, "LICENSE", tag, NEON2, FONT_SEC)
        self.lic_status = self.T(228, 124, "", tag, NEON, ("Segoe UI", 15, "bold"))
        self.lic_reason = self.T(228, 146, "", tag, TEXT_DIM, FONT_XS)
        self.lic_vals = []
        for i, label in enumerate(("Name", "Tier", "Expires", "Key ID", "Machine ID")):
            y = 172 + i * 24
            self.T(228, y, label, tag, TEXT_DIM, FONT_S)
            self.lic_vals.append(self.T(340, y, "-", tag, TEXT, FONT_B))
        NeonButton(self, (500, 256, 580, 280), "COPY", self.lic_copy_hwid, tag, pg)
        self.T(228, 288, "Send your Machine ID to the seller if your key must be tied to this PC.", tag,
               TEXT_DIM, FONT_XS)

        self.T(228, 330, "ACTIVATE", tag, NEON2, FONT_SEC)
        self.T(228, 348, "Paste your key, or load the key file you received.", tag, TEXT_DIM, FONT_XS)
        self.lic_entry = self.entry((228, 364, 660, 28), tag)
        NeonButton(self, (228, 406, 388, 442), "ACTIVATE", self.lic_activate, tag, pg)
        NeonButton(self, (396, 406, 556, 442), "PASTE KEY", self.lic_paste, tag, pg)
        NeonButton(self, (564, 406, 724, 442), "LOAD KEY FILE", self.lic_file, tag, pg)
        NeonButton(self, (732, 406, 888, 442), "REMOVE KEY", self.lic_remove, tag, pg)
        self.lic_msg_txt = self.T(228, 466, "", tag, NEON, FONT_S)
        for i, line in enumerate(("Keys are signed : they cannot be forged or edited.",
                                  "An expired key locks the app again automatically.",
                                  "Locked : macros, combos, recorder playback and hotkey actions do nothing.")):
            self.T(228, 510 + i * 18, line, tag, TEXT_DIM, FONT_XS)

    def build_tools(self):
        tag, pg = "pg_tools", "tools"
        self.panel((212, 76, 904, 376), tag, 0.5)
        self.panel((212, 388, 904, 644), tag, 1.7)
        self.T(228, 94, "SETTINGS", tag, NEON2, FONT_SEC)
        self.b_top2 = NeonButton(self, (228, 112, 448, 148), "STAY ON TOP : OFF", self.toggle_top, tag, pg)
        NeonButton(self, (460, 112, 680, 148), "SAVE CONFIG  (Ctrl+S)",
                   lambda: save_config(True), tag, pg)
        self.T(228, 170, "Frosted glass", tag, TEXT)
        self.frost_slider = Slider(self, 360, 640, 170, 20, 100, tag, pg, self.set_frost,
                                   on_release=self.rerender_glass)
        self.frost_txt = self.T(660, 170, "", tag, NEON, FONT_B)
        self.T(228, 196, "Start delay", tag, TEXT)
        self.delay_slider = Slider(self, 360, 640, 196, 0, 10, tag, pg, self.set_delay,
                                   on_release=self.changed)
        self.delay_txt = self.T(660, 196, "", tag, NEON, FONT_B)
        self.T(228, 222, "Opacity", tag, TEXT)
        self.opacity_slider = Slider(self, 360, 640, 222, 30, 100, tag, pg, self.set_opacity,
                                     on_release=self.changed)
        self.opacity_txt = self.T(660, 222, "", tag, NEON, FONT_B)
        self.T(228, 252, "Window", tag, TEXT)
        self.b_win = {}
        for i, (mode, label) in enumerate((("normal", "NORMAL"), ("semi", "SEMI-FULL"),
                                           ("full", "FULLSCREEN"))):
            self.b_win[mode] = NeonButton(self, (360 + i * 124, 238, 478 + i * 124, 266), label,
                                          lambda m=mode: self.set_window_mode(m), tag, pg)
        self.T(228, 282, "Theme", tag, TEXT)
        self.b_theme = {}
        for i, (name, label) in enumerate((("neon", "NEON"), ("xmas", "CHRISTMAS"))):
            self.b_theme[name] = NeonButton(self, (360 + i * 124, 268, 478 + i * 124, 296), label,
                                            lambda n=name: self.set_theme(n), tag, pg)
        self.b_snow = NeonButton(self, (608, 268, 726, 296), "SNOW : OFF", self.toggle_snow, tag, pg)
        self.cfg_txt = self.T(228, 324, "", tag, TEXT_DIM, FONT_XS)
        NeonButton(self, (228, 336, 448, 364), "OPEN CONFIG FOLDER",
                   lambda: open_folder(CONFIG_PATH.parent), tag, pg)
        NeonButton(self, (460, 336, 680, 364), "OPEN MACROS FOLDER",
                   lambda: open_folder(MACROS_DIR), tag, pg)
        self.T(228, 406, "JOURNAL", tag, NEON2, FONT_SEC)
        self.journal = TextLines(self, 228, 426, 11, 19, tag)

    # ------------------------------- animations --------------------------------
    def intro(self):
        order = [("side", 0), ("top", 90), (f"pg_{self.page}", 180)]
        for tag, _ in order:
            self.cv.itemconfigure(tag, state="hidden")
        for tag, delay in order:
            self.root.after(delay, lambda t=tag: self.slide_in(t))
        self.root.after(800, self.settle)

    def settle(self):
        self.settled = True

    def slide_in(self, tag):
        self.gen[tag] = self.gen.get(tag, 0) + 1
        g = self.gen[tag]
        self.cv.move(tag, 0, 24)
        self.off[tag] = 24
        self.cv.itemconfigure(tag, state="normal")
        self.slide_step(tag, g, [6, 5, 4, 3, 2, 2, 1, 1])

    def slide_step(self, tag, g, steps):
        if self.gen.get(tag) != g or not steps:
            return
        self.cv.move(tag, 0, -steps[0])
        self.off[tag] -= steps[0]
        self.root.after(22, lambda: self.slide_step(tag, g, steps[1:]))

    def hide(self, tag):
        self.gen[tag] = self.gen.get(tag, 0) + 1
        rest = self.off.get(tag, 0)
        if rest:
            self.cv.move(tag, 0, -rest)
            self.off[tag] = 0
        self.cv.itemconfigure(tag, state="hidden")

    def show_page(self, name):
        if name == self.page:
            return
        if not licensed() and name != "license":
            log("Locked : enter a valid key to use the other pages")
            return
        self.hide(f"pg_{self.page}")
        self.page = name
        self.slide_until = time.time() + 0.3
        self.changed()
        self.slide_in(f"pg_{name}")

    def tick(self):
        self.t += 0.033
        t = self.t
        locked = (not self.settled) or time.time() < self.slide_until
        self.cv.itemconfig(self.logo, fill=PULSE[int(t * 8) % len(PULSE)])
        for p in self.panels:
            p.tick(t, locked)
        self.tick_decor(t)
        for b in self.buttons:
            b.tick()
        for s in self.sliders:
            s.tick(locked)
        self.mlist.tick(locked)
        self.clist.tick(locked)

        if self.page == "recorder" and (REC["on"], len(REC["events"])) != self._rec_key:
            self.update_recorder()
        fade = max(0.0, min(1.0, (t - self.toast_t) / 4.0))
        self.cv.itemconfig(self.toast, fill=mix(NEON, BG, fade))

        if state["running"]:
            self.root.after(33, self.tick)

    def poll(self):
        try:
            while True:
                kind, payload = UI_Q.get_nowait()
                if kind == "log":
                    self.write_log(payload)
                elif kind == "refresh":
                    self.refresh()
                elif kind == "reload":
                    self.reload()
                elif kind == "captured":
                    self.on_captured(payload)
                elif kind == "rec_toggle":
                    self.rec_end() if REC["on"] else self.rec_begin()
                elif kind == "overlay":
                    self.toggle_overlay()
                elif kind == "window":
                    self.cycle_window()
        except queue.Empty:
            pass
        self.license_watch()
        if state["running"]:
            self.root.after(50, self.poll)

    # --------------------------------- affichage -------------------------------
    def write_log(self, msg):
        line = f"[{time.strftime('%H:%M:%S')}] {msg}"
        for part in textwrap.wrap(line, 96) or [line]:
            self.log_buf.append(part)
        self.journal.set(self.log_buf)
        self.cv.itemconfig(self.toast, text=msg[:110])
        self.toast_t = self.t

    def refresh(self):
        cv = self.cv
        n_armed = sum(1 for m in MACROS if m["armed"]) + (1 if JITTER["armed"] else 0)
        cv.itemconfig(self.armed_txt, text=tr("● LOCKED") if not licensed() else tr("● {n} ARMED", n=n_armed))
        cv.itemconfig(self.title, text="◆  " + tr(PAGE_TITLE[self.page]))
        for b in (self.b_top, self.b_top2):
            b.active = SETTINGS["topmost"]
        self.b_top.set_text(tr("Stay on Top: {state}", state=onoff(SETTINGS["topmost"])))
        self.b_top2.set_text(tr("STAY ON TOP : {state}", state=onoff(SETTINGS["topmost"])))
        self.b_frost.set_text(tr("Frosted: {n}%", n=SETTINGS["frosted"]))
        self.b_lang.set_text(f"{SETTINGS['lang'].upper()} ▾")
        for b in self.menu_buttons:
            b.active = b.code == SETTINGS["lang"]
        for p, b in self.nav.items():
            b.active = p == self.page

        # --- Macros
        self.mlist.query = self.query
        self.mlist.rebuild_view()
        if self.cur not in MACROS:
            self.cur = MACROS[0] if MACROS else None
        self.mlist.refresh()
        m = self.cur
        if m:
            if self.name_entry.get() != m["name"]:
                self.name_entry.delete(0, "end")
                self.name_entry.insert(0, m["name"])
            cv.itemconfig(self.summary, text=f"{macro_summary(m)}   ~ {m['pps']} pps")
            self.b_mode.set_text(tr("Toggle" if m["mode"] == "toggle" else "Hold") + " ▾")
            self.hold_step.refresh()
            self.pps_slider.set(m["pps"])
            cv.itemconfig(self.pps_txt, text=tr("{n} presses/sec", n=m["pps"]))
            for c in self.chips:
                c.active = c.value == m["pps"]
        self.trig_picker.refresh()
        self.out_picker.refresh()

        # --- Combos
        self.clist.refresh()
        self.b_loop.active = state["loop"]
        self.b_loop.set_text(tr("LOOP : {state}  ({key})", state=onoff(state["loop"]), key=hk_label("loop")))
        self.b_reload_c.set_text(tr("RELOAD  ({key})", key=hk_label("reload")))
        self.b_run_c.set_text(tr("RUN  ▶  ({key})", key=hk_label("combo")))
        self.b_stop_c.set_text(tr("STOP  ■  ({key})", key=hk_label("stop")))
        cv.itemconfig(self.hint_next, text=tr("{key} : next combo", key=hk_label("next")))
        for b in self.binders:
            b.refresh()
        self.b_m1.active = state["m1"]
        self.b_m1.set_text(f"SPAM M1 : {onoff(state['m1'])}  ({hk_label('m1')})")

        # --- Mouse Jitter
        self.b_jit.active = JITTER["armed"]
        self.b_jit.set_text(tr("JITTER : {state}", state=onoff(JITTER["armed"])))
        self.jit_picker.refresh()
        self.b_jmode.set_text(tr("Toggle" if JITTER["mode"] == "toggle" else "Hold") + " ▾")
        self.amp_slider.set(JITTER["amp"])
        cv.itemconfig(self.amp_txt, text=f"{JITTER['amp']} px")
        self.int_slider.set(JITTER["interval"])
        cv.itemconfig(self.int_txt, text=f"{JITTER['interval']} ms")

        # --- Tools
        self.frost_slider.set(SETTINGS["frosted"])
        cv.itemconfig(self.frost_txt, text=f"{SETTINGS['frosted']} %")

        self.update_recorder(force=True)
        cv.itemconfig(self.cfg_txt, text=shorten(tr("Config : {path}", path=str(CONFIG_PATH))))
        self.delay_slider.set(SETTINGS["start_delay"])
        n = SETTINGS["start_delay"]
        cv.itemconfig(self.delay_txt, text=tr("none") if n == 0 else f"{n} s")
        cv.itemconfig(self.hint_delay, text=tr("Buttons act immediately (keys go to the active window).")
                      if n == 0 else tr("Buttons start after {n} s : switch to Roblox.", n=n))
        self.opacity_slider.set(SETTINGS["opacity"])
        cv.itemconfig(self.opacity_txt, text=f"{SETTINGS['opacity']} %")
        for mode, b in self.b_win.items():
            b.active = SETTINGS["window"] == mode
        for name, b in self.b_theme.items():
            b.active = SETTINGS["theme"] == name
        self.b_snow.active = SETTINGS["snow"]
        self.b_snow.set_text(tr("SNOW : {state}", state=onoff(SETTINGS["snow"])))
        self.refresh_license()
        self.sync_ui_state()

    def update_recorder(self, force=False):
        n = len(REC["events"])
        self._rec_key = (REC["on"], n)
        self.b_rec.active = REC["on"]
        self.b_rec.set_text(f"{tr('■ STOP REC') if REC['on'] else tr('● RECORD')}  ({hk_label('record')})")
        status = "● REC" if REC["on"] else tr("Idle")
        self.cv.itemconfig(self.rec_status, text=tr("{status}  ·  {n} events", status=status, n=n))
        lines = [f"{t:7.3f}s  {'↓' if pr else '↑'}  "
                 f"{(tr('Mouse') + ' ' + tr(MOUSE_LABEL.get(nm, nm))) if k == 'mouse' else (tr('Key') + ' ' + nm.upper())}"
                 for t, k, nm, pr in REC["events"][-19:]]
        self.rec_lines.set(lines)

    # ----------------------------------- souris --------------------------------
    def on_motion(self, e):
        over = False
        for b in self.buttons:
            b.hovering = b.contains(e.x, e.y) and (not self.lang_open or b.page == "langmenu")
            over = over or b.hovering
        for lst in (self.mlist, self.clist):
            lst.hover = lst.row_at(e.x, e.y)
            over = over or lst.hover is not None
        over = over or any(s.hit(e.x, e.y) for s in self.sliders)
        self.cv.configure(cursor="hand2" if over else "")

    def on_leave(self, _e):
        for b in self.buttons:
            b.hovering = False
        self.mlist.hover = self.clist.hover = None

    def on_click(self, e):
        self.cv.focus_set()
        if self.lang_open:                      # menu ouvert : il prend le clic (sinon il se referme)
            for b in self.menu_buttons:
                if b.contains(e.x, e.y):
                    b.flash = 1.0
                    b.cmd()
                    return
            self.close_lang_menu()
            return
        for b in self.buttons:
            if b.contains(e.x, e.y):
                b.flash = 1.0
                b.cmd()
                return
        for s in self.sliders:
            if s.hit(e.x, e.y):
                self.drag = s
                s.drag_to(e.x)
                return
        i = self.mlist.row_at(e.x, e.y)
        if i is not None:
            if self.mlist.pill_hit(e.x):
                m = self.mlist.view[i]
                m["armed"] = not m["armed"]
                if not m["armed"]:
                    stop_runner(m)
                self.changed()
            else:
                self.mlist.select(i)
                self.changed()
            return
        i = self.clist.row_at(e.x, e.y)
        if i is not None:
            self.clist.select(i)
            self.changed()

    def on_drag(self, e):
        if self.drag:
            self.drag.drag_to(e.x)

    def on_release(self, _e):
        if self.drag:
            s, self.drag = self.drag, None
            if s.on_release:
                s.on_release()

    def on_wheel(self, d):
        lst = {"macros": self.mlist, "combos": self.clist}.get(self.page)
        if lst:
            lst.wheel(d)

    # ------------------------------ capture / config ----------------------------
    def changed(self):
        """Une valeur a changé : rafraîchir et planifier la sauvegarde."""
        self.refresh()
        if not self._save_pending:
            self._save_pending = True
            self.root.after(800, self._do_save)

    def _do_save(self):
        self._save_pending = False
        save_config()

    def start_capture(self, picker):
        if self.capture_picker:
            self.capture_picker.capturing = False
        self.capture_picker = picker
        picker.capturing = True
        log("Press a key or a mouse button... (Esc to cancel)")
        self.root.after(250, self.arm_capture)
        self.refresh()

    def arm_capture(self):
        if self.capture_picker:
            CAPTURE["active"] = True

    def on_captured(self, token):
        p, self.capture_picker = self.capture_picker, None
        CAPTURE["active"] = False
        if p:
            p.capturing = False
            if token:
                p.apply(token)
                return
        self.refresh()

    # ------------------------------- page Macros --------------------------------
    def on_search(self):
        self.query = self.search.get()
        self.refresh()

    def on_rename(self):
        if self.cur:
            name = self.name_entry.get()[:40]
            if name.strip():
                self.cur["name"] = name
                self.changed()

    def new_macro_clicked(self):
        m = new_macro(len(MACROS) + 1)
        MACROS.append(m)
        self.cur = m
        self.query = ""
        self.search.delete(0, "end")
        self.changed()

    def duplicate_macro(self):
        if self.cur:
            m = sanitize_macro(plain(self.cur))
            m["name"] = (m["name"] + " copy")[:40]
            m["armed"] = False
            MACROS.insert(MACROS.index(self.cur) + 1, m)
            self.cur = m
            self.changed()

    def delete_macro(self):
        if not self.cur:
            return
        i = MACROS.index(self.cur)
        stop_runner(self.cur)
        MACROS.remove(self.cur)
        if not MACROS:
            MACROS.append(new_macro(1))
        self.cur = MACROS[min(i, len(MACROS) - 1)]
        self.changed()

    def start_all(self):
        for m in MACROS:
            m["armed"] = True
        log("{n} macro(s) armed", n=len(MACROS))
        self.changed()

    def stop_all_macros(self):
        for m in MACROS:
            m["armed"] = False
            stop_runner(m)
        log("All macros are disarmed")
        self.changed()

    def start_current(self):
        if self.cur:
            m = self.cur
            self.delayed(lambda: runner_of(m).start())

    def stop_current(self):
        if self.cur:
            stop_runner(self.cur)

    def cycle_mode(self):
        if self.cur:
            stop_runner(self.cur)                 # on ne laisse pas tourner une macro dont le mode change
            self.cur["mode"] = "toggle" if self.cur["mode"] == "hold" else "hold"
            self.changed()

    def set_min_hold(self, v):
        if self.cur:
            self.cur["min_hold"] = int(v)
            self.changed()

    def set_pps(self, v):
        if self.cur:
            self.cur["pps"] = int(max(1, min(100, v)))
            self.changed()

    def set_pps_drag(self, v):
        if self.cur:
            self.cur["pps"] = int(v)
            self.cv.itemconfig(self.pps_txt, text=tr("{n} presses/sec", n=int(v)))
            self.cv.itemconfig(self.summary, text=f"{macro_summary(self.cur)}   ~ {int(v)} pps")

    # ------------------------------- page Recorder ------------------------------
    def click_rec(self):
        if REC["on"]:
            self.rec_end(trim=True)
        else:
            self.delayed(lambda: self.rec_begin(mute=0.4))

    def rec_begin(self, mute=0.0):
        stop_all_runners()                       # rien ne doit tourner pendant qu'on enregistre
        REC.update(on=True, t0=time.perf_counter(), events=[], mute=time.perf_counter() + mute)
        log("Recording... ({key} to stop)", key=hk_label("record"))
        self.refresh()

    def rec_end(self, trim=False):
        if not REC["on"]:
            return
        REC["on"] = False
        if trim and REC["events"]:
            end = time.perf_counter() - REC["t0"]
            REC["events"] = [e for e in REC["events"]
                             if not (e[1] == "mouse" and e[2] == "left" and end - e[0] < 0.6)]
        log("Recording finished : {n} event(s)", n=len(REC["events"]))
        self.refresh()

    def rec_clear(self):
        REC["events"] = []
        self.refresh()

    def rec_play(self):
        steps, _ = events_to_steps(REC["events"])
        if not steps:
            log("Nothing to replay : record something first")
            return
        self.delayed(lambda: threading.Thread(target=run_steps, args=(steps,), daemon=True).start())

    def rec_save(self):
        steps, skipped = events_to_steps(REC["events"])
        if not steps:
            log("Nothing to save : record something first")
            return
        name = re.sub(r"[^A-Za-z0-9 _-]", "", self.rec_name.get()).strip()[:40] or "recorded"
        try:
            MACROS_DIR.mkdir(exist_ok=True)
            data = {"name": name, "steps": [list(s) for s in steps]}
            (MACROS_DIR / f"{name}.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
        except OSError as e:
            log("Cannot save : {err}", err=e)
            return
        msg = tr("Combo « {name} » saved ({n} steps)", name=name, n=len(steps))
        if skipped:
            msg += tr(", {n} non-left click(s) ignored", n=skipped)
        log(msg)
        self.reload()

    # ------------------------------- page Combos --------------------------------
    def do_import(self):
        paths = filedialog.askopenfilenames(
            title="Importer des macros",
            filetypes=[("Macros", "*.json *.txt *.tgm *.ahk"), ("Tous les fichiers", "*.*")])
        added = 0
        for p in paths:
            src = Path(p)
            try:
                MACROS_DIR.mkdir(parents=True, exist_ok=True)
                dst = MACROS_DIR / src.name
                if dst.exists() and src.resolve() == dst.resolve():
                    added += 1
                    continue
                k = 2
                while dst.exists():
                    dst = MACROS_DIR / f"{src.stem} ({k}){src.suffix}"
                    k += 1
                shutil.copy2(src, dst)
                added += 1
            except OSError as e:
                log("Import failed ({name}) : {err}", name=src.name, err=e)
        if added:
            log("{n} file(s) copied to {path}", n=added, path=MACROS_DIR)
            self.reload()

    def reload(self):
        if state["busy"]:
            log("Combo running : cannot reload right now")
            return
        rebuild_combos()
        self.refresh()

    def delayed(self, fn):
        sec = int(SETTINGS.get("start_delay", 0))
        if sec <= 0:
            fn()                                  # aucune attente : l'action part immédiatement
            return
        log("Starting in {n} s... switch to Roblox", n=sec)
        self.root.after(sec * 1000, fn)

    def click_run(self):
        self.delayed(lambda: threading.Thread(target=combo_once, daemon=True).start())

    def click_loop(self):
        toggle_loop() if state["loop"] else self.delayed(toggle_loop)

    def click_m1(self):
        toggle_m1() if state["m1"] else self.delayed(toggle_m1)

    # ------------------------------ page Mouse Jitter ---------------------------
    def toggle_jitter(self):
        JITTER["armed"] = not JITTER["armed"]
        if not JITTER["armed"]:
            stop_runner(JITTER)
        self.changed()

    def cycle_jmode(self):
        stop_runner(JITTER)
        JITTER["mode"] = "toggle" if JITTER["mode"] == "hold" else "hold"
        self.changed()

    def set_amp(self, v):
        JITTER["amp"] = int(v)
        self.cv.itemconfig(self.amp_txt, text=f"{int(v)} px")

    def set_interval(self, v):
        JITTER["interval"] = int(v)
        self.cv.itemconfig(self.int_txt, text=f"{int(v)} ms")

    # --------------------------------- Tools -------------------------------------
    # ------------------------------- page License --------------------------------
    def refresh_license(self):
        cv = self.cv
        info = LICENSE["info"] if LICENSE["valid"] else None
        if not LICENSE["enabled"]:
            status, colour, sub = tr("● LICENSE SYSTEM OFF"), TEXT_DIM, "MACRO  ·  v1.0"
            reason = tr("No public key found in assets/ : the app runs unlocked (see LISEZMOI-licences.md).")
        elif LICENSE["valid"]:
            tier = info["tier"].upper()
            status, colour = tr("● LICENSED · {tier}", tier=tier), NEON
            sub, reason = tr("LICENSED  ·  {tier}", tier=tier), ""
        else:
            status, colour, sub = tr("● LOCKED"), ERR, tr("LOCKED")
            reason = tr("Reason : {reason}", reason=rtext(LICENSE["reason"]))
        cv.itemconfig(self.lic_status, text=status, fill=colour)
        cv.itemconfig(self.lic_reason, text=reason)
        cv.itemconfig(self.logo_sub, text=sub)
        vals = ["-", "-", "-", "-"]
        if info:
            exp = info["expires"]
            vals = [info["name"] or "-", info["tier"].upper(),
                    tr("{date}  ({n} days left)", date=exp.isoformat(), n=(exp - date.today()).days) if exp
                    else tr("Lifetime"),
                    info["key_id"].upper() + ("  ·  " + tr("bound to this PC") if info["hwid"] else "")]
        vals.append(lic.format_hwid(LICENSE["hwid"]) if LICENSE["hwid"] else "-")
        for tid, v in zip(self.lic_vals, vals):
            cv.itemconfig(tid, text=v)

    def set_lic_msg(self, text, bad=False):
        self.cv.itemconfig(self.lic_msg_txt, text=tr(text), fill=ERR if bad else NEON)

    def license_watch(self):
        """Revérifie l'expiration chaque minute : une clé qui expire verrouille l'appli en direct."""
        now = time.time()
        if now - self._lic_t < 60:
            return
        self._lic_t = now
        if LICENSE["enabled"] and LICENSE["valid"]:
            check_stored_license()
            if not LICENSE["valid"]:
                stop_all()
                log("License invalid : {reason}", reason=rtext(LICENSE["reason"]))
                self.show_page("license")
                self.refresh()

    def lic_activate(self, text=None):
        text = self.lic_entry.get() if text is None else text
        if not LICENSE["enabled"]:
            self.set_lic_msg("License system is off : nothing to activate.", bad=True)
            return
        if not re.sub(r"\s+", "", str(text)):
            self.set_lic_msg("Paste a key first.", bad=True)
            return
        ok, msg, _ = check_license_text(text)
        if not ok:
            self.set_lic_msg(tr("Key refused : {reason}", reason=rtext(msg)), bad=True)
            log("Key refused : {reason}", reason=rtext(msg))
            return
        try:
            save_license(text)
        except OSError as e:
            self.set_lic_msg(tr("Cannot save the key : {err}", err=e), bad=True)
            return
        check_stored_license()
        self.lic_entry.delete(0, "end")
        self.set_lic_msg("Key accepted. Welcome !")
        log("License activated")
        self.refresh()

    def lic_paste(self):
        try:
            text = self.root.clipboard_get()
        except tk.TclError:
            self.set_lic_msg("The clipboard is empty.", bad=True)
            return
        self.lic_entry.delete(0, "end")
        self.lic_entry.insert(0, text.strip()[:600])
        self.lic_activate(text)

    def lic_file(self):
        path = filedialog.askopenfilename(
            title="Load a key file",
            filetypes=[("Key files", "*.key *.txt *.sedixkey"), ("All files", "*.*")])
        if not path:
            return
        try:
            if Path(path).stat().st_size > 4096:
                raise OSError("file too big")
            self.lic_activate(Path(path).read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError) as e:
            self.set_lic_msg(tr("Cannot read this file : {err}", err=e), bad=True)

    def lic_remove(self):
        remove_license()
        check_stored_license()
        if LICENSE["enabled"]:
            stop_all()
            self.set_lic_msg("Key removed.")
            log("License removed")
            self.show_page("license")
        self.refresh()

    def lic_copy_hwid(self):
        self.root.clipboard_clear()
        self.root.clipboard_append(lic.format_hwid(LICENSE["hwid"]))
        self.set_lic_msg("Machine ID copied to the clipboard.")

    def reset_hotkeys(self):
        HOTKEYS.clear()
        HOTKEYS.update(DEFAULT_HOTKEYS)
        rebuild_hotkeys()
        log("Hotkeys reset to defaults")
        self.changed()

    def reset_game_keys(self):
        for table in (GAME_KEYS, SLOT_KEYS):
            for k in table:
                table[k] = k
        log("Game keys reset to defaults")
        self.changed()

    def toggle_top(self):
        SETTINGS["topmost"] = not SETTINGS["topmost"]
        self.root.attributes("-topmost", SETTINGS["topmost"])
        self.changed()

    def set_delay(self, v):
        SETTINGS["start_delay"] = int(v)
        self.cv.itemconfig(self.delay_txt, text=tr("none") if int(v) == 0 else f"{int(v)} s")

    def set_frost(self, v):
        SETTINGS["frosted"] = int(v)
        self.cv.itemconfig(self.frost_txt, text=f"{int(v)} %")

    def cycle_frost(self):
        cur = SETTINGS["frosted"]
        later = [v for v in FROST_STEPS if v < cur]
        SETTINGS["frosted"] = later[0] if later else FROST_STEPS[0]
        self.rerender_glass()

    def rerender_glass(self):
        for p in self.panels:
            p.set_alpha()
        self.changed()

    def close(self):
        state.update(running=False, loop=False, m1=False, abort=True)
        CAPTURE["active"] = False
        stop_all_runners()
        self.sync_ui_state()
        save_config()
        self.root.destroy()


def main():
    global kb, ms, MACROS_DIR
    kb = keyboard.Controller()
    ms = mouse.Controller()

    extra_paths.extend(Path(a) for a in sys.argv[1:])
    if not writable_dir(MACROS_DIR):                    # ex. exe dans un dossier protégé
        MACROS_DIR = CONFIG_DIR / "macros"
    seed_user_files()
    MACROS_DIR.mkdir(parents=True, exist_ok=True)
    load_config()
    init_license()

    root = tk.Tk()
    rebuild_combos()
    if UI_STATE["combo"] in combo_names:
        state["index"] = combo_names.index(UI_STATE["combo"])
    SedixApp(root)
    log("{app} ready", app=APP_NAME)

    threading.Thread(target=loop_worker, daemon=True).start()
    threading.Thread(target=m1_worker, daemon=True).start()
    kopts, mopts = {}, {}
    if os.name == "nt":          # Windows : on sait distinguer tes vrais appuis de ceux envoyés par la macro
        kopts["win32_event_filter"] = win_key_filter
        mopts["win32_event_filter"] = win_mouse_filter
    kl = keyboard.Listener(on_press=on_press, on_release=on_release, **kopts)
    ml = mouse.Listener(on_click=on_click, **mopts)
    kl.start()
    ml.start()

    root.mainloop()
    state["running"] = False
    kl.stop()
    ml.stop()


if __name__ == "__main__":
    main()
