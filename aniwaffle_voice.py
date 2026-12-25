#!/usr/bin/env python3
"""Voice every line of a Ren'Py game with Aniwaffle, without changing the script.

    python aniwaffle_voice.py MYGAME              voice new and changed lines
    python aniwaffle_voice.py MYGAME --dry-run    only say what would be done
    python aniwaffle_voice.py MYGAME --all        the same, with the identifier and state of every line
    python aniwaffle_voice.py --voices            list voices and their licence

Runs with the Python inside the Ren'Py SDK, so there is nothing to install.
"""
import argparse
import configparser
import contextlib
import csv
import getpass
import hashlib
import http.client
import io
import itertools
import json
import os
import platform
import re
import shutil
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import uuid
import wave
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

if os.name == "nt":
    import msvcrt
else:
    import fcntl

VERSION = "0.1.0"
API = "https://aniwaffle.com/v1"
RATE = 48000
CONFIG = "aniwaffle.ini"
STATE = "aniwaffle-voiced.json"
ORDERS = "aniwaffle-orders.json"
OFF = "aniwaffle-off"
LOCK = ".aniwaffle.lock"   # Ren'Py leaves names with a dot in front out of builds.
SETUP = "game/aniwaffle_voice.rpy"
DELIVERY = ("whispering", "shouting")
FREE_LIMIT = 500
FREE_NOTE = ("Free is for personal use only. For commercial use, generate on a paid plan with Kohana, Miharu or Shiho.")
AUDIO_LIMIT = 256 << 20   # about 46 minutes in one line
# The tags of the Waffle models, and the escapes a writer may use. Any other [, < or \ is a character to speak.
PIECE = re.compile(r"\\[\[<\\]|</?(?:happy|sad|angry|afraid|disgusted|surprised|embarrassed|aroused|whispering|shouting|center"
                   r"|(?:left|right):(?:near|far))>|\[(?:sighing|gasping|panting|sniffing|laughing|groaning|crying|coughing"
                   r"|licking)\]|[\[<\\]")
FORMATS = {".wav": ["-c:a", "pcm_s16le"], ".ogg": ["-c:a", "libvorbis", "-q:a", "5"],
           ".opus": ["-c:a", "libopus", "-b:a", "64k"], ".mp3": ["-c:a", "libmp3lame", "-q:a", "3"], ".flac": []}

# The state of a line, as --all shows it, and how the summary says it.
SEND, VOICED, CONVERT = "to send", "voiced", "voiced, to convert"
RECORDED, ADOPT = "your recording", "your recording, to convert"
SKIPPED = {
    RECORDED: "already have a recording",
    ADOPT: "already have a recording",
    "no voice": "have a character without a voice",
    "variable": "hold a [variable]; write what to say under [lines]",
    "no words": "have no words",
    "switched off": "are switched off under [lines]",
    "menu question": "are menu questions no character says; Ren'Py cannot voice those",
}

CONFIG_TEMPLATE = """\
# Voices for this game. Your API key does not belong in this file.

[settings]
# waffle:0.1-flash-preview uses half the credits per minute of audio.
model = waffle:0.1-preview

[voices]
# character = voice ID. Leave it empty for no voice.
{voices}

[emotions]
# image attribute = tag. With "happy = happy", the line   e happy "Hi!"   is spoken happily.
happy = happy
sad = sad
angry = angry
afraid = afraid
surprised = surprised
embarrassed = embarrassed
whispering = whispering
shouting = shouting

[lines]
# line identifier = what the voice says instead of the text on screen. Tags are allowed.
# start_1a2b3c4d = <whispering>Over here.</whispering> [laughing]
"""

SETUP_TEMPLATE = """\
# Made by aniwaffle_voice.py. Plays the voice file of each line, and keeps the tool's own files out of builds.
{auto_voice}init python:
    build.classify("aniwaffle*", None)
    build.classify("aniwaffle*/**", None)
"""


class Stop(Exception):
    """A problem the user can fix. Shown without a traceback."""


class Conflict(Exception):
    """A file is no longer the one that was planned. It stays as it is."""


@contextlib.contextmanager
def only_run(project):
    """One command at a time for a game. The system opens the lock again when the process ends, however it ends."""
    with open(project / LOCK, "ab") as file:
        try:
            if os.name == "nt":
                msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except (BlockingIOError, PermissionError):
            raise Stop("This tool is already working on this game. Wait until it is done, then run this again.")
        yield


# Reading the game ------------------------------------------------------------

def find_sdk(option):
    """The Ren'Py SDK: --renpy, or the one whose Python is running this script."""
    places = [Path(option)] if option else list(Path(sys.executable).resolve().parents)[:4]
    for place in places:
        if (place / "renpy.py").is_file() and (place / "lib").is_dir():
            return place.resolve()
    raise Stop("Ren'Py was not found. Add --renpy with the folder that holds renpy.py.")


def sdk_python(sdk):
    folder = Path(sys.executable).resolve().parent
    if sdk not in folder.parents:
        system = {"win32": "windows", "darwin": "mac"}.get(sys.platform, "linux")
        machine = {"arm64": "aarch64", "amd64": "x86_64"}.get(platform.machine().lower(), platform.machine())
        folder = sdk / "lib" / f"py3-{system}-{'universal' if system == 'mac' else machine}"
    python = folder / ("python.exe" if sys.platform == "win32" else "python")
    if not python.is_file():
        raise Stop(f"This Ren'Py has no Python for your computer ({python}).")
    return python


def child_environment():
    """Other programs do not get the API key."""
    return {name: value for name, value in os.environ.items() if name.upper() != "ANIWAFFLE_API_KEY"}


def export_dialogue(sdk, project):
    """Runs Ren'Py's own dialogue export and returns its rows. An earlier dialogue.tab waits under another name."""
    tab = project / "dialogue.tab"
    kept = project / "dialogue.tab.aniwaffle-kept"
    if os.path.lexists(kept):   # An earlier run was cut off.
        if os.path.lexists(tab):
            raise Stop(f"An earlier run was cut off. Your own dialogue.tab is safe in {kept.name}.\n"
                       "Rename it back to dialogue.tab, or delete it if you do not need it. Then run this again.")
        kept.rename(tab)
    if os.path.lexists(tab):
        tab.rename(kept)
    try:
        run = subprocess.run([str(sdk_python(sdk)), str(sdk / "renpy.py"), str(project), "dialogue", "None"],
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=child_environment(),
                             encoding="utf-8", errors="replace", timeout=600)
        if run.returncode or not tab.exists():
            raise Stop("Ren'Py could not read the dialogue:\n" + run.stdout.strip()[-2000:])
        return parse_dialogue(tab.read_text(encoding="utf-8"))
    except subprocess.TimeoutExpired:
        raise Stop("Ren'Py did not finish reading the dialogue in ten minutes.")
    finally:
        tab.unlink(missing_ok=True)
        if os.path.lexists(kept):
            kept.rename(tab)


def parse_dialogue(text):
    rows = csv.reader(io.StringIO(text), delimiter="\t", quoting=csv.QUOTE_NONE)
    next(rows, None)
    lines = []
    for row in rows:
        if len(row) < 6 or not row[0]:
            continue
        ident, who, what, filename, number, code = row[:6]
        if ident == "<menu caption>":   # Ren'Py gives these no identifier, so automatic voice never plays them.
            ident = ""
        speaker = who.split(" ", 1)[1] if who.startswith("extend ") else who
        lines.append({
            "id": ident,
            "who": speaker.strip().strip("\"'") or "narrator",
            "what": re.sub(r"\\(.)", lambda m: {"n": "\n", "t": "\t"}.get(m[1], m[1]), what),
            "attributes": attributes(code, who),
            "file": filename,
            "line": int(number),
        })
    # Ren'Py lists the menu questions after the dialogue of their file.
    files = list(dict.fromkeys(line["file"] for line in lines))
    return sorted(lines, key=lambda line: (files.index(line["file"]), line["line"]))


def attributes(code, who):
    """The image attributes on a say statement: 'e happy @ wink "[what]"' gives happy and wink."""
    head = code.split('"[what]"')[0].strip()
    name = "extend" if who.startswith("extend ") else who
    if head.startswith(name):
        head = head[len(name):]
    return [word for word in head.split() if word != "@" and not word.startswith("-")]


def has_voice_statement(project, line):
    """True when the script already plays a file for this line with a voice statement."""
    try:
        source = (project / line["file"]).read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        return False
    for text in reversed(source[:line["line"] - 1]):
        text = text.strip()
        if text and not text.startswith("#"):
            return re.match(r"voice\s", text) is not None
    return False


# What the voice says ---------------------------------------------------------

def for_waffle(text):
    """Keeps Waffle tags and escapes, and puts a backslash before every other [, < and \\."""
    return PIECE.sub(lambda m: m[0] if len(m[0]) > 1 else "\\" + m[0], text)


def spoken(what):
    """Turns on-screen text into plain spoken text, or None when it holds a [variable]."""
    text = what.replace("{{", "\1").replace("[[", "\0")   # Ren'Py shows these as { and [
    text = re.sub(r"\{alt\}.*?\{/alt\}", "", text, flags=re.S)
    text = re.sub(r"\{rb\}.*?\{/rb\}\s*\{rt\}(.*?)\{/rt\}", r"\1", text, flags=re.S)   # furigana: say the reading
    text = re.sub(r"【[^】|｜]*[|｜]([^】]*)】", r"\1", text)
    text = re.sub(r"\{(p|para|vspace)(=[^}]*)?\}", "\n", text)
    text = re.sub(r"\{[^}]*\}", "", text)
    if "[" in text:
        return None
    text = text.replace("\1", "{").replace("\0", "[").replace("%%", "%")
    return re.sub(r"[ \t]+", " ", for_waffle(text)).strip()


def direct(text, attrs, emotions):
    """Wraps the text in the tags of its image attributes, delivery inside emotion."""
    tags = [tag for a in attrs for tag in emotions.get(a, "").split()]
    emotion = [t for t in tags if t not in DELIVERY][:1]
    delivery = [t for t in tags if t in DELIVERY][:1]
    for tag in delivery + emotion:
        text = f"<{tag}>{text}</{tag}>"
    return text


# Files in the project --------------------------------------------------------

def read_config(path):
    config = configparser.ConfigParser(delimiters=("=",), comment_prefixes=("#",), interpolation=None, strict=False)
    config.optionxform = str
    try:
        config.read(path, encoding="utf-8-sig")
    except configparser.Error as error:
        raise Stop(f"{path.name} has a mistake: {error}")
    return {name: dict(config[name]) if name in config else {} for name in ("settings", "voices", "emotions", "lines")}


def add_characters(path, names):
    """Adds new characters under [voices], and leaves the rest of the file as the user wrote it."""
    before = path.read_bytes()
    text = before.decode("utf-8-sig")
    end = "\r\n" if "\r\n" in text else "\n"
    new = "".join(f"{name} ={end}" for name in names)
    text, count = re.subn(r"(?m)^\[voices\][^\n]*\n(?:#[^\n]*\n)*", lambda m: m[0] + new, text, count=1)
    if not count:
        text += f"{end}[voices]{end}{new}"
    backup = free_name(path.with_name(path.name + ".bak"))
    with open(backup, "xb") as file:
        file.write(before)
    temporary = write_temporary(path, text.encode())
    if path.read_bytes() != before:
        temporary.unlink()
        raise Stop(f"{path.name} was changed while this was running. Nothing was sent. Run this again.")
    temporary.replace(path)
    return backup


def setup_auto_voice(project, write=True):
    """Returns the config.auto_voice pattern. Adds one small file to the game when it has none."""
    pattern = None
    for path in sorted((project / "game").rglob("*.rpy")):
        for match in re.finditer(r"(?m)^\s*(?:define\s+|\$\s*)?config\.auto_voice\s*=\s*(.+?)\s*$",
                                 path.read_text(encoding="utf-8-sig", errors="replace")):
            text = re.fullmatch(r"u?([\"'])([^\"']*\{id\}[^\"']*\.\w+)\1\s*(?:#.*)?", match[1])
            if not text:
                raise Stop(f"config.auto_voice in {path.name} must be a plain name such as \"voice/{{id}}.ogg\".")
            pattern = text[2]
    setup = project / SETUP
    if write and not setup.exists():
        with open(setup, "x", encoding="utf-8") as file:
            file.write(SETUP_TEMPLATE.format(
                auto_voice="" if pattern else 'define config.auto_voice = "voice/{id}.wav"\n\n'))
    return pattern or "voice/{id}.wav"


def in_game(project, name):
    """The real path of a file of the game. Nothing outside the game folder is ever touched."""
    game = (project / "game").resolve()
    path = (game / name).parent.resolve() / Path(name).name
    if game not in path.parents:
        raise Stop(f"{name} leads out of the game folder. Check config.auto_voice, and links in the folder.")
    return path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def free_name(path):
    """The path itself, or the first name like it that is not taken."""
    names = itertools.chain([path], (path.with_name(f"{path.stem}-{n}{path.suffix}") for n in itertools.count(2)))
    return next(name for name in names if not os.path.lexists(name))   # A link that leads nowhere counts as taken.


def write_temporary(path, data):
    """Writes the data next to the path, under a hidden name that Ren'Py leaves out of builds."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex[:8]}.aniwaffle-new")
    with open(temporary, "xb") as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())
    return temporary


def create(temporary, path):
    """Gives the temporary file its name. Raises FileExistsError when the name is taken."""
    if os.name == "nt":
        os.rename(temporary, path)   # On Windows this refuses a name that is taken.
        return
    try:
        os.link(temporary, path)
        os.unlink(temporary)
    except FileExistsError:
        raise
    except OSError:   # A disk without hard links. The empty file holds the name; it never counts as a recording.
        open(path, "xb").close()
        os.replace(temporary, path)


def read_state(project):
    path = project / STATE
    if not path.exists():
        return {}
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
        for entry in state.values():
            for made in (entry, *entry.get("other", [])):
                made["path"], made["file"]   # both have to be there
        return state
    except (ValueError, AttributeError, KeyError, TypeError):
        raise Stop(f"{STATE} is damaged, so this tool cannot tell its own files from your recordings.\n"
                   "Put back a copy from a backup. If you delete it, every voice file counts as your own recording.")


def our_files(project, entry):
    """The files this tool made for a line and nobody replaced since, newest first, as (path, entry)."""
    found = []
    for made in (entry, *entry.get("other", [])) if entry else ():
        path = in_game(project, made["path"])
        if path.is_file() and digest(path.read_bytes()) == made["file"] and path not in [p for p, _ in found]:
            found.append((path, made))
    return found


def find_recording(project, path, ours):
    """The user's own audio for a line, in any file type. The file type the game plays comes first, then the newest."""
    game = (project / "game").resolve()
    audio = game / "audio" / path.relative_to(game)   # Ren'Py looks there too.
    found = [file for place in (path, audio) for suffix in (*FORMATS, ".mp2")
             for file in (place.with_suffix(suffix), place.with_suffix(suffix.upper()))
             if file.is_file() and file.stat().st_size and not any(file.samefile(own) for own, _ in ours)]
    return max(found, key=lambda file: (file in (path, audio), file.stat().st_mtime), default=None)


def spoken_line(line, config):
    """The text to send, or None and the reason there is none."""
    text = config["lines"].get(line["id"])
    if text is not None:
        return (for_waffle(text), None) if text else (None, "switched off")
    text = spoken(line["what"])
    if text is None:
        return None, "variable"
    if not any(c.isalnum() for c in text):
        return None, "no words"
    return direct(text, line["attributes"], config["emotions"]), None


def plan(project, lines, config, pattern, state):
    """Gives every line its state, and what is needed to send or convert it."""
    model = config["settings"].get("model") or "waffle:0.1-preview"
    return [plan_line(project, line, config, model, pattern, state) for line in lines]


def plan_line(project, line, config, model, pattern, state):
    if not line["id"]:
        return dict(line, state="menu question")
    if has_voice_statement(project, line):
        return dict(line, state=RECORDED)
    path = in_game(project, pattern.format(id=line["id"]))
    ours = our_files(project, state.get(line["id"]))
    made, entry = ours[0] if ours else (None, {})
    job = dict(line, path=path, made=made)

    recording = find_recording(project, path, ours)
    copied = entry.get("recording")   # made is a converted copy of a recording
    if recording or copied:
        source = recording or made
        if made == path:   # Ren'Py finds this file first, so it has to hold the recording.
            plays = copied and (not recording or digest(recording.read_bytes()) == copied)
        else:
            plays = source.suffix == path.suffix
        return dict(job, state=RECORDED if plays else ADOPT, source=source)

    voice = config["voices"].get(line["who"], "")
    if not voice:
        return dict(job, state="no voice")
    text, problem = spoken_line(line, config)
    if problem:
        return dict(job, state=problem)
    key = digest("\n".join((voice, model, text)).encode())
    job.update(voice=voice, model=model, text=text, key=key, source=made)
    if not made or entry["key"] != key:
        return dict(job, state=SEND)
    return dict(job, state=VOICED if made == path else CONVERT)


# Aniwaffle -------------------------------------------------------------------

def tls():
    try:   # The Python inside Ren'Py brings its own certificates.
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


class Refused(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


class Ended(Exception):
    """The run is over, so this line is not sent."""


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """The API never redirects, and a redirect would carry the key to another address."""

    def redirect_request(self, *_):
        return None


class Pace:
    """What the workers of a run share: one pause for all when Aniwaffle is busy, and the end of the run."""

    def __init__(self):
        self.end = threading.Event()
        self.lock = threading.Lock()
        self.until = 0.0
        self.waits = 0   # pauses in a row

    def sleep(self, seconds):
        if self.end.wait(seconds):
            raise Ended

    def ready(self):
        """Returns when nothing asks for a pause any more."""
        while (left := self.until - time.monotonic()) > 0:
            self.sleep(left)
        if self.end.is_set():
            raise Ended

    def busy(self, seconds):
        """Starts a pause for everyone, or joins the one that is on. False after six pauses in a row."""
        with self.lock:
            now = time.monotonic()
            if now >= self.until:
                self.waits += 1
            self.until = max(self.until, now + min(max(seconds, 2 ** min(self.waits - 1, 5)), 60))
            return self.waits <= 6

    def fine(self):
        with self.lock:
            self.waits = 0


def clean(text, key):
    """Text from outside, safe to show: without the key and control characters, and short."""
    text = str(text).replace(key, "[key]")
    return " ".join("".join(c if c.isprintable() else " " for c in text).split())[:300]


def read_all(response, limit, seconds=300):
    """Reads an answer that must not be larger or slower than this."""
    end, parts, size = time.monotonic() + seconds, [], 0
    while part := response.read1(1 << 16):
        parts.append(part)
        size += len(part)
        if size > limit:
            raise Refused(-1, "Aniwaffle sent more than expected.")
        if time.monotonic() > end:
            raise OSError("the answer took too long")
    if response.length:
        raise OSError("the answer was cut off")
    return b"".join(parts)


def explain(error, key):
    """The status, code and reason of an error answer, and whether to try again."""
    if 300 <= error.code < 400:
        return f"{error.code}: a redirect, which this tool does not follow.", False
    try:
        info = json.loads(read_all(error, 64 << 10, 30))
        info = info if isinstance(info, dict) else {}
    except (ValueError, OSError, Refused):
        info = {}
    code = clean(info.get("code") or "", key)
    return f"{error.code}{' ' + code if code else ''}: {clean(info.get('detail') or 'no reason given', key)}", (
        error.code in (409, 429) and info.get("retryable") is not False or info.get("retryable") is True
        or not info and error.code >= 500)


def request(key, path, body=None, pace=None, limit=4 << 20, order=None):
    pace = pace or Pace()
    headers = {"Authorization": "Bearer " + key, "User-Agent": f"aniwaffle-renpy/{VERSION}",
               "X-Aniwaffle-Client": f"renpy/{VERSION}"}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        # The same key on every retry, so a lost connection is never charged twice.
        headers.update({"Content-Type": "application/json", "Idempotency-Key": order or str(uuid.uuid4())})
    opener = urllib.request.build_opener(NoRedirect, urllib.request.HTTPSHandler(context=tls()))
    failures = 0
    while True:
        pace.ready()
        try:
            with opener.open(urllib.request.Request(API + path, data, headers), timeout=120) as response:
                answer = read_all(response, limit)
            pace.fine()
            return answer
        except urllib.error.HTTPError as error:
            with error:
                message, again = explain(error, key)
                try:
                    wait = float(error.headers.get("Retry-After") or 0)
                except ValueError:
                    wait = 0
            if not again:
                raise Refused(error.code, message)
            if error.code == 429:
                if not pace.busy(wait):
                    raise Refused(429, message)
                continue
            status = error.code
        except (OSError, http.client.HTTPException) as error:
            status, message, wait = 0, f"no connection to aniwaffle.com ({clean(error, key)})", 0
        failures += 1
        if failures == 6:
            raise Refused(status, message)
        pace.sleep(min(max(wait, 2 ** (failures - 1)), 60))


def generate(key, line, saver, pace):
    body = {"text": line["text"], "voice_id": line["voice"], "model": line["model"], "output_format": f"pcm_{RATE}"}
    line["order"] = digest(json.dumps([line["id"], body]).encode())
    pcm = request(key, "/tts", body, pace, AUDIO_LIMIT, saver.order(line["order"]))
    channels = 2 if "stereo" in line["model"] else 1
    if not pcm or len(pcm) % (2 * channels):
        raise Refused(-1, "Aniwaffle sent no audio, or only a part of it.")
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as out:
        out.setnchannels(channels)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(pcm)
    try:
        saver.save(line, encode(buffer.getvalue(), ".wav", line["path"].suffix.lower()), {"key": line["key"]})
    except Conflict:   # The audio is kept in another place.
        saver.forget(line["order"])
        raise
    saver.forget(line["order"])


class Saver:
    """Saves audio and remembers it as ours. Runs in the worker, so a line that was paid for is never dropped."""

    def __init__(self, project, state):
        self.project, self.state, self.lock = project, state, threading.Lock()
        path = project / ORDERS
        try:
            self.orders = dict(json.loads(path.read_text())) if path.exists() else {}
        except (ValueError, TypeError):
            raise Stop(f"{ORDERS} is damaged. Delete it and run this again. Lines that got no answer can be charged again.")

    def order(self, name):
        """The number a line is ordered under. It is on the disk before the line is sent, so that the next run asks
        with the same number when no answer came, and the line is charged once."""
        with self.lock:
            number = self.orders.setdefault(name, str(uuid.uuid4()))
            self.write_orders()
            return number

    def forget(self, name):
        """The audio is saved, or the user has read that it is gone. The next run that wants the line orders it anew."""
        with self.lock:
            self.orders.pop(name, None)
            self.write_orders()

    def write_orders(self):
        path = self.project / ORDERS
        if self.orders:
            write_temporary(path, json.dumps(self.orders, indent=1).encode()).replace(path)
        else:
            path.unlink(missing_ok=True)

    def write_state(self):
        write_temporary(self.project / STATE, json.dumps(self.state, indent=1, sort_keys=True).encode()
                        ).replace(self.project / STATE)

    def save(self, line, audio, origin):
        """Puts the audio in its place, or raises Conflict when the user put a file there since the plan."""
        with self.lock:
            game = (self.project / "game").resolve()
            ident, path = line["id"], in_game(self.project, line["path"].relative_to(game))   # The folder may be a link by now.
            earlier = self.state.get(ident)
            ours = our_files(self.project, earlier)   # Read again now: the plan can be an hour old.
            recording = find_recording(self.project, path, ours)
            if recording and (line["state"] != ADOPT or digest(recording.read_bytes()) != origin["recording"]):
                raise Conflict(self.keep(path, audio, origin))
            entry = {**origin, "file": digest(audio), "path": path.relative_to(game).as_posix()}
            temporary = write_temporary(path, audio)
            try:
                # Until the swap is done, either file may be the one on the disk. The hashes tell which.
                others = [{k: v for k, v in made.items() if k != "other"} for _, made in ours]
                self.state[ident] = {**entry, "other": others} if others else entry
                self.write_state()
                made = dict(ours).get(path)
                if made and path.is_file() and digest(path.read_bytes()) == made["file"]:   # Still ours, this very moment.
                    temporary.replace(path)
                else:
                    create(temporary, path)
            except FileExistsError:   # A file came in this very moment.
                self.state.pop(ident)
                if earlier:
                    self.state[ident] = earlier
                self.write_state()
                raise Conflict(self.keep(path, audio, origin))
            finally:
                temporary.unlink(missing_ok=True)
            for own, made in ours:   # Our own file of an earlier type. A recording is never deleted.
                if own != path and digest(own.read_bytes()) == made["file"]:
                    own.unlink()
            self.state[ident] = entry   # Reaches the disk with the next line or at the end. The hashes do until then.

    def keep(self, path, audio, origin):
        """The new audio of a line whose place is taken. It was paid for, so it is kept outside the game."""
        if "key" not in origin:
            return None
        place = free_name(self.project / OFF / path.relative_to((self.project / "game").resolve()))
        create(write_temporary(place, audio), place)
        return place

    def switch_off(self, line):
        """Moves our own file of a line out of the game. Nothing is deleted."""
        with self.lock:
            for own, made in our_files(self.project, self.state.get(line["id"])):
                place = free_name(self.project / OFF / own.relative_to((self.project / "game").resolve()))
                place.parent.mkdir(parents=True, exist_ok=True)
                if digest(own.read_bytes()) == made["file"]:
                    shutil.move(own, place)

    def tidy(self):
        """Finishes what a run that was cut off left behind."""
        for ident, entry in self.state.items():
            ours = our_files(self.project, entry) if entry.get("other") else []
            for own, _ in ours[1:]:
                own.unlink()
            if ours:
                self.state[ident] = {k: v for k, v in ours[0][1].items() if k != "other"}


def encode(audio, old, new):
    """Turns audio of one file type into another, with ffmpeg."""
    if old == new:
        return audio
    with tempfile.TemporaryDirectory() as folder:
        source, target = Path(folder, "in" + old), Path(folder, "out" + new)
        source.write_bytes(audio)
        try:
            run = subprocess.run(["ffmpeg", "-v", "error", "-i", str(source), "-vn", *FORMATS[new], str(target)],
                                 stdin=subprocess.DEVNULL, capture_output=True, env=child_environment(), timeout=300)
        except subprocess.TimeoutExpired:
            raise Stop(f"ffmpeg did not finish writing {new} in five minutes.")
        if run.returncode:
            raise Stop(f"ffmpeg could not write {new}: {run.stderr.decode(errors='replace').strip()[-300:]}")
        return target.read_bytes()


def check_format(suffix, jobs):
    if suffix not in FORMATS:
        raise Stop(f"config.auto_voice ends in {suffix}. Use .wav, .ogg, .opus, .mp3 or .flac.")
    if shutil.which("ffmpeg"):
        return
    if suffix != ".wav":
        raise Stop(f"config.auto_voice ends in {suffix}, which needs ffmpeg. Install ffmpeg, or use .wav.")
    for job in jobs:
        if job["state"] in (CONVERT, ADOPT):
            raise Stop(f"The game plays {suffix} files, and {job['source'].name} is another type. "
                       "Install ffmpeg and run this again to convert it.")


def get_key():
    key = os.environ.get("ANIWAFFLE_API_KEY", "").strip()
    if not key and sys.stdin.isatty():
        key = getpass.getpass("Paste your Aniwaffle API key (it stays hidden and is not saved): ").strip()
    if not key:
        raise Stop("No API key. Set ANIWAFFLE_API_KEY, or run this in a terminal and paste it.")
    if not re.fullmatch(r"[!-~]+", key):
        raise Stop("This is not an API key: it has a space, a line break or a special character in it. Copy it again.")
    return key


def get_voices(key):
    """The voices that Waffle can speak with. The list also names voices of other suppliers, which it cannot."""
    try:
        voices = json.loads(request(key, "/voices"))["voices"]
        return {voice["id"]: voice for voice in voices
                if voice.get("output_formats") is None or {"pcm_24000", "pcm_48000"} <= set(voice["output_formats"])}
    except Refused as error:
        raise Stop("The API key was not accepted. Copy it again." if error.status == 401 else f"Aniwaffle said {error}")
    except (ValueError, KeyError, TypeError, AttributeError):
        raise Stop("Aniwaffle sent a voice list that this tool cannot read. Try again later.")


# The command -----------------------------------------------------------------

def show_line(job, state=""):
    name = job["id"] or f"{job['file']}:{job['line']}"
    text = job.get("text", job["what"]).replace("\n", " ")
    print(f"  {name}  {state}{job['who']}: {text}")


def show_plan(jobs, show_all):
    groups = {}
    for job in jobs:
        groups.setdefault(job["state"], []).append(job)
    send = groups.get(SEND, [])
    if show_all:
        print(f"All {len(jobs)} lines:")
        for job in jobs:
            show_line(job, f"({job['state']})  ")
    characters = sum(len(job["text"]) for job in send)
    print(f"To send: {len(send)} {'line' if len(send) == 1 else 'lines'}, {characters} characters of text.")
    long = [job for job in send if len(job["text"].encode("utf-16-le")) // 2 > FREE_LIMIT]
    if long:
        print(f"Over {FREE_LIMIT} characters, which the Free plan does not accept: "
              + ", ".join(job["id"] for job in long[:10]) + (" ..." if len(long) > 10 else ""))
    if not show_all:
        for job in send[:10]:
            show_line(job)
        if len(send) > 10:
            print(f"  ... and {len(send) - 10} more. Add --all to see every line.")
    voiced = len(groups.get(VOICED, []) + groups.get(CONVERT, []))
    if voiced:
        print(f"Already voiced: {voiced}.")
    reasons = {}
    for state, reason in SKIPPED.items():
        reasons.setdefault(reason, []).extend(groups.get(state, []))
    for reason, skipped in reasons.items():
        if not skipped:
            continue
        who = ": " + ", ".join(dict.fromkeys(job["who"] for job in skipped)) if "without a voice" in reason else ""
        print(f"Skipped: {len(skipped)} that {reason}{who}.")
        if skipped[0]["state"] in ("variable", "menu question") and not show_all:
            for job in skipped[:10]:
                show_line(job)


def report_conflict(line, conflict):
    kept = f" The new audio is in {conflict}." if conflict.args[0] else ""
    print(f"  {line['id']}: you put a file there while this was running. Yours stays.{kept}")


def voice_lines(key, send, saver):
    """Generates three lines at a time. Returns how many were not saved."""
    failed, pace, pool = 0, Pace(), ThreadPoolExecutor(3)
    jobs = {pool.submit(generate, key, line, saver, pace): line for line in send}
    try:
        for count, job in enumerate(as_completed(jobs), 1):
            ident, error = jobs[job]["id"], job.exception()
            if isinstance(error, Refused) and (error.status in (0, 401, 402, 403, 429) or 300 <= error.status < 400):
                raise Stop(f"Stopped at {ident}. Aniwaffle said {error}\n"
                           "Finished lines are saved. Run the same command to go on.")
            if error and not isinstance(error, (Refused, Conflict)):
                raise error
            failed += bool(error)
            print(f"  [{count}/{len(send)}] {ident}" + (f" failed. Aniwaffle said {error}" if isinstance(error, Refused) else ""))
    except BaseException as error:
        pace.end.set()
        if isinstance(error, KeyboardInterrupt):
            print("\nStopping. Waiting for the lines on their way, because they are already paid for.")
        raise
    finally:   # On every way out, after the lines on their way are done.
        pool.shutdown(cancel_futures=True)
        ended = [(line, job.exception()) for job, line in jobs.items() if not job.cancelled()]
        for line, error in ended:
            if isinstance(error, Conflict):
                report_conflict(line, error)
        gone = [line for line, error in ended if isinstance(error, Refused) and error.status == 410]
        if gone:
            print("Aniwaffle no longer has the audio of these lines, and they may already have been charged: "
                  f"{', '.join(line['id'] for line in gone)}. Run the same command to order them once more.", flush=True)
            for line in gone:   # Only now, after the user was told.
                saver.forget(line["order"])
    return failed


def agree(args, question):
    if args.yes:
        return True
    return sys.stdin.isatty() and input(question + " [y/N] ").strip().lower() in ("y", "yes")


def run(args):
    if args.voices:
        for voice in sorted(get_voices(get_key()).values(), key=lambda v: v["name"]):
            licence = {"allowed": "commercial use allowed", "prohibited": "non-commercial"}.get(
                voice.get("commercial_use"), "licence not stated")
            print(f"{voice['id']}  {voice['name']}  ({licence})")
        print(FREE_NOTE)
        return 0
    if not args.project:
        raise Stop("Add the folder of your game, the one that holds the game folder.")
    project = Path(args.project).expanduser().resolve()
    if not (project / "game").is_dir():
        raise Stop(f"{project} has no game folder. Give the project folder itself.")
    with only_run(project):
        return voice_game(args, project)


def voice_game(args, project):
    lines = export_dialogue(find_sdk(args.renpy), project)
    names = list(dict.fromkeys(line["who"] for line in lines if line["id"]))
    path = project / CONFIG
    if not path.exists():
        print(f"Found {sum(1 for line in lines if line['id'])} lines and {len(names)} characters: {', '.join(names)}.")
        if args.dry_run:
            print(f"Run this without --dry-run to write {CONFIG}, where each character gets a voice.")
            return 0
        with open(path, "x", encoding="utf-8") as file:
            file.write(CONFIG_TEMPLATE.format(voices="\n".join(f"{name} =" for name in names)))
        print(f"Now open {path}, give each character a voice ID, and run this again.")
        return 0
    config = read_config(path)
    new = [name for name in names if name not in config["voices"]]
    if new and args.dry_run:
        print(f"New characters: {', '.join(new)}. A run without --dry-run adds them to {CONFIG}.")
    elif new:
        backup = add_characters(path, new)
        print(f"New characters added to {CONFIG}: {', '.join(new)}. The file as it was is in {backup.name}.")

    pattern = setup_auto_voice(project, write=not args.dry_run)
    state = read_state(project)
    jobs = plan(project, lines, config, pattern, state)
    off = [job for job in jobs if job.get("made") and job["state"] not in (SEND, VOICED, CONVERT, RECORDED, ADOPT)]
    if not any(config["voices"].values()) and not off:
        raise Stop(f"No character has a voice yet. Open {path} and add a voice ID.")
    check_format(Path(pattern).suffix.lower(), jobs)
    show_plan(jobs, args.all)
    send = [job for job in jobs if job["state"] == SEND]
    convert = [job for job in jobs if job["state"] in (CONVERT, ADOPT)]
    known = {line["id"] for line in lines}
    unused = [made["path"] for ident, entry in state.items() if ident not in known
              for _, made in our_files(project, entry)]
    if unused:
        print(f"Made by this tool, and no line uses them any more: {', '.join(unused)}")
    for ident in sorted(config["lines"].keys() - known):
        print(f"Note: {ident} under [lines] matches no line. The text of a line is part of its identifier.")
    if off:
        print(f"Voiced earlier and now without a voice, but the game still plays them: {', '.join(j['id'] for j in off)}")
    if args.dry_run:
        return 0
    saver = Saver(project, state)
    saver.tidy()
    try:
        return work(args, project, pattern, saver, off, convert, send)
    finally:
        if state:
            saver.write_state()


def work(args, project, pattern, saver, off, convert, send):
    if off:
        if agree(args, f"Move these {len(off)} generated files out of the game, to {OFF}?"):
            for job in off:
                saver.switch_off(job)
            print(f"Moved to {project / OFF}. Move a file back to hear it again.")
        else:
            print("They stay where they are.")
    if convert:
        own = sum(job["state"] == ADOPT for job in convert)
        print(f"Converting {len(convert)} files to {Path(pattern).suffix}, {own} of them your own recordings. "
              "This uses no credits.")
        for job in convert:
            audio = job["source"].read_bytes()
            origin = {"recording": digest(audio)} if job["state"] == ADOPT else {"key": job["key"]}
            try:
                saver.save(job, encode(audio, job["source"].suffix.lower(), job["path"].suffix.lower()), origin)
            except Conflict as conflict:
                report_conflict(job, conflict)
    if not send:
        return 0

    key = get_key()
    voices = get_voices(key)
    used = list(dict.fromkeys(line["voice"] for line in send))
    unknown = [voice for voice in used if voice not in voices]
    if unknown:
        raise Stop(f"This key has no voice {', '.join(unknown)}. Run with --voices to see the list.")
    print(FREE_NOTE)
    for right, words in (("prohibited", "Not for commercial use"), (None, "Licence not stated")):
        limited = [voices[v]["name"] for v in used if voices[v].get("commercial_use") != "allowed"
                   and (voices[v].get("commercial_use") == "prohibited") == (right == "prohibited")]
        if limited:
            print(f"{words}: {', '.join(limited)}.")
    if not args.yes and not sys.stdin.isatty():
        raise Stop("Nothing was sent. Add --yes to go ahead without a question.")
    if not agree(args, "Send these lines? This uses credits."):
        print("Nothing was sent.")
        return 0
    failed = voice_lines(key, send, saver)
    print(f"Saved {len(send) - failed} of {len(send)} in {(project / 'game' / pattern).parent}. Start your game to hear them.")
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser(description="Voice every line of a Ren'Py game with Aniwaffle.")
    parser.add_argument("project", nargs="?", help="the folder of your game")
    parser.add_argument("--renpy", help="the Ren'Py SDK folder, when you run this with another Python")
    parser.add_argument("--dry-run", action="store_true", help="say what would be done, then stop")
    parser.add_argument("--all", action="store_true", help="show every line with its identifier and state")
    parser.add_argument("--yes", action="store_true", help="do not ask before sending or moving files")
    parser.add_argument("--voices", action="store_true", help="list the voices your key can use")
    sys.stdout.reconfigure(errors="replace")
    try:
        return run(parser.parse_args())
    except Stop as problem:
        sys.stdout.flush()
        print(problem, file=sys.stderr)
        return 1
    except OSError as problem:
        print(f"A file could not be read or written, so this stopped: {problem}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nStopped. Finished lines are saved.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
