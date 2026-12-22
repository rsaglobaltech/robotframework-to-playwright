"""Shared helpers: hashing, JSON files, path safety and secret redaction."""
import hashlib
import json
import os
import re
import shlex
import sys
import time
from pathlib import Path

SKIP_DIRS = {".git", ".hg", ".svn", ".venv", "venv", "env", "node_modules", "__pycache__", ".tox",
             ".idea", ".vscode", ".pytest_cache", "site-packages"}
SECRET_NAME = re.compile(r"(^|[_\s.-])(pass|passwd|password|pwd|passphrase|secret|token|api_?key|apikey|credentials?|"
                         r"private_?key|auth)([_\s.-]|$)|password|passwd|secret|token", re.I)
LOCATOR_LIKE = re.compile(r"^(id|name|css|xpath|link|partial link|class|tag|text|data|dom|jquery|sizzle|identifier|default)"
                          r"\s*[:=]|^\(?//|^[#.]", re.I)
SECRET_KEYWORDS = {"inputpassword", "fillsecret", "typesecret"}
TYPING_KEYWORDS = {"inputtext", "filltext", "typetext"}
SECRET_FIELD = re.compile(r"pass(word|wd|phrase)?\b|pwd|secret|token|passw", re.I)       # in a locator
JSON_FIELD = re.compile(r'\\*"([\w.-]+)\\*"\s*:\s*\\*"([^"\\]+)')       # "name": "value" inside a text
MASK = "***"


PACKAGE = "pythonpath:"       # starts the name of a file that is in a package folder, not in the project


class UsageError(Exception):
    """A problem the user can fix; printed without a traceback."""


def fail(message):
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(2)


def main_guard(fn):
    for stream in (sys.stdout, sys.stderr):          # names can hold characters that a Windows console page lacks
        stream.reconfigure(encoding="utf-8", errors="replace")
    try:
        raise SystemExit(fn() or 0)
    except UsageError as e:
        fail(e)


def norm(name):
    """Robot Framework ignores case, spaces and underscores in keyword and variable names."""
    return re.sub(r"[\s_]", "", name).lower()


def sha(data):
    if not isinstance(data, (bytes, str)):
        data = json.dumps(data, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(data.encode() if isinstance(data, str) else data).hexdigest()


def file_sha(path):
    """Hash of a file. Line endings do not count, because Git can change them from one system to another."""
    p = Path(path)
    return sha(p.read_bytes().replace(b"\r\n", b"\n")) if p.is_file() else None


def patient(action):
    """Try again while another program uses the file, which Windows does not allow."""
    for wait in (0.1, 0.3, 1):
        try:
            return action()
        except PermissionError:
            time.sleep(wait)
    return action()


def portable_path(path, base, os_path=os.path):
    """`path` seen from `base`, with / on every system; absolute when they are on different Windows drives."""
    try:
        found = os_path.relpath(path, base)
    except ValueError:
        found = os_path.abspath(path)
    return found.replace("\\", "/") if os_path.sep == "\\" else found


def split_command(text, windows=os.name == "nt"):
    """A command line as a list. On Windows, \\ separates folders and does not escape."""
    if not windows:
        return shlex.split(text)
    return [x[1:-1] if len(x) > 1 and x[0] == x[-1] and x[0] in "\"'" else x for x in shlex.split(text, posix=False)]


def walk_files(root):
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS)
        for f in sorted(files):
            yield Path(d) / f


def tree_hash(root):
    return sha([(p.relative_to(root).as_posix(), file_sha(p)) for p in walk_files(root)])


def read_json(path, default=None):
    p = Path(path)
    if not p.exists():
        if default is not None:
            return default
        raise UsageError(f"{p} does not exist; run the previous step first")
    return json.loads(patient(lambda: p.read_text(encoding="utf-8")))


def write_json(path, data):
    """Atomic, so that an interrupted run never leaves half a file."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    patient(lambda: os.replace(tmp, p))


def source_path(root, folders, rel):
    """Where a file of the inventory is on disk."""
    if not rel.startswith(PACKAGE):
        return Path(root) / rel
    found = [Path(f) / rel[len(PACKAGE):] for f in folders]
    return next((p for p in found if p.is_file()), found[0] if found else Path(rel))


def ensure_outside(source, target):
    s, t = Path(source).resolve(), Path(target).resolve()
    if t == s or s in t.parents:
        raise UsageError(f"{t} is inside the Robot Framework project {s}; choose a directory outside it")
    return t


class Redactor:
    """Masks known secret values in free text. The values live in memory only."""

    def __init__(self):
        self.values = set()
        self._pattern = (0, None)

    def add(self, value):
        v = str(value)
        m = re.fullmatch(r"%\{[^}=]+=(.*)\}", v)
        v = m.group(1) if m else v
        if v and v != MASK and not re.search(r"[$@&%]\{", v) and not re.match(r"^\$\w+$", v) and not LOCATOR_LIKE.search(v):
            self.values.add(v)
            return True
        return bool(m)

    def add_json(self, text):
        for name, value in JSON_FIELD.findall(text):
            if SECRET_NAME.search(name):
                self.add(value)

    def text(self, s):
        if s in self.values:
            return MASK
        if self._pattern[0] != len(self.values):
            long = sorted((v for v in self.values if len(v) >= 4), key=len, reverse=True)
            self._pattern = (len(self.values), re.compile(rf"(?<!\w)(?:{'|'.join(map(re.escape, long))})(?!\w)") if long else None)
        return self._pattern[1].sub(MASK, s) if self._pattern[1] else s

    def scrub(self, obj, keys=("args", "value", "values", "condition", "doc", "message", "expected", "detail")):
        def go(o, active):
            if isinstance(o, str):
                return self.text(o) if active else o
            if isinstance(o, list):
                return [go(x, active) for x in o]
            if isinstance(o, dict):
                return {k: go(v, active or k in keys) for k, v in o.items()}
            return o
        return go(obj, False)
