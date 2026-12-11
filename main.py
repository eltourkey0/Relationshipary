import math
import os
import random
import shutil
import threading
import time
from datetime import datetime

import kivy

from kivy.animation import Animation
from kivy.app import App
from kivy.clock import Clock
from kivy.core.clipboard import Clipboard
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, InstructionGroup, Line, Rectangle, RoundedRectangle, Triangle
from kivy.graphics.texture import Texture
from kivy.properties import NumericProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen, ScreenManager
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.image import Image as KivyImage
from kivy.uix.widget import Widget

BG = (0.05, 0.03, 0.09, 1)
PINK = (1, 0.45, 0.65, 1)
LIGHT = (1, 0.88, 0.92, 1)
MUTED = (0.62, 0.54, 0.68, 1)
CARD = (0.16, 0.10, 0.22, 1)
CARD2 = (0.21, 0.13, 0.28, 1)
ACCENT = (0.90, 0.25, 0.45, 1)
DANGER = (0.55, 0.13, 0.22, 1)
DEEP = (0.11, 0.07, 0.15, 1)


THEMES = {
    "pink": {
        "PINK": (1, 0.45, 0.65, 1), "ACCENT": (0.90, 0.25, 0.45, 1),
        "LIGHT": (1, 0.88, 0.92, 1), "MUTED": (0.62, 0.54, 0.68, 1),
        "CARD": (0.16, 0.10, 0.22, 1), "CARD2": (0.21, 0.13, 0.28, 1),
        "DEEP": (0.11, 0.07, 0.15, 1), "BORDER": (1, 0.45, 0.65, 0.16),
        "GRAD": ((0.05, 0.02, 0.08), (0.12, 0.05, 0.19), (0.24, 0.09, 0.26)),
    },
    "purple": {
        "PINK": (0.72, 0.55, 1, 1), "ACCENT": (0.55, 0.35, 0.95, 1),
        "LIGHT": (0.94, 0.90, 1, 1), "MUTED": (0.62, 0.56, 0.78, 1),
        "CARD": (0.15, 0.11, 0.26, 1), "CARD2": (0.20, 0.15, 0.34, 1),
        "DEEP": (0.10, 0.08, 0.18, 1), "BORDER": (0.72, 0.55, 1, 0.18),
        "GRAD": ((0.04, 0.03, 0.10), (0.10, 0.07, 0.22), (0.20, 0.12, 0.36)),
    },
    "paper": {
        "PINK": (0.70, 0.24, 0.42, 1), "ACCENT": (0.93, 0.63, 0.72, 1),
        "LIGHT": (0.22, 0.13, 0.17, 1), "MUTED": (0.52, 0.42, 0.46, 1),
        "CARD": (1.0, 0.985, 0.97, 1), "CARD2": (0.97, 0.94, 0.91, 1),
        "DEEP": (0.95, 0.91, 0.89, 1), "BORDER": (0.80, 0.66, 0.66, 0.45),
        "GRAD": ((0.99, 0.965, 0.945), (0.985, 0.94, 0.92), (0.96, 0.90, 0.89)),
    },
    "gold": {
        "PINK": (1, 0.80, 0.42, 1), "ACCENT": (0.92, 0.60, 0.18, 1),
        "LIGHT": (1, 0.96, 0.88, 1), "MUTED": (0.72, 0.64, 0.52, 1),
        "CARD": (0.17, 0.13, 0.09, 1), "CARD2": (0.23, 0.18, 0.11, 1),
        "DEEP": (0.11, 0.09, 0.06, 1), "BORDER": (1, 0.80, 0.42, 0.18),
        "GRAD": ((0.05, 0.04, 0.03), (0.12, 0.09, 0.05), (0.24, 0.17, 0.06)),
    },
}
CURRENT_THEME = "pink"
_backdrop = {"rect": None}


def apply_theme(name):
    global CURRENT_THEME
    if name not in THEMES:
        name = "pink"
    CURRENT_THEME = name
    for k, v in THEMES[name].items():
        if k != "GRAD":
            globals()[k] = v
    backdrop()


Window.clearcolor = BG
Window.softinput_mode = "below_target"

START = datetime(2026, 11, 21)
DEFAULT_CODE = "2111"

BOLD_FONT = os.path.join(os.path.dirname(kivy.__file__), "data", "fonts", "Roboto-Bold.ttf")

def migrate_timeline_once():
    """Old timeline entries become memories, so nothing he wrote is lost."""
    try:
        flag = os.path.join(DIR, "jody_timeline_moved.txt")
        if os.path.exists(flag):
            return
        lines = load_lines(F_TIME)
        if lines:
            for line in lines:
                if "|" in line:
                    stamp, text = line.split("|", 1)
                    append_line(F_MEM, stamp.strip() + ": " + text.strip())
            save_lines(F_TIME, [])
        with open(flag, "w") as f:
            f.write("1")
    except Exception:
        pass


def pick_dir():
    for env in ("ANDROID_PRIVATE", "ANDROID_APP_PATH"):
        d = os.environ.get(env, "")
        if d and os.path.isdir(d):
            try:
                probe = os.path.join(d, ".app_probe")
                with open(probe, "w") as f:
                    f.write("x")
                os.remove(probe)
                return d
            except Exception:
                continue
    cands = ["/sdcard", "/storage/emulated/0"]
    try:
        cands.append(os.path.dirname(os.path.abspath(__file__)))
    except Exception:
        pass
    for d in cands:
        try:
            probe = os.path.join(d, ".jody_probe")
            with open(probe, "w") as f:
                f.write("x")
            os.remove(probe)
            return d
        except Exception:
            continue
    return "."


DIR = pick_dir()
F_MEM = DIR + "/jody_memories.txt"
PHOTO_DIR = DIR + "/jody_photos"
PHOTO_TAG = "PHOTO\t"


def photo_dir():
    try:
        if not os.path.isdir(PHOTO_DIR):
            os.makedirs(PHOTO_DIR)
    except Exception:
        pass
    return PHOTO_DIR


def photo_path(name):
    return os.path.join(PHOTO_DIR, name)


def photo_thumb(name):
    small = os.path.join(PHOTO_DIR, "t" + name)
    if os.path.exists(small):
        return small
    return photo_path(name)


def save_photo(src):
    """Copy a picture in, shrunk so the phone stays light. Returns the stored name."""
    if not src or not os.path.exists(src):
        return None
    photo_dir()
    stamp = str(int(time.time() * 1000))
    try:
        from PIL import Image as PILImage
        im = PILImage.open(src)
        im = im.convert("RGB")
        im.thumbnail((1200, 1200))
        name = "p" + stamp + ".jpg"
        im.save(photo_path(name), "JPEG", quality=85)
        big = im.copy()
        big.thumbnail((300, 300))
        big.save(os.path.join(PHOTO_DIR, "t" + name), "JPEG", quality=80)
        return name
    except Exception:
        ext = os.path.splitext(src)[1].lower()
        if ext not in (".jpg", ".jpeg", ".png", ".webp", ".bmp"):
            ext = ".jpg"
        name = "p" + stamp + ext
        try:
            shutil.copyfile(src, photo_path(name))
            return name
        except Exception:
            return None


THUMB_DIR = DIR + "/jody_thumbs"


def photo_roots():
    """Every place Android might keep this phone's storage."""
    roots = []
    env = os.environ.get("EXTERNAL_STORAGE") or os.environ.get("ANDROID_STORAGE")
    if env:
        roots.append(env)
    roots += ["/sdcard", "/storage/emulated/0", "/storage/self/primary"]
    try:
        for name in os.listdir("/storage"):
            if name in ("emulated", "self"):
                continue
            roots.append(os.path.join("/storage", name))
    except Exception:
        pass
    out, seen = [], set()
    for r in roots:
        if r in seen:
            continue
        seen.add(r)
        try:
            if os.path.isdir(r) and os.access(r, os.R_OK):
                out.append(r)
        except Exception:
            pass
    return out


PHOTO_SUBS = ["DCIM/Camera", "DCIM/Screenshots", "DCIM",
              "Pictures", "Pictures/Screenshots", "Pictures/Instagram",
              "Download", "Downloads", "Telegram",
              "Android/media/com.whatsapp/WhatsApp/Media/WhatsApp Images",
              "Android/media/com.whatsapp/WhatsApp/Media/WhatsApp Images/Sent",
              "WhatsApp/Media/WhatsApp Images",
              "Android/media/com.whatsapp/WhatsApp/Media/WhatsApp Animated Gifs"]

PHOTO_EXTS = (".jpg", ".jpeg", ".png", ".webp", ".bmp")


def photo_dirs():
    seen, out = set(), []
    for r in photo_roots():
        for sub in PHOTO_SUBS:
            d = os.path.join(r, sub)
            if d in seen:
                continue
            seen.add(d)
            try:
                if os.path.isdir(d):
                    out.append(d)
            except Exception:
                pass
    return out


def _grab(dirpath, out, depth=1, deadline=None, budget=None):
    """Collect picture paths under one folder, never running past the deadline."""
    try:
        for root, dirs, files in os.walk(dirpath):
            if deadline is not None and time.time() > deadline:
                return True
            if budget is not None and budget[0] <= 0:
                return True
            level = root[len(dirpath):].count(os.sep)
            if level >= depth:
                dirs[:] = []
            dirs[:] = [d for d in dirs
                       if d not in ("Android/data", ".thumbnails", "cache", ".cache",
                                    "LOST.DIR", "log", "logs", "obb")]
            for f in files:
                if budget is not None:
                    budget[0] -= 1
                    if budget[0] <= 0:
                        return True
                if f.lower().endswith(PHOTO_EXTS) and not f.startswith("."):
                    full = os.path.join(root, f)
                    try:
                        out.append((os.path.getmtime(full), full))
                    except Exception:
                        pass
    except Exception:
        pass
    return False


SCAN_CACHE = DIR + "/jody_photo_scan.txt"


def scan_photos(limit=48, seconds=6.0, progress=None):
    """Newest pictures first, time boxed so the screen never feels stuck."""
    started = time.time()
    deadline = started + seconds
    found = []
    dirs = photo_dirs()
    for i, d in enumerate(dirs):
        if progress:
            try:
                progress(i + 1, len(dirs), len(found))
            except Exception:
                pass
        if time.time() > deadline:
            break
        _grab(d, found, depth=1, deadline=deadline, budget=[6000])
    if len(found) < 3:
        for r in photo_roots():
            if time.time() > deadline:
                break
            _grab(r, found, depth=4, deadline=deadline, budget=[8000])
    found.sort(reverse=True)
    out, seen = [], set()
    for stamp, path in found:
        if path in seen:
            continue
        seen.add(path)
        out.append(path)
        if len(out) >= limit:
            break
    try:
        save_lines(SCAN_CACHE, out)
    except Exception:
        pass
    return out


def cached_photos():
    try:
        return load_lines(SCAN_CACHE)
    except Exception:
        return []


def ask_photo_permission():
    """Ask android for storage access when the runtime allows it."""
    try:
        from android.permissions import request_permissions, Permission
        perms = []
        for name in ("READ_MEDIA_IMAGES", "READ_EXTERNAL_STORAGE"):
            if hasattr(Permission, name):
                perms.append(getattr(Permission, name))
        if perms:
            request_permissions(perms)
    except Exception:
        pass


def photo_report():
    """Where the app looked and what it found there, for when the grid is empty."""
    lines = ["if every line is 0, pydroid 3 has no permission to read files:",
             "android settings - apps - pydroid 3 - permissions - files and media - allow",
             ""]
    roots = photo_roots()
    if not roots:
        return ("no storage folder can be read at all.\n\n"
                "open android settings, apps, pydroid 3, permissions, and allow files "
                "and media, then open this screen again")
    for d in photo_dirs():
        try:
            n = len([f for f in os.listdir(d) if f.lower().endswith(PHOTO_EXTS)])
            lines.append(str(n) + "  " + d)
        except Exception as e:
            lines.append("x  " + d)
    if not lines:
        lines.append("none of the usual picture folders exist on this phone")
    return "\n".join(lines)


def thumb_for(path):
    """A small copy of a phone picture; falls back to the original file."""
    import hashlib
    try:
        if not os.path.isdir(THUMB_DIR):
            os.makedirs(THUMB_DIR)
        key = hashlib.md5(path.encode("utf-8", "ignore")).hexdigest()
        out = os.path.join(THUMB_DIR, key + ".jpg")
        if os.path.exists(out) and os.path.getsize(out) > 0:
            return out
        from PIL import Image as PILImage
        im = PILImage.open(path)
        im = im.convert("RGB")
        im.thumbnail((150, 150))
        im.save(out, "JPEG", quality=65)
        return out
    except Exception:
        return path if os.path.exists(path) else None


def mem_text(line):
    if line.startswith(PHOTO_TAG):
        parts = line.split("\t")
        cap = parts[2] if len(parts) > 2 else ""
        return cap if cap else "a photo memory"
    return line


def pick_photo_dir():
    for d in ("/storage/emulated/0/DCIM/Camera", "/storage/emulated/0/DCIM",
              "/storage/emulated/0/Pictures", "/storage/emulated/0", DIR):
        try:
            if os.path.isdir(d):
                return d
        except Exception:
            continue
    return "."

F_LET = DIR + "/jody_letters.txt"
F_REA = DIR + "/jody_reasons.txt"
F_QUIZ = DIR + "/jody_quiz.txt"
F_MOOD = DIR + "/jody_mood.txt"
F_SET = DIR + "/app_settings.txt"
try:
    _old_set = DIR + "/jody_settings.txt"
    if os.path.exists(_old_set) and not os.path.exists(F_SET):
        os.rename(_old_set, F_SET)
except Exception:
    pass
F_WISH = DIR + "/jody_wish.txt"
F_TIME = DIR + "/jody_timeline.txt"
F_CAP = DIR + "/jody_capsules.txt"
F_DIARY = DIR + "/jody_diary.txt"
F_WORDS = DIR + "/jody_words.txt"
F_DRAW = DIR + "/jody_drawings.txt"
F_MISS = DIR + "/jody_missyou.txt"
F_SLIDE = DIR + "/jody_slideshow.txt"
MUSIC_DIR = DIR + "/jody_music"
SOUND_DIR = DIR + "/jody_sounds"
SOUNDS = {}
SOUND_ON = {"on": True}


def make_tone(name, freqs, ms=110, volume=0.35):
    """Write a tiny wav by hand so the app needs no sound files shipped."""
    import wave
    try:
        if not os.path.isdir(SOUND_DIR):
            os.makedirs(SOUND_DIR)
        path = os.path.join(SOUND_DIR, name + ".wav")
        if os.path.exists(path):
            return path
        rate = 22050
        frames = int(rate * ms / 1000.0)
        data = bytearray()
        per = max(1, frames // len(freqs))
        for f in freqs:
            for n in range(per):
                t = float(n) / rate
                env = 1.0 - (float(n) / per)
                val = int(127 * volume * env * math.sin(2 * math.pi * f * t))
                data.append(max(0, min(255, 128 + val)))
        w = wave.open(path, "wb")
        w.setnchannels(1)
        w.setsampwidth(1)
        w.setframerate(rate)
        w.writeframes(bytes(data))
        w.close()
        return path
    except Exception:
        return None


def load_sounds():
    try:
        from kivy.core.audio import SoundLoader
    except Exception:
        return
    for name, freqs in (("tap", (880, 1180)),
                        ("save", (660, 990, 1320)),
                        ("heart", (520, 780, 1040)),
                        ("tick", (1250, 1560)),
                        ("correct", (740, 990, 1320)),
                        ("wrong", (330, 240)),
                        ("milestone", (523, 659, 784, 1046))):
        try:
            path = make_tone(name, freqs)
            if path:
                snd = SoundLoader.load(path)
                if snd:
                    SOUNDS[name] = snd
        except Exception:
            pass


def play_sound(name):
    if not SOUND_ON["on"]:
        return
    snd = SOUNDS.get(name)
    if snd is None:
        return
    try:
        snd.stop()
        snd.play()
    except Exception:
        pass

F_MSG = DIR + "/jody_messages.txt"
F_DATE = DIR + "/jody_dates.txt"
F_CDOWN = DIR + "/jody_countdowns.txt"
F_QOTD = DIR + "/jody_question.txt"

MESSAGES = [
    "I love you, {}",
    "Every day I love you a little more",
    "You are the best thing that ever happened to me",
    "I miss you even when we just talked",
    "You made me a better person",
    "I hope every day ends with you",
    "You are my favourite part of the day",
    "Still the same me, still crazy about you",
]

DATES = [
    ("Jody birthday", 3, 8),
    ("Our day", 21, 11),
    ("Mohamed birthday", 6, 4),
]

MILESTONES = [30, 50, 100, 200, 300, 365, 500, 730, 1000]

MOODS = [("happy", "\u263a"), ("sad", "\u2639"), ("miss you", ".."),
         ("love", "<3"), ("tired", "zZ"), ("angry", "!!")]

SHAPE_COLORS = {
    "heart": PINK,
    "circle": (1, 0.80, 0.45, 1),
    "diamond": (0.65, 0.85, 1, 1),
    "triangle": (0.80, 0.62, 1, 1),
}


# ---------------- helpers ----------------

def caps(text):
    try:
        if has_arabic(text):
            return text
    except Exception:
        pass
    return "   ".join(" ".join(word) for word in text.upper().split())


def start_date():
    raw = get_setting("start", "2026-11-21")
    try:
        y, m, d = [int(p) for p in raw.split("-")]
        return datetime(y, m, d)
    except Exception:
        return START


def her_name():
    return get_setting("her_name", "") or ""


PRAISE = ["you're my favourite", "I'd pick you every time", "still crazy about you",
          "you make me smile", "my person", "I love you more", "always you"]
WIN_LINES = ["all matched, like us", "perfect, just like you", "you cleared it",
             "that's my girl", "every single one"]

def messages_pool():
    """His own lines if he wrote any, otherwise the built-in ones with her name."""
    items = load_lines(F_MSG)
    if items:
        return items
    who = her_name()
    return [t_fmt(m, who) for m in MESSAGES]


def days_together():
    return (datetime.now() - start_date()).days


def next_milestone(d):
    for m in MILESTONES:
        if m > d:
            return m
    return None


def days_until(day, month):
    now = datetime.now()
    target = datetime(now.year, month, day)
    if target.date() < now.date():
        target = datetime(now.year + 1, month, day)
    return (target.date() - now.date()).days


def parse_bday(raw):
    """Read a day/month written as 8/3 or 8-3. Returns (day, month) or None."""
    try:
        raw = (raw or "").strip().replace("-", "/").replace(".", "/")
        if not raw:
            return None
        a, b = raw.split("/")[:2]
        day, month = int(a), int(b)
        if not (1 <= day <= 31 and 1 <= month <= 12):
            return None
        return (day, month)
    except Exception:
        return None


def her_bday():
    return parse_bday(get_setting("her_bday", ""))


def my_bday():
    return parse_bday(get_setting("my_bday", ""))


def load_lines(path):
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r") as f:
            return [line.rstrip("\n") for line in f if line.strip()]
    except Exception:
        return []


def save_lines(path, items):
    try:
        with open(path, "w") as f:
            for item in items:
                f.write(item + "\n")
        return True
    except Exception:
        return False


def append_line(path, text):
    try:
        with open(path, "a") as f:
            f.write(text + "\n")
        return True
    except Exception:
        return False


def get_setting(key, default=""):
    for line in load_lines(F_SET):
        if "=" in line:
            k, v = line.split("=", 1)
            if k.strip() == key:
                return v.strip()
    return default


def set_setting(key, value):
    items = [line for line in load_lines(F_SET)
             if "=" not in line or line.split("=", 1)[0].strip() != key]
    items.append(key + "=" + value)
    save_lines(F_SET, items)


FILE_KEYS = {
    "F_MEM": "memories.txt", "F_LET": "letters.txt", "F_REA": "reasons.txt",
    "F_QUIZ": "quiz.txt", "F_MOOD": "mood.txt",
    "F_WISH": "wish.txt", "F_TIME": "timeline.txt", "F_CAP": "capsules.txt",
    "F_DIARY": "diary.txt", "F_WORDS": "words.txt", "F_DRAW": "drawings.txt",
    "F_MISS": "missyou.txt", "F_SLIDE": "slideshow.txt", "F_MSG": "messages.txt",
    "F_DATE": "dates.txt", "F_CDOWN": "countdowns.txt", "F_QOTD": "question.txt",
}


def file_prefix():
    """What the saved files are called. Always a plain name, never a person."""
    return "app"


def repoint_files(prefix):
    """Point every saved-file name at the chosen prefix."""
    g = globals()
    for key, tail in FILE_KEYS.items():
        g[key] = DIR + "/" + prefix + "_" + tail
    g["PHOTO_DIR"] = DIR + "/" + prefix + "_photos"


def rename_saved_files(old, new):
    """Move every saved file from one prefix to another."""
    for key, tail in FILE_KEYS.items():
        a = DIR + "/" + old + "_" + tail
        b = DIR + "/" + new + "_" + tail
        try:
            if os.path.exists(a) and not os.path.exists(b):
                os.rename(a, b)
        except Exception:
            pass
    a = DIR + "/" + old + "_photos"
    b = DIR + "/" + new + "_photos"
    try:
        if os.path.isdir(a) and not os.path.isdir(b):
            os.rename(a, b)
    except Exception:
        pass


def app_title():
    return get_setting("appname", "") or her_name()


def lock_code():
    return get_setting("code", "") or ""


def fade(widget, d=0.5):
    widget.opacity = 0
    Animation(opacity=1, d=d).start(widget)


def stagger(widgets, step=0.05, dur=0.25):
    for i, w in enumerate(widgets):
        w.opacity = 0
        Clock.schedule_once(lambda dt, x=w: fade(x, dur), step * i)


def flash(label, text, secs=1.8):
    label.text = text
    fade(label, 0.2)
    Clock.schedule_once(lambda dt: setattr(label, "text", ""), secs)


def add_heart(g, cx, cy, s):
    r = s * 0.23
    g.add(Ellipse(pos=(cx - 0.21 * s - r, cy + 0.10 * s - r), size=(2 * r, 2 * r)))
    g.add(Ellipse(pos=(cx + 0.21 * s - r, cy + 0.10 * s - r), size=(2 * r, 2 * r)))
    g.add(Triangle(points=[cx - 0.44 * s, cy + 0.12 * s,
                           cx + 0.44 * s, cy + 0.12 * s,
                           cx, cy - 0.44 * s]))


def add_shape(g, kind, cx, cy, s):
    if kind == "heart":
        add_heart(g, cx, cy, s)
    elif kind == "circle":
        r = s * 0.40
        g.add(Ellipse(pos=(cx - r, cy - r), size=(2 * r, 2 * r)))
    elif kind == "diamond":
        g.add(Triangle(points=[cx, cy + s * 0.46, cx + s * 0.40, cy, cx, cy - s * 0.46]))
        g.add(Triangle(points=[cx, cy + s * 0.46, cx - s * 0.40, cy, cx, cy - s * 0.46]))
    elif kind == "triangle":
        g.add(Triangle(points=[cx, cy + s * 0.42,
                               cx + s * 0.44, cy - s * 0.32,
                               cx - s * 0.44, cy - s * 0.32]))


BORDER = (1, 0.45, 0.65, 0.16)


def make_gradient(c1, c2, c3=None, steps=160):
    tex = Texture.create(size=(1, steps), colorfmt="rgba")
    buf = bytearray()
    for i in range(steps):
        t = i / float(steps - 1)
        if c3 is None or t <= 0.5:
            a, b, u = c1, (c2 if c3 is None else c2), (t * 2 if c3 else t)
        else:
            a, b, u = c2, c3, (t - 0.5) * 2
        buf += bytes([int(255 * (a[0] * (1 - u) + b[0] * u)),
                      int(255 * (a[1] * (1 - u) + b[1] * u)),
                      int(255 * (a[2] * (1 - u) + b[2] * u)), 255])
    tex.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
    tex.mag_filter = "linear"
    tex.min_filter = "linear"
    return tex


def backdrop():
    g = THEMES.get(CURRENT_THEME, THEMES["pink"])["GRAD"]
    tex = make_gradient(g[0], g[1], g[2])
    if _backdrop["rect"] is None:
        with Window.canvas.before:
            Color(1, 1, 1, 1)
            rect = Rectangle(texture=tex, pos=(0, 0), size=Window.size)
        _backdrop["rect"] = rect

        def sync(*a):
            rect.pos = (0, 0)
            rect.size = Window.size

        Window.bind(size=sync)
    else:
        _backdrop["rect"].texture = tex


# ---------------------------------------------------------------- arabic support
FONT_REG_B64 = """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
PtwimcGQeQtOPQTRnmDwf6XJA+5ouQMA"""

FONT_BOLD_B64 = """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
OOQmtLKhEJBXwOyooszmolts5ey4quYpH2p7oMrHZwTOEHW4+le9mr+TFxwZgBey+9AEd6N6Z2ni9tTIYzyWmDve3LIUuxl8QDNr+88Hw1W2I9YW5mOr99
JHXrlalAuCmXOOss/H/Mbj3pH3BH1BzkML6IiCV1bpTJLvytQXSJJQjMu5zsVO9paUF9aD2aRfvQeehKdBO6C92LPog+gf4G/br0Anju4K8oV7ZE+YhyZY
sWS3FNjBNh1MwbsT5pSHA6s143b8HmtJziTDazad6BbRl7E2d12azzHuzKubOcM+RyzqOQNxiaC2Bfsz/PeYM+L5SEggdacDAUnHnikx/+0Lvve/PdJ26+
+qoLzj+wf/u2jRsG+ttaE+pdMJ/7zCf/5om/efSRD33iw5944P77PvjuD77jbXff++Z73/TGm+86cdcN111109U3XXbJ+VdecOWRQ/vPO3Denrlt+7bvm9
68YXbj7Ohw//qB9cXO1r42UJzxlkTL8ptkWsXyzonV7/eodtkiK8BHVjic8Psqb1/hvXiDwWo1mKzWK402mxF+/4P697j6vXCF+mCd+o1/qD45+bxaQnT1
JRWYhYFyycXlkqfrXnS1+k28VqPRYjEara7yj/J3X33BjvqCQ+U/lhWUv3fUF/TVF7jKP2j8sBhDn1780hn65eX44btL4QOL6TvwS1wTSnK/3Y9IEmL6p7
DE/RbTTO3KrPBTldgrCLD3cU0EYKEAoNCnq2Kw2UoMtnWm0dzdbCUGa/Cc1RexheU0kReuIHfjX4Nl7UAldLh0jhnshElDeJzAggbccoGnZhZ0PZhXDvFg
CuaR1oA1glYzjwQdNWaHkCSJB+i1lWZxqqsz04RRf29nqavU2tzUkemIR70etxPGjQ6lcdq4pAWXH/iJmjjFE6EKkltJYq8+/OC+ox+/IH/FWHzI7QiMxs
cu3L+nJW1svub4BWNDx4bPf13Txru76b0j7OoQ5XvhirETB89/8CK/ya8Vb9MaAonA2/3FLUdLpelY8zXRIL404qFXQXoiby3/UPnDtQN/utEY2oKuLF1e
4U/GRwS+E0u6LioJNUwSOPXOFj1lkt6EdRKoOySBSpKAW4IgHgB7IYtT4+t6ezCanFi3ZXxLabBnrHeso5CMh4MVhnXjbvOqDJOClauLm0nqd2JfOGVo39
xOHfzu/ROt2q7zdnaUmTmzBmZKhTYTdSnk5j0T1u5NZxfLjN2+jLHKPZdkL/44SeL7lfsz0T8v1tx0qawVUtkEWbWrd2PeQJ5hdR5Q63yB7ginMwwcGzh0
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
po/dI6ZP3KOmz92jpi/cY6ar1hHbN+ax233rROWP9rnbR+Z52yfm+9Zb1tnbbesc5Y71pnrT9Y56w/WuetP1kXrPesi9afrUvWX6zL1l+tK9bfrPetv1tX
rX9Y16x/Wtetf1k3rA+sDqtTaEIXhjCFJYSQwiFyRK7IE/miQBQKpygSLlEs3MIjvKJE+ESp8IuACIqQKBPlokJ0E5Wiu6gSPUS1uEP0FB8RvcSdorf4qO
gj7hI14m5RK+pEvWgQjaJJhEVEREWz6Cs+JvqJ/xL9xcfFABETcZEQSZESafEJMVDcIwaJT4rB4l4xRHxK3Cc+LYaKz4hh4rNiuLhfjBAPiJHic2KU+LwY
LR4UY8RYMU48JFrEeNEqHhZtYoKYKB4Rk8SjYrJ4TEwRj2tBMVVME+3iCTFdPClmiKfETPG0mCW+IGaLZ8Qc8d9irnhWzBNfFPPFl8QC8WWxUDwnFomviM
Xiq2KJ+JpYKr4ulon/EcvFN8QK8U2xUnxLrBLfFqvF82KN+I5YK74r1onvifXi+2KD+IHYKF4Qm8QPxWbxI7FFC4gfi63iRbFN/ERsFy+JHeJlsVO8InaJ
n4rd4lWxR7wm9orXxT7xM7Ff/FwcEL8QB8UvxSHxK3FY/FocEb8RR8Ub4pj4rTgu3hQnxP+Kk+J34pT4vXhLvC1Oi3fEGfGuOCv+IM6JP4rz4k/ignhPXB
R/FpfEX8Rl8VdxRfxNvC/+Lq6Kf4hr4p/iuviXuCE+EB2iU2pSl4Y0pSWFxFegc2SuzJP5skAWSqcski5ZLN3SI72yRPpkqfTLgAzKkCyT5bJCdpOVsrus
kj1ktbxD9pQfkb3knbK3/KjsI++SNfJuWSvrZL1skI2ySYZlREZls+wrP6b5ZD/5X7K//LgcIGMyLhMyKVMyLT8hB8p75CD5STlY3iuHyE/J++Sn5VD5GT
lMK5GflcPl/XKEfECOlJ+To+Tn5Wj5oBwjx8px8iHZIsfLVvmwbJMT5ET5iJwkH5WT5WNyinxcTpXTZLt8Qk6XT8oZ8ik5Uz4tZ8kvyNnyGTlH/recK5+V
8+QX5Xz5JblAflkulM/JRfIrcrH8qlwivyaXyq/LZfJ/5HL5DblCflOulN+Sq+S35Wr5vFwjvyPXyu/KdfJ7cr38vtwgfyA3yhfkJvlDuVn+SG6RP5Zb5Y
tym/yJ3C5fkjvky3KnfEXukj+Vu+Wrco98Te6Vr8t98mdyv/y5PCB/IQ/KX8pD8lfysPy1PCJ/I4/KN+Qx+Vt5XL4pT8j/lSfl7+Qp+Xv5lnxbnpbvyDPy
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
k3rj1aTeeDWpIlmEr6Qj6pV0RL2SjmTuRsumjR8/GdR8UvInPdmeifFE/dtMbObfZirIyIdfzerhV7N6+NWcOfwq57aUw4b27CnHVCYhPGFhdcLC6oSF1Q
mL8DVbRL1mi6jXbJGUelXF2GZfUdln7jFbsGDsYEOzpH2JzxaxiTqW02xrTWYrySaub1vI1jE74jvxJLOTpH2YZ58b16ULOFSksrhtomcf7HMjYdZ/wvau
5f0XZp5Wy4OwzZPT/BB1US9O/IeEw9sBaRj5lJPZSi4lrqpI9h0dk806ps5hZuNp5hnpCFkUsBjJeyli2yTZNoPMtPnBEmn7LopnkR88ka4vntY2tqVlbO
baLnvrBiWYbaftWylmGrw+qbhttscSTNym5rZJDu/qtLqr0+quTsdUNOLl57PXJBs7JuttImajEy93mFcybJ9scHnbdsPmaWzEmay36bWNZnZ9uz9G43rb
bNBGMzufV56NgJO27YhNBNlIMxnmdtioM8lGnMlaDm1D+DQ/T12sZFrbbbAmeFtoZiozWRkEKlYTCjYxDw/bxmxhZqK2ZMWXkKmIbSllywT22bG93Ly8LP
2lWNpL8eVkKmETcZY+mtW70Wb1brQ5rTLnBmbBDSpzblCZc4OKHbx6dTa35c3OymHCXrUGW6uxXzPgfc32ZcmILasyUqcZu1jWC9c15bWPbetik2O/YRC1
FTCWenjHxfkuJx7hCY/zRMTViYirExFXxQ7bQo6l5bhtn2vrYfYLBUyBUqxWp1gdTrF6nWrmbcf4leLL5FQzU5MEy6aJLhbzfFyhWoOEVWuQcBdrEOa8YZ
XzhlXOG+7Kefk6qUm9TmpSr5Oa1DVm8SVhr02tzRh47ZjUJZvsNJO0mK3g2/Xs2xouz+JokhX7pG1mXWszKsaJbD/MgLh+gnlAImKbe3M/KbuezbAYl5ps
hmdfNvM4I3bIlIOvxxORJk/7bfTS9v9ozm3rmTbaML2Ps9gZZ+odt83UmFyl+GA5ZV9tZbQTDBW0YAEy1WzjnJ22cYtXxn65JxIrojPim8Itz5DNknkm62
y7OttqxT4KsjVOpo0Rux7PdCTubW/78HQEbgdU58g2EmXGGuatkLYZrH17j82zzNTy2JOTuaWuQKYJ3W4HrJk6flr71AkPtY9vcbfffCeC21FBKmWJpljd
ypyEQRjjkNWvlH07bL+nwveDzPrizPriYftMguVvmyI12bhhm/wzSbGPiMJM9NL1/vaMgXXbY1MnzHxscvvYSVksvDWDn8DX3tUkm8vfCu5CSfnELs52L3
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
AaL2SOGGkXTxSfv0LPOslpPG8Q7NxhgD7zPupxUdCpJrHvBsXfudvkBdQ/PNzBlE1zW0cqmdU5n3yTS0mH66o74Lrr1AqzybSpwi29Hvdn6kSxsPonUpYP
UNfNMDR6sPzdK8TIm+VGIzlWikEh+F55GEE3l0hl6god37dB1P0v3/N75oZn/P7P/JV9D80DN+r6MN3GRw7ex2gcN3fOaA287p+eBQjsDz8hXgVnPeOs5H
eWmLUn4vOHzb8X56uvHkP0H+RPLXZO4wyF9N/sPkf4n8peSvIP+P5A8m/8vk0ymltjhzc0E+fjMqgFp89l5jBMojKE/haTCeAUP5ZdkbF5SSdmv4NstYtL
3WWjt9+M4AvQU6t6Mdx/HBX8lKG+8+ftKJ67SxA98Fnd45Ct8Nw/chtR305s/Dnfjm6ryOY+Dv7UAL/uUdP6I30BB+vQN50mLCnsGdaHs9n/zHO76N1A6t
9rWVHUPISvsNemPzV1m80Akv0HJ5hIW20p/+f+mbdf/ffrHu0/+//bLezVF+GpBmOpDGheA2QzwNbgo4wDKgcpp+ENwIcKMzZfQWcBM5forLQn19Frh94D
YxfC64BeAAN/Vl4FaCW8P56zncCm4HuN3gznB97O8IuOPcDsLPg7sE7n1w1/nzfRIvC9htAFdwSxp2NPA3zahm1xtcLbgwOOBpRhzcQHBDwA0DNxLcGHCt
4P6v1q4CXKui+e/u7C63EC7d0khIC0hLSwmItEiJCJfulO5U8oqItAUqHSolDVJKSCihCKi0zff/zZz3Fh/q5/P8n/vcnXPve87M7Ozkvrt7YvDbC78D8D
sMv6ND8pmOX9ipmY/fRaHfFSI3rTZp3kOxUtop0o6S9qS0HaW9Le1Wad+SNpZbHSXXs6RdKO1MaSdIO0Ta3tKOkLa73s+eRK7XSDtM2qnS9hCcWeR6kbSH
pJ0j7VxpP5R2vLSb5X4l13elfVfa9dJOknawtGOkPSvtZGnrSjtOMDwt13ekHSrtdGkXyKd1pD2u4Rv053LdVNr00paVO3dJezigKN5smly/orfLXgm+7o
S2IXwtZ2jrOC+Db+Xc5TRyl2/VdVjYLzw7riM4ykIKOWFhhRFpyurKugZHbt1Mt+ZqVvfQ/fQQPVKP11P1TB2rF+plnCvrDfoTvVPv04dhjWf0BV45qO9w
lirZk+RNJrcpYIqaUqa8qWJqmfqmMeeuiDIxphd+Bsi+wNd5z406QbybqjV53vkhO7o28S4xtYR4f8lM2S0aK7vKxlNx2QvC96wVL9eR+KT4uyQ7d8nKju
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
JrPtxmXoPB6y1k1YMKzQmq/wMteq2ZDNwDAA=="""

AR_FORMS = {
    0x0621: ("\uFE80"),
    0x0622: ("\uFE81", "\uFE82"),
    0x0623: ("\uFE83", "\uFE84"),
    0x0624: ("\uFE85", "\uFE86"),
    0x0625: ("\uFE87", "\uFE88"),
    0x0626: ("\uFE89", "\uFE8A", "\uFE8B", "\uFE8C"),
    0x0627: ("\uFE8D", "\uFE8E"),
    0x0628: ("\uFE8F", "\uFE90", "\uFE91", "\uFE92"),
    0x0629: ("\uFE93", "\uFE94"),
    0x062A: ("\uFE95", "\uFE96", "\uFE97", "\uFE98"),
    0x062B: ("\uFE99", "\uFE9A", "\uFE9B", "\uFE9C"),
    0x062C: ("\uFE9D", "\uFE9E", "\uFE9F", "\uFEA0"),
    0x062D: ("\uFEA1", "\uFEA2", "\uFEA3", "\uFEA4"),
    0x062E: ("\uFEA5", "\uFEA6", "\uFEA7", "\uFEA8"),
    0x062F: ("\uFEA9", "\uFEAA"),
    0x0630: ("\uFEAB", "\uFEAC"),
    0x0631: ("\uFEAD", "\uFEAE"),
    0x0632: ("\uFEAF", "\uFEB0"),
    0x0633: ("\uFEB1", "\uFEB2", "\uFEB3", "\uFEB4"),
    0x0634: ("\uFEB5", "\uFEB6", "\uFEB7", "\uFEB8"),
    0x0635: ("\uFEB9", "\uFEBA", "\uFEBB", "\uFEBC"),
    0x0636: ("\uFEBD", "\uFEBE", "\uFEBF", "\uFEC0"),
    0x0637: ("\uFEC1", "\uFEC2", "\uFEC3", "\uFEC4"),
    0x0638: ("\uFEC5", "\uFEC6", "\uFEC7", "\uFEC8"),
    0x0639: ("\uFEC9", "\uFECA", "\uFECB", "\uFECC"),
    0x063A: ("\uFECD", "\uFECE", "\uFECF", "\uFED0"),
    0x0641: ("\uFED1", "\uFED2", "\uFED3", "\uFED4"),
    0x0642: ("\uFED5", "\uFED6", "\uFED7", "\uFED8"),
    0x0643: ("\uFED9", "\uFEDA", "\uFEDB", "\uFEDC"),
    0x0644: ("\uFEDD", "\uFEDE", "\uFEDF", "\uFEE0"),
    0x0645: ("\uFEE1", "\uFEE2", "\uFEE3", "\uFEE4"),
    0x0646: ("\uFEE5", "\uFEE6", "\uFEE7", "\uFEE8"),
    0x0647: ("\uFEE9", "\uFEEA", "\uFEEB", "\uFEEC"),
    0x0648: ("\uFEED", "\uFEEE"),
    0x0649: ("\uFEEF", "\uFEF0"),
    0x064A: ("\uFEF1", "\uFEF2", "\uFEF3", "\uFEF4"),
}


FONT_ERR = ""
FONT_PATH = ""


def install_arabic_font():
    global BOLD_FONT, FONT_ERR, FONT_PATH
    """Unpack the bundled font once and make it the app default."""
    import base64
    import gzip
    import tempfile
    try:
        from kivy.core.text import LabelBase
    except Exception as e:
        FONT_ERR = "no LabelBase: %r" % (e,)
        return None
    cands = [DIR, tempfile.gettempdir(), os.path.expanduser("~"), "."]
    reg = bold = None
    last = ""
    for d in cands:
        try:
            r = os.path.join(d, "arabic.ttf")
            b = os.path.join(d, "arabic_bold.ttf")
            if (not os.path.exists(r)) or os.path.getsize(r) < 50000:
                data = gzip.decompress(base64.b64decode(FONT_REG_B64))
                with open(r, "wb") as f:
                    f.write(data)
            if (not os.path.exists(b)) or os.path.getsize(b) < 50000:
                data = gzip.decompress(base64.b64decode(FONT_BOLD_B64))
                with open(b, "wb") as f:
                    f.write(data)
            if os.path.getsize(r) > 50000:
                reg, bold = r, b
                break
        except Exception as e:
            last = "%s: %r" % (d, e)
            continue
    if not reg:
        FONT_ERR = last or "font unpack failed"
        return None
    try:
        LabelBase.register(name="ArabicFont", fn_regular=reg, fn_bold=bold)
        LabelBase.register(name="ArabicFontBold", fn_regular=bold, fn_bold=bold)
        FONT_PATH = reg
        return reg
    except Exception as e:
        FONT_ERR = "register: %r" % (e,)
        return None


def has_arabic(text):
    for ch in text:
        if "\u0600" <= ch <= "\u06ff" or "\ufb50" <= ch <= "\ufeff":
            return True
    return False


AR_SUBS = [
    (" days together", " يوم مع بعض"),
    ("memory of the day", "ذكرى اليوم"),
    ("save one in memories", "احفظ واحدة في الذكريات"),
    (" days to ", " يوم على "),
    ("my birthday in", "عيد ميلادي بعد"),
    (" memories", " ذكريات"),
    (" reasons", " اسباب"),
    (" to do", " حاجة"),
    (" times", " مرة"),
    (" time", " مرة"),
    ("MISS YOU", "وحشتني"),
    (" days", " يوم"),
]


def tr_plain(key):
    """Translate without shaping, for pieces that get shaped later."""
    entry = TR.get(key)
    if not entry:
        return key
    return entry.get(get_setting("lang", "en"), entry.get("en", key))


def t_fmt(key, *args):
    """Translate a template and fill its numbers."""
    entry = TR.get(key)
    lang = get_setting("lang", "en")
    if not entry:
        return key
    out = entry.get(lang, entry.get("en", key))
    try:
        return out.format(*args)
    except Exception:
        return out


def localize_text(txt):
    if not txt:
        return txt
    if txt in TR:
        return tr(txt)
    if get_setting("lang", "en") != "ar":
        return txt
    return txt



_WIDGET_PATCHED = False


def fmt_text(txt):
    """Translate then shape any text before it reaches a label."""
    if not txt:
        return txt
    try:
        out = localize_text(txt)
    except Exception:
        out = txt
    try:
        if get_setting("lang", "en") == "ar":
            out = shape_ar(out)
    except Exception:
        pass
    return out


def force_font(lbl):
    try:
        _pick_font(lbl, lbl.text)
    except Exception:
        pass


def _pick_font(inst, txt):
    """The bundled font covers latin and arabic, so every label uses it."""
    if not FONT_PATH:
        return
    try:
        inst.font_name = "ArabicFont" if has_arabic(txt or "") else "Roboto"
    except Exception:
        pass


def patch_widgets():
    global _WIDGET_PATCHED
    if _WIDGET_PATCHED:
        return
    _WIDGET_PATCHED = True
    try:
        from kivy.uix.label import Label
        from kivy.uix.textinput import TextInput
    except Exception:
        return
    old_init = Label.__init__

    def new_init(self, **kw):
        if "text" in kw:
            kw["text"] = fmt_text(kw["text"])
        old_init(self, **kw)
        _pick_font(self, self.text)
        self.bind(text=_sync)

    def _sync(inst, val):
        if getattr(inst, "_busy", False):
            return
        new = fmt_text(val)
        _pick_font(inst, new)
        if new != val:
            inst._busy = True
            try:
                inst.text = new
            finally:
                inst._busy = False

    Label.__init__ = new_init

    old_ti = TextInput.__init__

    def new_ti(self, **kw):
        if "hint_text" in kw:
            kw["hint_text"] = fmt_text(kw["hint_text"])
        old_ti(self, **kw)
        _pick_font(self, self.text or self.hint_text or "")
        self.bind(text=_sync_ti)

    def _sync_ti(inst, val):
        if getattr(inst, "_busy2", False):
            return
        _pick_font(inst, val)

    TextInput.__init__ = new_ti


def apply_lang(widget, depth=0):
    """Translate any label whose text is a known english string."""
    if depth > 60:
        return
    try:
        from kivy.uix.label import Label
        from kivy.uix.textinput import TextInput
    except Exception:
        return
    try:
        kids = list(widget.children)
    except Exception:
        kids = []
    for ch in kids:
        apply_lang(ch, depth + 1)
    if isinstance(widget, TextInput):
        try:
            widget.hint_text = tr(widget.hint_text or "")
        except Exception:
            pass
        return
    if isinstance(widget, Label):
        txt = widget.text or ""
        if txt and not getattr(widget, "_lang_done", False):
            new = localize_text(txt)
            if new != txt:
                try:
                    widget.text = new
                    widget._lang_done = True
                except Exception:
                    pass


def apply_rtl(widget, depth=0):
    """Shape every label that holds arabic, once."""
    if depth > 60:
        return
    try:
        from kivy.uix.label import Label
        from kivy.uix.textinput import TextInput
    except Exception:
        return
    try:
        kids = list(widget.children)
    except Exception:
        kids = []
    for ch in kids:
        apply_rtl(ch, depth + 1)
    if isinstance(widget, TextInput):
        if FONT_PATH:
            def _swap(inst, val):
                try:
                    _pick_font(inst, val or inst.hint_text or "")
                except Exception:
                    pass
            try:
                widget.bind(text=_swap)
                _swap(widget, widget.text or "")
            except Exception:
                pass
        return
    if isinstance(widget, Label):
        txt = widget.text or ""
        if txt and has_arabic(txt) and FONT_PATH:
            try:
                widget.font_name = "ArabicFontBold" if getattr(widget, "bold", False) else "ArabicFont"
            except Exception:
                pass
        if txt and has_arabic(txt) and not getattr(widget, "_rtl_done", False):
            try:
                widget.text = shape_ar(txt)
                widget._rtl_done = True
            except Exception:
                pass


AR_FORMS = dict((chr(_k), _v) for _k, _v in AR_FORMS.items())


def _arabic_shape(text):
    out = []
    n = len(text)
    for i, ch in enumerate(text):
        forms = AR_FORMS.get(ch)
        if not forms:
            out.append(ch)
            continue
        prev = text[i - 1] if i > 0 else ""
        nxt = text[i + 1] if i + 1 < n else ""
        joins_forward = len(forms) >= 3
        prev_joins = prev in AR_FORMS and len(AR_FORMS[prev]) >= 3
        next_accepts = nxt in AR_FORMS
        can_prev = prev_joins and len(forms) >= 2
        can_next = next_accepts and joins_forward
        if can_prev and can_next and len(forms) == 4:
            out.append(forms[3])
        elif can_prev:
            out.append(forms[1])
        elif can_next and len(forms) >= 3:
            out.append(forms[2])
        else:
            out.append(forms[0])
    return "".join(out)


def _is_arabic(ch):
    return ch in AR_FORMS or "\u0600" <= ch <= "\u06ff"


MIRROR = {"(": ")", ")": "(", "[": "]", "]": "[", "{": "}", "}": "{",
          "<": ">", ">": "<", "\u00ab": "\u00bb", "\u00bb": "\u00ab"}


def _rtl(text):
    """Reverse the line and keep digit groups reading the right way."""
    text = "".join(MIRROR.get(ch, ch) for ch in text)
    rev = text[::-1]
    out = []
    i = 0
    n = len(rev)
    while i < n:
        ch = rev[i]
        if ch.isdigit():
            j = i
            while j < n and rev[j].isdigit():
                j += 1
            out.append(rev[i:j][::-1])
            i = j
        else:
            out.append(ch)
            i += 1
    return "".join(out)


_SHAPED = {}


def shape_ar(text):
    """Join the letters and put them in right-to-left order for Kivy."""
    if not text:
        return text
    if not has_arabic(text):
        return text
    for _ch in text:
        if "\ufb50" <= _ch <= "\ufeff":
            return text
    if text in _SHAPED:
        return text
    text = text.replace("\u00b7", "-")
    try:
        out = _rtl(_arabic_shape(text))
        _SHAPED[out] = text
        return out
    except Exception:
        return text


TR = {
"your code (4 numbers)": {"en": "your code (4 numbers)", "ar": "الكود بتاعك (4 أرقام)", "de": "dein Code (4 Zahlen)", "fr": "ton code (4 chiffres)", "es": "tu código (4 números)"},
"write a code of 4 numbers or more": {"en": "write a code of 4 numbers or more", "ar": "اكتب كود 4 أرقام على الأقل", "de": "mindestens 4 Zahlen", "fr": "au moins 4 chiffres", "es": "al menos 4 números"},
"the app name": {"en": "the app name", "ar": "اسم البرنامج", "de": "der App-Name", "fr": "le nom de l'app", "es": "el nombre"},
"app name": {"en": "app name", "ar": "اسم البرنامج", "de": "App-Name", "fr": "nom de l'app", "es": "nombre de la app"},
"the name on the lock screen and the title": {"en": "the name on the lock screen and the title", "ar": "الاسم اللي على شاشة القفل", "de": "Name auf dem Sperrbildschirm", "fr": "le nom sur l'écran", "es": "el nombre en la pantalla"},
"file name": {"en": "file name", "ar": "اسم الملفات", "de": "Dateiname", "fr": "nom des fichiers", "es": "nombre de archivos"},
"what the saved files are called in the file manager": {"en": "what the saved files are called in the file manager", "ar": "الاسم اللي بتحفظ بيه الملفات في مدير الملفات", "de": "wie die Dateien heissen", "fr": "le nom des fichiers", "es": "el nombre de los archivos"},
"SAVE NAME": {"en": "SAVE NAME", "ar": "احفظ الاسم", "de": "NAME SPEICHERN", "fr": "ENREGISTRER", "es": "GUARDAR"},
"SAVE NAMES": {"en": "SAVE NAMES", "ar": "احفظ الأسماء", "de": "NAMEN SPEICHERN", "fr": "ENREGISTRER", "es": "GUARDAR"},
"her birthday (day/month)": {"en": "her birthday (day/month)", "ar": "عيد ميلادها (يوم/شهر)", "de": "ihr Geburtstag (Tag/Monat)", "fr": "son anniversaire (jour/mois)", "es": "su cumpleaños (día/mes)"},
"your birthday (day/month)": {"en": "your birthday (day/month)", "ar": "عيد ميلادك (يوم/شهر)", "de": "dein Geburtstag (Tag/Monat)", "fr": "ton anniversaire (jour/mois)", "es": "tu cumpleaños (día/mes)"},
"her birthday": {"en": "her birthday", "ar": "عيد ميلادها", "de": "ihr Geburtstag", "fr": "son anniversaire", "es": "su cumpleaños"},
"my birthday": {"en": "my birthday", "ar": "عيد ميلادي", "de": "mein Geburtstag", "fr": "mon anniversaire", "es": "mi cumpleaños"},
"our day": {"en": "our day", "ar": "يومنا", "de": "unser Tag", "fr": "notre jour", "es": "nuestro día"},
"lock code": {"en": "lock code", "ar": "كود القفل", "de": "Sperrcode", "fr": "code du cadenas", "es": "código de bloqueo"},
"the code that opens the app": {"en": "the code that opens the app", "ar": "الكود اللي بيفتح البرنامج", "de": "der Code, der die App öffnet", "fr": "le code qui ouvre l'app", "es": "el código que abre la app"},
"secret message": {"en": "secret message", "ar": "الرسالة السرية", "de": "Geheime Nachricht", "fr": "message secret", "es": "mensaje secreto"},
"it shows when you tap the heart 5 times": {"en": "it shows when you tap the heart 5 times", "ar": "بيظهر لما تدوس على القلب 5 مرات", "de": "erscheint nach 5 Mal Herz", "fr": "apparaît après 5 taps sur le cœur", "es": "aparece al tocar el corazón 5 veces"},
"start date": {"en": "start date", "ar": "تاريخ البداية", "de": "Startdatum", "fr": "date de début", "es": "fecha de inicio"},
"the day you count from, like 2026-11-21": {"en": "the day you count from, like 2026-11-21", "ar": "اليوم اللي بتعد منه، زي 2026-11-21", "de": "der Tag, ab dem gezählt wird, z.B. 2026-11-21", "fr": "le jour de départ, comme 2026-11-21", "es": "el día desde el que cuentas, como 2026-11-21"},
"the name on the lock screen": {"en": "the name on the lock screen", "ar": "الاسم اللي على شاشة القفل", "de": "der Name auf dem Sperrbildschirm", "fr": "le nom sur l'écran de verrouillage", "es": "el nombre en la pantalla de bloqueo"},
"love lines": {"en": "love lines", "ar": "سطور الحب", "de": "Liebeszeilen", "fr": "lignes d'amour", "es": "líneas de amor"},
"the lines that show on the home screen": {"en": "the lines that show on the home screen", "ar": "السطور اللي بتظهر في الرئيسية", "de": "die Zeilen auf dem Startbildschirm", "fr": "les lignes de l'accueil", "es": "las líneas de la pantalla principal"},
"the language of the whole app": {"en": "the language of the whole app", "ar": "لغة البرنامج كلها", "de": "die Sprache der ganzen App", "fr": "la langue de toute l'app", "es": "el idioma de toda la app"},
"colours": {"en": "colours", "ar": "الألوان", "de": "Farben", "fr": "couleurs", "es": "colores"},
"the colour of the whole app": {"en": "the colour of the whole app", "ar": "لون البرنامج كله", "de": "die Farbe der ganzen App", "fr": "la couleur de toute l'app", "es": "el color de toda la app"},
"a big picture on home that changes by itself": {"en": "a big picture on home that changes by itself", "ar": "صورة كبيرة في الرئيسية بتتغير لوحدها", "de": "ein großes Bild, das sich selbst ändert", "fr": "une grande photo qui change seule", "es": "una foto grande que cambia sola"},
"calm music while the app is open. you can put your own file": {"en": "calm music while the app is open. you can put your own file", "ar": "موسيقى هادية والبرنامج مفتوح. وتقدر تحط ملفك", "de": "ruhige Musik, solange die App offen ist. Du kannst eigene Dateien nehmen", "fr": "musique douce quand l'app est ouverte. tu peux mettre ton fichier", "es": "música tranquila con la app abierta. puedes poner tu archivo"},
"little taps and chimes, made inside the app": {"en": "little taps and chimes, made inside the app", "ar": "أصوات صغيرة معمولة جوه البرنامج", "de": "kleine Töne, in der App gemacht", "fr": "petits sons faits dans l'app", "es": "sonidos pequeños hechos en la app"},
"deletes everything you saved, for good": {"en": "deletes everything you saved, for good", "ar": "بيمسح كل حاجة حفظتها خلاص", "de": "löscht alles für immer", "fr": "efface tout pour de bon", "es": "borra todo para siempre"},
"it stays locked until its day": {"en": "it stays locked until its day", "ar": "بيفضل مقفول لحد يومه", "de": "bleibt bis zu seinem Tag verschlossen", "fr": "reste fermé jusqu'à son jour", "es": "queda cerrado hasta su día"},
"FIND THE PAIRS": {"en": "FIND THE PAIRS", "ar": "لاقي الأزواج", "de": "PAARE FINDEN", "fr": "TROUVE LES PAIRES", "es": "BUSCA LAS PAREJAS"},
"REPEAT AFTER ME": {"en": "REPEAT AFTER ME", "ar": "قول ورايا", "de": "SPRICH NACH", "fr": "RÉPÈTE", "es": "REPITE"},
"GOLD": {"en": "GOLD", "ar": "دهبي", "de": "GOLD", "fr": "OR", "es": "ORO"},
"PAPER": {"en": "PAPER", "ar": "ورقي", "de": "PAPIER", "fr": "PAPIER", "es": "PAPEL"},
"PINK": {"en": "PINK", "ar": "بمبي", "de": "PINK", "fr": "ROSE", "es": "ROSA"},
"PURPLE": {"en": "PURPLE", "ar": "بنفسجي", "de": "LILA", "fr": "VIOLET", "es": "MORADO"},
"K N O W   H E R": {"en": "K N O W   H E R", "ar": "اعرفها", "de": "KENN SIE", "fr": "CONNAIS-LA", "es": "CONÓCELA"},
"I love you more than I can say": {"en": "I love you more than I can say", "ar": "بحبك اكتر من اللي اقدر اقوله", "de": "ich liebe dich mehr als Worte", "fr": "je t'aime plus que les mots", "es": "te quiero más de lo que digo"},
"you are my favourite person": {"en": "you are my favourite person", "ar": "انت اغلى انسان عندي", "de": "du bist mein Lieblingsmensch", "fr": "tu es ma personne préférée", "es": "eres mi persona favorita"},
"add one below": {"en": "add one below", "ar": "ضيف واحد تحت", "de": "eins unten hinzufügen", "fr": "ajoutes-en un en bas", "es": "añade uno abajo"},
"COPIED": {"en": "COPIED", "ar": "اتنسخ", "de": "KOPIERT", "fr": "COPIÉ", "es": "COPIADO"},
"TAP AGAIN": {"en": "TAP AGAIN", "ar": "دوس تاني", "de": "NOCHMAL TIPPEN", "fr": "TOUCHE ENCORE", "es": "TOCA OTRA VEZ"},
"TAP AGAIN TO WIPE": {"en": "TAP AGAIN TO WIPE", "ar": "دوس تاني عشان تمسح كل حاجة", "de": "NOCHMAL TIPPEN ZUM LÖSCHEN", "fr": "TOUCHE ENCORE POUR EFFACER", "es": "TOCA OTRA VEZ PARA BORRAR"},
"MUSIC  OFF": {"en": "MUSIC  OFF", "ar": "الموسيقى  مقفولة", "de": "MUSIK  AUS", "fr": "MUSIQUE  OFF", "es": "MÚSICA  OFF"},
"SLIDESHOW  OFF": {"en": "SLIDESHOW  OFF", "ar": "عرض الصور  مقفول", "de": "DIASHOW  AUS", "fr": "DIAPORAMA  OFF", "es": "FOTOS  OFF"},
"pick a file": {"en": "pick a file", "ar": "اختار ملف", "de": "Datei wählen", "fr": "choisis un fichier", "es": "elige un archivo"},
"pick a song": {"en": "pick a song", "ar": "اختار أغنية", "de": "Lied wählen", "fr": "choisis une chanson", "es": "elige una canción"},
"no photos yet": {"en": "no photos yet", "ar": "لسه مفيش صور", "de": "noch keine Fotos", "fr": "pas encore de photos", "es": "aún no hay fotos"},
"no pictures found. tap WHERE to see why": {"en": "no pictures found. tap WHERE to see why", "ar": "مفيش صور. دوس فين عشان تعرف السبب", "de": "keine Bilder gefunden. WO antippen", "fr": "aucune photo. touche OÙ", "es": "no hay fotos. toca DÓNDE"},
"no questions yet. press + to add one": {"en": "no questions yet. press + to add one", "ar": "لسه مفيش اسئلة. دوس + تضيف واحد", "de": "noch keine Fragen. + drücken", "fr": "pas de questions. appuie sur +", "es": "sin preguntas. pulsa +"},
"could not read that picture": {"en": "could not read that picture", "ar": "مش قادر اقرا الصورة دي", "de": "Bild nicht lesbar", "fr": "photo illisible", "es": "no puedo leer esa foto"},
"could not use that file": {"en": "could not use that file", "ar": "مش قادر استخدم الملف ده", "de": "Datei nicht nutzbar", "fr": "fichier inutilisable", "es": "no puedo usar ese archivo"},
"picture ready. write what happened, then SAVE": {"en": "picture ready. write what happened, then SAVE", "ar": "الصورة جاهزة. اكتب حصل ايه وبعدين احفظ", "de": "Bild bereit. schreib was war, dann SPEICHERN", "fr": "photo prête. écris, puis ENREGISTRER", "es": "foto lista. escribe y GUARDA"},
"saving the picture...": {"en": "saving the picture...", "ar": "بيحفظ الصورة...", "de": "Bild wird gespeichert...", "fr": "j'enregistre la photo...", "es": "guardando la foto..."},
"watch...": {"en": "watch...", "ar": "استنى...", "de": "warte...", "fr": "attends...", "es": "espera..."},
"tap two cards": {"en": "tap two cards", "ar": "دوس على كرتين", "de": "zwei Karten antippen", "fr": "touche deux cartes", "es": "toca dos cartas"},
"wrong. you reached ": {"en": "wrong. you reached ", "ar": "غلط. وصلت ", "de": "falsch. du hast ", "fr": "faux. tu as atteint ", "es": "mal. llegaste a "},
"your answer: ": {"en": "your answer: ", "ar": "جوابك: ", "de": "deine Antwort: ", "fr": "ta réponse : ", "es": "tu respuesta: "},
"your turn (": {"en": "your turn (", "ar": "دورك (", "de": "du bist dran (", "fr": "à toi (", "es": "tu turno ("},
"today's line": {"en": "today's line", "ar": "سطر النهاردة", "de": "die Zeile von heute", "fr": "la ligne du jour", "es": "la línea de hoy"},
"more than a thousand. still counting": {"en": "more than a thousand. still counting", "ar": "اكتر من الف. ولسه بنعد", "de": "über tausend. und wir zählen weiter", "fr": "plus de mille. on compte encore", "es": "más de mil. seguimos contando"},
"day and month, like 21 and 11": {"en": "day and month, like 21 and 11", "ar": "يوم وشهر، زي 21 و 11", "de": "Tag und Monat, z.B. 21 und 11", "fr": "jour et mois, comme 21 et 11", "es": "día y mes, como 21 y 11"},
"date like 2027-02-14": {"en": "date like 2027-02-14", "ar": "تاريخ زي 2027-02-14", "de": "Datum wie 2027-02-14", "fr": "date comme 2027-02-14", "es": "fecha como 2027-02-14"},
"save the things she says": {"en": "save the things she says", "ar": "احفظ الحاجات اللي بتقولها", "de": "speichere, was sie sagt", "fr": "garde ce qu'elle dit", "es": "guarda lo que dice"},
"memory of the day\nsave one in memories": {"en": "memory of the day\nsave one in memories", "ar": "ذكرى اليوم\nاحفظ واحدة في الذكريات", "de": "Erinnerung des Tages\nspeichere eine", "fr": "souvenir du jour\ngardes-en un", "es": "recuerdo del día\nguarda uno"},
"{} days together": {"en": "{} days together", "ar": "{} يوم مع بعض", "de": "{} Tage zusammen", "fr": "{} jours ensemble", "es": "{} días juntos"},
"days to": {"en": "days to", "ar": "فاضل {} يوم على {}", "de": "{} Tage bis {}", "fr": "{} jours jusqu'à {}", "es": "{} días hasta {}"},
"{} memories   {} reasons   {} to do": {"en": "{} memories   {} reasons   {} to do", "ar": "{} ذكريات   {} اسباب   {} حاجة", "de": "{} Erinnerungen   {} Gründe   {} offen", "fr": "{} souvenirs   {} motifs   {} à faire", "es": "{} recuerdos   {} motivos   {} por hacer"},
"MISS YOU  ·  {} times": {"en": "MISS YOU  ·  {} times", "ar": "وحشتني  ·  {} مرة", "de": "VERMISSE DICH  ·  {} mal", "fr": "TU ME MANQUES  ·  {} fois", "es": "TE EXTRAÑO  ·  {} veces"},
"{} in {} days": {"en": "{} in {} days", "ar": "{} بعد {} يوم", "de": "{} in {} Tagen", "fr": "{} dans {} jours", "es": "{} en {} días"},
"opens on  {}": {"en": "opens on  {}", "ar": "يفتح  {}", "de": "öffnet am  {}", "fr": "ouvre le  {}", "es": "abre el  {}"},
"SAVE TODAY": {"en": "SAVE TODAY", "ar": "احفظ النهاردة", "de": "HEUTE SPEICHERN", "fr": "ENREGISTRER", "es": "GUARDAR HOY"},
"NEW": {"en": "NEW", "ar": "جديد", "de": "NEU", "fr": "NOUVEAU", "es": "NUEVO"},
"COPY": {"en": "COPY", "ar": "كوبي", "de": "KOPIEREN", "fr": "COPIER", "es": "COPIAR"},
"CLOSE": {"en": "CLOSE", "ar": "اقفل", "de": "SCHLIESSEN", "fr": "FERMER", "es": "CERRAR"},
"REFRESH": {"en": "REFRESH", "ar": "تحديث", "de": "NEU LADEN", "fr": "ACTUALISER", "es": "ACTUALIZAR"},
"WHERE": {"en": "WHERE", "ar": "فين", "de": "WO", "fr": "OÙ", "es": "DÓNDE"},
"BROWSE FILES": {"en": "BROWSE FILES", "ar": "اختار ملفات", "de": "DATEIEN", "fr": "FICHIERS", "es": "ARCHIVOS"},
"SELECT": {"en": "SELECT", "ar": "اختار", "de": "WÄHLEN", "fr": "CHOISIR", "es": "ELEGIR"},
"ANOTHER ONE": {"en": "ANOTHER ONE", "ar": "واحد تاني", "de": "NOCH EINS", "fr": "UN AUTRE", "es": "OTRO"},
"ADD DATE": {"en": "ADD DATE", "ar": "ضيف تاريخ", "de": "DATUM HINZU", "fr": "AJOUTER DATE", "es": "AÑADIR FECHA"},
"CHECK": {"en": "CHECK", "ar": "شوف", "de": "PRÜFEN", "fr": "VERIFIER", "es": "MIRAR"},
"NEXT": {"en": "NEXT", "ar": "التالي", "de": "WEITER", "fr": "SUIVANT", "es": "SIGUIENTE"},
"PLAY AGAIN": {"en": "PLAY AGAIN", "ar": "العب تاني", "de": "NOCHMAL", "fr": "REJOUER", "es": "JUGAR OTRA VEZ"},
"ADD LINE": {"en": "ADD LINE", "ar": "ضيف سطر", "de": "ZEILE HINZU", "fr": "AJOUTER LIGNE", "es": "AÑADIR LÍNEA"},
"SAVE CODE": {"en": "SAVE CODE", "ar": "احفظ الكود", "de": "CODE SPEICHERN", "fr": "GARDER LE CODE", "es": "GUARDAR CÓDIGO"},
"MANAGE LINES": {"en": "MANAGE LINES", "ar": "ظبط السطور", "de": "ZEILEN", "fr": "LIGNES", "es": "LÍNEAS"},
"SLIDESHOW  ON": {"en": "SLIDESHOW  ON", "ar": "عرض الصور  شغال", "de": "DIASHOW  AN", "fr": "DIAPORAMA  ON", "es": "FOTOS  ON"},
"MUSIC  ON": {"en": "MUSIC  ON", "ar": "الموسيقى  شغالة", "de": "MUSIK  AN", "fr": "MUSIQUE  ON", "es": "MÚSICA  ON"},
"SOUNDS  ON": {"en": "SOUNDS  ON", "ar": "الصوت  شغال", "de": "TÖNE  AN", "fr": "SONS  ON", "es": "SONIDOS  ON"},
"USE THIS": {"en": "USE THIS", "ar": "استخدم ده", "de": "NEHMEN", "fr": "PRENDRE", "es": "USAR"},
"today's question": {"en": "today's question", "ar": "سؤال النهاردة", "de": "die Frage von heute", "fr": "la question du jour", "es": "la pregunta de hoy"},
"what is what": {"en": "what is what", "ar": "ايه ده وايه ده", "de": "was ist was", "fr": "c'est quoi quoi", "es": "qué es qué"},
"her words": {"en": "her words", "ar": "كلامها", "de": "ihre Worte", "fr": "ses mots", "es": "sus palabras"},
"letters to Jody": {"en": "letters to Jody", "ar": "رسايل ليها", "de": "Briefe an sie", "fr": "lettres pour elle", "es": "cartas para ella"},
"why I love her": {"en": "why I love her", "ar": "ليه بحبها", "de": "warum ich sie liebe", "fr": "pourquoi je l'aime", "es": "por qué la amo"},
"add a question": {"en": "add a question", "ar": "ضيف سؤال", "de": "Frage hinzufügen", "fr": "ajouter une question", "es": "añadir pregunta"},
"our timeline": {"en": "our timeline", "ar": "حكايتنا", "de": "unsere Zeit", "fr": "notre histoire", "es": "nuestra historia"},
"our mood today": {"en": "our mood today", "ar": "مزاجنا النهاردة", "de": "Stimmung heute", "fr": "humeur du jour", "es": "ánimo de hoy"},
"special dates": {"en": "special dates", "ar": "تواريخ مهمة", "de": "wichtige Tage", "fr": "dates importantes", "es": "fechas importantes"},
"find the pairs": {"en": "find the pairs", "ar": "لاقي الأزواج", "de": "Paare finden", "fr": "trouve les paires", "es": "busca las parejas"},
"repeat after me": {"en": "repeat after me", "ar": "قول ورايا", "de": "sprich nach", "fr": "répète", "es": "repite"},
"a small drawing and one line for every part": {"en": "a small drawing and one line for every part", "ar": "رسمة صغيرة وسطر لكل حتة", "de": "eine Zeichnung und eine Zeile", "fr": "un dessin et une ligne", "es": "un dibujo y una línea"},
"nothing yet": {"en": "nothing yet", "ar": "لسه مفيش حاجة", "de": "noch nichts", "fr": "rien encore", "es": "nada aún"},
"nothing saved yet": {"en": "nothing saved yet", "ar": "لسه مفيش حاجة محفوظة", "de": "noch nichts gespeichert", "fr": "rien d'enregistré", "es": "nada guardado"},
"your pictures": {"en": "your pictures", "ar": "صورك", "de": "deine Bilder", "fr": "tes photos", "es": "tus fotos"},
"looking...": {"en": "looking...", "ar": "بيدور...", "de": "suche...", "fr": "je cherche...", "es": "buscando..."},
"where the app looked": {"en": "where the app looked", "ar": "البرنامج دور فين", "de": "wo gesucht wurde", "fr": "où l'app a cherché", "es": "dónde buscó la app"},
"tap a letter to copy it": {"en": "tap a letter to copy it", "ar": "دوس على حرف تنقله", "de": "Buchstabe antippen", "fr": "touche une lettre", "es": "toca una letra"},
"no letters yet": {"en": "no letters yet", "ar": "لسه مفيش رسايل", "de": "noch keine Briefe", "fr": "pas encore de lettres", "es": "aún no hay cartas"},
"add your first reason": {"en": "add your first reason", "ar": "اكتب اول سبب", "de": "erster Grund", "fr": "premier motif", "es": "primer motivo"},
"no reasons yet": {"en": "no reasons yet", "ar": "لسه مفيش اسباب", "de": "noch keine Gründe", "fr": "pas encore de motifs", "es": "aún no hay motivos"},
"no questions yet": {"en": "no questions yet", "ar": "لسه مفيش اسئلة", "de": "noch keine Fragen", "fr": "pas encore de questions", "es": "aún no hay preguntas"},
"press start": {"en": "press start", "ar": "دوس ابدأ", "de": "START drücken", "fr": "appuie sur START", "es": "pulsa EMPEZAR"},
"the words under your days counter on the home screen": {"en": "the words under your days counter on the home screen", "ar": "الكلام اللي تحت عداد الأيام", "de": "die Worte unter dem Zähler", "fr": "les mots sous le compteur", "es": "las palabras bajo el contador"},
"no custom lines yet": {"en": "no custom lines yet", "ar": "لسه مفيش سطور", "de": "noch keine Zeilen", "fr": "pas encore de lignes", "es": "aún no hay líneas"},
"tap a picture to include it or leave it out": {"en": "tap a picture to include it or leave it out", "ar": "دوس على الصورة تحطها او تشيلها", "de": "Bild antippen", "fr": "touche une photo", "es": "toca una foto"},
"your answer": {"en": "your answer", "ar": "جوابك", "de": "deine Antwort", "fr": "ta réponse", "es": "tu respuesta"},
"the message": {"en": "the message", "ar": "الرسالة", "de": "die Nachricht", "fr": "le message", "es": "el mensaje"},
"one line about today": {"en": "one line about today", "ar": "سطر عن النهاردة", "de": "eine Zeile zu heute", "fr": "une ligne sur aujourd'hui", "es": "una línea de hoy"},
"something she said": {"en": "something she said", "ar": "حاجة قالتها", "de": "etwas, das sie sagte", "fr": "un mot d'elle", "es": "algo que dijo"},
"write a letter": {"en": "write a letter", "ar": "اكتب رسالة", "de": "Brief schreiben", "fr": "écris une lettre", "es": "escribe una carta"},
"write a reason": {"en": "write a reason", "ar": "اكتب سبب", "de": "Grund schreiben", "fr": "écris un motif", "es": "escribe un motivo"},
"what is it": {"en": "what is it", "ar": "ايه ده", "de": "was ist das", "fr": "c'est quoi", "es": "qué es"},
"day": {"en": "day", "ar": "يوم", "de": "Tag", "fr": "jour", "es": "día"},
"month": {"en": "month", "ar": "شهر", "de": "Monat", "fr": "mois", "es": "mes"},
"the question": {"en": "the question", "ar": "السؤال", "de": "die Frage", "fr": "la question", "es": "la pregunta"},
"the answer": {"en": "the answer", "ar": "الجواب", "de": "die Antwort", "fr": "la réponse", "es": "la respuesta"},
"something we want to do": {"en": "something we want to do", "ar": "حاجة عايزين نعملها", "de": "etwas, das wir wollen", "fr": "quelque chose à faire", "es": "algo que queremos"},
"what happened": {"en": "what happened", "ar": "حصل ايه", "de": "was passiert ist", "fr": "ce qui s'est passé", "es": "qué pasó"},
"write a new line": {"en": "write a new line", "ar": "اكتب سطر جديد", "de": "neue Zeile", "fr": "nouvelle ligne", "es": "línea nueva"},
"new code": {"en": "new code", "ar": "كود جديد", "de": "neuer Code", "fr": "nouveau code", "es": "código nuevo"},
"your secret line": {"en": "your secret line", "ar": "سطرك السري", "de": "deine geheime Zeile", "fr": "ta ligne secrète", "es": "tu línea secreta"},
"choose your language": {"en": "choose your language", "ar": "اختار اللغة", "de": "Sprache wählen", "fr": "choisis la langue", "es": "elige el idioma"},
"hi there": {"en": "hi there", "ar": "اهلا بيك", "de": "hallo", "fr": "salut", "es": "hola"},
"let's set it up in a minute": {"en": "let's set it up in a minute", "ar": "هظبطلك كل حاجة في دقيقة", "de": "in einer Minute eingerichtet", "fr": "on configure en une minute", "es": "lo configuramos en un minuto"},
"are you": {"en": "are you", "ar": "انت", "de": "bist du", "fr": "tu es", "es": "eres"},
"A BOY": {"en": "A BOY", "ar": "ولد", "de": "JUNGE", "fr": "GARCON", "es": "CHICO"},
"A GIRL": {"en": "A GIRL", "ar": "بنت", "de": "MÄDCHEN", "fr": "FILLE", "es": "CHICA"},
"her name": {"en": "her name", "ar": "اسمها", "de": "ihr Name", "fr": "son nom", "es": "su nombre"},
"his name": {"en": "his name", "ar": "اسمه", "de": "sein Name", "fr": "son nom", "es": "su nombre"},
"the day you started": {"en": "the day you started", "ar": "يوم ما بدأتوا", "de": "euer Anfang", "fr": "le jour du début", "es": "el día que empezó"},
"START": {"en": "START", "ar": "ابدأ", "de": "START", "fr": "COMMENCER", "es": "EMPEZAR"},
"write her name first": {"en": "write her name first", "ar": "اكتب اسمها الاول", "de": "erst den Namen", "fr": "écris son nom", "es": "escribe su nombre"},
"date like 2026-11-21": {"en": "date like 2026-11-21", "ar": "التاريخ زي 2026-11-21", "de": "Datum wie 2026-11-21", "fr": "date comme 2026-11-21", "es": "fecha como 2026-11-21"},
"pick a boy or a girl first": {"en": "pick a boy or a girl first", "ar": "اختار ولد ولا بنت الاول", "de": "erst Junge oder Mädchen", "fr": "choisis garçon ou fille", "es": "elige chico o chica"},
"enter our code": {"en": "enter our code", "ar": "اكتب الكود", "de": "unser Code", "fr": "notre code", "es": "nuestro código"},
"OPEN": {"en": "OPEN", "ar": "افتح", "de": "ÖFFNEN", "fr": "OUVRIR", "es": "ABRIR"},
"not that one": {"en": "not that one", "ar": "مش ده", "de": "nicht der", "fr": "pas celui-là", "es": "no es ese"},
"days together": {"en": "days together", "ar": "ايام مع بعض", "de": "Tage zusammen", "fr": "jours ensemble", "es": "días juntos"},
"memory of the day": {"en": "memory of the day", "ar": "ذكرى اليوم", "de": "Erinnerung des Tages", "fr": "souvenir du jour", "es": "recuerdo del día"},
"ANOTHER LINE": {"en": "ANOTHER LINE", "ar": "جملة تانية", "de": "NEUE ZEILE", "fr": "AUTRE PHRASE", "es": "OTRA FRASE"},
"MISS YOU": {"en": "MISS YOU", "ar": "وحشتني", "de": "VERMISSE DICH", "fr": "TU ME MANQUES", "es": "TE EXTRAÑO"},
"EMPTY THE JAR": {"en": "EMPTY THE JAR", "ar": "فضي البرطمان", "de": "GLAS LEEREN", "fr": "VIDER LE BOCAL", "es": "VACIAR EL FRASCO"},
"TAP AGAIN TO EMPTY": {"en": "TAP AGAIN TO EMPTY", "ar": "دوس تاني تفضيه", "de": "NOCHMAL ZUM LEEREN", "fr": "RETAPE POUR VIDER", "es": "TOCA OTRA VEZ"},
"TAP AGAIN TO CLEAR": {"en": "TAP AGAIN TO CLEAR", "ar": "دوس تاني للمسح", "de": "NOCHMAL ZUM LÖSCHEN", "fr": "RETAPE POUR EFFACER", "es": "TOCA OTRA VEZ"},
"MEMORIES": {"en": "MEMORIES", "ar": "ذكريات", "de": "ERINNERUNGEN", "fr": "SOUVENIRS", "es": "RECUERDOS"},
"LETTERS": {"en": "LETTERS", "ar": "رسايل", "de": "BRIEFE", "fr": "LETTRES", "es": "CARTAS"},
"REASONS": {"en": "REASONS", "ar": "اسباب", "de": "GRÜNDE", "fr": "RAISONS", "es": "RAZONES"},
"DATES": {"en": "DATES", "ar": "تواريخ", "de": "DATEN", "fr": "DATES", "es": "FECHAS"},
"QUIZ": {"en": "QUIZ", "ar": "كويز", "de": "QUIZ", "fr": "QUIZ", "es": "QUIZ"},
"WISHLIST": {"en": "WISHLIST", "ar": "امنيات", "de": "WUNSCHLISTE", "fr": "ENVIES", "es": "DESEOS"},
"GAMES": {"en": "GAMES", "ar": "العاب", "de": "SPIELE", "fr": "JEUX", "es": "JUEGOS"},
"LOVE LINES": {"en": "LOVE LINES", "ar": "جمل حب", "de": "LIEBESZEILEN", "fr": "PHRASES", "es": "FRASES"},
"MORE": {"en": "MORE", "ar": "اكتر", "de": "MEHR", "fr": "PLUS", "es": "MÁS"},
"SETTINGS": {"en": "SETTINGS", "ar": "الاعدادات", "de": "EINSTELLUNGEN", "fr": "RÉGLAGES", "es": "AJUSTES"},
"LOCK": {"en": "LOCK", "ar": "قفل", "de": "SPERREN", "fr": "VERROU", "es": "BLOQUEO"},
"HOME": {"en": "HOME", "ar": "الرئيسية", "de": "START", "fr": "ACCUEIL", "es": "INICIO"},
"BACK": {"en": "BACK", "ar": "رجوع", "de": "ZURÜCK", "fr": "RETOUR", "es": "ATRÁS"},
"SAVE": {"en": "SAVE", "ar": "احفظ", "de": "SPEICHERN", "fr": "ENREGISTRER", "es": "GUARDAR"},
"ADD": {"en": "ADD", "ar": "ضيف", "de": "HINZU", "fr": "AJOUTER", "es": "AÑADIR"},
"DELETE": {"en": "DELETE", "ar": "امسح", "de": "LÖSCHEN", "fr": "SUPPRIMER", "es": "BORRAR"},
"CLEAR ALL": {"en": "CLEAR ALL", "ar": "امسح الكل", "de": "ALLES LÖSCHEN", "fr": "TOUT EFFACER", "es": "BORRAR TODO"},
"DONE": {"en": "DONE", "ar": "خلصت", "de": "FERTIG", "fr": "FINI", "es": "LISTO"},
"CANCEL": {"en": "CANCEL", "ar": "الغاء", "de": "ABBRECHEN", "fr": "ANNULER", "es": "CANCELAR"},
"PHOTO": {"en": "PHOTO", "ar": "صورة", "de": "FOTO", "fr": "PHOTO", "es": "FOTO"},
"our memories": {"en": "our memories", "ar": "ذكرياتنا", "de": "unsere Erinnerungen", "fr": "nos souvenirs", "es": "nuestros recuerdos"},
"write a memory": {"en": "write a memory", "ar": "اكتب ذكرى", "de": "Erinnerung schreiben", "fr": "écris un souvenir", "es": "escribe un recuerdo"},
"letters": {"en": "letters", "ar": "رسايل", "de": "Briefe", "fr": "lettres", "es": "cartas"},
"reasons": {"en": "reasons", "ar": "اسباب", "de": "Gründe", "fr": "raisons", "es": "razones"},
"dates": {"en": "dates", "ar": "تواريخ", "de": "Daten", "fr": "dates", "es": "fechas"},
"quiz": {"en": "quiz", "ar": "كويز", "de": "Quiz", "fr": "quiz", "es": "quiz"},
"things to do together": {"en": "things to do together", "ar": "حاجات نعملها مع بعض", "de": "was wir zusammen machen", "fr": "à faire ensemble", "es": "cosas juntos"},
"games": {"en": "games", "ar": "العاب", "de": "Spiele", "fr": "jeux", "es": "juegos"},
"more": {"en": "more", "ar": "اكتر", "de": "mehr", "fr": "plus", "es": "más"},
"settings": {"en": "settings", "ar": "الاعدادات", "de": "Einstellungen", "fr": "réglages", "es": "ajustes"},
"love lines": {"en": "love lines", "ar": "جمل حب", "de": "Liebeszeilen", "fr": "phrases", "es": "frases"},
"time capsule": {"en": "time capsule", "ar": "كبسولة وقت", "de": "Zeitkapsel", "fr": "capsule", "es": "cápsula"},
"one line a day": {"en": "one line a day", "ar": "سطر كل يوم", "de": "eine Zeile am Tag", "fr": "une ligne par jour", "es": "una línea al día"},
"draw": {"en": "draw", "ar": "ارسم", "de": "Zeichnen", "fr": "dessiner", "es": "dibujar"},
"TIME CAPSULE": {"en": "TIME CAPSULE", "ar": "كبسولة وقت", "de": "ZEITKAPSEL", "fr": "CAPSULE", "es": "CÁPSULA"},
"ONE LINE A DAY": {"en": "ONE LINE A DAY", "ar": "سطر كل يوم", "de": "ZEILE AM TAG", "fr": "UNE LIGNE", "es": "UNA LÍNEA"},
"DRAW": {"en": "DRAW", "ar": "ارسم", "de": "ZEICHNEN", "fr": "DESSINER", "es": "DIBUJAR"},
"CHOOSE PHOTOS": {"en": "CHOOSE PHOTOS", "ar": "اختار صور", "de": "FOTOS WÄHLEN", "fr": "CHOISIR PHOTOS", "es": "ELEGIR FOTOS"},
"CHANGE MUSIC": {"en": "CHANGE MUSIC", "ar": "غير المزيكا", "de": "MUSIK ÄNDERN", "fr": "CHANGER MUSIQUE", "es": "CAMBIAR MÚSICA"},
"home photos": {"en": "home photos", "ar": "صور الرئيسية", "de": "Startfotos", "fr": "photos d'accueil", "es": "fotos de inicio"},
"music": {"en": "music", "ar": "مزيكا", "de": "Musik", "fr": "musique", "es": "música"},
"sounds": {"en": "sounds", "ar": "اصوات", "de": "Töne", "fr": "sons", "es": "sonidos"},
"colours": {"en": "colours", "ar": "الالوان", "de": "Farben", "fr": "couleurs", "es": "colores"},
"danger": {"en": "danger", "ar": "خطر", "de": "Gefahr", "fr": "danger", "es": "peligro"},
"CLEAR ALL DATA": {"en": "CLEAR ALL DATA", "ar": "امسح كل حاجة", "de": "ALLES LÖSCHEN", "fr": "TOUT EFFACER", "es": "BORRAR TODO"},
"language": {"en": "language", "ar": "اللغة", "de": "Sprache", "fr": "langue", "es": "idioma"},
"choose your language": {"en": "choose your language", "ar": "اختار لغتك", "de": "wähle deine Sprache", "fr": "choisis ta langue", "es": "elige tu idioma"},
}


def tr(text):
    entry = TR.get(text)
    if not entry:
        return shape_ar(text) if get_setting("lang", "en") == "ar" else text
    out = entry.get(get_setting("lang", "en"), text)
    return shape_ar(out) if get_setting("lang", "en") == "ar" else out



GUIDE_AR = {
"what is what": "إيه ده إيه",
"a small drawing and one line for every part": "رسمة صغيرة وسطر واحد لكل قسم",
"home": "الرئيسية",
"days together, the memory of the day, a line for her, and the tiles": "أيام مع بعض، ذكرى اليوم، سطر ليها، وكل الأقسام",
"memories": "ذكريات",
"small moments you keep. tap one to read it big": "لحظات صغيرة بتحفظها. دوس على واحدة تقراها كبيرة",
"letters": "رسايل",
"longer messages you write for her": "رسايل طويلة بتكتبها ليها",
"reasons": "أسباب",
"why you love her, one line each": "أسباب بتحبها عشانها، سطر لكل سبب",
"countdown": "العدّاد",
"dates you are waiting for. add as many as you want": "تواريخ مستنيها. زوّد قد ما تحب",
"quiz": "اختبار",
"questions about her. you answer, it says right or wrong": "أسئلة عنها. تجاوب وهو يقول صح ولا غلط",
"mood": "المزاج",
"how you both feel today": "إحساسكو انتو الاتنين النهاردة",
"wishlist": "أمنيات",
"things you want to do together. tap to tick it off": "حاجات عايزين تعملوها مع بعض. دوس تعلّمها",
"timeline": "الأحداث",
"the story of you two, in order": "حكايتكو بالترتيب",
"dates": "تواريخ",
"special dates. it counts the days for each one": "تواريخ مهمة. بيعد الأيام لكل واحدة",
"games": "ألعاب",
"the two games: find the pairs, and repeat after me": "اللعبتين: لاقي الأزواج، وقول ورايا",
"question": "سؤال اليوم",
"one question every day for the two of you": "سؤال كل يوم ليكو انتو الاتنين",
"love lines": "جمل حب",
"the words under the days counter. add your own": "الكلام اللي تحت العدّاد. زوّد بتاعك",
"settings": "الإعدادات",
"her name, the code, the secret line, colours, and wiping everything": "اسمها، الكود، الرسالة السرية، الألوان، ومسح كل حاجة",
}

for _k, _v in GUIDE_AR.items():
    _e = TR.get(_k)
    if _e is None:
        TR[_k] = {"en": _k, "ar": _v, "de": _k, "fr": _k, "es": _k}
    else:
        _e["ar"] = _v


LINES_AR = {
"I love you, {}": ("بحبك يا {}", "Ich liebe dich, {}", "Je t'aime, {}", "Te quiero, {}"),
"Every day I love you a little more": ("كل يوم بحبك أكتر شوية", "Jeden Tag liebe ich dich mehr", "Chaque jour je t'aime un peu plus", "Cada día te quiero más"),
"You are the best thing that ever happened to me": ("انتي أحلى حاجة حصلتلي", "Du bist das Beste, was mir passiert ist", "Tu es la meilleure chose qui me soit arrivée", "Eres lo mejor que me ha pasado"),
"I miss you even when we just talked": ("وحشتيني حتى لو لسه كلمتك", "Ich vermisse dich, kaum aufgelegt", "Tu me manques même après t'avoir parlé", "Te extraño aunque acabemos de hablar"),
"You made me a better person": ("انتي خلتيني إنسان أحسن", "Du hast mich zu einem besseren Menschen gemacht", "Tu m'as rendu meilleur", "Me hiciste mejor persona"),
"I hope every day ends with you": ("يارب كل يوم يخلص وانتي معايا", "Jeder Tag soll mit dir enden", "J'aimerais que chaque jour finisse avec toi", "Ojalá cada día acabe contigo"),
"You are my favourite part of the day": ("احلى حاجة في يومي", "Du bist mein liebster Teil des Tages", "Tu es mon moment préféré de la journée", "Eres mi parte favorita del día"),
"Still the same me, still crazy about you": ("لسه زي ما أنا، لسه مجنون بيكي", "Immer noch ich, immer noch verrückt nach dir", "Toujours moi, toujours fou de toi", "Sigo siendo yo, sigo loco por ti"),
"letters to {}": ("رسايل لـ {}", "Briefe an {}", "lettres pour {}", "cartas para {}"),
}

for _k, _vals in LINES_AR.items():
    TR[_k] = {"en": _k, "ar": _vals[0], "de": _vals[1], "fr": _vals[2], "es": _vals[3]}

class Decor(object):
    pass


def decorate(widget, radius=18, bg=None, border=None, shadow=0.22):
    d = Decor()
    bg = bg if bg else CARD
    with widget.canvas.before:
        d.sh_col = Color(0, 0, 0, shadow)
        d.sh = RoundedRectangle(radius=[radius])
        d.col = Color(*bg)
        d.rect = RoundedRectangle(radius=[radius])
        d.bd_col = Color(*(border if border else BORDER))
        d.bd = Line(rounded_rectangle=(0, 0, 1, 1, radius), width=1)

    def sync(*a):
        w, h = widget.width, widget.height
        r = min(radius, max(2.0, min(w, h) / 2.0 - 0.5))
        d.sh.pos = (widget.x + 1, widget.y - 5)
        d.sh.size = (w, h)
        d.sh.radius = [r]
        d.rect.pos = widget.pos
        d.rect.size = (w, h)
        d.rect.radius = [r]
        d.bd.rounded_rectangle = (widget.x, widget.y, w, h, r)

    widget.bind(pos=sync, size=sync)
    sync()
    return d

# ---------------- widgets ----------------

class Heart(ButtonBehavior, FloatLayout):
    scale = NumericProperty(1.0)

    def __init__(self, **kw):
        kw.setdefault("size_hint", (1, None))
        kw.setdefault("height", 120)
        super().__init__(**kw)
        self.group = InstructionGroup()
        self.canvas.add(self.group)
        self.bind(pos=self.redraw, size=self.redraw, scale=self.redraw)
        self.redraw()
        a1 = Animation(scale=1.13, d=1.0, t="in_out_sine")
        a2 = Animation(scale=1.0, d=1.0, t="in_out_sine")
        anim = a1 + a2
        anim.repeat = True
        anim.start(self)

    def redraw(self, *args):
        self.group.clear()
        s = min(self.width, self.height) * 0.85 * self.scale
        self.group.add(Color(PINK[0], PINK[1], PINK[2], 0.13))
        add_heart(self.group, self.center_x, self.center_y, s * 1.22)
        self.group.add(Color(PINK[0], PINK[1], PINK[2], 0.10))
        add_heart(self.group, self.center_x, self.center_y, s * 1.42)
        self.group.add(Color(*PINK))
        add_heart(self.group, self.center_x, self.center_y, s)


PILL_SOUNDS = {"BACK": "back", "X": "delete", "CLEAR ALL": "delete",
               "DELETE": "delete", "SAVE": "save", "SAVE CODE": "save",
               "ADD": "save", "START": "start", "SPIN": "sparkle",
               "COPY": "copy", "ANOTHER LINE": "open", "OPEN": "open",
               "SHOW": "open", "DONE": "save", "BLANK": "delete"}


class Pill(ButtonBehavior, BoxLayout):
    def __init__(self, text="", bg=None, fg=None, height=58,
                 font_size=16, radius=None, sound="auto", **kw):
        raw_text = text
        kw.setdefault("size_hint", (1, None))
        kw["height"] = height
        super().__init__(**kw)
        bg = bg or ACCENT
        fg = fg or LIGHT
        self._bg = bg
        self._radius = height / 2.0 if radius is None else radius
        self.dec = decorate(self, radius=int(self._radius), bg=bg,
                            border=(1, 1, 1, 0.12), shadow=0.25)
        self.col = self.dec.col
        if sound == "auto":
            sound = PILL_SOUNDS.get((raw_text or "").strip().upper(), "tap")
        self.sound = sound
        text = tr(text)
        self.lbl = Label(text=text, font_size=font_size, bold=True, color=fg)
        self.add_widget(self.lbl)

    def set_bg(self, color):
        self._bg = color
        self.col.rgba = color

    def set_text(self, text):
        self.lbl.text = text

    def on_press(self):
        play_sound(getattr(self, "sound", "tap"))
        self.col.rgba = (min(1, self._bg[0] * 1.35),
                         min(1, self._bg[1] * 1.35),
                         min(1, self._bg[2] * 1.35), self._bg[3])

    def on_release(self):
        self.col.rgba = self._bg



def field_get(inp):
    try:
        return getattr(inp, "_raw", None) if getattr(inp, "_raw", None) is not None else inp.text
    except Exception:
        return ""


def field_set(inp, val):
    try:
        val = "" if val is None else str(val)
        inp._raw = val
        inp._shaping = True
        try:
            inp.text = val if inp.focus else shape_ar(val)
        finally:
            inp._shaping = False
    except Exception:
        try:
            inp.text = val
        except Exception:
            pass


class Field(BoxLayout):
    def __init__(self, hint="", input_type="number", multiline=False, halign="center",
                 font_size=26, bold=True, height=76, padding=None, **kw):
        hint = tr(hint)
        kw.setdefault("size_hint", (1, None))
        kw["height"] = height
        super().__init__(**kw)
        self.dec = decorate(self, radius=20, bg=CARD, border=(1, 0.45, 0.65, 0.24))
        opts = dict(multiline=multiline, input_type=input_type, halign=halign,
                    font_size=font_size, hint_text=hint,
                    background_normal="", background_active="",
                    background_color=(0, 0, 0, 0),
                    foreground_color=LIGHT, cursor_color=PINK,
                    hint_text_color=MUTED,
                    padding=padding if padding else [0, max(4, int((height - font_size * 1.5) / 2))])
        if FONT_PATH and has_arabic(hint):
            opts["font_name"] = "ArabicFont"
        elif bold and os.path.exists(BOLD_FONT):
            opts["font_name"] = BOLD_FONT
        self.input = TextInput(**opts)
        self.input._raw = ""
        self.input._shaping = False

        def _changed(inst, val):
            if getattr(inst, "_shaping", False):
                return
            inst._raw = val

        def _focus(inst, val):
            inst._shaping = True
            try:
                if val:
                    inst.text = inst._raw
                else:
                    inst._raw = inst.text
                    inst.text = shape_ar(inst.text)
            finally:
                inst._shaping = False

        self.input.bind(text=_changed, focus=_focus)
        self.add_widget(self.input)


class Bar(FloatLayout):
    value = NumericProperty(0.0)

    def __init__(self, **kw):
        kw.setdefault("size_hint", (1, None))
        kw.setdefault("height", 12)
        super().__init__(**kw)
        with self.canvas:
            self.glow_col = Color(PINK[0], PINK[1], PINK[2], 0.16)
            self.glow = RoundedRectangle(radius=[9])
            self.track_col = Color(*CARD2)
            self.track = RoundedRectangle(radius=[6])
            self.fill_col = Color(*PINK)
            self.fill = RoundedRectangle(radius=[6])
        self.bind(pos=self.redraw, size=self.redraw, value=self.redraw)

    def set_value(self, v):
        self.value = max(0.0, min(100.0, v))

    def animate_to(self, v):
        Animation(value=max(0.0, min(100.0, v)), d=0.9, t="out_quad").start(self)

    def redraw(self, *args):
        self.track.pos = self.pos
        self.track.size = self.size
        w = max(2.0, self.width * self.value / 100.0)
        self.fill.pos = self.pos
        self.fill.size = (w, self.height)
        self.glow.pos = (self.x - 3, self.y - 4)
        self.glow.size = (w + 6, self.height + 8)


class CheckDot(Widget):
    """Empty circle, or a filled circle with a tick drawn in it."""

    def __init__(self, done=False, **kw):
        kw.setdefault("size_hint", (None, 1))
        kw.setdefault("width", 28)
        super().__init__(**kw)
        self.done = done
        with self.canvas:
            self.c_ring = Color(1, 1, 1, 0.22)
            self.ring = Line(width=1.4)
            self.c_fill = Color(*PINK)
            self.fill = Ellipse()
            self.c_tick = Color(0.09, 0.03, 0.06, 1)
            self.tick = Line(width=2.0, points=[])
        self.bind(pos=self.redraw, size=self.redraw)
        self.redraw()

    def redraw(self, *args):
        cx, cy = self.center_x, self.center_y
        r = min(self.width, self.height) * 0.38
        self.ring.circle = (cx, cy, r)
        if self.done:
            self.c_fill.a = 1
            self.fill.pos = (cx - r, cy - r)
            self.fill.size = (2 * r, 2 * r)
            self.c_tick.a = 1
            self.tick.points = [cx - r * 0.46, cy + r * 0.02,
                                cx - r * 0.12, cy - r * 0.38,
                                cx + r * 0.52, cy + r * 0.44]
        else:
            self.c_fill.a = 0
            self.fill.size = (0, 0)
            self.c_tick.a = 0
            self.tick.points = []


class WishRow(BoxLayout):
    """A wishlist line: tap it to tick it off, the text gets a line through it."""

    def __init__(self, text, done=False, on_tap=None, on_action=None,
                 height=58, **kw):
        text = tr(text)
        kw.setdefault("size_hint_y", None)
        kw["height"] = height
        kw.setdefault("padding", (12, 8))
        kw.setdefault("spacing", 10)
        super().__init__(**kw)
        self.dec = decorate(self, radius=18)
        self.col = self.dec.col
        self.on_tap = on_tap

        self.check = CheckDot(done)
        self.add_widget(self.check)

        shown = "[s]" + text + "[/s]" if done else text
        self.lbl = Label(text=shown, markup=True, font_size=16,
                         color=MUTED if done else LIGHT,
                         halign="left", valign="middle", line_height=1.2)
        self.lbl.bind(size=lambda w, sz: setattr(w, "text_size", sz))
        self.add_widget(self.lbl)

        if on_action:
            x = Pill("X", bg=DANGER, height=40, font_size=14, sound=None,
                     size_hint=(None, None), width=46, radius=20)
            x.bind(on_release=lambda *a: on_action())
            self.add_widget(x)

        if on_tap:
            self.lbl.bind(on_touch_down=self._touch)
            self.check.bind(on_touch_down=self._touch)

    def _touch(self, widget, touch):
        if widget.collide_point(*touch.pos):
            self.on_tap()
            return True
        return False


class Jar(Widget):
    """A little glass jar that fills with hearts as the counter climbs."""

    FULL_AT = 100

    def __init__(self, count=0, **kw):
        kw.setdefault("size_hint", (None, 1))
        kw.setdefault("width", 52)
        super().__init__(**kw)
        self.count = count
        with self.canvas:
            self.c_glass = Color(1, 1, 1, 0.10)
            self.glass = RoundedRectangle(radius=[12])
            self.c_edge = Color(1, 1, 1, 0.28)
            self.edge = Line(width=1.3)
            self.c_water = Color(*PINK[:3], 0.34)
            self.water = RoundedRectangle(radius=[9])
            self.c_lid = Color(1, 1, 1, 0.30)
            self.lid = RoundedRectangle(radius=[4])
            self.hearts = []
            for _ in range(9):
                self.c_h = Color(*PINK[:3], 0.95)
                g = InstructionGroup()
                self.hearts.append((g, self.c_h))
                self.canvas.add(self.c_h)
                self.canvas.add(g)
        self.bind(pos=self.redraw, size=self.redraw)
        self.redraw()

    def level(self):
        if self.count >= self.FULL_AT:
            return 1.0
        return max(0.0, min(1.0, float(self.count) / float(self.FULL_AT)))

    def jars_full(self):
        return int(self.count // self.FULL_AT)

    def redraw(self, *args):
        w, h = self.size
        x, y = self.pos
        bw = w * 0.86
        bx = x + (w - bw) / 2.0
        by = y + h * 0.06
        bh = h * 0.80
        self.glass.pos = (bx, by)
        self.glass.size = (bw, bh)
        self.edge.rounded_rectangle = (bx, by, bw, bh, 12, 12, 12, 12)
        self.lid.pos = (bx + bw * 0.22, by + bh)
        self.lid.size = (bw * 0.56, max(4, h * 0.07))

        lv = self.level()
        wh = bh * lv
        self.c_water.a = 0.34 if lv > 0 else 0
        self.water.pos = (bx + 2, by + 2)
        self.water.size = (bw - 4, max(0, wh - 4))

        n = int(round(lv * len(self.hearts)))
        for i, (g, col) in enumerate(self.hearts):
            g.clear()
            if i < n:
                col.a = 0.95
                cx = bx + bw * (0.26 + 0.24 * (i % 3))
                cy = by + bh * (0.14 + 0.22 * (i // 3))
                sz = min(bw, bh) * 0.30
                g.add(Ellipse(pos=(cx - 0.21 * sz - sz * 0.23, cy + 0.10 * sz - sz * 0.23),
                              size=(sz * 0.46, sz * 0.46)))
                g.add(Ellipse(pos=(cx + 0.21 * sz - sz * 0.23, cy + 0.10 * sz - sz * 0.23),
                              size=(sz * 0.46, sz * 0.46)))
                g.add(Triangle(points=[cx - 0.44 * sz, cy + 0.12 * sz,
                                       cx + 0.44 * sz, cy + 0.12 * sz,
                                       cx, cy - 0.44 * sz]))
            else:
                col.a = 0


class Row(BoxLayout):
    """Rounded card with a text label and an optional small action pill."""

    def __init__(self, text, action="X", on_action=None, on_tap=None,
                 height=64, font_size=16, color=None, **kw):
        text = tr(text)
        kw.setdefault("size_hint_y", None)
        kw["height"] = height
        kw.setdefault("padding", (16, 10))
        kw.setdefault("spacing", 8)
        super().__init__(**kw)
        self.dec = decorate(self, radius=18)
        self.col = self.dec.col
        self.rect = self.dec.rect
        self.lbl = Label(text=text, font_size=font_size, color=color or LIGHT,
                         halign="left", valign="middle", line_height=1.2)
        self.lbl.bind(size=lambda w, s: setattr(w, "text_size", s))
        self.add_widget(self.lbl)
        self.on_tap = on_tap
        if on_tap:
            self.lbl.bind(on_touch_down=self._touch)
        if action and on_action:
            x = Pill(action, bg=DANGER, height=40, font_size=14, sound=None,
                     size_hint=(None, None), width=46, radius=20)
            x.bind(on_release=lambda *a: on_action())
            self.add_widget(x)

    def _touch(self, widget, touch):
        if widget.collide_point(*touch.pos):
            self.on_tap()


class ButtonBehaviorBox(ButtonBehavior, BoxLayout):
    """A plain tappable box, used for the picture grid."""

    def __init__(self, height=118, **kw):
        kw.setdefault("size_hint", (1, None))
        kw["height"] = height
        kw.setdefault("padding", 1)
        super().__init__(**kw)
        self.dec = decorate(self, radius=10, bg=CARD, border=(1, 1, 1, 0.08),
                            shadow=0.12)
        self.col = self.dec.col

    def on_press(self):
        self.col.rgba = CARD2


class PhotoRow(BoxLayout):
    """A memory that has a picture with it."""

    def __init__(self, name, caption, on_action=None, on_tap=None, **kw):
        kw.setdefault("size_hint_y", None)
        kw["height"] = 92
        kw.setdefault("padding", (10, 10))
        kw.setdefault("spacing", 10)
        super().__init__(**kw)
        self.dec = decorate(self, radius=18)
        self.col = self.dec.col
        thumb = KivyImage(source=photo_thumb(name), size_hint=(None, None),
                          size=(72, 72), allow_stretch=True, keep_ratio=True)
        self.add_widget(thumb)
        box = BoxLayout(orientation="vertical", spacing=2)
        self.lbl = Label(text=caption or "a photo memory", font_size=15, color=LIGHT,
                         halign="left", valign="middle")
        self.lbl.bind(size=lambda w, s: setattr(w, "text_size", s))
        box.add_widget(self.lbl)
        self.add_widget(box)
        self.on_tap = on_tap
        if on_tap:
            thumb.bind(on_touch_down=self._touch)
            self.lbl.bind(on_touch_down=self._touch)
        if on_action:
            x = Pill("X", bg=DANGER, height=40, font_size=14, sound=None,
                     size_hint=(None, None), width=46, radius=20)
            x.bind(on_release=lambda *a: on_action())
            self.add_widget(x)

    def _touch(self, widget, touch):
        if widget.collide_point(*touch.pos):
            self.on_tap()
            return True
        return False


class TwoLine(BoxLayout):
    def __init__(self, top, bottom, on_action=None, height=74, on_tap=None, **kw):
        top = tr(top)
        kw.setdefault("size_hint_y", None)
        kw["height"] = height
        kw.setdefault("padding", (16, 10))
        kw.setdefault("spacing", 6)
        super().__init__(**kw)
        self.dec = decorate(self, radius=18)
        self.col = self.dec.col
        self.rect = self.dec.rect
        box = BoxLayout(orientation="vertical", spacing=2)
        self.lbl_top = Label(text=top, font_size=13, bold=True, color=PINK,
                             halign="left", size_hint=(1, None), height=18)
        self.lbl_top.bind(size=lambda w, s: setattr(w, "text_size", s))
        self.lbl_bottom = Label(text=bottom, font_size=16, color=LIGHT,
                                halign="left", valign="middle")
        self.lbl_bottom.bind(size=lambda w, s: setattr(w, "text_size", s))
        box.add_widget(self.lbl_top)
        box.add_widget(self.lbl_bottom)
        self.add_widget(box)
        self.on_tap = on_tap
        if on_tap:
            self.lbl_bottom.bind(on_touch_down=self._touch)
            self.lbl_top.bind(on_touch_down=self._touch)
        if on_action:
            x = Pill("X", bg=DANGER, height=40, font_size=14, sound=None,
                     size_hint=(None, None), width=46, radius=20)
            x.bind(on_release=lambda *a: on_action())
            self.add_widget(x)

    def _touch(self, widget, touch):
        if self.on_tap and widget.collide_point(*touch.pos):
            self.on_tap()
            return True
        return False


class Card(ButtonBehavior, FloatLayout):
    def __init__(self, kind="heart", **kw):
        super().__init__(**kw)
        self.kind = kind
        self.shown = False
        self.dec = decorate(self, radius=20, bg=CARD, border=(1, 0.45, 0.65, 0.18))
        self.bg_color = self.dec.col
        self.group = InstructionGroup()
        self.canvas.add(self.group)
        self.bind(pos=self.redraw, size=self.redraw)

    def set_bg(self, color):
        self.bg_color.rgba = color

    def redraw(self, *args):
        self.group.clear()
        s = min(self.width, self.height)
        if self.shown:
            col = SHAPE_COLORS.get(self.kind, PINK)
            self.group.add(Color(col[0], col[1], col[2], 0.16))
            add_shape(self.group, self.kind, self.center_x, self.center_y, s * 0.72)
            self.group.add(Color(*col))
            add_shape(self.group, self.kind, self.center_x, self.center_y, s * 0.46)
        else:
            self.group.add(Color(MUTED[0], MUTED[1], MUTED[2], 0.55))
            d = s * 0.11
            self.group.add(Ellipse(pos=(self.center_x - d / 2, self.center_y - d / 2),
                                   size=(d, d)))


class ClearPill(ButtonBehavior, BoxLayout):
    """Two-tap clear button for one saved list."""

    def __init__(self, path, on_clear=None, label="CLEAR ALL", **kw):
        kw.setdefault("size_hint", (1, None))
        kw["height"] = 46
        super().__init__(**kw)
        self.path = path
        self.on_clear = on_clear
        self._armed = False
        self.dec = decorate(self, radius=23, bg=DEEP, border=(1, 0.45, 0.65, 0.20),
                            shadow=0.18)
        self.col = self.dec.col
        self.lbl = Label(text=label, font_size=12, bold=True, color=MUTED)
        self.add_widget(self.lbl)
        self.bind(on_release=self.tap)

    def tap(self, *args):
        play_sound("tap" if not self._armed else "delete")
        if not self._armed:
            self._armed = True
            self.lbl.text = "TAP AGAIN TO CLEAR"
            self.lbl.color = PINK
            Clock.schedule_once(self.disarm, 4)
            return
        save_lines(self.path, [])
        self._armed = False
        self.lbl.text = "CLEAR ALL"
        self.lbl.color = MUTED
        if self.on_clear:
            self.on_clear()

    def disarm(self, dt):
        self._armed = False
        self.lbl.text = "CLEAR ALL"
        self.lbl.color = MUTED


TILE_ICONS = {
    "MEMORIES": "heart", "LETTERS": "circle", "REASONS": "diamond",
    "COUNTDOWN": "triangle", "QUIZ": "diamond", "MOOD": "circle",
    "WISHLIST": "heart", "TIMELINE": "triangle", "DATES": "circle",
    "GAME": "heart", "SIMON": "diamond", "LINES": "triangle",
    "SETTINGS": "circle", "LOCK": "diamond", "LOVE LINES": "heart",
    "GAMES": "triangle", "QUESTION": "circle",
}


class Icon(FloatLayout):
    def __init__(self, kind="heart", color=None, **kw):
        super().__init__(**kw)
        self.kind = kind
        self.color = color or PINK
        self.group = InstructionGroup()
        self.canvas.add(self.group)
        self.bind(pos=self.redraw, size=self.redraw)

    def redraw(self, *args):
        self.group.clear()
        self.group.add(Color(self.color[0], self.color[1], self.color[2], 0.18))
        add_shape(self.group, self.kind, self.center_x, self.center_y,
                  min(self.width, self.height) * 1.05)
        self.group.add(Color(*self.color))
        add_shape(self.group, self.kind, self.center_x, self.center_y,
                  min(self.width, self.height) * 0.72)


class Tile(ButtonBehavior, BoxLayout):
    def __init__(self, text, kind="heart", **kw):
        super().__init__(orientation="vertical", padding=(6, 9), spacing=1, **kw)
        self.dec = decorate(self, radius=18, bg=CARD, border=(1, 0.45, 0.65, 0.14))
        self.col = self.dec.col
        self._bg = CARD
        ic = Icon(kind, PINK, size_hint=(1, None), height=26)
        self.add_widget(ic)
        self.lbl = Label(text=text, font_size=10, bold=True, color=LIGHT,
                         size_hint=(1, None), height=14)
        self.add_widget(self.lbl)

    def on_press(self):
        play_sound("tile")
        self.col.rgba = CARD2
        Animation(rgba=(1, 0.45, 0.65, 0.85), d=0.10).start(self.dec.bd_col)

    def on_release(self):
        self.col.rgba = self._bg
        Animation(rgba=BORDER, d=0.35).start(self.dec.bd_col)


def heading(text, size=13):
    text = tr(text)
    box = BoxLayout(size_hint=(1, None), height=26, spacing=9, padding=(0, 2))
    bar = FloatLayout(size_hint=(None, 1), width=4)
    with bar.canvas:
        Color(*ACCENT)
        r = RoundedRectangle(radius=[2])

    def sync(*a):
        r.pos = (bar.x, bar.y + 2)
        r.size = (bar.width, max(2, bar.height - 4))

    bar.bind(pos=sync, size=sync)
    sync()
    lbl = Label(text=caps(text), font_size=size, bold=True, color=MUTED,
                halign="left", valign="middle")
    lbl.bind(size=lambda w, s: setattr(w, "text_size", s))
    box.add_widget(bar)
    box.add_widget(lbl)
    return box


def gap(h):
    return BoxLayout(size_hint=(1, None), height=h)


def body(text, size=17, color=LIGHT, h=None):
    lbl = Label(text=text, font_size=size, color=color, halign="center", valign="middle",
                size_hint=(1, None), height=h if h else size * 2.2, line_height=1.25)
    lbl.bind(size=lambda w, s: setattr(w, "text_size", (s[0], None)))
    return lbl




PALETTE_KEYS = ["PINK", "ACCENT", "LIGHT", "MUTED", "CARD", "CARD2", "DEEP", "BORDER"]


def palette_now():
    return dict((k, globals().get(k)) for k in PALETTE_KEYS)


def remap_colour(col, pairs):
    if col is None or len(col) < 3:
        return None
    for old, new in pairs:
        if (abs(col[0] - old[0]) < 0.04 and abs(col[1] - old[1]) < 0.04
                and abs(col[2] - old[2]) < 0.04):
            if len(col) == 4:
                return (new[0], new[1], new[2], col[3])
            return (new[0], new[1], new[2])
    return None


def all_widgets(root):
    yield root
    for c in root.children:
        for w in all_widgets(c):
            yield w


def _remap_instr(ins, pairs):
    if isinstance(ins, Color):
        new = remap_colour(tuple(ins.rgba), pairs)
        if new:
            ins.rgba = new
    elif isinstance(ins, InstructionGroup):
        for ch in list(ins.children):
            _remap_instr(ch, pairs)


def recolor_canvas(w, pairs):
    canv = getattr(w, "canvas", None)
    if canv is None:
        return
    for section in (canv.before, canv, canv.after):
        for ins in list(section.children):
            _remap_instr(ins, pairs)


def recolor_tree(root, pairs):
    for w in all_widgets(root):
        try:
            recolor_canvas(w, pairs)
        except Exception:
            pass
        col = getattr(w, "color", None)
        if col is not None:
            new = remap_colour(tuple(col), pairs)
            if new:
                try:
                    w.color = new
                except Exception:
                    pass
        dec = getattr(w, "dec", None)
        if dec is not None:
            for attr in ("col", "bd_col"):
                c = getattr(dec, attr, None)
                if c is None:
                    continue
                new = remap_colour(tuple(c.rgba), pairs)
                if new:
                    c.rgba = new
        bg = getattr(w, "_bg", None)
        if bg is not None:
            new = remap_colour(tuple(bg), pairs)
            if new:
                w._bg = new
        if isinstance(w, (Heart, Icon, Card, Bar, Burst, FloatingHearts)):
            for meth in ("redraw", "draw"):
                f = getattr(w, meth, None)
                if callable(f):
                    try:
                        f()
                    except Exception:
                        pass


def next_occasion():
    cands = []
    hb = her_bday()
    if hb:
        cands.append(("her birthday", hb[0], hb[1]))
    sd = start_date()
    cands.append(("our day", sd.day, sd.month))
    mb = my_bday()
    if mb:
        cands.append(("my birthday", mb[0], mb[1]))
    for line in load_lines(F_DATE):
        parts = line.split("|")
        if len(parts) == 3:
            try:
                cands.append((parts[2], int(parts[0]), int(parts[1])))
            except Exception:
                pass
    best = None
    for name, d, m in cands:
        left = days_until(d, m)
        if best is None or left < best[1]:
            best = (name, left)
    return best


def go(screen, name):
    screen.manager.current = name


apply_theme(get_setting("theme", "pink"))


# ---------------- screens ----------------

class Burst(FloatLayout):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.size_hint = (1, 1)
        self.disabled = True
        self.group = InstructionGroup()
        self.canvas.add(self.group)
        self.parts = []
        self.ev = None
        self.bind(pos=self.draw, size=self.draw)

    def on_touch_down(self, touch):
        return False

    def on_touch_move(self, touch):
        return False

    def on_touch_up(self, touch):
        return False

    def fire(self, cx, cy):
        self.parts = []
        for i in range(9):
            ang = random.uniform(0.3, 2.85)
            sp = random.uniform(0.6, 1.4)
            self.parts.append([cx, cy, math.cos(ang) * sp * 70,
                               math.sin(ang) * sp * 90, 1.0, 9 + random.random() * 9])
        if self.ev:
            self.ev.cancel()
        self.ev = Clock.schedule_interval(self.step, 1 / 24.0)

    def step(self, dt):
        alive = False
        for pt in self.parts:
            pt[0] += pt[2] * dt
            pt[1] += pt[3] * dt
            pt[3] -= 70 * dt
            pt[4] -= dt * 1.1
            if pt[4] > 0:
                alive = True
        self.draw()
        if not alive and self.ev:
            self.ev.cancel()
            self.ev = None
            self.parts = []
            self.draw()

    def draw(self, *a):
        self.group.clear()
        for x, y, vx, vy, life, size in self.parts:
            if life <= 0:
                continue
            self.group.add(Color(PINK[0], PINK[1], PINK[2], min(0.85, life)))
            add_heart(self.group, self.x + x, self.y + y, size)


class Reveal(FloatLayout):
    """Big pink line that appears over the screen and fades away on its own."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.size_hint = (1, 1)
        self.opacity = 0
        self.disabled = True
        with self.canvas.before:
            self.dim_col = Color(0, 0, 0, 0.0)
            self.dim_rect = Rectangle(pos=(0, 0), size=Window.size)
        self.bind(size=self._sync)
        self.lbl = Label(text="", font_size=30, bold=True, color=PINK,
                         halign="center", valign="middle", line_height=1.3,
                         size_hint=(1, None), height=240)
        self.lbl.bind(size=lambda w, s: setattr(w, "text_size", (s[0] * 0.84, None)))
        self.lbl.pos_hint = {"center_x": 0.5, "center_y": 0.5}
        self.add_widget(self.lbl)

    def _sync(self, *a):
        self.dim_rect.pos = (0, 0)
        self.dim_rect.size = Window.size

    def on_touch_down(self, touch):
        return False

    def on_touch_move(self, touch):
        return False

    def on_touch_up(self, touch):
        return False

    def show(self, text):
        play_sound("reveal")
        self.lbl.text = text
        self.lbl.font_size = 26
        self.disabled = False
        self.opacity = 0
        Animation(opacity=1, d=0.5, t="out_quad").start(self)
        Animation(rgba=(0, 0, 0, 0.72), d=0.5).start(self.dim_col)
        Animation(font_size=34, d=1.1, t="out_quad").start(self.lbl)
        Clock.schedule_once(self.out, 3.6)

    def out(self, dt):
        anim = Animation(opacity=0, d=1.5, t="in_quad")
        anim.bind(on_complete=lambda *x: setattr(self, "disabled", True))
        anim.start(self)
        Animation(rgba=(0, 0, 0, 0.0), d=1.5).start(self.dim_col)


def show_reveal(text):
    app = App.get_running_app()
    rv = getattr(app, "reveal", None) if app else None
    if rv:
        rv.show(text)


QUESTIONS = [
    "what was the first thing you noticed about me",
    "when did you know you loved me",
    "what song makes you think of us",
    "what is your favourite day we spent together",
    "where do you want us to be in five years",
    "what do I do that makes you laugh every time",
    "what is the one thing you never told me",
    "what do you miss most when we are apart",
]


class QOTD(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        b = BoxLayout(orientation="vertical", padding=(22, 16), spacing=0)
        b.add_widget(heading("today's question", 13))
        b.add_widget(gap(12))

        self.q = Label(text="", font_size=20, bold=True, color=PINK,
                       halign="center", valign="middle", line_height=1.3,
                       size_hint=(1, None), height=110)
        self.q.bind(size=lambda w, s: setattr(w, "text_size", (s[0] * 0.94, None)))
        b.add_widget(self.q)
        b.add_widget(gap(10))

        self.field = Field(hint="your answer", input_type="text", font_size=16, height=56)
        b.add_widget(self.field)
        b.add_widget(gap(8))

        row = BoxLayout(size_hint=(1, None), height=50, spacing=8)
        save = Pill("SAVE", bg=ACCENT, height=50, font_size=14)
        save.bind(on_release=self.save)
        back = Pill("BACK", bg=CARD, height=50, font_size=14)
        back.bind(on_release=lambda *a: go(self, "home"))
        row.add_widget(save)
        row.add_widget(back)
        b.add_widget(row)
        b.add_widget(gap(10))

        self.saved = Label(text="", font_size=15, color=LIGHT, bold=True,
                           halign="left", valign="top", line_height=1.25,
                           size_hint=(1, None), height=120)
        self.saved.bind(size=lambda w, s: setattr(w, "text_size", (s[0], None)))
        b.add_widget(self.saved)
        b.add_widget(BoxLayout())
        self.add_widget(b)

    def today(self):
        return datetime.now().strftime("%Y-%m-%d")

    def question(self):
        day = datetime.now().timetuple().tm_yday
        return QUESTIONS[day % len(QUESTIONS)]

    def answer_today(self):
        for line in load_lines(F_QOTD):
            parts = line.split("|", 2)
            if len(parts) == 3 and parts[0] == self.today():
                return parts[2]
        return ""

    def on_pre_enter(self, *args):
        self.q.text = self.question()
        ans = self.answer_today()
        self.saved.text = ("your answer: " + ans) if ans else "no answer yet today"
        field_set(self.field.input, "")
        fade(self.q, 0.35)

    def save(self, *args):
        text = field_get(self.field.input).strip()
        if not text:
            return
        append_line(F_QOTD, self.today() + "|" + self.question() + "|" + text)
        self.saved.text = "your answer: " + text
        field_set(self.field.input, "")
        fade(self.saved, 0.4)


GUIDE = [
    ("home", "days together, the memory of the day, a line for her, and the tiles", "home"),
    ("memories", "small moments you keep. tap one to read it big", "memories"),
    ("letters", "longer messages you write for her", "letters"),
    ("reasons", "why you love her, one line each", "reasons"),
    ("countdown", "dates you are waiting for. add as many as you want", "countdown"),
    ("quiz", "questions about her. you answer, it says right or wrong", "quiz"),
    ("mood", "how you both feel today", "mood"),
    ("wishlist", "things you want to do together. tap to tick it off", "wishlist"),
    ("timeline", "the story of you two, in order", "timeline"),
    ("dates", "special dates. it counts the days for each one", "dates"),
    ("games", "the two games: find the pairs, and repeat after me", "games"),
    ("question", "one question every day for the two of you", "question"),
    ("love lines", "the words under the days counter. add your own", "love lines"),
    ("settings", "her name, the code, the secret line, colours, and wiping everything", "settings"),
]


class Glyph(Widget):
    """Small drawn diagram for one part of the app. No image files."""

    def __init__(self, kind, **kw):
        kw.setdefault("size_hint", (None, None))
        kw.setdefault("size", (58, 58))
        super().__init__(**kw)
        self.kind = kind
        self.g = InstructionGroup()
        self.canvas.add(self.g)
        self.bind(pos=self.redraw, size=self.redraw)

    def redraw(self, *args):
        self.g.clear()
        w, h = self.size
        x, y = self.pos
        cx, cy = self.center_x, self.center_y
        k = self.kind

        def col(c, a=1.0):
            self.g.add(Color(c[0], c[1], c[2], a))

        def rr(px, py, pw, ph, r=4, c=None, a=1.0):
            if c is not None:
                col(c, a)
            self.g.add(RoundedRectangle(pos=(px, py), size=(pw, ph), radius=[r]))

        def ln(pts, c=None, a=1.0, wd=1.6):
            if c is not None:
                col(c, a)
            self.g.add(Line(points=pts, width=wd))

        def circ(px, py, d, c=None, a=1.0):
            if c is not None:
                col(c, a)
            self.g.add(Ellipse(pos=(px, py), size=(d, d)))

        lx, ly = x + 4, y + 4
        iw, ih = w - 8, h - 8

        if k == "home":
            col(PINK, 0.9)
            add_shape(self.g, "heart", cx, y + h * 0.66, w * 0.52)
            col(LIGHT, 0.35)
            for i in range(3):
                rr(lx + i * (iw / 3.0) + 1, ly, iw / 3.0 - 4, h * 0.2, 3)
        elif k == "memories":
            col(LIGHT, 0.22)
            rr(lx + 6, ly + 10, iw - 12, ih - 14, 4)
            col(PINK, 0.75)
            rr(lx + 2, ly + 2, iw - 12, ih - 14, 4)
        elif k == "letters":
            col(PINK, 0.75)
            rr(lx + 2, ly + 12, iw - 4, ih - 24, 4)
            ln([lx + 2, ly + ih - 12, cx, cy + 2, lx + iw - 2, ly + ih - 12], LIGHT, 0.8, 1.4)
        elif k == "reasons":
            col(PINK, 0.9)
            add_shape(self.g, "heart", lx + 8, cy, 16)
            for i in range(3):
                yy = y + h * (0.72 - i * 0.24)
                ln([lx + 20, yy, lx + iw - 4, yy], LIGHT, 0.45, 1.6)
        elif k == "countdown":
            col(LIGHT, 0.25)
            rr(lx + 2, ly + 4, iw - 4, ih - 12, 5)
            col(PINK, 0.85)
            rr(lx + 2, ly + ih - 14, iw - 4, 8, 4)
            add_shape(self.g, "heart", cx, cy - 4, w * 0.32)
        elif k == "quiz":
            col(LIGHT, 0.22)
            rr(lx + 2, ly + ih * 0.55, iw - 4, ih * 0.34, 4)
            rr(lx + 2, ly + 2, iw - 4, ih * 0.34, 4)
            ln([lx + 10, ly + ih * 0.72, lx + 15, ly + ih * 0.62, lx + 24, ly + ih * 0.85],
               PINK, 0.95, 2.0)
        elif k == "mood":
            col(PINK, 0.8)
            self.g.add(Line(circle=(cx, cy, iw * 0.42), width=1.8))
            circ(cx - 8, cy + 5, 4, LIGHT, 0.8)
            circ(cx + 4, cy + 5, 4, LIGHT, 0.8)
            ln([cx - 8, cy - 6, cx - 3, cy - 11, cx + 3, cy - 11, cx + 8, cy - 6], LIGHT, 0.8, 1.6)
        elif k == "wishlist":
            for i in range(3):
                yy = y + h * (0.74 - i * 0.24)
                col(PINK, 0.8)
                rr(lx + 4, yy - 4, 9, 9, 2)
                ln([lx + 18, yy + 1, lx + iw - 4, yy + 1], LIGHT, 0.45, 1.6)
        elif k == "timeline":
            ln([cx, ly + 4, cx, ly + ih - 4], LIGHT, 0.35, 1.6)
            for i in range(3):
                circ(cx - 4, y + h * (0.72 - i * 0.24), 8, PINK, 0.9)
        elif k == "dates":
            col(LIGHT, 0.25)
            rr(lx + 2, ly + 2, iw - 4, ih - 10, 5)
            col(PINK, 0.85)
            rr(lx + 2, ly + ih - 14, iw - 4, 8, 4)
            add_shape(self.g, "heart", cx, cy - 4, w * 0.30)
        elif k == "games":
            col(PINK, 0.85)
            rr(lx + 3, ly + ih * 0.54, iw * 0.42, ih * 0.40, 5)
            rr(lx + iw * 0.54, ly + ih * 0.54, iw * 0.42, ih * 0.40, 5)
            col(LIGHT, 0.3)
            rr(lx + 3, ly + 2, iw * 0.42, ih * 0.40, 5)
            rr(lx + iw * 0.54, ly + 2, iw * 0.42, ih * 0.40, 5)
        elif k == "question":
            col(LIGHT, 0.22)
            rr(lx + 2, ly + 10, iw - 4, ih - 20, 6)
            col(PINK, 0.95)
            self.g.add(Triangle(points=[cx - 6, ly + 12, cx + 6, ly + 12, cx - 2, ly + 2]))
            circ(cx - 5, cy + 2, 10, PINK, 0.95)
        elif k == "love lines":
            col(PINK, 0.9)
            add_shape(self.g, "heart", cx, y + h * 0.78, w * 0.26)
            for i, wd in enumerate((0.9, 0.7, 0.5)):
                yy = y + h * (0.48 - i * 0.16)
                ln([lx + 2, yy, lx + 2 + (iw - 6) * wd, yy], LIGHT, 0.45, 1.6)
        elif k == "settings":
            col(PINK, 0.85)
            self.g.add(Line(circle=(cx, cy, iw * 0.30), width=1.8))
            circ(cx - 4, cy - 4, 8, LIGHT, 0.7)
            for i in range(8):
                import math
                ang = i * math.pi / 4
                ln([cx + math.cos(ang) * iw * 0.36, cy + math.sin(ang) * iw * 0.36,
                    cx + math.cos(ang) * iw * 0.46, cy + math.sin(ang) * iw * 0.46], PINK, 0.8, 2.0)
        else:
            col(PINK, 0.85)
            rr(lx + 2, ly + 2, iw - 4, ih - 4, 6)


class GuideRow(BoxLayout):
    """One guide entry: a drawn diagram plus a name and one line."""

    def __init__(self, kind, name, what, **kw):
        kw.setdefault("size_hint_y", None)
        kw["height"] = 96
        kw.setdefault("padding", (12, 10))
        kw.setdefault("spacing", 10)
        super().__init__(**kw)
        self.dec = decorate(self, radius=18)
        self.col = self.dec.col
        self.add_widget(Glyph(kind))
        box = BoxLayout(orientation="vertical", spacing=2)
        top = Label(text=name, font_size=13, bold=True, color=PINK,
                    halign="left", size_hint=(1, None), height=18)
        top.bind(size=lambda w, s: setattr(w, "text_size", s))
        bot = Label(text=what, font_size=13, color=LIGHT, halign="left", valign="middle")
        bot.bind(size=lambda w, s: setattr(w, "text_size", s))
        box.add_widget(top)
        box.add_widget(bot)
        self.add_widget(box)


class Guide(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        b = BoxLayout(orientation="vertical", padding=(22, 16), spacing=0)
        b.add_widget(heading("what is what", 13))
        b.add_widget(gap(4))
        sub = Label(text="a small drawing and one line for every part", font_size=11,
                    color=MUTED, bold=False, halign="left", size_hint=(1, None), height=18)
        b.add_widget(sub)
        b.add_widget(gap(10))

        scroll = ScrollView(bar_width=2)
        self.list = GridLayout(cols=1, spacing=8, size_hint_y=None, padding=(0, 4))
        self.list.bind(minimum_height=self.list.setter("height"))
        for name, what, kind in GUIDE:
            self.list.add_widget(GuideRow(kind, name, what))
        scroll.add_widget(self.list)
        b.add_widget(scroll)
        b.add_widget(gap(8))

        back = Pill("BACK", bg=CARD, height=50, font_size=14)
        row = BoxLayout(size_hint=(1, None), height=50, spacing=8)
        home = Pill("HOME", bg=ACCENT, height=50, font_size=14)
        home.bind(on_release=lambda *a: go(self, "home"))
        back = Pill("BACK", bg=CARD, height=50, font_size=14)
        back.bind(on_release=lambda *a: go(self, "settings"))
        row.add_widget(home)
        row.add_widget(back)
        b.add_widget(row)
        self.add_widget(b)

    def on_pre_enter(self, *args):
        stagger(list(reversed(self.list.children)))

class More(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        b = BoxLayout(orientation="vertical", padding=(26, 20), spacing=0)
        b.add_widget(heading("more", 14))
        b.add_widget(gap(16))
        for label, target in [("TIME CAPSULE", "capsule"), ("ONE LINE A DAY", "diary"),
                              ("DRAW", "draw")]:
            btn = Pill(label, bg=CARD, height=84, font_size=15, radius=22)
            btn.bind(on_release=lambda btn_, t=target: go(self, t))
            b.add_widget(btn)
            b.add_widget(gap(12))
        b.add_widget(BoxLayout())
        back = Pill("BACK", bg=CARD, height=52, font_size=14)
        back.bind(on_release=lambda *a: go(self, "home"))
        b.add_widget(back)
        self.add_widget(b)


class Capsule(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        b = BoxLayout(orientation="vertical", padding=(22, 16), spacing=0)
        b.add_widget(heading("time capsule", 14))
        b.add_widget(gap(6))
        b.add_widget(body("it stays locked until its day", 13, MUTED, 24))
        b.add_widget(gap(8))
        self.field = Field(hint="the message", input_type="text", multiline=True,
                           halign="left", font_size=16, bold=False, height=86,
                           padding=[12, 10])
        b.add_widget(self.field)
        b.add_widget(gap(8))
        self.when = Field(hint=t_fmt("opens on  {}", "2027-02-14"), input_type="text", font_size=15,
                          height=50)
        b.add_widget(self.when)
        b.add_widget(gap(8))
        row = BoxLayout(size_hint=(1, None), height=50, spacing=8)
        add = Pill("ADD", bg=ACCENT, height=50, font_size=14)
        add.bind(on_release=self.add)
        back = Pill("BACK", bg=CARD, height=50, font_size=14)
        back.bind(on_release=lambda *a: go(self, "more"))
        row.add_widget(add)
        row.add_widget(back)
        b.add_widget(row)
        b.add_widget(gap(10))
        scroll = ScrollView(bar_width=2)
        self.list = GridLayout(cols=1, spacing=8, size_hint_y=None, padding=(0, 4))
        self.list.bind(minimum_height=self.list.setter("height"))
        scroll.add_widget(self.list)
        b.add_widget(scroll)
        self.add_widget(b)

    def items(self):
        out = []
        for line in load_lines(F_CAP):
            if "|" in line:
                stamp, text = line.split("|", 1)
                out.append((stamp.strip(), text.strip()))
        out.sort()
        return out

    def on_pre_enter(self, *args):
        self.reload()

    def reload(self):
        self.list.clear_widgets()
        items = self.items()
        if not items:
            self.list.add_widget(Label(text="nothing yet", font_size=14, color=MUTED,
                                       size_hint_y=None, height=40))
            return
        today = datetime.now().date()
        for stamp, text in items:
            try:
                when = datetime.strptime(stamp, "%Y-%m-%d").date()
            except Exception:
                continue
            left = (when - today).days
            if left > 0:
                self.list.add_widget(TwoLine("locked", "opens in " + str(left) + " days",
                                             height=70,
                                             on_tap=lambda: play_sound("locked")))
            else:
                self.list.add_widget(TwoLine(stamp, text, height=76,
                                             on_tap=lambda t=text: show_panel("time capsule", t)))
        stagger(list(reversed(self.list.children)))

    def add(self, *args):
        text = field_get(self.field.input).strip()
        stamp = field_get(self.when.input).strip()
        try:
            datetime.strptime(stamp, "%Y-%m-%d")
        except Exception:
            field_set(self.when.input, "")
            field_set(self.field.input, "date like 2027-02-14")
            return
        if not text:
            return
        append_line(F_CAP, stamp + "|" + text)
        field_set(self.field.input, "")
        field_set(self.when.input, "")
        self.reload()


class Diary(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        b = BoxLayout(orientation="vertical", padding=(22, 16), spacing=0)
        b.add_widget(heading("one line a day", 14))
        b.add_widget(gap(6))
        self.streak = Label(text="", font_size=14, bold=True, color=PINK,
                            size_hint=(1, None), height=24)
        b.add_widget(self.streak)
        b.add_widget(gap(6))
        self.field = Field(hint="one line about today", input_type="text", font_size=16,
                           height=64, halign="left", bold=False, padding=[12, 8])
        b.add_widget(self.field)
        b.add_widget(gap(8))
        row = BoxLayout(size_hint=(1, None), height=50, spacing=8)
        save = Pill("SAVE TODAY", bg=ACCENT, height=50, font_size=13)
        save.bind(on_release=self.save)
        back = Pill("BACK", bg=CARD, height=50, font_size=13)
        back.bind(on_release=lambda *a: go(self, "more"))
        row.add_widget(save)
        row.add_widget(back)
        b.add_widget(row)
        b.add_widget(gap(10))
        scroll = ScrollView(bar_width=2)
        self.list = GridLayout(cols=1, spacing=6, size_hint_y=None, padding=(0, 4))
        self.list.bind(minimum_height=self.list.setter("height"))
        scroll.add_widget(self.list)
        b.add_widget(scroll)
        self.add_widget(b)

    def items(self):
        out = []
        for line in load_lines(F_DIARY):
            if "|" in line:
                stamp, text = line.split("|", 1)
                out.append((stamp.strip(), text.strip()))
        out.sort(reverse=True)
        return out

    def streak_count(self):
        days = set(d for d, t in self.items())
        n = 0
        day = datetime.now().date()
        if day.isoformat() not in days:
            day = day.fromordinal(day.toordinal() - 1)
        while day.isoformat() in days:
            n += 1
            day = day.fromordinal(day.toordinal() - 1)
        return n

    def on_pre_enter(self, *args):
        self.reload()

    def reload(self):
        self.streak.text = str(self.streak_count()) + " days in a row"
        today = datetime.now().strftime("%Y-%m-%d")
        mine = [t for d, t in self.items() if d == today]
        field_set(self.field.input, mine[0] if mine else "")
        self.list.clear_widgets()
        items = self.items()
        if not items:
            self.list.add_widget(Label(text="nothing yet", font_size=14, color=MUTED,
                                       size_hint_y=None, height=40))
            return
        for stamp, text in items[:60]:
            self.list.add_widget(TwoLine(stamp, text, height=70))
        stagger(list(reversed(self.list.children)))

    def save(self, *args):
        text = field_get(self.field.input).strip()
        if not text:
            return
        today = datetime.now().strftime("%Y-%m-%d")
        items = [ln for ln in load_lines(F_DIARY) if not ln.startswith(today + "|")]
        items.append(today + "|" + text)
        save_lines(F_DIARY, items)
        self.reload()


class Words(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        b = BoxLayout(orientation="vertical", padding=(22, 16), spacing=0)
        b.add_widget(heading("her words", 14))
        b.add_widget(gap(8))
        self.quote = Label(text="", font_size=19, bold=True, color=PINK, halign="center",
                         valign="middle", size_hint=(1, None), height=96, line_height=1.3)
        self.quote.bind(size=lambda w, s: setattr(w, "text_size", (s[0] * 0.95, None)))
        b.add_widget(self.quote)
        b.add_widget(gap(8))
        self.field = Field(hint="something she said", input_type="text", font_size=16,
                           height=64, halign="left", bold=False, padding=[12, 8])
        b.add_widget(self.field)
        b.add_widget(gap(8))
        row = BoxLayout(size_hint=(1, None), height=50, spacing=8)
        add = Pill("ADD", bg=ACCENT, height=50, font_size=14)
        add.bind(on_release=self.add)
        back = Pill("BACK", bg=CARD, height=50, font_size=14)
        back.bind(on_release=lambda *a: go(self, "more"))
        row.add_widget(add)
        row.add_widget(back)
        b.add_widget(row)
        b.add_widget(gap(10))
        scroll = ScrollView(bar_width=2)
        self.list = GridLayout(cols=1, spacing=6, size_hint_y=None, padding=(0, 4))
        self.list.bind(minimum_height=self.list.setter("height"))
        scroll.add_widget(self.list)
        b.add_widget(scroll)
        self.add_widget(b)

    def on_pre_enter(self, *args):
        self.reload()

    def reload(self):
        items = load_lines(F_WORDS)
        if items:
            self.quote.text = '"' + random.choice(items) + '"'
        else:
            self.quote.text = "save the things she says"
        self.list.clear_widgets()
        for i, text in enumerate(reversed(items)):
            self.list.add_widget(Row(text, on_action=lambda idx=i: self.remove(idx)))
        stagger(list(reversed(self.list.children)))

    def remove(self, index):
        items = list(reversed(load_lines(F_WORDS)))
        if 0 <= index < len(items):
            items.pop(index)
            save_lines(F_WORDS, list(reversed(items)))
            play_sound("delete")
        self.reload()

    def add(self, *args):
        text = field_get(self.field.input).strip()
        if not text:
            return
        append_line(F_WORDS, text)
        field_set(self.field.input, "")
        self.reload()


class DrawPad(Widget):
    """Finger drawing pad. Strokes are kept as points, so nothing big is stored."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.strokes = []
        self.cur = None
        with self.canvas.before:
            self.bg_col = Color(*CARD2)
            self.bg_rect = RoundedRectangle(radius=[18])
        self.g = InstructionGroup()
        self.canvas.add(self.g)
        self.bind(pos=self.sync, size=self.sync)

    def sync(self, *args):
        self.bg_rect.pos = self.pos
        self.bg_rect.size = self.size
        self.redraw()

    def redraw(self):
        self.g.clear()
        self.g.add(Color(PINK[0], PINK[1], PINK[2], 1))
        for stroke in self.strokes:
            if len(stroke) > 1:
                pts = []
                for nx, ny in stroke:
                    pts += [self.x + nx * self.width, self.y + ny * self.height]
                self.g.add(Line(points=pts, width=2.4, joint="round"))
            elif stroke:
                nx, ny = stroke[0]
                self.g.add(Ellipse(pos=(self.x + nx * self.width - 2,
                                        self.y + ny * self.height - 2), size=(4, 4)))

    def norm(self, pos):
        return ((pos[0] - self.x) / max(1.0, self.width),
                (pos[1] - self.y) / max(1.0, self.height))

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            play_sound("draw")
            self.cur = [self.norm(touch.pos)]
            self.strokes.append(self.cur)
            self.redraw()
            return True
        return super().on_touch_down(touch)

    def on_touch_move(self, touch):
        if self.cur is not None and self.collide_point(*touch.pos):
            self.cur.append(self.norm(touch.pos))
            self.redraw()
            return True
        return super().on_touch_move(touch)

    def on_touch_up(self, touch):
        self.cur = None
        return super().on_touch_up(touch)

    def dump(self):
        parts = []
        for stroke in self.strokes:
            parts.append(";".join("%.3f,%.3f" % (x, y) for x, y in stroke))
        return "|".join(parts)

    def load(self, blob):
        self.strokes = []
        for chunk in blob.split("|"):
            pts = []
            for pair in chunk.split(";"):
                if "," in pair:
                    try:
                        x, y = pair.split(",")
                        pts.append((float(x), float(y)))
                    except Exception:
                        pass
            if pts:
                self.strokes.append(pts)
        self.redraw()


class Draw(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        b = BoxLayout(orientation="vertical", padding=(22, 16), spacing=0)
        b.add_widget(heading("draw", 14))
        b.add_widget(gap(8))
        self.pad = DrawPad(size_hint=(1, None), height=300)
        b.add_widget(self.pad)
        b.add_widget(gap(10))
        self.status = Label(text="", font_size=13, color=MUTED,
                            size_hint=(1, None), height=22)
        b.add_widget(self.status)
        b.add_widget(gap(6))
        row = BoxLayout(size_hint=(1, None), height=50, spacing=8)
        save = Pill("SAVE", bg=ACCENT, height=50, font_size=14)
        save.bind(on_release=self.save)
        new = Pill("NEW", bg=CARD, height=50, font_size=14)
        new.bind(on_release=self.blank)
        row.add_widget(save)
        row.add_widget(new)
        b.add_widget(row)
        b.add_widget(gap(8))
        back = Pill("BACK", bg=CARD, height=50, font_size=14)
        back.bind(on_release=lambda *a: go(self, "more"))
        b.add_widget(back)
        self.add_widget(b)

    def on_pre_enter(self, *args):
        items = load_lines(F_DRAW)
        self.status.text = str(len(items)) + " saved"
        if items:
            self.pad.load(items[-1])

    def blank(self, *args):
        self.pad.strokes = []
        self.pad.redraw()

    def save(self, *args):
        blob = self.pad.dump()
        if not blob:
            return
        append_line(F_DRAW, blob)
        items = load_lines(F_DRAW)
        self.status.text = str(len(items)) + " saved"


class Games(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        b = BoxLayout(orientation="vertical", padding=(26, 20), spacing=0)
        b.add_widget(heading("games", 14))
        b.add_widget(gap(14))
        for label, target in [("FIND THE PAIRS", "game"), ("REPEAT AFTER ME", "simon")]:
            btn = Pill(label, bg=CARD, height=104, font_size=16, radius=24)
            btn.bind(on_release=lambda btn_, t=target: go(self, t))
            b.add_widget(btn)
            b.add_widget(gap(14))
        b.add_widget(BoxLayout())
        back = Pill("BACK", bg=CARD, height=52, font_size=14)
        back.bind(on_release=lambda *a: go(self, "home"))
        b.add_widget(back)
        self.add_widget(b)


class Panel(FloatLayout):
    """Floating detail card that slides over whatever screen is showing."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.size_hint = (1, 1)
        self.opacity = 0
        self.disabled = True
        self._copy_text = ""
        with self.canvas.before:
            self.dim_col = Color(0, 0, 0, 0.0)
            self.dim_rect = Rectangle(pos=(0, 0), size=Window.size)

        self.card = BoxLayout(orientation="vertical", size_hint=(None, None),
                              padding=(24, 20), spacing=10)
        self.dec = decorate(self.card, radius=26, bg=CARD2,
                            border=(1, 0.45, 0.65, 0.40), shadow=0.45)
        self.tl = Label(text="", font_size=12, bold=True, color=PINK,
                        halign="left", size_hint=(1, None), height=20)
        self.tl.bind(size=lambda w, s: setattr(w, "text_size", s))
        self.card.add_widget(self.tl)

        scroll = ScrollView(bar_width=0, do_scroll_x=False)
        self.body = Label(text="", font_size=22, color=LIGHT, halign="left",
                          valign="top", line_height=1.3, size_hint_y=None)
        self.body.bind(width=lambda w, v: setattr(w, "text_size", (v, None)),
                       texture_size=lambda w, v: setattr(w, "height", v[1]))
        scroll.add_widget(self.body)
        self.card.add_widget(scroll)

        row = BoxLayout(size_hint=(1, None), height=46, spacing=8)
        self.copy_btn = Pill("COPY", bg=DEEP, height=46, font_size=12, radius=23)
        self.copy_btn.bind(on_release=self.copy)
        close = Pill("CLOSE", bg=CARD, height=46, font_size=12, radius=23)
        close.bind(on_release=lambda *a: self.hide())
        row.add_widget(self.copy_btn)
        row.add_widget(close)
        self.card.add_widget(row)
        self.add_widget(self.card)
        self.bind(size=self.place)

    def target_size(self):
        w = min(self.width * 0.88, 460)
        need = self.body.texture_size[1] + 210
        h = min(self.height * 0.66, max(240, need))
        return w, h

    def place(self, *a):
        w, h = self.target_size()
        self.card.size = (w, h)
        self.card.pos = (self.x + (self.width - w) / 2, self.y + (self.height - h) / 2)
        self.dim_rect.pos = (0, 0)
        self.dim_rect.size = Window.size

    def show(self, title, body, allow_copy=True):
        play_sound("open")
        self.tl.text = caps(title) if title else ""
        self.body.text = body
        self._copy_text = body
        self.copy_btn.opacity = 1 if allow_copy else 0
        self.copy_btn.disabled = not allow_copy
        self.disabled = False
        Clock.schedule_once(self._pop, 0)
        Animation(opacity=1, d=0.18).start(self)
        Animation(rgba=(0, 0, 0, 0.62), d=0.2).start(self.dim_col)

    def _pop(self, dt):
        w, h = self.target_size()
        self.place()
        self.card.size = (w * 0.92, h * 0.92)
        self.place()
        Animation(size=(w, h), d=0.22, t="out_back").start(self.card)

    def hide(self, *a):
        anim = Animation(opacity=0, d=0.16)
        anim.bind(on_complete=lambda *x: setattr(self, "disabled", True))
        anim.start(self)
        Animation(rgba=(0, 0, 0, 0.0), d=0.16).start(self.dim_col)

    def copy(self, *a):
        if self._copy_text:
            play_sound("copy")
            Clipboard.copy(self._copy_text)
            self.copy_btn.set_text("COPIED")
            Clock.schedule_once(lambda dt: self.copy_btn.set_text("COPY"), 1.4)

    def on_touch_down(self, touch):
        if self.disabled:
            return False
        if not self.card.collide_point(*touch.pos):
            self.hide()
            return True
        return super().on_touch_down(touch)


def show_panel(title, body, allow_copy=True):
    app = App.get_running_app()
    panel = getattr(app, "panel", None) if app else None
    if panel:
        panel.show(title, body, allow_copy)


class FloatingHearts(FloatLayout):
    def __init__(self, count=10, **kw):
        super().__init__(**kw)
        self.group = InstructionGroup()
        self.canvas.add(self.group)
        self.items = []
        for i in range(count):
            self.items.append([random.random(), random.random(),
                               0.015 + random.random() * 0.045,
                               7 + random.random() * 14,
                               0.04 + random.random() * 0.10])
        self.bind(pos=self.draw, size=self.draw)
        Clock.schedule_interval(self.step, 1 / 20.0)

    def on_touch_down(self, touch):
        return False

    def on_touch_move(self, touch):
        return False

    def on_touch_up(self, touch):
        return False

    def step(self, dt):
        for it in self.items:
            it[1] += it[2] * dt
            if it[1] > 1.08:
                it[1] = -0.08
                it[0] = random.random()
        self.draw()

    def draw(self, *a):
        self.group.clear()
        for x, y, sp, size, alpha in self.items:
            self.group.add(Color(PINK[0], PINK[1], PINK[2], alpha))
            add_heart(self.group, self.x + x * self.width,
                      self.y + y * self.height, size * 2.4)


class DecorLayer(FloatLayout):
    """Soft shapes drifting up the screen. Tap one and it pops."""

    def __init__(self, count=12, **kw):
        super().__init__(**kw)
        self.group = InstructionGroup()
        self.canvas.add(self.group)
        self.items = []
        for _ in range(count):
            self.items.append({
                "x": random.random(), "y": random.random(),
                "sp": 0.008 + random.random() * 0.022,
                "size": 16 + random.random() * 26,
                "a": 0.05 + random.random() * 0.09,
                "kind": random.choice(["heart", "circle", "diamond"]),
                "sway": random.random() * 6.28,
            })
        self.bind(pos=self.draw, size=self.draw)
        Clock.schedule_interval(self.step, 1 / 16.0)

    def on_touch_down(self, touch):
        for it in self.items:
            cx, cy = self.place_of(it)
            if abs(touch.x - cx) < 30 and abs(touch.y - cy) < 30:
                play_sound("heart")
                try:
                    app = App.get_running_app()
                    burst = getattr(app, "spark", None)
                    if burst is not None:
                        burst.fire(cx, cy)
                except Exception:
                    pass
                it["y"] = -0.06
                it["x"] = random.random()
                return True
        return False

    def place_of(self, it):
        cx = self.x + (it["x"] + 0.025 * math.sin(it["sway"])) * self.width
        cy = self.y + it["y"] * self.height
        return cx, cy

    def step(self, dt):
        for it in self.items:
            it["y"] += it["sp"] * dt
            it["sway"] += dt * 1.1
            if it["y"] > 1.06:
                it["y"] = -0.06
                it["x"] = random.random()
        self.draw()

    def draw(self, *a):
        self.group.clear()
        for it in self.items:
            cx, cy = self.place_of(it)
            self.group.add(Color(PINK[0], PINK[1], PINK[2], it["a"]))
            add_shape(self.group, it["kind"], cx, cy, it["size"])


LANGS = [("ENGLISH", "en"), ("العربية", "ar"), ("DEUTSCH", "de"),
         ("FRANCAIS", "fr"), ("ESPANOL", "es")]


class Language(Screen):
    """The very first question: which language."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.add_widget(FloatingHearts(size_hint=(1, 1)))
        b = BoxLayout(orientation="vertical", padding=(30, 40), spacing=0)
        b.add_widget(BoxLayout())
        b.add_widget(Heart(height=120))
        b.add_widget(gap(24))
        b.add_widget(Label(text="choose your language", font_size=26, bold=True,
                           color=LIGHT, size_hint=(1, None), height=40))
        b.add_widget(gap(26))
        for label, code in LANGS:
            btn = Pill(label, bg=CARD, height=62, font_size=17, radius=22)
            btn.bind(on_release=lambda btn_, c=code: self.pick(c))
            b.add_widget(btn)
            b.add_widget(gap(12))
        b.add_widget(BoxLayout())
        self.add_widget(b)

    def pick(self, code):
        set_setting("lang", code)
        play_sound("tap")
        app = App.get_running_app()
        target = "home" if get_setting("her_name", "") else "welcome"
        app.rebuild(target)


class Welcome(Screen):
    """First run: ask her name and the day they started."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.add_widget(FloatingHearts(size_hint=(1, 1)))
        b = BoxLayout(orientation="vertical", padding=(28, 24), spacing=0, size_hint_y=None)
        b.add_widget(Heart(height=120))
        b.add_widget(gap(18))
        b.add_widget(Label(text=tr("hi there"), font_size=34, bold=True, color=LIGHT,
                           size_hint=(1, None), height=44))
        b.add_widget(Label(text=tr("let's set it up in a minute"),
                           font_size=15, color=MUTED,
                           size_hint=(1, None), height=24))
        b.add_widget(gap(22))

        b.add_widget(heading("are you", 12))
        b.add_widget(gap(8))
        who = BoxLayout(size_hint=(1, None), height=54, spacing=10)
        self.boy = Pill("A BOY", bg=CARD, height=54, font_size=14)
        self.girl = Pill("A GIRL", bg=CARD, height=54, font_size=14)
        self.boy.bind(on_release=lambda *a: self.set_role("boy"))
        self.girl.bind(on_release=lambda *a: self.set_role("girl"))
        who.add_widget(self.boy)
        who.add_widget(self.girl)
        b.add_widget(who)
        b.add_widget(gap(22))

        self.name_head = heading("her name", 12)
        b.add_widget(self.name_head)
        b.add_widget(gap(8))
        self.name_field = Field(hint="her name", input_type="text", font_size=22, height=64)
        b.add_widget(self.name_field)
        b.add_widget(gap(16))

        b.add_widget(heading("app name", 12))
        b.add_widget(gap(8))
        self.app_field = Field(hint="the app name", input_type="text", font_size=20, height=56)
        b.add_widget(self.app_field)
        b.add_widget(gap(16))

        b.add_widget(heading("your code (4 numbers)", 12))
        b.add_widget(gap(8))
        self.code_field = Field(hint="1234", input_type="number", font_size=22, height=56)
        b.add_widget(self.code_field)
        b.add_widget(gap(22))

        b.add_widget(heading("the day you started", 12))
        b.add_widget(gap(8))
        self.when_field = Field(hint="2026-11-21", input_type="text", font_size=20, height=64)
        b.add_widget(self.when_field)
        b.add_widget(gap(16))

        b.add_widget(heading("her birthday (day/month)", 12))
        b.add_widget(gap(8))
        self.hb_field = Field(hint="8/3", input_type="text", font_size=20, height=56)
        b.add_widget(self.hb_field)
        b.add_widget(gap(14))

        b.add_widget(heading("your birthday (day/month)", 12))
        b.add_widget(gap(8))
        self.mb_field = Field(hint="4/6", input_type="text", font_size=20, height=56)
        b.add_widget(self.mb_field)
        b.add_widget(gap(26))

        start = Pill("START", bg=ACCENT, height=62, font_size=17)
        start.bind(on_release=self.begin)
        b.add_widget(start)
        self.err = Label(text="", font_size=14, bold=True, color=(1, 0.42, 0.48, 1),
                         size_hint=(1, None), height=24)
        b.add_widget(self.err)
        if FONT_ERR:
            dbg = Label(text="font: " + FONT_ERR[:70], font_size=9, color=MUTED,
                        size_hint=(1, None), height=30)
            dbg.bind(size=lambda w, sz: setattr(w, "text_size", sz))
            b.add_widget(dbg)
        b.add_widget(gap(12))
        b.size_hint_y = None
        b.bind(minimum_height=b.setter("height"))
        scroll = ScrollView(bar_width=2)
        scroll.add_widget(b)
        self.add_widget(scroll)

    def on_pre_enter(self, *args):
        field_set(self.when_field.input, get_setting("start", "") or "2026-11-21")
        role = get_setting("role", "")
        if role:
            self.set_role(role, quiet=True)

    def set_role(self, role, quiet=False):
        set_setting("role", role)
        self.boy.set_bg(ACCENT if role == "boy" else CARD)
        self.girl.set_bg(ACCENT if role == "girl" else CARD)
        words = "her name" if role == "boy" else "his name"
        try:
            for child in self.name_head.children:
                if isinstance(child, Label):
                    child.text = words
                    break
        except Exception:
            pass
        self.name_field.input.hint_text = words
        if not quiet:
            play_sound("tap")

    def begin(self, *args):
        if not get_setting("role", ""):
            self.err.text = "pick a boy or a girl first"
            play_sound("wrong")
            return
        name = field_get(self.name_field.input).strip()
        if not name:
            self.err.text = "write her name first"
            play_sound("wrong")
            return
        stamp = field_get(self.when_field.input).strip() or "2026-11-21"
        try:
            y, m, d = [int(x) for x in stamp.replace("/", "-").split("-")]
            datetime(y, m, d)
        except Exception:
            self.err.text = "date like 2026-11-21"
            play_sound("wrong")
            return
        code = field_get(self.code_field.input).strip()
        if len(code) < 4 or not code.isdigit():
            self.err.text = "write a code of 4 numbers or more"
            play_sound("wrong")
            return
        set_setting("code", code)
        set_setting("appname", field_get(self.app_field.input).strip() or name)
        set_setting("her_name", name)
        set_setting("start", "%04d-%02d-%02d" % (y, m, d))
        hb = parse_bday(field_get(self.hb_field.input))
        mb = parse_bday(field_get(self.mb_field.input))
        set_setting("her_bday", "%d/%d" % hb if hb else "")
        set_setting("my_bday", "%d/%d" % mb if mb else "")
        if not get_setting("seen_guide", ""):
            set_setting("seen_guide", "1")
            play_sound("save")
            go(self, "guide")
            return
        play_sound("save")
        self.manager.current = "lock"


class Lock(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.add_widget(FloatingHearts(size_hint=(1, 1)))
        b = BoxLayout(orientation="vertical", padding=(30, 26), spacing=0)

        b.add_widget(BoxLayout())
        b.add_widget(Heart(height=170))
        b.add_widget(gap(16))
        self.title = Label(text="", font_size=54, bold=True, color=LIGHT,
                           size_hint=(1, None), height=70)
        b.add_widget(self.title)
        b.add_widget(heading("enter our code", 12))
        b.add_widget(gap(26))

        self.field = Field(hint="")
        b.add_widget(self.field)
        b.add_widget(gap(14))

        btn = Pill("OPEN", bg=ACCENT, height=62, font_size=18)
        btn.bind(on_release=self.check)
        b.add_widget(btn)

        self.err = Label(text="", font_size=15, bold=True, color=(1, 0.42, 0.48, 1),
                         size_hint=(1, None), height=26)
        b.add_widget(self.err)

        self.add_widget(b)

    def on_pre_enter(self, *args):
        self.title.text = tr(app_title())

    def check(self, *args):
        if not lock_code():
            play_sound("unlock")
            self.manager.current = "home"
            return
        if field_get(self.field.input).strip() == lock_code():
            field_set(self.field.input, "")
            self.err.text = ""
            play_sound("unlock")
            self.manager.current = "home"
        else:
            play_sound("wrong")
            flash(self.err, "not that one", 2)
            field_set(self.field.input, "")


MUSIC = {"snd": None, "name": ""}


def wipe_everything():
    """Back to a fresh install: every saved list, picture, sound and setting."""
    stop_music()
    try:
        for name in os.listdir(DIR):
            if name.startswith("jody_"):
                full = os.path.join(DIR, name)
                try:
                    if os.path.isdir(full):
                        shutil.rmtree(full, ignore_errors=True)
                    else:
                        os.remove(full)
                except Exception:
                    pass
    except Exception:
        pass
    for d in (PHOTO_DIR, THUMB_DIR, SOUND_DIR2, MUSIC_DIR):
        try:
            shutil.rmtree(d, ignore_errors=True)
        except Exception:
            pass
    for key in ("theme", "music", "slides", "music_file", "milestone_heard",
                "her_name", "start", "secret"):
        try:
            set_setting(key, "")
        except Exception:
            pass


def music_file():
    custom = get_setting("music_file", "")
    if custom and os.path.exists(custom):
        return custom
    return os.path.join(MUSIC_DIR, "calm2.wav")


def make_calm_loop():
    """A slow piano-ish arpeggio, written by hand so no audio file is needed."""
    import struct
    import wave
    try:
        if not os.path.isdir(MUSIC_DIR):
            os.makedirs(MUSIC_DIR)
        path = os.path.join(MUSIC_DIR, "calm2.wav")
        if os.path.exists(path) and os.path.getsize(path) > 40000:
            return path
        rate = 16000
        notes = [220.00, 261.63, 329.63, 261.63,
                 174.61, 220.00, 261.63, 220.00,
                 130.81, 196.00, 261.63, 196.00,
                 196.00, 246.94, 293.66, 246.94]
        step = 0.55
        samples = []
        for f in notes:
            n = int(rate * step)
            for i in range(n):
                t = i / float(n)
                env = min(1.0, i / (rate * 0.03)) * ((1.0 - t) ** 2.4)
                v = (0.55 * math.sin(2 * math.pi * f * (i / float(rate)))
                     + 0.22 * math.sin(4 * math.pi * f * (i / float(rate)))
                     + 0.10 * math.sin(6 * math.pi * f * (i / float(rate))))
                samples.append(0.40 * env * v)
        w = wave.open(path, "wb")
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        buf = bytearray()
        for v in samples:
            buf += struct.pack("<h", int(max(-1.0, min(1.0, v)) * 30000))
        w.writeframes(bytes(buf))
        w.close()
        return path
    except Exception:
        return None


def music_on():
    return get_setting("music", "on") == "on"


def start_music():
    if not music_on():
        return
    try:
        from kivy.core.audio import SoundLoader
        if MUSIC["snd"] is not None:
            MUSIC["snd"].stop()
        path = music_file()
        if not path or not os.path.exists(path):
            path = make_calm_loop()
        snd = SoundLoader.load(path) if path else None
        if snd:
            snd.loop = True
            try:
                snd.volume = 0.45
            except Exception:
                pass
            snd.play()
            MUSIC["snd"] = snd
    except Exception:
        pass


def stop_music():
    try:
        if MUSIC["snd"] is not None:
            MUSIC["snd"].stop()
    except Exception:
        pass
    MUSIC["snd"] = None


def photo_caption(name):
    for line in load_lines(F_MEM):
        if line.startswith(PHOTO_TAG):
            parts = line.split("\t")
            if len(parts) > 1 and parts[1] == name:
                return parts[2] if len(parts) > 2 else ""
    return ""


def slideshow_on():
    return get_setting("slides", "on") == "on"


def slideshow_photos():
    """Chosen photos first, otherwise every photo saved with a memory."""
    chosen = [n for n in load_lines(F_SLIDE) if n and os.path.exists(photo_path(n))]
    if chosen:
        return chosen
    out = []
    for line in load_lines(F_MEM):
        if line.startswith(PHOTO_TAG):
            parts = line.split("\t")
            if len(parts) > 1 and os.path.exists(photo_path(parts[1])):
                out.append(parts[1])
    return out


class Home(Screen):
    shown = NumericProperty(0)

    def __init__(self, **kw):
        super().__init__(**kw)
        self.taps = 0
        outer = BoxLayout(orientation="vertical", padding=(22, 16), spacing=0)
        top = BoxLayout(size_hint=(1, None), height=36, spacing=8)
        top.add_widget(BoxLayout())
        help_btn = Pill("what is what", bg=CARD, height=32, font_size=12)
        help_btn.size_hint = (None, None)
        help_btn.width = 150
        help_btn.bind(on_release=lambda *a: go(self, "guide"))
        top.add_widget(help_btn)
        outer.add_widget(top)
        scroll = ScrollView(bar_width=2)
        inner = BoxLayout(orientation="vertical", size_hint_y=None, spacing=0)
        inner.bind(minimum_height=inner.setter("height"))

        self.heart = Heart(height=70)
        self.heart.bind(on_release=self.tap_heart)
        inner.add_widget(self.heart)

        self.slide_box = BoxLayout(orientation="vertical", size_hint=(1, None),
                                   height=0, spacing=4)
        self.slide_frame = BoxLayout(size_hint=(1, 1), padding=(6, 6))
        self.slide_dec = decorate(self.slide_frame, radius=24, bg=CARD,
                                  border=(1, 0.45, 0.65, 0.45), shadow=0.42)
        self.slide_img = KivyImage(allow_stretch=True, keep_ratio=True)
        self.slide_frame.add_widget(self.slide_img)
        self.slide_box.add_widget(self.slide_frame)
        self.slide_cap = Label(text="", font_size=13, bold=True, color=PINK,
                               size_hint=(1, None), height=24,
                               halign="center", valign="middle")
        self.slide_box.add_widget(self.slide_cap)
        inner.add_widget(self.slide_box)

        self.secret = Label(text=get_setting("secret", "I love you more than I can say"),
                            font_size=16, bold=True, color=PINK, opacity=0,
                            halign="center", valign="middle",
                            size_hint=(1, None), height=26)
        inner.add_widget(self.secret)
        inner.add_widget(gap(8))
        inner.add_widget(heading("days together"))

        self.counter = Label(text="0", font_size=82, bold=True, color=LIGHT,
                             size_hint=(1, None), height=96)
        self.counter.bind(on_touch_down=self.copy_counter)
        self.bind(shown=lambda w, v: setattr(self.counter, "text", str(int(v))))
        inner.add_widget(self.counter)

        self.bar = Bar()
        inner.add_widget(self.bar)
        inner.add_widget(gap(8))

        self.mile = Label(text="", font_size=14, bold=True, color=PINK,
                          size_hint=(1, None), height=22)
        inner.add_widget(self.mile)

        self.occasion = Label(text="", font_size=13, color=MUTED,
                              size_hint=(1, None), height=20)
        inner.add_widget(self.occasion)
        inner.add_widget(gap(16))

        self.mem_row = Row("", action="", on_action=None, height=78, font_size=15,
                           on_tap=self.copy_memory)
        inner.add_widget(self.mem_row)
        inner.add_widget(gap(10))

        self.stats = Label(text="", font_size=13, bold=True, color=MUTED,
                           halign="center", size_hint=(1, None), height=22)
        inner.add_widget(self.stats)
        inner.add_widget(gap(14))

        self.msg = Label(text=random.choice(messages_pool()), font_size=21, color=PINK,
                         bold=True,
                         halign="center", valign="middle", line_height=1.25,
                         size_hint=(1, None), height=78)
        self.msg.bind(size=lambda w, s: setattr(w, "text_size", (s[0], None)))
        self.msg.bind(on_touch_down=self._tap_line)
        inner.add_widget(self.msg)
        inner.add_widget(gap(8))

        copy = Pill("ANOTHER LINE", bg=DEEP, height=46, font_size=13, radius=23)
        copy.bind(on_release=self.copy_message)
        inner.add_widget(copy)
        inner.add_widget(gap(10))

        miss_row = BoxLayout(size_hint=(1, None), height=64, spacing=10)
        self.jar = Jar(0)
        miss_row.add_widget(self.jar)
        self.miss = Pill("MISS YOU", bg=CARD, height=52, font_size=14, radius=26,
                         size_hint=(1, None))
        self.miss.bind(on_release=self.tap_miss)
        miss_row.add_widget(self.miss)
        inner.add_widget(miss_row)
        inner.add_widget(gap(6))
        self.empty_jar = Pill("EMPTY THE JAR", bg=DEEP, height=36, font_size=11, radius=18)
        self.empty_jar.bind(on_release=self.tap_empty_jar)
        inner.add_widget(self.empty_jar)
        self._jar_armed = False
        inner.add_widget(gap(16))

        tiles = [("MEMORIES", "memories"), ("LETTERS", "letters"),
                 ("REASONS", "reasons"), ("DATES", "countdown"),
                 ("QUIZ", "quiz"), ("WISHLIST", "wishlist"),
                 ("GAMES", "games"),
                 ("LOVE LINES", "lines"), ("MORE", "more"),
                 ("SETTINGS", "settings"), ("LOCK", "lock")]
        for i in range(0, len(tiles), 2):
            row = BoxLayout(size_hint=(1, None), height=74, spacing=8)
            for label, target in tiles[i:i + 2]:
                tile = Tile(label, TILE_ICONS.get(label, "heart"), size_hint=(1, 1))
                tile.bind(on_release=lambda b, t=target: go(self, t))
                row.add_widget(tile)
            inner.add_widget(row)
            inner.add_widget(gap(8))

        credit = Label(text="by Eltourkey", font_size=10, color=MUTED,
                       size_hint=(1, None), height=20, halign="right", valign="middle")
        credit.bind(size=lambda w, sz: setattr(w, "text_size", sz))
        inner.add_widget(credit)

        scroll.add_widget(inner)
        outer.add_widget(scroll)
        self.add_widget(outer)
        self.burst = Burst()
        self.add_widget(self.burst)

    def on_enter(self, *args):
        Clock.schedule_interval(self.rotate_line, 9)

    def on_leave(self, *args):
        Clock.unschedule(self.rotate_line)
        if getattr(self, "_slide_clock", None) is not None:
            Clock.unschedule(self._slide_clock)
            self._slide_clock = None

    def on_pre_enter(self, *args):
        self.show_miss()
        self.check_milestone()
        self.refresh_slides()
        d = days_together()
        self.shown = 0
        Animation(shown=d, d=0.9, t="out_quad").start(self)
        m = next_milestone(d)
        if m:
            self.bar.animate_to(100.0 * d / m)
            self.mile.text = t_fmt("days to", m - d, m)
            force_font(self.mile)
        else:
            self.bar.animate_to(100)
            self.mile.text = "more than a thousand. still counting"

        mems = load_lines(F_MEM)
        if mems:
            self.mem_row.lbl.text = tr("memory of the day") + "\n" + mem_text(mems[d % len(mems)])
        else:
            self.mem_row.lbl.text = t_fmt("memory of the day\nsave one in memories")

        occ = next_occasion()
        self.occasion.text = t_fmt("{} in {} days", tr_plain(occ[0]), occ[1]) if occ else ""
        force_font(self.occasion)
        self.stats.text = t_fmt("{} memories   {} reasons   {} to do",
                                len(mems), len(load_lines(F_REA)), len(load_lines(F_WISH)))
        force_font(self.stats)
        force_font(self.mem_row.lbl)

    def tap_heart(self, *args):
        self.taps += 1
        try:
            self.burst.fire(self.heart.center_x, self.heart.center_y)
        except Exception:
            pass
        if self.taps >= 5:
            self.taps = 0
            show_reveal(get_setting("secret", "I love you more than I can say"))

    def copy_counter(self, widget, touch):
        play_sound("copy")
        if widget.collide_point(*touch.pos):
            Clipboard.copy(t_fmt("{} days together", days_together()))
        return False

    def copy_memory(self, *args):
        play_sound("copy")
        mems = load_lines(F_MEM)
        if mems:
            show_panel("memory of the day", mem_text(mems[days_together() % len(mems)]))

    def next_line(self):
        items = load_lines(F_MSG)
        pool = list(items)
        for m in MESSAGES:
            if m not in pool:
                pool.append(m)
        if not pool:
            return "I love you"
        others = [x for x in pool if x != self.msg.text]
        return random.choice(others if others else pool)

    def rotate_line(self, dt):
        Animation(opacity=0, d=0.7, t="in_quad").start(self.msg)

        def swap(dt2):
            self.msg.text = self.next_line()
            Animation(opacity=1, d=0.9, t="out_quad").start(self.msg)

        Clock.schedule_once(swap, 0.75)

    def open_line(self, *args):
        show_panel("today's line", self.msg.text)

    def copy_message(self, *args):
        Clipboard.copy(self.msg.text)
        self.msg.text = random.choice(messages_pool())

    def miss_count(self):
        try:
            items = load_lines(F_MISS)
            return int(items[-1]) if items else 0
        except Exception:
            return 0

    def tap_empty_jar(self, *args):
        if not self._jar_armed:
            self._jar_armed = True
            self.empty_jar.set_text("TAP AGAIN TO EMPTY")
            Clock.schedule_once(self.disarm_jar, 4)
            return
        self._jar_armed = False
        self.empty_jar.set_text("EMPTY THE JAR")
        save_lines(F_MISS, ["0"])
        play_sound("delete")
        self.show_miss()

    def disarm_jar(self, dt):
        self._jar_armed = False
        try:
            self.empty_jar.set_text("EMPTY THE JAR")
        except Exception:
            pass

    def rotate_slide(self, dt=None):
        photos = slideshow_photos() if slideshow_on() else []
        if not photos:
            self.slide_box.height = 0
            return
        self.slide_box.height = 250
        self._slide_i = (getattr(self, "_slide_i", -1) + 1) % len(photos)
        name = photos[self._slide_i]
        try:
            self.slide_img.source = photo_path(name)
            cap = photo_caption(name)
            self.slide_cap.text = cap if cap else ""
            self.slide_cap.height = 24 if cap else 0
        except Exception:
            pass

    def refresh_slides(self):
        photos = slideshow_photos() if slideshow_on() else []
        if not photos:
            self.slide_box.height = 0
            self.slide_img.source = ""
            return
        if getattr(self, "_slide_clock", None) is None:
            self._slide_clock = Clock.schedule_interval(self.rotate_slide, 6)
        self.rotate_slide()

    def check_milestone(self):
        try:
            d = days_together()
        except Exception:
            return
        if d not in (30, 50, 100, 200, 300, 365, 500, 730, 1000):
            return
        if get_setting("milestone_heard", "") == str(d):
            return
        set_setting("milestone_heard", str(d))
        play_sound("milestone")
        try:
            self.burst.fire(self.center_x, self.center_y)
            Clock.schedule_once(
                lambda dt: self.burst.fire(self.width * 0.3, self.height * 0.6), 0.35)
            Clock.schedule_once(
                lambda dt: self.burst.fire(self.width * 0.7, self.height * 0.5), 0.7)
            show_reveal(str(d) + " days")
        except Exception:
            pass

    def show_miss(self):
        n = self.miss_count()
        if n == 1:
            self.miss.set_text(t_fmt("MISS YOU  ·  {} times", 1))
        else:
            self.miss.set_text(t_fmt("MISS YOU  ·  {} times", n))
        try:
            self.jar.count = n
            self.jar.redraw()
        except Exception:
            pass

    def tap_miss(self, *args):
        n = self.miss_count() + 1
        save_lines(F_MISS, [str(n)])
        self.show_miss()
        play_sound("heart")
        try:
            self.burst.fire(self.miss.center_x, self.miss.center_y)
        except Exception:
            pass

    def _tap_line(self, widget, touch):
        if widget.collide_point(*touch.pos):
            self.open_line()
            return True
        return False
        fade(self.msg)


class Memories(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        b = BoxLayout(orientation="vertical", padding=(22, 22), spacing=0)
        b.add_widget(heading("our memories", 14))
        b.add_widget(gap(12))

        self.field = Field(hint="write a memory", input_type="text", multiline=True,
                           halign="left", font_size=17, bold=False, height=104,
                           padding=[14, 12])
        b.add_widget(self.field)
        b.add_widget(gap(10))

        self.pending = None
        self.preview = BoxLayout(size_hint=(1, None), height=0, spacing=10, opacity=0)
        self.preview_img = KivyImage(size_hint=(None, None), size=(64, 64),
                                     allow_stretch=True, keep_ratio=True)
        self.preview_lbl = Label(text="", font_size=13, color=MUTED, halign="left")
        self.preview_lbl.bind(size=lambda w, s: setattr(w, "text_size", s))
        self.preview.add_widget(self.preview_img)
        self.preview.add_widget(self.preview_lbl)
        b.add_widget(self.preview)

        row = BoxLayout(size_hint=(1, None), height=54, spacing=10)
        save = Pill("SAVE", bg=ACCENT, height=54, font_size=15)
        save.bind(on_release=self.save)
        photo = Pill("PHOTO", bg=CARD, height=54, font_size=15)
        photo.bind(on_release=self.open_picker)
        back = Pill("BACK", bg=CARD, height=54, font_size=15)
        back.bind(on_release=lambda *a: go(self, "home"))
        row.add_widget(save)
        row.add_widget(photo)
        row.add_widget(back)
        b.add_widget(row)
        b.add_widget(gap(8))
        b.add_widget(ClearPill(F_MEM, self.reload))
        self.status = Label(text="", font_size=12, color=PINK, bold=True,
                            size_hint=(1, None), height=20)
        b.add_widget(self.status)
        b.add_widget(gap(6))

        scroll = ScrollView(bar_width=2)
        self.list = GridLayout(cols=1, spacing=8, size_hint_y=None, padding=(0, 4))
        self.list.bind(minimum_height=self.list.setter("height"))
        scroll.add_widget(self.list)
        b.add_widget(scroll)
        self.add_widget(b)

    def on_pre_enter(self, *args):
        self.reload()

    def reload(self):
        self.list.clear_widgets()
        items = load_lines(F_MEM)
        if not items:
            self.list.add_widget(Label(text="nothing saved yet", font_size=15,
                                       color=MUTED, size_hint_y=None, height=44))
            return
        for i, item in enumerate(items):
            if item.startswith(PHOTO_TAG):
                parts = item.split("\t")
                name = parts[1] if len(parts) > 1 else ""
                cap = parts[2] if len(parts) > 2 else ""
                self.list.add_widget(PhotoRow(
                    name, cap,
                    on_action=lambda idx=i: self.remove(idx),
                    on_tap=lambda nm=name, c=cap: self.show_big(nm, c)))
            else:
                self.list.add_widget(Row(item, on_action=lambda idx=i: self.remove(idx)))

    def remove(self, index):
        items = load_lines(F_MEM)
        if 0 <= index < len(items):
            items.pop(index)
            save_lines(F_MEM, items)
            play_sound("delete")
        self.reload()

    def say(self, text):
        try:
            self.status.text = text
            Clock.schedule_once(lambda dt: setattr(self.status, "text", ""), 3)
        except Exception:
            pass

    def save(self, *args):
        text = field_get(self.field.input).strip()
        try:
            if self.pending:
                append_line(F_MEM, PHOTO_TAG + self.pending + "\t" + text)
                play_sound("save")
                self.pending = None
                self.preview_img.source = ""
                self.preview_lbl.text = ""
                self.preview.height = 0
                self.preview.opacity = 0
                field_set(self.field.input, "")
                self.say("saved with the picture")
            elif text:
                append_line(F_MEM, text)
                play_sound("save")
                field_set(self.field.input, "")
                self.say("saved")
            else:
                self.say("write something first")
                return
        except Exception as e:
            self.say("could not save: " + str(e)[:36])
        self.reload()

    def open_picker(self, *args):
        import threading
        content = BoxLayout(orientation="vertical", spacing=6, padding=6)

        title = Label(text="your pictures", font_size=15, bold=True, color=PINK,
                      size_hint=(1, None), height=26)
        content.add_widget(title)
        self.pick_note = Label(text="looking...", font_size=12,
                               color=MUTED, size_hint=(1, None), height=20)
        content.add_widget(self.pick_note)

        scroll = ScrollView(bar_width=2)
        grid = GridLayout(cols=3, spacing=4, size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        scroll.add_widget(grid)
        content.add_widget(scroll)

        bar = BoxLayout(size_hint=(1, None), height=48, spacing=8)
        cancel = Pill("CANCEL", bg=CARD, height=48, font_size=13)
        again = Pill("REFRESH", bg=CARD, height=48, font_size=13)
        where = Pill("WHERE", bg=CARD, height=48, font_size=13)
        bar.add_widget(cancel)
        bar.add_widget(again)
        bar.add_widget(where)
        content.add_widget(bar)

        pop = Popup(title="", content=content, size_hint=(0.97, 0.92),
                    background="", background_color=(0.08, 0.03, 0.11, 0.99),
                    separator_height=0, border=(10, 10, 10, 10))

        state = {"ready": [], "paths": [], "shown": 0, "scanning": True,
                 "note": "looking...", "gen": 0}

        def choose(path):
            try:
                self.pick_note.text = "saving the picture..."
            except Exception:
                pass
            name = save_photo(path)
            pop.dismiss()
            play_sound("photo" if name else "wrong")
            if name:
                self.pending = name
                self.preview_img.source = photo_thumb(name)
                self.preview_lbl.text = "picture ready. write what happened, then SAVE"
                self.preview.height = 64
                self.preview.opacity = 1
            else:
                self.preview_lbl.text = "could not read that picture"

        def tile(path, thumb):
            holder = ButtonBehaviorBox(height=118)
            if thumb:
                holder.add_widget(KivyImage(source=thumb, allow_stretch=True,
                                            keep_ratio=True, size_hint=(1, 1)))
            else:
                holder.add_widget(Label(text="...", font_size=11, color=MUTED))
            holder.bind(on_release=lambda *a, pth=path: choose(pth))
            return holder

        def pump(dt):
            added = 0
            while state["ready"] and added < 3:
                path, thumb = state["ready"].pop(0)
                grid.add_widget(tile(path, thumb))
                state["shown"] += 1
                added += 1
            if state["scanning"] or state["ready"]:
                self.pick_note.text = state["note"] + "  " + str(state["shown"]) + " pictures"
                Clock.schedule_once(pump, 0.06)
            else:
                self.pick_note.text = str(state["shown"]) + " pictures"
                if state["shown"] == 0:
                    self.pick_note.text = "no pictures found. tap WHERE to see why"

        def progress(done_dirs, total_dirs, found):
            state["note"] = "looking... " + str(done_dirs) + "/" + str(total_dirs) + " folders"

        def work():
            paths = scan_photos(progress=progress)
            state["note"] = "making thumbnails..."
            for path in paths:
                if state["gen"] != gen_at_start[0]:
                    return
                state["ready"].append((path, thumb_for(path)))
            state["scanning"] = False

        gen_at_start = [state["gen"]]

        def start_scan(*a):
            state["gen"] += 1
            gen_at_start[0] = state["gen"]
            state["ready"] = []
            state["shown"] = 0
            state["scanning"] = True
            state["note"] = "looking..."
            grid.clear_widgets()
            Clock.schedule_once(pump, 0.05)
            threading.Thread(target=work, daemon=True).start()

        cancel.bind(on_release=lambda *a: pop.dismiss())
        again.bind(on_release=start_scan)
        where.bind(on_release=lambda *a: self.photo_help())
        pop.open()

        cached = cached_photos()
        if cached:
            state["scanning"] = False
            state["note"] = "last time"
            for path in cached[:48]:
                state["ready"].append((path, thumb_for(path)))
            Clock.schedule_once(pump, 0.05)
        else:
            start_scan()

    def photo_help(self, *args):
        content = BoxLayout(orientation="vertical", spacing=8, padding=10)
        head = Label(text="where the app looked", font_size=14, bold=True, color=PINK,
                     size_hint=(1, None), height=24)
        content.add_widget(head)
        scroll = ScrollView(bar_width=2)
        body = Label(text=photo_report(), font_size=11, color=LIGHT, halign="left",
                     valign="top", size_hint_y=None)
        body.bind(width=lambda w, v: setattr(w, "text_size", (v, None)))
        body.bind(texture_size=lambda w, v: setattr(w, "height", v[1]))
        scroll.add_widget(body)
        content.add_widget(scroll)
        bar = BoxLayout(size_hint=(1, None), height=48, spacing=8)
        close = Pill("CLOSE", bg=CARD, height=48, font_size=13)
        browse = Pill("BROWSE FILES", bg=ACCENT, height=48, font_size=12)
        bar.add_widget(close)
        bar.add_widget(browse)
        content.add_widget(bar)
        pop = Popup(title="", content=content, size_hint=(0.96, 0.8),
                    background="", background_color=(0.08, 0.03, 0.11, 0.99),
                    separator_height=0, border=(10, 10, 10, 10))
        close.bind(on_release=lambda *a: pop.dismiss())
        browse.bind(on_release=lambda *a: (pop.dismiss(), self.file_picker()))
        pop.open()

    def file_picker(self, *args):
        content = BoxLayout(orientation="vertical", spacing=8, padding=8)
        chooser = FileChooserListView(path=pick_photo_dir(),
                                      filters=["*.jpg", "*.jpeg", "*.png", "*.webp", "*.bmp"])
        content.add_widget(chooser)
        bar = BoxLayout(size_hint=(1, None), height=48, spacing=8)
        cancel = Pill("CANCEL", bg=CARD, height=48, font_size=14)
        pick = Pill("SELECT", bg=ACCENT, height=48, font_size=14)
        bar.add_widget(cancel)
        bar.add_widget(pick)
        content.add_widget(bar)
        pop = Popup(title="pick a file", content=content, size_hint=(0.96, 0.9),
                    background="", background_color=(0.08, 0.03, 0.11, 0.99),
                    separator_height=0, border=(10, 10, 10, 10))

        def do_pick(*a):
            sel = chooser.selection
            if not sel:
                return
            name = save_photo(sel[0])
            pop.dismiss()
            play_sound("photo" if name else "wrong")
            if name:
                self.pending = name
                self.preview_img.source = photo_thumb(name)
                self.preview_lbl.text = "picture ready. write what happened, then SAVE"
                self.preview.height = 64
                self.preview.opacity = 1
            else:
                self.preview_lbl.text = "could not read that picture"

        cancel.bind(on_release=lambda *a: pop.dismiss())
        pick.bind(on_release=do_pick)
        pop.open()

    def show_big(self, name, caption):
        content = BoxLayout(orientation="vertical", spacing=6, padding=6)
        content.add_widget(KivyImage(source=photo_path(name), allow_stretch=True,
                                     keep_ratio=True))
        cap = Label(text=caption or "", font_size=15, color=LIGHT, size_hint=(1, None),
                    height=48)
        content.add_widget(cap)
        close = Pill("CLOSE", bg=CARD, height=48, font_size=14)
        content.add_widget(close)
        pop = Popup(title="", content=content, size_hint=(0.95, 0.9))
        close.bind(on_release=lambda *a: pop.dismiss())
        pop.open()


class Letters(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        b = BoxLayout(orientation="vertical", padding=(22, 22), spacing=0)
        b.add_widget(heading(t_fmt("letters to {}", her_name()), 14))
        b.add_widget(gap(12))

        self.field = Field(hint="write a letter", input_type="text", multiline=True,
                           halign="left", font_size=17, bold=False, height=120,
                           padding=[14, 12])
        b.add_widget(self.field)
        b.add_widget(gap(10))

        self.status = Label(text="tap a letter to copy it", font_size=13, color=MUTED,
                            size_hint=(1, None), height=22)
        b.add_widget(self.status)

        row = BoxLayout(size_hint=(1, None), height=54, spacing=10)
        save = Pill("SAVE", bg=ACCENT, height=54, font_size=15)
        save.bind(on_release=self.save)
        back = Pill("BACK", bg=CARD, height=54, font_size=15)
        back.bind(on_release=lambda *a: go(self, "home"))
        row.add_widget(save)
        row.add_widget(back)
        b.add_widget(row)
        b.add_widget(gap(8))
        b.add_widget(ClearPill(F_LET, self.reload))
        b.add_widget(gap(12))

        scroll = ScrollView(bar_width=2)
        self.list = GridLayout(cols=1, spacing=8, size_hint_y=None, padding=(0, 4))
        self.list.bind(minimum_height=self.list.setter("height"))
        scroll.add_widget(self.list)
        b.add_widget(scroll)
        self.add_widget(b)

    def on_pre_enter(self, *args):
        self.reload()

    def reload(self):
        self.list.clear_widgets()
        items = load_lines(F_LET)
        if not items:
            self.list.add_widget(Label(text="no letters yet", font_size=15,
                                       color=MUTED, size_hint_y=None, height=44))
            return
        for i, item in enumerate(items):
            self.list.add_widget(Row(item, action="X", on_action=lambda idx=i: self.remove(idx),
                                     on_tap=lambda t=item: self.copy(t), height=76))

    def copy(self, text):
        Clipboard.copy(text)
        flash(self.status, "copied, paste it in whatsapp", 2.5)

    def remove(self, index):
        items = load_lines(F_LET)
        if 0 <= index < len(items):
            items.pop(index)
            save_lines(F_LET, items)
            play_sound("delete")
        self.reload()

    def save(self, *args):
        text = field_get(self.field.input).strip()
        if text:
            append_line(F_LET, text)
            field_set(self.field.input, "")
            self.reload()


class Reasons(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        b = BoxLayout(orientation="vertical", padding=(22, 18), spacing=0)
        b.add_widget(heading("why I love her", 14))
        b.add_widget(gap(14))

        self.big = Label(text="add your first reason", font_size=21, bold=True,
                         color=LIGHT, halign="center", valign="middle", line_height=1.3,
                         size_hint=(1, None), height=120)
        self.big.bind(size=lambda w, s: setattr(w, "text_size", (s[0], None)))
        b.add_widget(self.big)
        b.add_widget(gap(10))

        again = Pill("ANOTHER ONE", bg=ACCENT, height=56, font_size=16)
        again.bind(on_release=self.spin)
        b.add_widget(again)
        b.add_widget(gap(14))

        self.field = Field(hint="write a reason", input_type="text", font_size=18,
                           height=58)
        b.add_widget(self.field)
        b.add_widget(gap(8))

        row = BoxLayout(size_hint=(1, None), height=52, spacing=8)
        add = Pill("ADD", bg=CARD, height=52, font_size=16)
        add.bind(on_release=self.add)
        back = Pill("BACK", bg=CARD, height=52, font_size=16)
        back.bind(on_release=lambda *a: go(self, "home"))
        row.add_widget(add)
        row.add_widget(back)
        b.add_widget(row)
        b.add_widget(gap(8))
        b.add_widget(ClearPill(F_REA, self.reload))
        b.add_widget(gap(10))

        scroll = ScrollView(bar_width=2)
        self.list = GridLayout(cols=1, spacing=8, size_hint_y=None, padding=(0, 4))
        self.list.bind(minimum_height=self.list.setter("height"))
        scroll.add_widget(self.list)
        b.add_widget(scroll)
        self.add_widget(b)

    def on_pre_enter(self, *args):
        self.reload()

    def reload(self):
        items = load_lines(F_REA)
        self.list.clear_widgets()
        if not items:
            self.big.text = "add your first reason"
            self.list.add_widget(Label(text="no reasons yet", font_size=16, color=MUTED,
                                       size_hint_y=None, height=40))
            return
        self.big.text = random.choice(items)
        for i, item in enumerate(items):
            self.list.add_widget(Row(item, on_action=lambda idx=i: self.remove(idx), height=58))
        stagger(list(reversed(self.list.children)))

    def spin(self, *args):
        items = load_lines(F_REA)
        if not items:
            return
        play_sound("sparkle")
        pick = random.choice(items)
        if len(items) > 1 and pick == self.big.text:
            pick = random.choice(items)
        self.big.text = pick
        fade(self.big, 0.3)

    def remove(self, index):
        items = load_lines(F_REA)
        if 0 <= index < len(items):
            items.pop(index)
            save_lines(F_REA, items)
            play_sound("delete")
        self.reload()

    def add(self, *args):
        text = field_get(self.field.input).strip()
        if text:
            append_line(F_REA, text)
            field_set(self.field.input, "")
            self.reload()
            self.spin()


class Countdown(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        b = BoxLayout(orientation="vertical", padding=(22, 16), spacing=0)
        b.add_widget(heading("dates", 13))
        b.add_widget(gap(6))

        self.big = Label(text="--", font_size=72, bold=True, color=LIGHT,
                         size_hint=(1, None), height=86)
        b.add_widget(self.big)
        self.big_name = Label(text="nothing yet", font_size=14, bold=True, color=PINK,
                              size_hint=(1, None), height=20)
        b.add_widget(self.big_name)
        b.add_widget(gap(10))

        self.field_name = Field(hint="what is it", input_type="text", font_size=15, height=52)
        b.add_widget(self.field_name)
        b.add_widget(gap(8))

        row = BoxLayout(size_hint=(1, None), height=52, spacing=8)
        self.d = Field(hint="day", height=52, font_size=22)
        self.m = Field(hint="month", height=52, font_size=22)
        row.add_widget(self.d)
        row.add_widget(self.m)
        b.add_widget(row)
        b.add_widget(gap(8))

        row2 = BoxLayout(size_hint=(1, None), height=48, spacing=8)
        add = Pill("ADD DATE", bg=ACCENT, height=48, font_size=13)
        add.bind(on_release=self.add)
        back = Pill("BACK", bg=CARD, height=48, font_size=13)
        back.bind(on_release=lambda *a: go(self, "home"))
        row2.add_widget(add)
        row2.add_widget(back)
        b.add_widget(row2)
        b.add_widget(gap(8))
        b.add_widget(ClearPill(F_CDOWN, self.reload))
        b.add_widget(gap(10))

        scroll = ScrollView(bar_width=2)
        self.list = GridLayout(cols=1, spacing=8, size_hint_y=None, padding=(0, 4))
        self.list.bind(minimum_height=self.list.setter("height"))
        scroll.add_widget(self.list)
        b.add_widget(scroll)
        self.add_widget(b)

    def items(self):
        out = []
        for line in load_lines(F_CDOWN):
            parts = line.split("|")
            if len(parts) == 3:
                try:
                    out.append((parts[2], int(parts[0]), int(parts[1])))
                except Exception:
                    pass
        out.sort(key=lambda it: days_until(it[1], it[2]))
        return out

    def custom(self):
        out = []
        for line in load_lines(F_DATE):
            parts = line.split("|")
            if len(parts) == 3:
                try:
                    out.append((parts[2], int(parts[0]), int(parts[1])))
                except Exception:
                    pass
        return out

    def all_rows(self):
        rows = []
        for i, (name, day, month) in enumerate(self.items()):
            rows.append((name, day, month, "c", i))
        sd = start_date()
        hb = her_bday()
        if hb:
            rows.append(("her birthday", hb[0], hb[1], "f", -1))
        rows.append(("our day", sd.day, sd.month, "f", -1))
        mb = my_bday()
        if mb:
            rows.append(("my birthday", mb[0], mb[1], "f", -1))
        for i, (name, day, month) in enumerate(self.custom()):
            rows.append((name, day, month, "d", i))
        rows.sort(key=lambda r: days_until(r[1], r[2]))
        return rows

    def on_pre_enter(self, *args):
        self.reload()

    def reload(self):
        rows = self.all_rows()
        if rows:
            name, day, month = rows[0][0], rows[0][1], rows[0][2]
            self.big.text = str(days_until(day, month))
            self.big_name.text = name
        else:
            self.big.text = "--"
            self.big_name.text = "add one below"
        self.list.clear_widgets()
        for name, day, month, kind, idx in rows:
            left = days_until(day, month)
            label = "in " + str(left) + " days"
            if kind == "c":
                self.list.add_widget(TwoLine(name, label, height=70,
                                             on_action=lambda i=idx: self.remove(i),
                                             on_tap=lambda i=idx: self.open(i)))
            elif kind == "d":
                self.list.add_widget(TwoLine(name, label, height=70,
                                             on_action=lambda i=idx: self.remove_custom(i)))
            else:
                self.list.add_widget(TwoLine(name, label, height=70))
        stagger(list(reversed(self.list.children)))
        fade(self.big)

    def remove_custom(self, index):
        items = load_lines(F_DATE)
        if 0 <= index < len(items):
            items.pop(index)
            save_lines(F_DATE, items)
            play_sound("delete")
        self.reload()

    def open(self, index):
        items = self.items()
        if 0 <= index < len(items):
            name, day, month = items[index]
            left = days_until(day, month)
            show_panel(name, str(left) + " days", allow_copy=False)

    def remove(self, index):
        items = load_lines(F_CDOWN)
        parsed = self.items()
        if 0 <= index < len(parsed):
            name, day, month = parsed[index]
            target = str(day) + "|" + str(month) + "|" + name
            if target in items:
                items.remove(target)
                save_lines(F_CDOWN, items)
                play_sound("delete")
        self.reload()

    def add(self, *args):
        name = field_get(self.field_name.input).strip()
        try:
            day = int(field_get(self.d.input).strip())
            month = int(field_get(self.m.input).strip())
            datetime(2027, month, day)
        except Exception:
            self.big_name.text = "day and month, like 21 and 11"
            return
        if not name:
            name = "our date"
        append_line(F_CDOWN, str(day) + "|" + str(month) + "|" + name)
        field_set(self.field_name.input, "")
        field_set(self.d.input, "")
        field_set(self.m.input, "")
        self.reload()


class Quiz(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        b = BoxLayout(orientation="vertical", padding=(22, 18), spacing=0)

        top = BoxLayout(size_hint=(1, None), height=34, spacing=8)
        lbl = Label(text=caps("know her"), font_size=14, bold=True,
                    color=MUTED, halign="left")
        lbl.bind(size=lambda w, s: setattr(w, "text_size", s))
        top.add_widget(lbl)
        self.score = Label(text="0/0", font_size=14, bold=True, color=PINK,
                           size_hint=(None, None), width=56, height=34)
        top.add_widget(self.score)
        plus = Pill("+", bg=CARD, height=34, font_size=20, radius=17,
                    size_hint=(None, None), width=44)
        plus.bind(on_release=lambda *a: go(self, "quizadd"))
        top.add_widget(plus)
        b.add_widget(top)
        b.add_widget(gap(16))

        self.q = Label(text="", font_size=20, bold=True, color=LIGHT,
                       halign="center", valign="middle", line_height=1.25,
                       size_hint=(1, None), height=100)
        self.q.bind(size=lambda w, s: setattr(w, "text_size", (s[0], None)))
        b.add_widget(self.q)
        b.add_widget(gap(10))

        self.ans = Field(hint="your answer", input_type="text", font_size=19, height=66)
        b.add_widget(self.ans)
        b.add_widget(gap(10))

        row = BoxLayout(size_hint=(1, None), height=54, spacing=8)
        check = Pill("CHECK", bg=ACCENT, height=54, font_size=15)
        check.bind(on_release=self.check)
        nxt = Pill("NEXT", bg=CARD, height=54, font_size=15)
        nxt.bind(on_release=self.next_question)
        row.add_widget(check)
        row.add_widget(nxt)
        b.add_widget(row)

        self.status = Label(text="", font_size=15, bold=True, color=PINK,
                            size_hint=(1, None), height=30)
        b.add_widget(self.status)
        b.add_widget(BoxLayout())

        back = Pill("BACK", bg=CARD, height=52, font_size=15)
        back.bind(on_release=lambda *a: go(self, "home"))
        b.add_widget(back)
        self.add_widget(b)

        self.current = None
        self.right = 0
        self.asked = 0
        self.answered = False

    def pairs(self):
        out = []
        for line in load_lines(F_QUIZ):
            if "|" in line:
                q, a = line.split("|", 1)
                out.append((q.strip(), a.strip()))
        return out

    def on_pre_enter(self, *args):
        self.right = 0
        self.asked = 0
        self.next_question()

    def next_question(self, *args):
        items = self.pairs()
        if not items:
            self.q.text = "no questions yet. press + to add one"
            self.current = None
            self.status.text = ""
            return
        self.current = random.choice(items)
        self.answered = False
        self.q.text = self.current[0]
        field_set(self.ans.input, "")
        self.score.text = str(self.right) + "/" + str(self.asked)
        self.status.text = ""
        fade(self.q, 0.3)

    def check(self, *args):
        if not self.current:
            return
        given = field_get(self.ans.input).strip().lower()
        if not given or self.answered:
            return
        self.answered = True
        self.asked += 1
        if given == self.current[1].lower():
            self.right += 1
            play_sound("correct")
            flash(self.status, "right. " + self.current[1], 3)
        else:
            play_sound("wrong")
            flash(self.status, "no, it is: " + self.current[1], 3.5)
        self.score.text = str(self.right) + "/" + str(self.asked)
        Animation(font_size=20, d=0.15).start(self.score)
        Clock.schedule_once(lambda dt: Animation(font_size=14, d=0.25).start(self.score), 0.2)


class QuizAdd(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        b = BoxLayout(orientation="vertical", padding=(22, 18), spacing=0)
        b.add_widget(heading("add a question", 13))
        b.add_widget(gap(12))

        self.nq = Field(hint="the question", input_type="text", font_size=17, height=58)
        b.add_widget(self.nq)
        b.add_widget(gap(8))
        self.na = Field(hint="the answer", input_type="text", font_size=17, height=58)
        b.add_widget(self.na)
        b.add_widget(gap(10))

        row = BoxLayout(size_hint=(1, None), height=52, spacing=8)
        add = Pill("ADD", bg=ACCENT, height=52, font_size=15)
        add.bind(on_release=self.add)
        back = Pill("BACK", bg=CARD, height=52, font_size=15)
        back.bind(on_release=lambda *a: go(self, "quiz"))
        row.add_widget(add)
        row.add_widget(back)
        b.add_widget(row)
        b.add_widget(gap(8))
        b.add_widget(ClearPill(F_QUIZ, self.reload))

        self.status = Label(text="", font_size=14, bold=True, color=PINK,
                            size_hint=(1, None), height=26)
        b.add_widget(self.status)
        b.add_widget(gap(10))

        scroll = ScrollView(bar_width=2)
        self.list = GridLayout(cols=1, spacing=8, size_hint_y=None, padding=(0, 4))
        self.list.bind(minimum_height=self.list.setter("height"))
        scroll.add_widget(self.list)
        b.add_widget(scroll)
        self.add_widget(b)

    def on_pre_enter(self, *args):
        self.reload()

    def reload(self):
        self.list.clear_widgets()
        items = load_lines(F_QUIZ)
        if not items:
            self.list.add_widget(Label(text="no questions yet", font_size=15, color=MUTED,
                                       size_hint_y=None, height=40))
            return
        for i, item in enumerate(items):
            q = item.split("|")[0]
            self.list.add_widget(Row(q, on_action=lambda idx=i: self.remove(idx), height=56))

    def remove(self, index):
        items = load_lines(F_QUIZ)
        if 0 <= index < len(items):
            items.pop(index)
            save_lines(F_QUIZ, items)
            play_sound("delete")
        self.reload()

    def add(self, *args):
        q = field_get(self.nq.input).strip()
        a = field_get(self.na.input).strip()
        if q and a:
            append_line(F_QUIZ, q + "|" + a)
            field_set(self.nq.input, "")
            field_set(self.na.input, "")
            self.reload()
            flash(self.status, "added", 1.5)


class Wishlist(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        b = BoxLayout(orientation="vertical", padding=(22, 18), spacing=0)
        b.add_widget(heading("things to do together", 13))
        b.add_widget(gap(12))

        self.field = Field(hint="something we want to do", input_type="text",
                           font_size=17, height=58)
        b.add_widget(self.field)
        b.add_widget(gap(10))

        row = BoxLayout(size_hint=(1, None), height=52, spacing=8)
        add = Pill("ADD", bg=ACCENT, height=52, font_size=15)
        add.bind(on_release=self.add)
        back = Pill("BACK", bg=CARD, height=52, font_size=15)
        back.bind(on_release=lambda *a: go(self, "home"))
        row.add_widget(add)
        row.add_widget(back)
        b.add_widget(row)
        b.add_widget(gap(8))
        b.add_widget(ClearPill(F_WISH, self.reload))

        self.status = Label(text="", font_size=13, color=MUTED,
                            size_hint=(1, None), height=24)
        b.add_widget(self.status)
        b.add_widget(gap(10))

        scroll = ScrollView(bar_width=2)
        self.list = GridLayout(cols=1, spacing=8, size_hint_y=None, padding=(0, 4))
        self.list.bind(minimum_height=self.list.setter("height"))
        scroll.add_widget(self.list)
        b.add_widget(scroll)
        self.add_widget(b)

    def on_pre_enter(self, *args):
        self.reload()

    def reload(self):
        self.list.clear_widgets()
        items = load_lines(F_WISH)
        if not items:
            self.list.add_widget(Label(text="nothing yet", font_size=15, color=MUTED,
                                       size_hint_y=None, height=40))
            return
        for i, item in enumerate(items):
            done = item.startswith("1|")
            text = item[2:] if len(item) > 2 else item
            self.list.add_widget(WishRow(text, done=done, height=58,
                                         on_tap=lambda idx=i: self.toggle(idx),
                                         on_action=lambda idx=i: self.remove(idx)))

    def toggle(self, index):
        items = load_lines(F_WISH)
        if 0 <= index < len(items):
            item = items[index]
            got_done = False
            if item.startswith("1|"):
                items[index] = "0|" + item[2:]
            elif item.startswith("0|"):
                items[index] = "1|" + item[2:]
                got_done = True
            save_lines(F_WISH, items)
            play_sound("tick" if got_done else "tap")
        self.reload()

    def remove(self, index):
        items = load_lines(F_WISH)
        if 0 <= index < len(items):
            items.pop(index)
            save_lines(F_WISH, items)
            play_sound("delete")
        self.reload()

    def add(self, *args):
        text = field_get(self.field.input).strip()
        if text:
            append_line(F_WISH, "0|" + text)
            field_set(self.field.input, "")
            play_sound("save")
            self.reload()


class Timeline(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        b = BoxLayout(orientation="vertical", padding=(22, 18), spacing=0)
        b.add_widget(heading("our timeline", 13))
        b.add_widget(gap(12))

        row = BoxLayout(size_hint=(1, None), height=58, spacing=8)
        self.date = Field(hint="21/11/2026", input_type="text", font_size=16, height=58)
        self.text = Field(hint="what happened", input_type="text", font_size=16, height=58)
        row.add_widget(self.date)
        row.add_widget(self.text)
        b.add_widget(row)
        b.add_widget(gap(10))

        row2 = BoxLayout(size_hint=(1, None), height=52, spacing=8)
        add = Pill("ADD", bg=ACCENT, height=52, font_size=15)
        add.bind(on_release=self.add)
        back = Pill("BACK", bg=CARD, height=52, font_size=15)
        back.bind(on_release=lambda *a: go(self, "home"))
        row2.add_widget(add)
        row2.add_widget(back)
        b.add_widget(row2)
        b.add_widget(gap(8))
        b.add_widget(ClearPill(F_TIME, self.reload))

        self.status = Label(text="", font_size=13, color=MUTED,
                            size_hint=(1, None), height=24)
        b.add_widget(self.status)
        b.add_widget(gap(10))

        scroll = ScrollView(bar_width=2)
        self.list = GridLayout(cols=1, spacing=8, size_hint_y=None, padding=(0, 4))
        self.list.bind(minimum_height=self.list.setter("height"))
        scroll.add_widget(self.list)
        b.add_widget(scroll)
        self.add_widget(b)

    def on_pre_enter(self, *args):
        self.reload()

    def sorted_items(self):
        items = []
        for line in load_lines(F_TIME):
            if "|" in line:
                d, t = line.split("|", 1)
                items.append((d.strip(), t.strip()))
        items.sort()
        return items

    def reload(self):
        self.list.clear_widgets()
        items = self.sorted_items()
        if not items:
            self.list.add_widget(Label(text="nothing yet", font_size=15, color=MUTED,
                                       size_hint_y=None, height=40))
            return
        rev = list(reversed(items))
        for i, (d, t) in enumerate(rev):
            self.list.add_widget(TwoLine(d + "   " + self.how_long(d), t, height=76,
                                         on_action=lambda idx=i: self.remove(idx)))

    def how_long(self, stamp):
        try:
            dt = datetime.strptime(stamp, "%Y-%m-%d")
            diff = (datetime.now().date() - dt.date()).days
            if diff == 0:
                return "today"
            if diff > 0:
                return str(diff) + " days ago"
            return "in " + str(-diff) + " days"
        except Exception:
            return ""

    def remove(self, index):
        items = list(reversed(self.sorted_items()))
        if 0 <= index < len(items):
            d, t = items.pop(index)
        save_lines(F_TIME, [d + "|" + t for d, t in items])
        self.reload()

    def add(self, *args):
        raw = field_get(self.date.input).strip().replace("-", "/").replace(".", "/")
        text = field_get(self.text.input).strip()
        if not raw or not text:
            flash(self.status, "date and text", 2)
            return
        parts = raw.split("/")
        try:
            if len(parts) == 3:
                d, m, y = [int(p) for p in parts]
            elif len(parts) == 2:
                d, m = [int(p) for p in parts]
                y = datetime.now().year
            else:
                raise ValueError
            stamp = datetime(y, m, d).strftime("%Y-%m-%d")
        except Exception:
            flash(self.status, "write it like 21/11/2026", 2.5)
            return
        append_line(F_TIME, stamp + "|" + text)
        field_set(self.date.input, "")
        field_set(self.text.input, "")
        self.reload()
        flash(self.status, "added", 1.5)


class Mood(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        b = BoxLayout(orientation="vertical", padding=(22, 18), spacing=0)
        b.add_widget(heading("our mood today", 14))
        b.add_widget(gap(10))

        self.picked = {"me": None, "her": None}
        self.buttons = {"me": [], "her": []}

        for who, label in [("me", "me"), ("her", "her")]:
            b.add_widget(Label(text=label.upper(), font_size=13, bold=True, color=MUTED,
                               halign="left", size_hint=(1, None), height=18))
            grid = GridLayout(cols=3, spacing=6, size_hint=(1, None), height=110)
            for name, sign in MOODS[:6]:
                p = Pill(name, bg=CARD, height=52, font_size=13, radius=14,
                         size_hint=(1, 1))
                p.bind(on_release=lambda btn, w=who, n=name: self.pick(w, n, btn))
                grid.add_widget(p)
                self.buttons[who].append(p)
            b.add_widget(grid)
            b.add_widget(gap(8))

        save = Pill("SAVE TODAY", bg=ACCENT, height=52, font_size=16)
        save.bind(on_release=self.save)
        b.add_widget(save)
        b.add_widget(gap(6))
        b.add_widget(ClearPill(F_MOOD, self.reload))
        b.add_widget(gap(6))

        self.status = Label(text="", font_size=14, color=PINK, bold=True,
                            size_hint=(1, None), height=22)
        b.add_widget(self.status)
        b.add_widget(gap(6))

        scroll = ScrollView(bar_width=2)
        self.list = GridLayout(cols=1, spacing=6, size_hint_y=None, padding=(0, 4))
        self.list.bind(minimum_height=self.list.setter("height"))
        scroll.add_widget(self.list)
        b.add_widget(scroll)
        b.add_widget(gap(8))

        back = Pill("BACK", bg=CARD, height=48, font_size=15)
        back.bind(on_release=lambda *a: go(self, "home"))
        b.add_widget(back)
        self.add_widget(b)

    def pick(self, who, name, btn):
        for p in self.buttons[who]:
            p.set_bg(CARD)
        btn.set_bg(ACCENT)
        self.picked[who] = name

    def on_pre_enter(self, *args):
        self.reload()

    def reload(self):
        self.list.clear_widgets()
        items = list(reversed(load_lines(F_MOOD)))
        if not items:
            self.list.add_widget(Label(text="nothing saved yet", font_size=15, color=MUTED,
                                       size_hint_y=None, height=40))
            return
        for i, line in enumerate(items[:20]):
            parts = line.split("|")
            if len(parts) == 3:
                self.list.add_widget(Row(parts[0] + "    me: " + parts[1] + "    her: " + parts[2],
                                         height=48, font_size=15,
                                         on_action=lambda idx=i: self.remove(idx)))

    def remove(self, index):
        items = list(reversed(load_lines(F_MOOD)))
        if 0 <= index < len(items):
            items.pop(index)
        save_lines(F_MOOD, list(reversed(items)))
        self.reload()

    def save(self, *args):
        if not self.picked["me"] or not self.picked["her"]:
            flash(self.status, "pick one for each of you", 2)
            return
        stamp = datetime.now().strftime("%d/%m")
        append_line(F_MOOD, stamp + "|" + self.picked["me"] + "|" + self.picked["her"])
        self.reload()
        flash(self.status, "saved", 1.5)


class Dates(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        b = BoxLayout(orientation="vertical", padding=(22, 16), spacing=0)
        b.add_widget(heading("special dates", 14))
        b.add_widget(gap(10))

        row = BoxLayout(size_hint=(1, None), height=56, spacing=8)
        self.d = Field(hint="day", height=56)
        self.m = Field(hint="month", height=56)
        row.add_widget(self.d)
        row.add_widget(self.m)
        b.add_widget(row)
        b.add_widget(gap(6))

        self.title_field = Field(hint="what is it", input_type="text", font_size=15, height=52)
        b.add_widget(self.title_field)
        b.add_widget(gap(8))

        row2 = BoxLayout(size_hint=(1, None), height=50, spacing=8)
        add = Pill("ADD DATE", bg=ACCENT, height=50, font_size=14)
        add.bind(on_release=self.add)
        back = Pill("BACK", bg=CARD, height=50, font_size=14)
        back.bind(on_release=lambda *a: go(self, "home"))
        row2.add_widget(add)
        row2.add_widget(back)
        b.add_widget(row2)
        b.add_widget(gap(10))

        scroll = ScrollView(bar_width=2)
        self.list = GridLayout(cols=1, spacing=8, size_hint_y=None, padding=(0, 4))
        self.list.bind(minimum_height=self.list.setter("height"))
        scroll.add_widget(self.list)
        b.add_widget(scroll)
        self.add_widget(b)

    def custom(self):
        out = []
        for line in load_lines(F_DATE):
            parts = line.split("|")
            if len(parts) == 3:
                try:
                    out.append((parts[2], int(parts[0]), int(parts[1])))
                except Exception:
                    pass
        return out

    def on_pre_enter(self, *args):
        self.reload()

    def reload(self):
        sd = start_date()
        fixed = []
        hb = her_bday()
        if hb:
            fixed.append((tr_plain("her birthday"), hb[0], hb[1]))
        fixed.append((tr_plain("our day"), sd.day, sd.month))
        mb = my_bday()
        if mb:
            fixed.append((tr_plain("my birthday"), mb[0], mb[1]))
        self.list.clear_widgets()
        for name, day, month in fixed:
            self.list.add_widget(TwoLine(name, "in " + str(days_until(day, month)) + " days",
                                         height=70))
        for i, (name, day, month) in enumerate(self.custom()):
            self.list.add_widget(TwoLine(name, "in " + str(days_until(day, month)) + " days",
                                         height=70,
                                         on_action=lambda idx=i: self.remove(idx)))
        stagger(list(reversed(self.list.children)))

    def remove(self, index):
        items = load_lines(F_DATE)
        if 0 <= index < len(items):
            items.pop(index)
            save_lines(F_DATE, items)
        self.reload()

    def add(self, *args):
        name = field_get(self.title_field.input).strip()
        try:
            day = int(field_get(self.d.input).strip())
            month = int(field_get(self.m.input).strip())
            datetime(2027, month, day)
        except Exception:
            return
        if not name:
            return
        append_line(F_DATE, str(day) + "|" + str(month) + "|" + name)
        field_set(self.d.input, "")
        field_set(self.m.input, "")
        field_set(self.title_field.input, "")
        self.reload()


class Game(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        b = BoxLayout(orientation="vertical", padding=(22, 16), spacing=0)
        b.add_widget(heading("find the pairs", 14))
        b.add_widget(gap(6))

        self.status = Label(text="", font_size=15, bold=True, color=PINK,
                            size_hint=(1, None), height=26)
        b.add_widget(self.status)
        b.add_widget(gap(6))

        grid = GridLayout(cols=4, spacing=8, size_hint=(1, None))
        grid.bind(width=lambda w, v: setattr(grid, "height", v * 0.62 + 8))
        self.cards = []
        for i in range(8):
            card = Card("heart")
            card.bind(on_release=self.tap)
            grid.add_widget(card)
            self.cards.append(card)
        b.add_widget(grid)
        b.add_widget(gap(12))

        again = Pill("PLAY AGAIN", bg=DEEP, height=46, font_size=13, radius=23)
        again.bind(on_release=lambda *a: self.reset())
        b.add_widget(again)
        b.add_widget(BoxLayout())

        back = Pill("BACK", bg=CARD, height=52, font_size=14)
        back.bind(on_release=lambda *a: go(self, "home"))
        b.add_widget(back)
        self.add_widget(b)

    def reset(self):
        self.kinds = ["heart", "heart", "circle", "circle",
                      "diamond", "diamond", "triangle", "triangle"]
        random.shuffle(self.kinds)
        for card, kind in zip(self.cards, self.kinds):
            card.kind = kind
            card.shown = False
            card.disabled = False
            card.opacity = 1
            card.set_bg(CARD)
            card.redraw()
        self.open = []
        self.done = []
        self.busy = False
        self.status.text = "tap two cards"
        stagger(self.cards, 0.04, 0.2)

    def tap(self, card):
        if self.busy or card.disabled or card.shown:
            return
        i = self.cards.index(card)
        card.shown = True
        card.set_bg(ACCENT)
        card.redraw()
        self.open.append(i)

        if len(self.open) == 2:
            a, c = self.open
            if self.kinds[a] == self.kinds[c]:
                self.cards[a].disabled = True
                self.cards[c].disabled = True
                self.done.extend([a, c])
                self.open = []
                for idx in (a, c):
                    Animation(opacity=0.45, d=0.35).start(self.cards[idx])
                self.status.text = random.choice(PRAISE)
                fade(self.status, 0.25)
                if len(self.done) == 8:
                    self.status.text = random.choice(WIN_LINES)
                    fade(self.status, 0.4)
            else:
                self.busy = True
                Clock.schedule_once(self.hide, 0.7)

    def hide(self, *args):
        a, c = self.open
        for i in (a, c):
            self.cards[i].shown = False
            self.cards[i].set_bg(CARD)
            self.cards[i].redraw()
        self.open = []
        self.busy = False

    def on_pre_enter(self, *args):
        self.reset()


class Simon(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        b = BoxLayout(orientation="vertical", padding=(22, 16), spacing=0)
        b.add_widget(heading("repeat after me", 14))
        b.add_widget(gap(6))

        self.status = Label(text="press start", font_size=15, bold=True, color=PINK,
                            size_hint=(1, None), height=26)
        b.add_widget(self.status)
        b.add_widget(gap(8))

        grid = GridLayout(cols=2, spacing=10, size_hint=(1, None))
        grid.bind(width=lambda w, v: setattr(grid, "height", v * 0.95 + 10))
        self.kinds = ["heart", "circle", "diamond", "triangle"]
        self.cards = []
        for k in self.kinds:
            card = Card(k)
            card.shown = True
            card.set_bg(CARD)
            card.redraw()
            card.bind(on_release=self.tap)
            grid.add_widget(card)
            self.cards.append(card)
        b.add_widget(grid)
        b.add_widget(gap(12))

        self.start_btn = Pill("START", bg=ACCENT, height=50, font_size=14)
        self.start_btn.bind(on_release=lambda *a: self.start())
        b.add_widget(self.start_btn)
        b.add_widget(BoxLayout())

        back = Pill("BACK", bg=CARD, height=52, font_size=14)
        back.bind(on_release=lambda *a: go(self, "home"))
        b.add_widget(back)
        self.add_widget(b)

        self.seq = []
        self.step = 0
        self.busy = True

    def on_pre_enter(self, *args):
        self.seq = []
        self.step = 0
        self.busy = True
        self.status.text = "press start"
        for c in self.cards:
            c.set_bg(CARD)

    def start(self):
        self.seq = [random.randrange(4), random.randrange(4)]
        self.step = 0
        self.show()

    def show(self):
        self.busy = True
        self.status.text = "watch..."
        delay = max(0.30, 0.52 - 0.03 * len(self.seq))
        for i, idx in enumerate(self.seq):
            Clock.schedule_once(lambda dt, k=idx: self.flash(k), delay * (i + 1))
        Clock.schedule_once(lambda dt: self.ready(), delay * len(self.seq) + 0.55)

    def flash(self, idx):
        c = self.cards[idx]
        play_sound("pad" + str(idx))
        c.set_bg(ACCENT)
        Clock.schedule_once(lambda dt: c.set_bg(CARD), 0.24)

    def ready(self):
        self.busy = False
        self.status.text = "your turn (" + str(len(self.seq)) + ")"

    def tap(self, card):
        if self.busy or not self.seq:
            return
        idx = self.cards.index(card)
        self.flash(idx)
        if idx == self.seq[self.step]:
            self.step += 1
            if self.step >= len(self.seq):
                self.step = 0
                self.seq.append(random.randrange(4))
                Clock.schedule_once(lambda dt: self.show(), 0.5)
        else:
            score = len(self.seq) - 1
            self.busy = True
            play_sound("wrong")
            self.status.text = "wrong. you reached " + str(score)
            fade(self.status, 0.3)
            self.seq = []


class Lines(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        b = BoxLayout(orientation="vertical", padding=(22, 16), spacing=0)
        b.add_widget(heading("love lines", 14))
        b.add_widget(gap(4))
        sub = Label(text="the words under your days counter on the home screen", font_size=11,
                    color=MUTED, bold=False, halign="left", size_hint=(1, None), height=18)
        b.add_widget(sub)
        b.add_widget(gap(8))

        self.field = Field(hint="write a new line", input_type="text", font_size=15, height=56)
        b.add_widget(self.field)
        b.add_widget(gap(8))

        row = BoxLayout(size_hint=(1, None), height=50, spacing=8)
        add = Pill("ADD LINE", bg=ACCENT, height=50, font_size=14)
        add.bind(on_release=self.add)
        clear = Pill("CLEAR ALL", bg=DANGER, height=50, font_size=14)
        clear.bind(on_release=self.ask_clear)
        row.add_widget(add)
        row.add_widget(clear)
        b.add_widget(row)
        b.add_widget(gap(10))

        scroll = ScrollView(bar_width=2)
        self.list = GridLayout(cols=1, spacing=8, size_hint_y=None, padding=(0, 4))
        self.list.bind(minimum_height=self.list.setter("height"))
        scroll.add_widget(self.list)
        b.add_widget(scroll)
        b.add_widget(gap(8))

        back = Pill("BACK", bg=CARD, height=50, font_size=15)
        back.bind(on_release=lambda *a: go(self, "home"))
        b.add_widget(back)
        self.add_widget(b)
        self._armed = False
        self.clear_btn = clear

    def on_pre_enter(self, *args):
        self.reload()

    def reload(self):
        items = load_lines(F_MSG)
        self.list.clear_widgets()
        if not items:
            empty = Label(text="no custom lines yet", font_size=12, color=MUTED, bold=False,
                          size_hint=(1, None), height=40)
            self.list.add_widget(empty)
        for i, item in enumerate(items):
            self.list.add_widget(TwoLine(item, "tap X to delete", height=76,
                                         on_action=lambda idx=i: self.remove(idx)))
        stagger(list(reversed(self.list.children)))

    def remove(self, index):
        items = load_lines(F_MSG)
        if 0 <= index < len(items):
            items.pop(index)
            save_lines(F_MSG, items)
        self.reload()

    def ask_clear(self, *args):
        if not self._armed:
            self._armed = True
            self.clear_btn.set_text("TAP AGAIN")
            Clock.schedule_once(self.disarm, 4)
            return
        save_lines(F_MSG, [])
        self._armed = False
        self.clear_btn.set_text("CLEAR ALL")
        self.reload()

    def disarm(self, dt):
        self._armed = False
        self.clear_btn.set_text("CLEAR ALL")

    def add(self, *args):
        text = field_get(self.field.input).strip()
        if not text:
            return
        append_line(F_MSG, text)
        field_set(self.field.input, "")
        self.reload()


class Settings(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        outer = BoxLayout(orientation="vertical", padding=(22, 16), spacing=0)
        outer.add_widget(heading("settings", 14))
        outer.add_widget(gap(8))

        scroll = ScrollView(bar_width=2)
        b = BoxLayout(orientation="vertical", size_hint_y=None, spacing=0)
        b.bind(minimum_height=b.setter("height"))

        def label(text, size=14, color=LIGHT, bold=True, h=22):
            return Label(text=text, font_size=size, bold=bold, color=color,
                         halign="left", size_hint=(1, None), height=h)

        def note(text):
            lbl = Label(text=text, font_size=11, color=MUTED, bold=False, halign="left",
                        size_hint=(1, None), height=18)
            lbl.bind(size=lambda w, s: setattr(w, "text_size", s))
            return lbl

        b.add_widget(label("lock code"))
        b.add_widget(note("the code that opens the app"))
        b.add_widget(gap(6))
        self.code = Field(hint="new code", height=56)
        b.add_widget(self.code)
        b.add_widget(gap(8))
        save = Pill("SAVE CODE", bg=ACCENT, height=50, font_size=14)
        save.bind(on_release=self.save_code)
        b.add_widget(save)
        b.add_widget(gap(16))

        b.add_widget(label("her name"))
        b.add_widget(note("the name on the lock screen"))
        b.add_widget(gap(6))
        self.name_field = Field(hint="Jody", input_type="text", font_size=17, height=56)
        b.add_widget(self.name_field)
        b.add_widget(gap(16))

        b.add_widget(label("app name"))
        b.add_widget(note("the name on the lock screen and the title"))
        b.add_widget(gap(6))
        self.app_field = Field(hint="the app name", input_type="text", font_size=17, height=56)
        b.add_widget(self.app_field)
        b.add_widget(gap(8))
        save_names = Pill("SAVE NAME", bg=CARD, height=50, font_size=14)
        save_names.bind(on_release=self.save_names)
        b.add_widget(save_names)
        b.add_widget(gap(16))

        b.add_widget(label("start date"))
        b.add_widget(note("the day you count from, like 2026-11-21"))
        b.add_widget(gap(6))
        self.start_field = Field(hint="2026-11-21", input_type="text", font_size=15, height=56)
        b.add_widget(self.start_field)
        b.add_widget(gap(16))

        b.add_widget(label("secret message"))
        b.add_widget(note("it shows when you tap the heart 5 times"))
        b.add_widget(gap(6))
        self.secret_field = Field(hint="your secret line", input_type="text", font_size=14, height=56)
        b.add_widget(self.secret_field)
        b.add_widget(gap(8))
        save2 = Pill("SAVE", bg=CARD, height=50, font_size=14)
        save2.bind(on_release=self.save_info)
        b.add_widget(save2)
        b.add_widget(gap(16))

        b.add_widget(label("love lines"))
        b.add_widget(note("the lines that show on the home screen"))
        b.add_widget(gap(6))
        lines_btn = Pill("MANAGE LINES", bg=CARD, height=50, font_size=14)
        lines_btn.bind(on_release=lambda *a: go(self, "lines"))
        b.add_widget(lines_btn)
        b.add_widget(gap(16))


        b.add_widget(label(tr("language")))
        b.add_widget(note("the language of the whole app"))
        b.add_widget(gap(6))
        lrow = BoxLayout(size_hint=(1, None), height=50, spacing=6)
        for lab, code in [("EN", "en"), ("AR", "ar"), ("DE", "de"), ("FR", "fr"), ("ES", "es")]:
            lb = Pill(lab, bg=CARD, height=50, font_size=12, radius=16)
            lb.bind(on_release=lambda btn, c=code: self.pick_language(c))
            lrow.add_widget(lb)
        b.add_widget(lrow)
        b.add_widget(gap(16))

        b.add_widget(label("colours"))
        b.add_widget(note("the colour of the whole app"))
        b.add_widget(gap(6))
        trow = BoxLayout(size_hint=(1, None), height=50, spacing=8)
        for nm, key in [("PINK", "pink"), ("PURPLE", "purple"),
                        ("GOLD", "gold"), ("PAPER", "paper")]:
            pbtn = Pill(nm, bg=CARD, height=50, font_size=11, radius=18)
            pbtn.bind(on_release=lambda btn, k=key: self.pick_theme(k))
            trow.add_widget(pbtn)
        b.add_widget(trow)
        b.add_widget(gap(16))

        b.add_widget(label("danger"))
        b.add_widget(note("deletes everything you saved, for good"))
        b.add_widget(gap(6))
        self.wipe = Pill("CLEAR ALL DATA", bg=DANGER, height=50, font_size=14)
        self.wipe.bind(on_release=self.ask_wipe)
        b.add_widget(self.wipe)
        b.add_widget(gap(10))

        b.add_widget(label("home photos"))
        b.add_widget(note("a big picture on home that changes by itself"))
        b.add_widget(gap(6))
        self.slide_pill = Pill("SLIDESHOW  ON", bg=CARD, height=48, font_size=13, radius=24)
        self.slide_pill.bind(on_release=self.toggle_slides)
        b.add_widget(self.slide_pill)
        b.add_widget(gap(8))
        self.pick_pill = Pill("CHOOSE PHOTOS", bg=CARD, height=48, font_size=13, radius=24)
        self.pick_pill.bind(on_release=self.choose_photos)
        b.add_widget(self.pick_pill)
        b.add_widget(gap(16))

        b.add_widget(label("music"))
        b.add_widget(note("calm music while the app is open. you can put your own file"))
        b.add_widget(gap(6))
        self.music_pill = Pill("MUSIC  ON", bg=CARD, height=48, font_size=13, radius=24)
        self.music_pill.bind(on_release=self.toggle_music)
        b.add_widget(self.music_pill)
        b.add_widget(gap(8))
        self.music_file_pill = Pill("CHANGE MUSIC", bg=CARD, height=48, font_size=13, radius=24)
        self.music_file_pill.bind(on_release=self.change_music)
        b.add_widget(self.music_file_pill)
        b.add_widget(gap(16))

        b.add_widget(label("sounds"))
        b.add_widget(note("little taps and chimes, made inside the app"))
        b.add_widget(gap(6))
        self.sound_pill = Pill("SOUNDS  ON", bg=CARD, height=48, font_size=13, radius=24)
        self.sound_pill.bind(on_release=self.toggle_sound)
        b.add_widget(self.sound_pill)
        b.add_widget(gap(10))

        self.status = Label(text="", font_size=13, color=PINK, bold=True,
                            size_hint=(1, None), height=24)
        b.add_widget(self.status)
        b.add_widget(gap(12))

        scroll.add_widget(b)
        outer.add_widget(scroll)
        outer.add_widget(gap(8))

        back = Pill("BACK", bg=CARD, height=50, font_size=15)
        back.bind(on_release=lambda *a: go(self, "home"))
        outer.add_widget(back)
        self.add_widget(outer)
        self._armed = False

    def toggle_slides(self, *args):
        now = get_setting("slides", "on") == "on"
        set_setting("slides", "off" if now else "on")
        self.slide_pill.set_text("SLIDESHOW  OFF" if now else "SLIDESHOW  ON")
        play_sound("tap")
        try:
            app = App.get_running_app()
            home = app.sm.get_screen("home")
            home.refresh_slides()
        except Exception:
            pass

    def toggle_music(self, *args):
        now = music_on()
        set_setting("music", "off" if now else "on")
        self.music_pill.set_text("MUSIC  OFF" if now else "MUSIC  ON")
        play_sound("tap")
        if now:
            stop_music()
        else:
            start_music()

    def choose_photos(self, *args):
        names = []
        for line in load_lines(F_MEM):
            if line.startswith(PHOTO_TAG):
                parts = line.split("\t")
                if len(parts) > 1 and os.path.exists(photo_path(parts[1])):
                    names.append(parts[1])
        if not names:
            show_panel("no photos yet", "add a picture to a memory first, then come back here")
            return
        chosen = [n for n in load_lines(F_SLIDE) if n in names]
        if not chosen:
            chosen = list(names)
            save_lines(F_SLIDE, chosen)

        content = BoxLayout(orientation="vertical", spacing=6, padding=8)
        content.add_widget(Label(text="tap a picture to include it or leave it out",
                                 font_size=12, color=MUTED, size_hint=(1, None), height=20))
        scroll = ScrollView(bar_width=2)
        grid = GridLayout(cols=3, spacing=4, size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        scroll.add_widget(grid)
        content.add_widget(scroll)
        done = Pill("DONE", bg=ACCENT, height=48, font_size=14)
        content.add_widget(done)
        pop = Popup(title="", content=content, size_hint=(0.97, 0.9),
                    background="", background_color=(0.08, 0.03, 0.11, 0.99),
                    separator_height=0, border=(10, 10, 10, 10))

        def toggle(name, holder, check):
            if name in chosen:
                chosen.remove(name)
                check.done = False
            else:
                chosen.append(name)
                check.done = True
            check.redraw()
            save_lines(F_SLIDE, chosen)
            play_sound("tick" if name in chosen else "tap")

        for name in names:
            holder = ButtonBehaviorBox(height=118)
            holder.add_widget(KivyImage(source=photo_thumb(name), allow_stretch=True,
                                        keep_ratio=True, size_hint=(1, 1)))
            check = CheckDot(name in chosen, size_hint=(None, None), size=(30, 30),
                             pos_hint={"right": 0.96, "top": 0.96})
            holder.add_widget(check)
            holder.bind(on_release=lambda b, nm=name, h=holder, c=check: toggle(nm, h, c))
            grid.add_widget(holder)
        done.bind(on_release=lambda *a: pop.dismiss())
        pop.open()

    def change_music(self, *args):
        content = BoxLayout(orientation="vertical", spacing=8, padding=8)
        chooser = FileChooserListView(path=pick_photo_dir(),
                                      filters=["*.mp3", "*.ogg", "*.wav", "*.m4a"])
        content.add_widget(chooser)
        bar = BoxLayout(size_hint=(1, None), height=48, spacing=8)
        cancel = Pill("CANCEL", bg=CARD, height=48, font_size=13)
        pick = Pill("USE THIS", bg=ACCENT, height=48, font_size=13)
        bar.add_widget(cancel)
        bar.add_widget(pick)
        content.add_widget(bar)
        pop = Popup(title="pick a song", content=content, size_hint=(0.96, 0.9),
                    background="", background_color=(0.08, 0.03, 0.11, 0.99),
                    separator_height=0, border=(10, 10, 10, 10))

        def use(*a):
            sel = chooser.selection
            if not sel:
                return
            try:
                if not os.path.isdir(MUSIC_DIR):
                    os.makedirs(MUSIC_DIR)
                ext = os.path.splitext(sel[0])[1].lower() or ".mp3"
                dest = os.path.join(MUSIC_DIR, "mine" + ext)
                shutil.copyfile(sel[0], dest)
                set_setting("music_file", dest)
                set_setting("music", "on")
                self.music_pill.set_text("MUSIC  ON")
                start_music()
                play_sound("save")
            except Exception:
                show_panel("could not use that file", "try another song")
            pop.dismiss()

        cancel.bind(on_release=lambda *a: pop.dismiss())
        pick.bind(on_release=use)
        pop.open()

    def toggle_sound(self, *args):
        SOUND_ON["on"] = not SOUND_ON["on"]
        self.sound_pill.set_text("SOUNDS  ON" if SOUND_ON["on"] else "SOUNDS  OFF")
        if SOUND_ON["on"]:
            play_sound("tap")

    def on_pre_enter(self, *args):
        self.sound_pill.set_text("SOUNDS  ON" if SOUND_ON["on"] else "SOUNDS  OFF")
        self.slide_pill.set_text("SLIDESHOW  ON" if slideshow_on() else "SLIDESHOW  OFF")
        self.music_pill.set_text("MUSIC  ON" if music_on() else "MUSIC  OFF")
        field_set(self.name_field.input, get_setting("her_name", ""))
        field_set(self.start_field.input, get_setting("start", "2026-11-21"))
        field_set(self.secret_field.input, get_setting("secret", ""))

    def save_names(self, *args):
        name = field_get(self.app_field.input).strip()
        set_setting("appname", name)
        try:
            from kivy.core.window import Window
            if name:
                Window.set_title(name)
        except Exception:
            pass
        play_sound("save")
        show_reveal("saved")

    def save_code(self, *args):
        code = field_get(self.code.input).strip()
        if len(code) < 3:
            flash(self.status, "at least 3 numbers", 2)
            return
        set_setting("code", code)
        field_set(self.code.input, "")
        flash(self.status, "code changed", 2)

    def save_info(self, *args):
        name = field_get(self.name_field.input).strip()
        if name:
            set_setting("her_name", name)
        raw = field_get(self.start_field.input).strip().replace("/", "-").replace(".", "-")
        parts = raw.split("-")
        try:
            if len(parts) != 3:
                raise ValueError
            y, m, d = [int(p) for p in parts]
            datetime(y, m, d)
            set_setting("start", "%04d-%02d-%02d" % (y, m, d))
        except Exception:
            flash(self.status, "date must be like 2026-11-21", 2.5)
            return
        secret = field_get(self.secret_field.input).strip()
        if secret:
            set_setting("secret", secret)
        flash(self.status, "saved", 2)

    def pick_language(self, code):
        set_setting("lang", code)
        play_sound("tap")
        App.get_running_app().rebuild("settings")

    def pick_theme(self, name):
        App.get_running_app().set_theme(name)

    def ask_wipe(self, *args):
        if not self._armed:
            self._armed = True
            self.wipe.set_text("TAP AGAIN TO WIPE")
            Clock.schedule_once(self.disarm, 4)
            return
        self._armed = False
        self.wipe.set_text("CLEAR ALL DATA")
        play_sound("delete")
        try:
            wipe_everything()
            flash(self.status, "everything cleared, like a fresh install", 3)
            app = App.get_running_app()
            Clock.schedule_once(lambda dt: app.set_theme("pink"), 0.6)
            Clock.schedule_once(lambda dt: setattr(app.sm, "current", "lock"), 1.4)
        except Exception as e:
            flash(self.status, "could not clear: " + str(e)[:30], 3)

    def disarm(self, dt):
        self._armed = False
        self.wipe.set_text("CLEAR ALL DATA")


class FadeManager(ScreenManager):
    def on_current(self, *args):
        super().on_current(*args)
        scr = self.current_screen
        if scr is not None and getattr(scr, "name", "") != "lock":
            play_sound("open")
        if scr is not None and scr.children:
            fade(scr.children[0], 0.35)
        app = App.get_running_app()
        panel = getattr(app, "panel", None) if app else None
        if panel is not None and not panel.disabled:
            panel.hide()
        rv = getattr(app, "reveal", None) if app else None
        if rv is not None and not rv.disabled:
            rv.disabled = True
            rv.opacity = 0
            rv.dim_col.rgba = (0, 0, 0, 0.0)



# ---------------------------------------------------------------- sound engine
SOUND_DIR2 = DIR + "/jody_sounds3"
SOUNDS = {}
SOUND_ON = {"on": True}
RATE = 22050


def _part(samples, f1=440.0, f2=None, ms=90, amp=0.3, wave="sine",
          harm=(1.0,), attack_ms=4.0, release=2.0):
    n = max(1, int(RATE * ms / 1000.0))
    f2 = f1 if f2 is None else f2
    att = max(1, int(RATE * attack_ms / 1000.0))
    norm = sum(abs(h) for h in harm) or 1.0
    for i in range(n):
        t = i / float(n)
        f = f1 + (f2 - f1) * t
        if wave == "sine":
            v = 0.0
            for k, h in enumerate(harm):
                v += h * math.sin(2 * math.pi * f * (k + 1) * (i / float(RATE)))
            v /= norm
        elif wave == "tri":
            v = 2.0 / math.pi * math.asin(math.sin(2 * math.pi * f * (i / float(RATE))))
        elif wave == "saw":
            v = 2.0 * (((f * (i / float(RATE))) % 1.0)) - 1.0
        else:
            v = random.uniform(-1.0, 1.0)
        env = (1.0 - t) ** release
        if i < att:
            env *= i / float(att)
        samples.append(amp * env * v)
    return samples


def _silence(samples, ms=12):
    samples.extend([0.0] * int(RATE * ms / 1000.0))
    return samples


SPECS = {
    "tap": [dict(f1=980, f2=760, ms=38, amp=0.22, harm=(1, 0.35), release=3),
            dict(wave="noise", ms=14, amp=0.10, release=5)],
    "tile": [dict(f1=560, f2=720, ms=70, amp=0.24, harm=(1, 0.5, 0.22), release=2.4)],
    "back": [dict(f1=760, f2=400, ms=95, amp=0.26, harm=(1, 0.3), release=2.2)],
    "open": [dict(wave="noise", ms=120, amp=0.09, release=2.6, attack_ms=20),
             dict(f1=430, f2=880, ms=150, amp=0.16, harm=(1, 0.4), release=2.4,
                  attack_ms=8)],
    "save": [dict(f1=660, ms=70, amp=0.28, harm=(1, 0.35), release=2.4),
             dict(f1=990, ms=120, amp=0.26, harm=(1, 0.35), release=2.2)],
    "delete": [dict(f1=360, f2=140, ms=150, amp=0.45, wave="tri", release=1.6),
               dict(f1=200, f2=110, ms=120, amp=0.3, wave="tri", release=2.0),
               dict(wave="noise", ms=55, amp=0.16, release=4)],
    "tick": [dict(f1=1480, ms=45, amp=0.24, harm=(1, 0.3), release=3),
             dict(f1=1980, ms=60, amp=0.18, harm=(1, 0.3), release=3)],
    "untick": [dict(f1=1380, f2=880, ms=80, amp=0.2, harm=(1, 0.25), release=2.6)],
    "heart": [dict(f1=520, ms=230, amp=0.3, harm=(1, 0.5, 0.26, 0.12), release=2.8),
              dict(f1=782, ms=190, amp=0.17, harm=(1, 0.3), release=3.0)],
    "correct": [dict(f1=523, ms=85, amp=0.26, harm=(1, 0.3)),
                dict(f1=659, ms=85, amp=0.26, harm=(1, 0.3)),
                dict(f1=784, ms=150, amp=0.28, harm=(1, 0.3), release=2.4)],
    "wrong": [dict(f1=210, f2=140, ms=230, amp=0.3, wave="saw", release=1.4)],
    "milestone": [dict(f1=523, ms=110, amp=0.24, harm=(1, 0.4)),
                  dict(f1=659, ms=110, amp=0.24, harm=(1, 0.4)),
                  dict(f1=784, ms=110, amp=0.24, harm=(1, 0.4)),
                  dict(f1=1046, ms=420, amp=0.26, harm=(1, 0.5, 0.25), release=2.2)],
    "photo": [dict(wave="noise", ms=26, amp=0.26, release=5),
              dict(f1=1700, ms=45, amp=0.14, harm=(1, 0.2), release=3)],
    "locked": [dict(f1=190, ms=95, amp=0.3, wave="tri", release=2),
               dict(f1=150, ms=130, amp=0.24, wave="tri", release=2)],
    "unlock": [dict(f1=520, f2=900, ms=95, amp=0.24, harm=(1, 0.4), release=2.4),
               dict(f1=1240, ms=90, amp=0.16, harm=(1, 0.25), release=3)],
    "draw": [dict(wave="noise", ms=26, amp=0.14, release=5)],
    "reveal": [dict(f1=880, f2=1320, ms=180, amp=0.16, harm=(1, 0.35), release=2.6,
                    attack_ms=15),
               dict(f1=1760, ms=260, amp=0.10, harm=(1, 0.3), release=3.2)],
    "copy": [dict(f1=1100, ms=35, amp=0.18, release=3),
             dict(f1=1450, ms=55, amp=0.15, release=3)],
    "newq": [dict(f1=880, ms=65, amp=0.2, harm=(1, 0.3)),
             dict(f1=1174, ms=110, amp=0.18, harm=(1, 0.3), release=2.6)],
    "sparkle": [dict(f1=1560, ms=55, amp=0.14, harm=(1, 0.3), release=3),
                dict(f1=2080, ms=55, amp=0.12, harm=(1, 0.3), release=3),
                dict(f1=2480, ms=110, amp=0.10, harm=(1, 0.3), release=3)],
    "start": [dict(f1=392, ms=90, amp=0.22, harm=(1, 0.4)),
              dict(f1=523, ms=90, amp=0.22, harm=(1, 0.4)),
              dict(f1=659, ms=170, amp=0.24, harm=(1, 0.4), release=2.2)],
    "pad0": [dict(f1=392, ms=200, amp=0.26, harm=(1, 0.5, 0.2), release=2.4)],
    "pad1": [dict(f1=523, ms=200, amp=0.26, harm=(1, 0.5, 0.2), release=2.4)],
    "pad2": [dict(f1=659, ms=200, amp=0.26, harm=(1, 0.5, 0.2), release=2.4)],
    "pad3": [dict(f1=784, ms=200, amp=0.26, harm=(1, 0.5, 0.2), release=2.4)],
}


def _build(name):
    import struct
    import wave
    try:
        if not os.path.isdir(SOUND_DIR2):
            os.makedirs(SOUND_DIR2)
        path = os.path.join(SOUND_DIR2, name + ".wav")
        if os.path.exists(path) and os.path.getsize(path) > 44:
            return path
        samples = []
        for part in SPECS[name]:
            _part(samples, **part)
        w = wave.open(path, "wb")
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        buf = bytearray()
        for v in samples:
            buf += struct.pack("<h", int(max(-1.0, min(1.0, v * 1.6)) * 30000))
        w.writeframes(bytes(buf))
        w.close()
        return path
    except Exception:
        return None


def _attach(paths):
    try:
        from kivy.core.audio import SoundLoader
    except Exception:
        return
    for name, path in paths.items():
        try:
            snd = SoundLoader.load(path)
            if snd:
                SOUNDS[name] = snd
        except Exception:
            pass


def load_sounds():
    """Build the wav files off the main thread, then load them on it."""
    def work():
        made = {}
        for name in SPECS:
            try:
                path = _build(name)
                if path:
                    made[name] = path
            except Exception:
                pass
        try:
            Clock.schedule_once(lambda dt: _attach(made), 0)
        except Exception:
            pass

    try:
        threading.Thread(target=work, daemon=True).start()
    except Exception:
        pass


def play_sound(name):
    if not SOUND_ON["on"] or not name:
        return
    snd = SOUNDS.get(name)
    if snd is None:
        return
    try:
        snd.stop()
        snd.play()
    except Exception:
        pass


rename_saved_files("jody", "app")
repoint_files(file_prefix())


SCREEN_LIST = [(Language, "language"), (Welcome, "welcome"), (Lock, "lock"), (Home, "home"), (Memories, "memories"),
               (Letters, "letters"), (Reasons, "reasons"),
               (Countdown, "countdown"), (Quiz, "quiz"),
               (QuizAdd, "quizadd"), (Wishlist, "wishlist"),
               (Games, "games"), (Game, "game"),
               (Settings, "settings"), (Lines, "lines"), (Simon, "simon"),
               (More, "more"), (Capsule, "capsule"),
               (Diary, "diary"), (Draw, "draw"), (Guide, "guide")]


class JodyApp(App):
    def set_theme(self, name):
        if name not in THEMES:
            return
        here = "home"
        try:
            here = self.sm.current or "home"
        except Exception:
            pass
        set_setting("theme", name)
        apply_theme(name)
        try:
            backdrop()
        except Exception:
            pass
        self.rebuild(here)

    def rebuild(self, target="home"):
        """Rebuild every screen so a new palette really takes effect."""
        root = self.root
        old = getattr(self, "sm", None)
        if old is not None:
            for scr in list(old.screens):
                try:
                    scr.on_leave()
                except Exception:
                    pass
            try:
                root.remove_widget(old)
            except Exception:
                pass
        sm = FadeManager()
        self.sm = sm
        for cls, nm in SCREEN_LIST:
            try:
                sm.add_widget(cls(name=nm))
            except Exception:
                pass
        root.add_widget(sm, index=len(root.children))
        if not get_setting("her_name", "") and target in ("home", "lock"):
            target = "welcome"
        Clock.schedule_once(lambda dt: setattr(sm, "current", target), 0.05)

    def _l10n_tick(self, dt):
        try:
            apply_lang(self.root)
            apply_rtl(self.root)
        except Exception:
            pass

    def build(self):
        try:
            if get_setting("appname", ""):
                from kivy.core.window import Window
                Window.set_title(get_setting("appname", ""))
        except Exception:
            pass
        install_arabic_font()
        patch_widgets()
        migrate_timeline_once()
        load_sounds()
        ask_photo_permission()
        Clock.schedule_once(lambda dt: start_music(), 1.0)
        sm = FadeManager()
        self.sm = sm
        for cls, name in SCREEN_LIST:
            sm.add_widget(cls(name=name))
        root = FloatLayout()
        root.add_widget(sm)
        apply_lang(root)
        apply_rtl(root)
        if not getattr(self, "_l10n_on", False):
            self._l10n_on = True
            Clock.schedule_interval(self._l10n_tick, 1.0)
        if not get_setting("lang", ""):
            first = "language"
        elif not get_setting("her_name", ""):
            first = "welcome"
        else:
            first = "lock"
        Clock.schedule_once(lambda dt: setattr(sm, "current", first), 0.05)
        self.spark = Burst()
        self.decor = DecorLayer()
        root.add_widget(self.spark)
        root.add_widget(self.decor)
        self.reveal = Reveal()
        root.add_widget(self.reveal)
        self.panel = Panel()
        root.add_widget(self.panel)
        return root


JodyApp().run()
