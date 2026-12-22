"""What a test does besides its assertions: list options, keys, files, request bodies and clicks, of both versions."""
import json
import re
import zipfile
from collections import Counter
from urllib.parse import parse_qsl

from .common import norm

CLICKS = {"clickelement", "clickbutton", "clicklink", "clickimage", "clickelementatcoordinates", "doubleclickelement", "click", "clickwithoptions",
          "selectcheckbox", "unselectcheckbox", "selectradiobutton", "checkcheckbox", "uncheckcheckbox", "tap"}
METHODS = {m + end: m.upper() for m in ("post", "put", "patch", "delete") for end in ("", "onsession", "request")}
KEYS = {"return": "enter", "ctrl": "control", "controlormeta": "control", "esc": "escape", "command": "meta", "cmd": "meta", "back_space": "backspace",
        "up": "arrowup", "down": "arrowdown", "left": "arrowleft", "right": "arrowright", "arrow_up": "arrowup", "arrow_down": "arrowdown",
        "arrow_left": "arrowleft", "arrow_right": "arrowright", "page_up": "pageup", "page_down": "pagedown", "": "space", " ": "space",
        "\\13": "enter", "\\9": "tab", "\\09": "tab", "\\27": "escape", "\\8": "backspace", "\\08": "backspace", "\\127": "delete", "\\32": "space"}
NAMED = set(KEYS.values()) | {"tab", "delete", "home", "end", "insert", "shift", "alt", *(f"f{i}" for i in range(1, 13))}
EDITING = {"key: " + k for k in ("control+a", "backspace", "delete", "home", "end", "shift+home", "shift+end")}


def _key(text):
    """One notation for a key or a combination of keys."""
    parts = ["space"] if text == " " else str(text).lower().split("+")
    return "+".join(re.sub(r"^(?:key|digit)(?=\w$)", "", KEYS.get(p, p)) for p in parts)


def _selenium_key(text):
    """A key for SeleniumLibrary, or None when the keyword types the text."""
    parts = _key(text).split("+")
    known = parts[0] in NAMED if len(parts) > 1 else parts[0] in NAMED and (str(text).isupper() or str(text).startswith("\\"))
    return "+".join(parts) if known else None


def _keys(r):
    """(keys, typed texts) of a record of the original."""
    n, args = norm(r["keyword"]), [str(a) for a in r["resolved"] if a is not None]
    if n == "keyboardinput":
        return [], args[1:2]
    if n == "keyboardkey":
        return [_key(a) for a in args[1:2] if args[0].lower() == "press"], []
    if n not in ("presskey", "presskeys"):
        return [], []
    given = [str(a) for a in r["resolved"][1:] if a is not None]
    if r["library"] == "Browser":
        return [_key(a) for a in given], []
    found = [(_selenium_key(a), a) for a in given]
    return [k for k, _ in found if k], [a for k, a in found if not k]


def typed_values(records):
    """Every text that the original types, in order."""
    return [v for r in records for v in ([r["typed"]] if r.get("typed") is not None else _keys(r)[1] if r.get("keyword") else [])]


def _leaves(value, path=""):
    if isinstance(value, dict) and value:
        return [x for k in value for x in _leaves(value[k], f"{path}.{k}" if path else str(k))]
    if isinstance(value, list) and value:
        return [x for i, v in enumerate(value) for x in _leaves(v, f"{path}.{i}" if path else str(i))]
    if isinstance(value, float) and value.is_integer():
        value = int(value)                      # JavaScript has one kind of number
    return [(path, json.dumps(value, ensure_ascii=False))]


def _body_values(method, body):
    """One entry for each value, so that a generated value does not hide the others."""
    if body.get("json") is not None:
        found = _leaves(body["json"])
    elif isinstance(data := body.get("data"), dict):
        found = [(k, str(x)) for k, v in data.items() for x in (v if isinstance(v, list) else [v])]
    elif data in (None, ""):
        found = []
    else:
        try:
            found = _leaves(json.loads(data))
        except (TypeError, ValueError):
            form = parse_qsl(str(data), keep_blank_values=True) if re.fullmatch(r"[^\s={}<>]+=[^\s{}<>]*", str(data)) else None
            found = form or [("", str(data))]
    return [f"{method} body{' ' + path if path else ''}: {value}" for path, value in found]


def _name(path):
    return re.split(r"[\\/]", str(path))[-1]


def original_actions(records):
    values, counts = [], Counter()
    for r in records:
        n, args = norm(r.get("keyword") or ""), r.get("resolved") or []
        if r.get("library") == "RequestsLibrary" and n in METHODS:
            counts[METHODS[n]] += 1
            values += _body_values(METHODS[n], r.get("body") or {})
        elif n in CLICKS:
            counts["click"] += 1
        elif m := re.fullmatch(r"selectfromlistby(label|value|index)", n):
            values += [f"option {m[1]}: {v}" for v in args[1:] if v is not None]
        elif n == "selectoptionsby" and len(args) > 2:
            by = str(args[1]).lower().replace("text", "label")
            values += [f"option {by}: {v}" for v in args[2:] if v is not None]
        elif n in ("choosefile", "uploadfilebyselector"):
            values += [f"file: {_name(p)}" for a in args[1:] if a is not None for p in str(a).split("\n")]
        elif n in ("uploadfile", "promisetouploadfile"):
            values += [f"file: {_name(a)}" for a in args[:1] if a is not None]
        else:
            values += [f"key: {k}" for k in _keys(r)[0]] if n else []
    return {"values": values, "counts": dict(counts)}


def merge_actions(runs):
    """What every run does; the other values are generated data."""
    values, counts = Counter(runs[0]["values"]) if runs else Counter(), Counter(runs[0]["counts"]) if runs else Counter()
    for r in runs[1:]:
        values &= Counter(r["values"])
        counts &= Counter(r["counts"])
    return {"values": sorted(values.elements()), "counts": dict(counts)}


def trace_actions(path):
    """The actions of a migrated test, from its Playwright trace. None when it cannot be read."""
    values, bodies, counts = [], [], Counter()
    try:
        with zipfile.ZipFile(path) as z:
            names = set(z.namelist())
            read = lambda end: [json.loads(x) for n in sorted(names) if n.endswith(end) for x in z.read(n).decode("utf-8").split("\n") if x.strip()]
            for e in read(".trace"):
                if e.get("type") != "before":
                    continue
                method, p = e.get("method"), e.get("params") or {}
                if method == "selectOption":
                    values += [f"option {'any' if k == 'valueOrLabel' else k}: {o[k]}" for o in p.get("options") or [] for k in ("valueOrLabel", "value", "label", "index") if k in o]
                elif method in ("press", "keyboardPress"):
                    values.append(f"key: {_key(p.get('key', ''))}")
                elif method == "setInputFiles":
                    values += [f"file: {_name(f)}" for f in p.get("localPaths") or [x.get("name") for x in p.get("payloads") or []]]
                elif method in ("click", "dblclick", "tap", "check", "uncheck"):
                    counts["click"] += 1
                elif method in ("fill", "blur"):
                    values.append({"fill": "clear"}.get(method, method))
            for e in read(".network"):
                s = e.get("snapshot") or {}
                request = s.get("request") or {}
                if not s.get("_apiRequestRef") or request.get("method") not in METHODS.values():
                    continue                    # the page sent it, or it only reads
                counts[request["method"]] += 1
                post = request.get("postData") or {}
                file = post.get("_file") or ("resources/" + post["_sha1"] if post.get("_sha1") else None)
                data = z.read(file).decode("utf-8", "replace") if file in names else post.get("text")
                if "urlencoded" in post.get("mimeType", ""):
                    data = {}
                    for k, v in parse_qsl(z.read(file).decode("utf-8", "replace") if file in names else "", keep_blank_values=True) or [(x["name"], x["value"]) for x in post.get("params") or []]:
                        data.setdefault(k, []).append(v)
                bodies += _body_values(request["method"], {"data": data})
    except (OSError, ValueError, KeyError, zipfile.BadZipFile):
        return None
    return {"values": values + bodies, "counts": dict(counts)}


def action_findings(src, tgt):
    """Values and actions of the original that the migrated test lacks."""
    def finding(code, detail, severity="error"):
        return {"code": code, "severity": severity, "id": None, "detail": detail}
    if tgt is None:
        return [finding("actions-not-recorded", "there is no Playwright trace, so the options, keys, files and request bodies of the original cannot be compared")] if src["values"] else []
    have, out = Counter(tgt["values"]), []
    for value, n in Counter(src["values"]).items():
        lacking = n
        for same in (value, re.sub(r"^option (?:label|value):", "option any:", value)):
            used = min(lacking, have[same])
            have[same] -= used
            lacking -= used
        if lacking:
            replaced = "clear" in tgt["values"] and value in EDITING or "blur" in tgt["values"] and value == "key: tab"
            out.append(finding("missing-action", f"the original uses {value!r}{f' {lacking} more times' if lacking > 1 else ''}, the migrated test does not"
                               + (" (it writes or leaves the field directly)" if replaced else ""), "warning" if replaced else "error"))
    for name, n in src["counts"].items():
        if (now := tgt["counts"].get(name, 0)) < n:
            out.append(finding("fewer-actions", f"{name}: {n} in the original, {now} in the migrated test", "warning"))
    return out


def last_attempts(records):
    """Without the earlier attempts of `Wait Until Keyword Succeeds`: they are one check that was repeated."""
    last = {}
    for r in records:
        if "retry_end" in r:
            last[r["retry_end"][0]] = r["retry_end"][1]
    return [r for r in records if "retry_end" not in r and all(last.get(w, n) == n for w, n in r.get("retry") or [])]


def suite_teardown_work(records):
    """What the suite teardown of the original does, in the words that the Playwright reporter also uses."""
    a = original_actions(records)
    return sorted([f"types {v}" for v in typed_values(records) if v] + (["click"] if a["counts"].get("click") else [])
                  + [f"{m} request" for m, n in a["counts"].items() if m != "click" for _ in range(n)])


def suite_teardown_findings(required, before, after):
    def finding(detail):
        return {"code": "missing-suite-teardown", "severity": "error", "id": None, "detail": detail}
    if not required:
        return []
    if after is None:
        return [finding("the original suite teardown has no counterpart that ran; put it in suiteCleanup, from afterAll")]
    lost = Counter(before) - Counter(after)
    return [finding(f"the original suite teardown does this and the migrated one does not: {', '.join(sorted(lost.elements()))}")] if lost else []
