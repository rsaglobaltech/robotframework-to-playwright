"""Robot Framework listener: records executed assertions with their source line. Self-contained on purpose,
because it runs inside the project's own Robot Framework environment."""
import json
import os
import re

ROBOT_LISTENER_API_VERSION = 2
OUT = os.environ.get("RFMIG_EVIDENCE")
ALLOWED = set(filter(None, os.environ.get("RFMIG_ALLOWED_HOSTS", "").lower().split(",")))
NAVIGATION = {"goto", "openbrowser", "newpage", "createwebdriver", "connecttobrowser", "get", "post", "put", "patch", "delete", "head", "options",
              "createsession"}
TYPING = {"inputtext", "inputpassword", "filltext", "typetext", "fillsecret", "typesecret"}
ACTIONS = re.compile(r"^(double)?click|^tap$|^(un)?(select|check)checkbox$|^selectradiobutton$|^selectfromlistby|^selectoptionsby$|^presskeys?$|^keyboard(key|input)$"
                     r"|^choosefile$|^uploadfile|^promisetouploadfile$")
BODY = re.compile(r"^(?:post|put|patch|delete)(onsession|request)?$")
RETRY = "waituntilkeywordsucceeds"
URL = re.compile(r"\b(?:https?|wss?)://(?:[^/\s@]*@)?(\[[^\]]+\]|[^/\s:?#]+)", re.I)
INTEREST = re.compile(r"should|^wait|^fail$|^get|storagegetitem|expecterror|^(post|put|patch|delete|head|options)(onsession)?$")
BDD = re.compile(r"^(given|when|then|and|but)\s+(?=\S)", re.I)
_test, _stack, _retries = [None], [], [0]


def _name(attrs):
    """Keyword name without the Given/When/Then prefix that Robot keeps in it."""
    return BDD.sub("", attrs.get("kwname") or "")


def _write(record):
    with open(OUT, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def _resolve(args):
    from robot.libraries.BuiltIn import BuiltIn
    out = []
    for a in args:
        try:
            secret = re.match(r"^[$%](\w+)$", a)       # Browser Library resolves $NAME itself, to keep it out of the log
            v = BuiltIn().replace_variables(f"{a[0]}{{{secret.group(1)}}}" if secret else a)
            if re.match(r"^@\{[^}]+\}$", a) and isinstance(v, (list, tuple)):
                out += json.loads(json.dumps(list(v), default=str))
                continue
            out.append(v if isinstance(v, (str, int, float, bool)) or v is None else json.loads(json.dumps(v, default=str)))
        except Exception:
            out.append(None)
    return out


def _plain(value):
    if isinstance(value, bytes):
        return value.decode("utf-8", "replace")
    return json.loads(json.dumps(value, default=str))


def _body(n, args, resolved):
    """data and json of a request, with their structure: Robot shows a named argument as text."""
    from robot.libraries.BuiltIn import BuiltIn
    first, out = 2 if BODY.match(n).group(1) else 1, {}
    named = [re.match(r"^(\w+)=", a) for a in args]
    for i, key in enumerate(("data", "json"), first):
        if i < len(args) and i < len(resolved) and not any(m and m.group(1) in ("data", "json", "params", "headers", "files", "expected_status", "msg") for m in named[:i + 1]):
            out[key] = resolved[i]
    for a, m in zip(args, named):
        if m and m.group(1) in ("data", "json"):
            try:
                out[m.group(1)] = _plain(BuiltIn().replace_variables(a[m.end():]))
            except Exception:
                pass
    return out


def _loopback(h):
    h = h.lower().strip("[]")
    return h in ("localhost", "::1") or h.endswith(".localhost") or re.match(r"127(\.\d+){3}$", h)


def start_test(name, attrs):
    _test[0] = name


def end_test(name, attrs):
    _test[0] = None


def start_keyword(name, attrs):
    n = re.sub(r"[\s_]", "", _name(attrs)).lower()
    interesting = bool(attrs.get("libname")) and (INTEREST.search(n) or ACTIONS.search(n) or n in NAVIGATION | TYPING) and attrs.get("status") != "NOT RUN"
    resolved = _resolve(attrs["args"]) if interesting else None
    body = _body(n, attrs["args"], resolved) if interesting and attrs["libname"] == "RequestsLibrary" and BODY.match(n) else None
    if _stack and _stack[-1]["retry"]:
        _stack[-1]["attempts"] += 1
    _retries[0] += n == RETRY
    ending = _stack[0]["ending"] if _stack else _test[0] is None and str(attrs.get("type")).upper() == "TEARDOWN"
    _stack.append({"resolved": resolved, "body": body, "source": attrs.get("source"), "line": attrs.get("lineno"), "ending": ending,
                   "retry": _retries[0] if n == RETRY else None, "attempts": 0})
    if n in NAVIGATION and resolved:
        for a in resolved:
            for h in URL.findall(str(a)):
                if not _loopback(h) and h.lower() not in ALLOWED:
                    _write({"violation": h})
                    os._exit(97)     # the only way a listener can stop the request before it is sent


def end_keyword(name, attrs):
    me = _stack.pop() if _stack else {"resolved": None, "retry": None}
    resolved = me["resolved"]
    if me["retry"]:
        _write({"retry_end": [me["retry"], me["attempts"]]})
    if resolved is None or attrs.get("status") == "NOT RUN":
        return
    n = re.sub(r"[\s_]", "", _name(attrs)).lower()
    typed = str(resolved[1]) if n in TYPING and len(resolved) > 1 and resolved[1] is not None else None
    _write({"test": _test[0], "typed": typed, "library": attrs["libname"], "keyword": _name(attrs), "args": [str(a) for a in attrs["args"]],
            "resolved": resolved, "source": attrs.get("source"), "line": attrs.get("lineno"),
            "callers": [[s["source"], s["line"]] for s in _stack if s["source"]], "status": attrs["status"], "body": me["body"],
            "retry": [[s["retry"], s["attempts"]] for s in _stack if s["retry"]], "ending": me["ending"]})
