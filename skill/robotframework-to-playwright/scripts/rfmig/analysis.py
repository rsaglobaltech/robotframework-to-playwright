"""Keyword resolution, dependency graph, assertion points and migration order."""
import json
import os
import re
from functools import lru_cache
from itertools import count
from pathlib import Path

from .common import PACKAGE, norm, sha, source_path
from .model import UI_LIBRARIES, container_steps, imported_from, python_keywords, walk_steps

DATA = json.loads((Path(__file__).parent / "data" / "library_keywords.json").read_text(encoding="utf-8"))
STANDARD = {"BuiltIn", "Collections", "String", "DateTime", "OperatingSystem", "Process", "XML", "Dialogs", "Screenshot", "Telnet", "Remote", "Easter"}
LIB_INDEX = {lib: {norm(k): k for k in d["keywords"]} for lib, d in DATA.items()}
VAR = re.compile(r"[$@&%]\{([^{}\[\]]+)\}")
OPENERS = {"openbrowser", "newbrowser", "newpage", "newcontext", "newpersistentcontext", "connecttobrowser", "createwebdriver"}
SUITE_SETTERS = {"setsuitevariable", "setglobalvariable"}
GUARDS = {"runkeywordandreturnstatus", "runkeywordandignoreerror", "runkeywordandexpecterror", "runkeywordandwarnonfailure",
          "runkeywordandcontinueonfailure"}
WAITS = re.compile(r"^wait(until|for)")
# Position of the first keyword name in BuiltIn "run keyword" variants.
RUNNERS = {"runkeyword": 0, "runkeywordandcontinueonfailure": 0, "runkeywordandexpecterror": 1, "runkeywordandignoreerror": 0,
           "runkeywordandreturn": 0, "runkeywordandreturnif": 1, "runkeywordandreturnstatus": 0, "runkeywordandwarnonfailure": 0,
           "runkeywordif": 1, "runkeywordunless": 1, "runkeywordifallcriticaltestspassed": 0, "runkeywordifanytestsfailed": 0,
           "runkeywordifalltestspassed": 0, "runkeywordiftestfailed": 0, "runkeywordiftestpassed": 0, "runkeywordiftimeoutoccurred": 0,
           "repeatkeyword": 1, "waituntilkeywordsucceeds": 2, "runkeywords": 0}


def nested_calls(name, args):
    """Keyword calls passed as arguments, e.g. to Run Keyword If."""
    n = norm(name).split("builtin.")[-1]
    if n not in RUNNERS:
        return []
    if n == "runkeywords":
        if "AND" not in args:
            return [(a, []) for a in args]
        groups, cur = [], []
        for a in [*args, "AND"]:
            if a == "AND":
                groups += [cur] if cur else []
                cur = []
            else:
                cur.append(a)
        return [(g[0], g[1:]) for g in groups]
    rest = args[RUNNERS[n]:]
    if n != "runkeywordif":
        return [(rest[0], rest[1:])] if rest else []
    out, cur, skip = [], [], False
    for a in [*rest, "ELSE"]:
        if a in ("ELSE", "ELSE IF"):
            out += [(cur[0], cur[1:])] if cur else []
            cur, skip = [], a == "ELSE IF"
        elif skip:
            skip = False
        else:
            cur.append(a)
    return out


def is_getter_assertion(lib, kw, args):
    names = DATA["Browser"]["keywords"].get(kw, [])
    if lib != "Browser" or "assertion_operator" not in names:
        return False
    if any(a.startswith("assertion_operator=") for a in args):
        return True
    named = re.compile(r"^(%s)=" % "|".join(map(re.escape, names)))
    return len([a for a in args if not named.match(a)]) > names.index("assertion_operator")


HTTP_VERBS = re.compile(r"^(get|post|put|patch|delete|head|options)(onsession)?$")


def assertion_kind(lib, kw, args):
    n = norm(kw)
    if lib == "RequestsLibrary" and HTTP_VERBS.match(n):      # raises on status 400 and above unless told otherwise
        return None if any(re.match(r"^expected_status=(any|anything)$", a, re.I) for a in args) else "assert"
    if lib == "BuiltIn" and n in ("fail", "runkeywordandexpecterror"):
        return "assert"
    if n == "waituntilkeywordsucceeds":
        return None
    if WAITS.match(n):
        return "wait"
    if "should" in n or is_getter_assertion(lib, kw, args):
        return "assert"
    return None


def module(dotted, bases):
    """The file of a Python module in one of some folders."""
    parts = dotted.replace(".", "/")
    return next((p for b in bases for p in (b / f"{parts}.py", b / parts / "__init__.py") if p.is_file()), None)


class Project:
    def __init__(self, inv, root, env=None, overrides=None, sinks=None):
        self.sinks = sinks      # tells which other calls must see the values given by callers
        self.inv, self.root = inv, Path(root)
        self.env = {**os.environ, **(env or {})}
        self.overrides = {norm(k): v for k, v in (overrides or {}).items()}
        self.files, self.keywords = inv["files"], inv["keywords"]
        self.exact, self.embedded = {}, {}      # keyword IDs by file and name, and keywords with arguments in their name
        for kid, k in self.keywords.items():
            self.exact.setdefault(k["file"], {}).setdefault(norm(k["name"]), []).append(kid)
            if pattern := self._pattern(k["name"]):
                self.embedded.setdefault(k["file"], []).append((pattern, kid))
        self._resolved, self._vars = {}, {}
        self._constants = self._receivers = None
        self.folders = [Path(f) for f in inv.get("project", {}).get("pythonpath", [])]
        self.problems, self.not_read, self._late = [], set(), {}
        self.targets = {f: self._imports(f) for f in self.files}
        self._scope = {}

    def _variables(self, rel):
        if rel not in self._vars:
            self._vars[rel] = self._read_variables(rel)
        return self._vars[rel]

    def _read_variables(self, rel):
        out = dict(self.overrides)
        for f in [rel, *[x for x in self.files if x != rel]]:
            for v in self.files[f]["variables"]:
                if len(v["value"]) == 1:
                    out.setdefault(norm(v["name"].strip("$@&{}= ")), v["value"][0])
        return out

    def expand(self, text, rel, depth=0, partial=False):
        """Replace variables whose value is literal. When one is unknown: None, or with `partial` the rest expanded."""
        here = {"curdir": str(self.path(rel).parent), "/": os.sep, "execdir": str(self.root), "space": " ", "empty": ""}
        variables, unknown = self._variables(rel), []

        def sub(m):
            raw = m.group(0)
            if raw[0] == "%":
                name, _, default = m.group(1).partition("=")
                value = self.env.get(name, default or None)
            else:
                value = here.get(norm(m.group(1)), variables.get(norm(m.group(1))))
            if value is not None and VAR.search(value) and depth < 8:
                value = self.expand(value, rel, depth + 1, partial)
            if value is None or VAR.search(value):
                unknown.append(raw)
                return value if partial and value else raw
            return value
        out = VAR.sub(sub, text)
        return None if unknown and not partial else out

    def path(self, rel):
        return source_path(self.root, self.folders, rel)

    def _find_file(self, rel, name):
        """An imported file, searched as Robot Framework does: next to the importing file, then in the package folders."""
        return next((p for base in [self.path(rel).parent, *self.folders] if (p := (base / name).resolve()).is_file()), None)

    def _key(self, path):
        """Name of a file in the inventory, or None when it is neither in the project nor in a package folder."""
        for base, prefix in [(self.root, ""), *[(f, PACKAGE) for f in self.folders]]:
            try:
                key = prefix + path.relative_to(base).as_posix()
            except ValueError:
                continue
            if prefix or key in self.files:
                return key
        return None

    def _python_library(self, rel, name, hops=2):
        """Keywords of a Python library given as a file, a module or a class in a module; None when it is not found."""
        if name.endswith(".py"):
            path = self._find_file(rel, name)
            return python_keywords(path) if path else None
        if not re.fullmatch(r"[\w.]+", name):
            return None
        bases = [self.root, self.path(rel).parent, *self.folders]
        if path := module(name, bases):
            own = python_keywords(path, name.rpartition(".")[2])        # a class named like its module is the library
            return python_keywords(path) if own is None else own
        owner, _, cls = name.rpartition(".")
        path = module(owner, bases) if owner else None
        while path and hops:
            if (found := python_keywords(path, cls)) is not None:
                return found
            source = imported_from(path, cls)
            if not source:
                return None
            dots, dotted = source
            if dots:
                base = path.parent
                for _ in range(dots - 1):
                    base = base.parent
                path = module(dotted, [base]) if dotted else base / "__init__.py"
            else:
                path = module(dotted, bases)
            hops -= 1
        return None

    def _library(self, rel, name, alias):
        """((alias, kind, data) or None, import problem or None) of a library import."""
        alias = alias or (Path(name).stem if name.endswith(".py") else name)
        if name in LIB_INDEX:
            return (alias, "known", name), None
        if name == "Remote":
            return (alias, "server", {}), "server-library"
        kws = self._python_library(rel, name)
        if kws is not None:
            return (alias, "python", {norm(k): k for k in kws}), "custom-python-library"
        return None, "missing" if name.endswith(".py") else "unknown-library"

    def _loaded_later(self, suite):
        """Libraries that the tests and keywords visible to a suite load with Import Library and a literal name."""
        if suite not in self._late:
            visible, found = set(self.scope(suite)[0]), []
            s = self.inv["suites"].get(suite, {})
            containers = [(suite, {"setup": s.get("setup"), "teardown": s.get("teardown"), "body": []})]
            containers += [(suite, self.inv["tests"][t]) for t in s.get("tests", [])] + [(k["file"], k) for k in self.keywords.values() if k["file"] in visible]
            for file, c in containers:
                stack = [(x["name"], x["args"]) for x in walk_steps(container_steps(c)) if x.get("name") and "args" in x]
                while stack:
                    name, args = stack.pop()
                    stack += nested_calls(name, args)
                    plain = norm(re.sub(r"^(given|when|then|and|but)\s+(?=\S)", "", name, flags=re.I))
                    if plain not in ("importlibrary", "builtin.importlibrary") or not args or VAR.search(args[0]):
                        continue
                    alias = args[-1] if len(args) > 2 and args[-2] in ("AS", "WITH NAME") else None
                    lib, _ = self._library(file, args[0], alias)
                    if lib and lib[0] not in [x[0] for x in found]:
                        found.append(lib)
            self._late[suite] = found
        return self._late[suite]

    def _imports(self, rel):
        res, libs = [], []
        for i in self.files[rel]["imports"]:
            where = {"file": rel, "line": i["line"], "type": i["type"], "name": i["name"]}
            name = self.expand(i["name"], rel) if VAR.search(i["name"]) else i["name"]
            if name is None:
                self.problems.append({**where, "status": "dynamic"})
                continue
            path = self._find_file(rel, name)
            if i["type"] == "VARIABLES" and not path and not name.endswith((".py", ".yaml", ".yml", ".json")):
                path = module(name, self.folders)          # Robot imports it by its Python name
            if i["type"] == "RESOURCE":
                target = self._key(path) if path else None
                if target in self.files:
                    res.append(target)
                else:
                    if target:
                        self.not_read.add(target)
                    self.problems.append({**where, "status": "outside-project" if path else "missing"})
            elif i["type"] == "LIBRARY":
                lib, problem = self._library(rel, name, i["alias"])
                libs += [lib] if lib else []
                if problem:
                    self.problems.append({**where, "status": problem})
            elif not path:
                self.problems.append({**where, "status": "missing"})
            else:
                self.problems.append({**where, "status": "variable-file"})
        return {"resources": res, "libraries": libs}

    def scope(self, suite):
        """Files and libraries visible to a suite: Robot resolves names in the running suite's namespace."""
        if suite not in self._scope:
            order, queue, libs = [], [suite], [("BuiltIn", "known", "BuiltIn")]
            while queue:
                f = queue.pop(0)
                if f in order:
                    continue
                order.append(f)
                queue += self.targets[f]["resources"]
                libs += [x for x in self.targets[f]["libraries"] if x[0] not in [y[0] for y in libs]]
            self._scope[suite] = (order, libs)
        return self._scope[suite]

    @staticmethod
    @lru_cache(maxsize=None)
    def _pattern(name):
        if "${" not in name:
            return None
        parts = re.split(r"\$\{[^}]*\}", name)
        return re.compile("(.+?)".join(re.escape(norm(p)) for p in parts))

    def _in_file(self, f, n):
        return self.exact.get(f, {}).get(n) or [kid for pattern, kid in self.embedded.get(f, []) if pattern.fullmatch(n)]

    def resolve(self, suite, caller_file, name):
        """Return (kind, target): user/library/python, or a problem kind with a detail."""
        key = (suite, caller_file, name)
        if key not in self._resolved:
            self._resolved[key] = self._resolve(*key)
        return self._resolved[key]

    def _resolve(self, suite, caller_file, name):
        found = self._find(suite, caller_file, name)
        if found[0] in ("unresolved-keyword", "dynamic-keyword-name"):
            m = re.match(r"^(given|when|then|and|but)\s+(.+)$", name, re.I)
            if m:
                kind, target = self._find(suite, caller_file, m.group(2))
                found = (kind, name) if kind == "dynamic-keyword-name" else (kind, target)
        if found[0] == "unresolved-keyword" and any(k == "server" for _, k, _ in self.scope(suite)[1]):
            return "server-keyword", found[1]           # the server decides which keywords exist
        return found

    def _find(self, suite, caller_file, name):
        embedded_static = VAR.sub("x", name)
        order, libs = self.scope(suite)
        n = norm(embedded_static)
        local = self._in_file(suite, n)
        if local:
            return "user", local[0]
        hits = [k for f in order[1:] for k in self._in_file(f, n)]
        if len(hits) > 1:
            same = [k for k in hits if self.keywords[k]["file"] == caller_file]
            hits = same or hits
        if len(hits) == 1:
            return "user", hits[0]
        if hits:
            return "ambiguous-keyword", sorted(hits)
        if embedded_static != name and re.fullmatch(r"\s*[$]\{[^}]+\}\s*", name):
            return "dynamic-keyword-name", name

        def search(libs):
            out = []
            for alias, kind, data in libs:
                table = LIB_INDEX[data] if kind == "known" else data
                for key in (n, n[len(norm(alias)) + 1:] if n.startswith(norm(alias) + ".") else None):
                    if key and key in table:
                        out.append((alias, kind, data if kind == "known" else alias, table[key]))
            return out
        lib_hits = search(libs) or search(self._loaded_later(suite))
        if "." in name and not lib_hits:
            owner, _, rest = name.rpartition(".")
            for f in order:
                if norm(Path(f).stem) == norm(owner):
                    h = self._in_file(f, norm(rest))
                    if h:
                        return "user", h[0]
        if len(lib_hits) > 1:
            custom = [h for h in lib_hits if h[2] not in STANDARD]
            lib_hits = custom if len(custom) == 1 else lib_hits
        if len(lib_hits) > 1:
            return "ambiguous-keyword", sorted(f"{h[2]}.{h[3]}" for h in lib_hits)
        if lib_hits:
            _, kind, lib, kw = lib_hits[0]
            return ("library", (lib, kw)) if kind == "known" else ("python", (lib, kw))
        if embedded_static != name:
            return "dynamic-keyword-name", name
        return "unresolved-keyword", name

    # -- keyword names given as arguments ------------------------------------------------------------------

    def _fixed(self, name):
        """The value of a variable that has the same single value everywhere and is never set by a test; else None."""
        if self._constants is None:
            values, changed = {}, set()
            for f in self.files.values():
                for v in f["variables"]:
                    values.setdefault(_plain(v["name"]), []).append(v["value"][0] if len(v["value"]) == 1 and v["name"].startswith("$") else None)
            fixtures = [{"body": [s["setup"], s["teardown"]]} for s in self.inv["suites"].values()]
            for c in [*self.keywords.values(), *self.inv["tests"].values(), *fixtures]:
                changed |= _assigned(c) | {norm(v.split(":")[0]) for v in VAR.findall(c.get("name", ""))}
            self._constants = {n: v[0] for n, v in values.items() if n not in changed and len(set(v)) == 1 and v[0] is not None}
            self._constants.update(self.overrides)
        return self._constants.get(norm(name))

    def _receives_names(self, kid):
        """Whether a keyword uses an argument, directly or through other keywords, as the name of a keyword."""
        if self._receivers is None:
            calls = {}
            for k, c in self.keywords.items():
                params = {n for _, n, _ in parameters(c)}
                names, direct = set(), False
                stack = [(s["name"], s["args"]) for s in walk_steps(container_steps(c)) if s.get("name") and "args" in s]
                while stack:
                    name, args = stack.pop()
                    plain = norm(VAR.sub("x", re.sub(r"^(given|when|then|and|but)\s+(?=\S)", "", name, flags=re.I)))
                    names |= {plain, plain.rpartition(".")[2], norm(VAR.sub("x", name))}
                    inner = nested_calls(name, args)
                    direct |= any(norm(v) in params for n, _ in inner for v in VAR.findall(n))
                    direct |= bool(self.sinks and self.sinks(name, args) and any(norm(v) in params for a in args for v in VAR.findall(a)))
                    stack += inner
                calls[k] = (names, direct)
            found = {k for k, (_, direct) in calls.items() if direct}
            while True:
                exact = {norm(self.keywords[k]["name"]) for k in found}
                patterns = [p for k in found if (p := self._pattern(self.keywords[k]["name"]))]
                more = {k for k, (names, _) in calls.items() if k not in found and (names & exact or any(p.fullmatch(n) for p in patterns for n in names))}
                if not more:
                    break
                found |= more
            self._receivers = found
        return kid in self._receivers

    def _bind(self, kid, args, site):
        """Values of the arguments of a user keyword at one call. Values keep the place where they were written."""
        k, bound, positional, open_end = self.keywords[kid], {}, [], False
        spec = parameters(k)
        scalars = {n for kind, n, _ in spec if kind == "$"}
        args = [a if isinstance(a, Given) and a.origin else Given(a, (*site, i), getattr(a, "unknown", False)) for i, a in enumerate(args)]
        for a in args:
            name, sep, value = a.partition("=")
            if sep and norm(name) in scalars:
                bound[norm(name)] = Given(value, a.origin, a.unknown)
            elif open_end or re.fullmatch(r"@\{[^}]+\}", a):      # a list of unknown length: later positions are unknown
                open_end = True
            else:
                positional.append(a)
        changed, end = _assigned(k), args[-1].origin if args else (*site, 0)
        for kind, n, default in spec:
            if kind == "@":
                bound[n] = positional if not open_end else [*positional, Given("@{%s}" % n, end, True)]
                positional = []
            elif kind == "$" and n not in bound:
                if positional:
                    bound[n] = positional.pop(0)
                else:
                    known = default is not None and not open_end
                    bound[n] = Given(default if known else "${%s}" % n, end, not known)
        return {n: v for n, v in bound.items() if n not in changed}

    @staticmethod
    def _fill(args, binding):
        """Arguments of a call with the arguments of the enclosing keyword replaced by their values."""
        out = []
        for a in args:
            m = re.fullmatch(r"([$@])\{([^{}]+)\}", a)
            value = binding.get(norm(m.group(2))) if m else None
            if isinstance(value, list) and m.group(1) == "@":
                out += value
            elif isinstance(value, Given) and m.group(1) == "$":
                out.append(value)
            else:
                used = [v for x in VAR.findall(a) if isinstance(v := binding.get(norm(x)), Given)]
                text = VAR.sub(lambda m: str(v) if m.group(0)[0] == "$" and isinstance(v := binding.get(norm(m.group(1))), Given) else m.group(0), a)
                out.append(Given(text, None, any(v.unknown for v in used)) if used else a)
        return out

    # -- calls ---------------------------------------------------------------------------------------------

    def calls(self, suite, caller_file, steps, guarded=False, cid=None, binding=None):
        """Yield every call in document order, including those passed as arguments."""
        order = count()
        for s, g in _guarded_steps(steps, guarded):
            if s["type"] in ("KEYWORD", "SETUP", "TEARDOWN") and s.get("name"):
                bound = self._fill(s["args"], binding) if binding else s["args"]
                yield from self._call(suite, caller_file, s["name"], s["args"], bound, s["line"], g, cid, order)

    def _call(self, suite, caller_file, name, args, bound, line, guarded, cid, order):
        if norm(name) == "none":
            return
        via = name.origin if isinstance(name, Given) else None
        wanted = str(name)
        if via and not name.unknown and VAR.search(wanted):
            wanted = VAR.sub(lambda m: v if m.group(0)[0] == "$" and (v := self._fixed(m.group(1))) is not None else m.group(0), wanted)
        elif not isinstance(name, Given) and (m := re.fullmatch(r"\$\{([^{}]+)\}", wanted)):
            own = {n for _, n, _ in parameters(self.keywords.get(cid, {}))}          # an argument hides the variable
            wanted = self._fixed(m.group(1)) or wanted if norm(m.group(1)) not in own else wanted
        kind, target = self.resolve(suite, caller_file, wanted)
        site = (cid, caller_file, line, next(order))
        call = {"name": str(name), "args": args, "bound": bound, "line": line, "file": caller_file, "kind": kind, "target": target,
                "guarded": guarded, "via": via, "binding": None}
        if via:
            call.update(file=via[1], line=via[2])
        if kind == "user" and self._receives_names(target):
            call["binding"] = self._bind(target, bound, site)
        yield call
        if kind == "library" and target[0] == "BuiltIn":
            raw = nested_calls(target[1], args)
            for i, (n, a) in enumerate(nested_calls(target[1], bound)):
                inner = guarded or norm(target[1]) in GUARDS or ("retry" if norm(target[1]) == "waituntilkeywordsucceeds" else False)
                if isinstance(n, Given) and n.origin is None:         # a name built here from a value given by the caller
                    n = Given(n, (*site, i), n.unknown)
                yield from self._call(suite, caller_file, n, raw[i][1] if i < len(raw) and args is not bound else a, a, line, inner, cid, order)

    def closure(self, suite, container, cid):
        """All containers (test and user keywords) reachable from one container, as (id, container, file, guarded, binding).
        A keyword that receives keyword names appears once for each different set of values."""
        first = (cid, container, container["file"], False, None)
        seen, order, stack = {(cid, None)}, [first], [(first, (cid,))]
        while stack:
            (here, c, f, g, binding), trail = stack.pop(0)
            for call in self.calls(suite, f, container_steps(c), g, here, binding):
                if call["kind"] != "user":
                    continue
                target, values = call["target"], call["binding"]
                if values and trail.count(target) >= MAX_NESTING:         # a recursion whose values change every time
                    continue
                key = (target, _freeze(values))
                if key not in seen:
                    k = self.keywords[target]
                    seen.add(key)
                    entry = (target, k, k["file"], call["guarded"], values)
                    order.append(entry)
                    stack.append((entry, (*trail, target)))
        return order


MAX_NESTING = 6


class Given(str):
    """Text given as an argument, with the place where it was written: (container, file, line, call, position)."""
    origin, unknown = None, False       # unknown: the value of an argument that the analysis cannot see

    def __new__(cls, text, origin=None, unknown=False):
        o = super().__new__(cls, text)
        o.origin, o.unknown = origin, unknown
        return o


ROBOT_ARG = re.compile(r"^([$@&])\{([^}:]*)(?::[^}]*)?\}(?:=(.*))?$", re.S)            # Robot Framework 6: ${name}=default
PYTHON_ARG = re.compile(r"^(\*{0,2})([^*=:/][^=:]*)(?::[^=]*)?(?:=(.*))?$", re.S)          # Robot Framework 7: name=default


def parameters(keyword):
    """Arguments of a user keyword as (kind, name, default); kind is $, @ or &."""
    out = []
    for a in keyword.get("arguments", []):
        if m := ROBOT_ARG.match(a):
            out.append((m.group(1), norm(m.group(2)), m.group(3)))
        elif m := PYTHON_ARG.match(a):
            out.append(("$@&"[len(m.group(1))], norm(m.group(2)), m.group(3)))
    return out


def _plain(name):
    return norm(re.sub(r"^\\?[$@&%]?\{?|:.*$|\}?\s*=?$", "", name.strip()))


def _assigned(c):
    """Variables that a container sets."""
    out = set()
    for s in walk_steps(container_steps(c)):
        out |= {_plain(a) for a in s.get("assign") or [] if isinstance(a, str)}
        if s["type"] == "VAR":
            out.add(_plain(s["name"]))
        stack = [(s["name"], s["args"])] if s.get("name") and "args" in s else []
        while stack:
            name, args = stack.pop()
            if args and re.fullmatch(r"(builtin\.)?set(local|test|task|suite|global)variable", norm(name)):
                out.add(_plain(args[0]))
            stack += nested_calls(name, args)
    return out


def _guarded_steps(steps, guarded):
    for s in steps:
        if s:
            yield s, guarded
            yield from _guarded_steps(s.get("body", []), guarded or s["type"] == "TRY")


def _freeze(binding):
    if not binding:
        return None
    return tuple((n, tuple((str(x), x.origin) for x in (v if isinstance(v, list) else [v]))) for n, v in sorted(binding.items()))


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def points(proj, suite, containers):
    """Assertion and wait calls of all containers, with IDs that survive line moves."""
    out, given, done = [], {}, set()
    for cid, c, file, guarded, binding in containers:
        n, first = 0, cid not in done
        done.add(cid)
        for call in proj.calls(suite, file, container_steps(c), guarded, cid, binding):
            if call["kind"] != "library" or not (call["via"] or first):
                continue
            lib, kw = call["target"]
            args = [str(a) for a in call["bound"]] if call["via"] else call["args"]
            kind = assertion_kind(lib, kw, args)
            if not kind:
                continue
            point = {"id": None, "kind": kind, "keyword": kw, "library": lib, "file": call["file"], "line": call["line"], "args": args,
                     "guarded": call["guarded"]}
            if call["via"]:                    # it belongs to the container that wrote the name, not to the wrapper that runs it
                owner, _, _, position, arg = call["via"]
                given.setdefault((owner, position, arg), {**point, "via": True})
            else:
                n += 1
                out.append({**point, "id": f"{file}/{slug(c['name'])}#{n}"})
    names, numbers = {cid: c["name"] for cid, c, *_ in containers}, {}
    for key in sorted(given, key=lambda k: (str(k[0]), k[1], k[2])):
        numbers[key[0]] = numbers.get(key[0], 0) + 1
        out.append({**given[key], "id": f"{given[key]['file']}/{slug(names[key[0]])}#via{numbers[key[0]]}"})
    return out


PASSIVE_TEARDOWN = {"closebrowser", "closeallbrowsers", "closecontext", "closepage", "unselectframe", "switchwindow",
                    "capturepagescreenshot", "takescreenshot", "logsource", "nooperation", "log", "logtoconsole", "logmany", "logvariables", "comment", "deleteallsessions"}


def teardown_needed(proj, suite, t):
    """True when the test teardown does more than close or reset the browser, which Playwright does by itself."""
    only = {"name": t["name"], "file": t["file"], "setup": None, "teardown": t["teardown"], "body": []}
    for cid, c, f, g, binding in proj.closure(suite, only, "teardown"):
        for call in proj.calls(suite, f, container_steps(c), g, cid, binding):
            if call["kind"] != "user" and not (call["kind"] == "library" and norm(call["target"][1]) in PASSIVE_TEARDOWN | set(RUNNERS)):
                return True
    return False


def _strip_lines(o):
    if isinstance(o, dict):
        return {k: _strip_lines(v) for k, v in o.items() if k not in ("line", "doc")}
    return [_strip_lines(x) for x in o] if isinstance(o, list) else o


def scc(edges):
    """Strongly connected groups with a cycle (iterative reachability; graphs here are small)."""
    def reach(a):
        seen, stack = set(), list(edges.get(a, ()))
        while stack:
            x = stack.pop()
            if x not in seen:
                seen.add(x)
                stack += edges.get(x, ())
        return seen
    r = {a: reach(a) for a in edges}
    groups = {tuple(sorted({b for b in r[a] if a in r.get(b, ())} | {a})) for a in edges if a in r[a]}
    return [list(g) for g in sorted(groups)]


def analyze(inv, root, declared=None):
    """`declared` are the server and Python keywords whose replacement a person gave, by normalised name."""
    declared = declared or {}
    proj = Project(inv, root)
    tests, suites, kw_edges, usage = {}, {}, {}, {}
    var_names, labels = {}, {}
    for f, d in inv["files"].items():
        for v in d["variables"]:
            var_names.setdefault(norm(v["name"].strip("$@&{}= ")), []).append((f, v))

    def summarize(suite, containers):
        blockers, libs, used, uses, sets, control, size, done = [], {}, [], set(), set(), 0, 0, set()
        for cid, c, f, _, binding in containers:
            first = cid not in done
            done.add(cid)
            if first and cid in inv["keywords"]:
                used.append(cid)
            for s in walk_steps(container_steps(c)) if first else []:
                size += 1
                control += s["type"] in ("FOR", "WHILE", "IF/ELSE ROOT", "TRY/EXCEPT ROOT")
                if s["type"] == "VAR" and str(s.get("scope", "")).upper() in ("SUITE", "SUITES", "GLOBAL"):
                    sets.add(norm(s["name"].strip("$@&{}")))
                    labels.setdefault(norm(s["name"].strip("$@&{}")), s["name"].strip("$@&{}"))
                for text in _strings({k: v for k, v in s.items() if k not in ("body", "assign", "type")}):
                    uses |= {norm(m.split(":")[0]) for m in VAR.findall(text)}
            kw_edges.setdefault(cid, set())
            for call in proj.calls(suite, f, container_steps(c), False, cid, binding):
                if not (first or call["via"]):
                    continue
                if call["kind"] == "user":         # who wrote the name depends on it, not the wrapper that runs it
                    kw_edges.setdefault(call["via"][0] if call["via"] else cid, set()).add(call["target"])
                elif call["kind"] == "library":
                    libs[(call["target"][0], call["target"][1])] = libs.get((call["target"][0], call["target"][1]), 0) + 1
                    if norm(call["target"][1]) in SUITE_SETTERS and call["bound"]:
                        raw = call["bound"][0].strip("$@&{}\\")
                        sets.add(norm(raw))
                        labels.setdefault(norm(raw), raw)
                elif call["kind"] == "server-keyword" and norm(call["target"]) in declared:
                    key = ("Remote", declared[norm(call["target"])]["name"])
                    libs[key] = libs.get(key, 0) + 1
                else:
                    name = call["name"].split(".")[-1]
                    if call["kind"] == "python" and norm(name) in declared:
                        key = (f"python:{call['target'][0]}", name)
                        libs[key] = libs.get(key, 0) + 1
                        continue
                    kind = "custom-python-keyword" if call["kind"] == "python" else call["kind"]
                    detail = call["target"] if isinstance(call["target"], list) else None
                    blocker = {"kind": kind, "name": call["target"] if kind == "server-keyword" else call["name"], "file": call["file"], "line": call["line"], "candidates": detail}
                    if not (call["via"] and blocker in blockers):
                        blockers.append(blocker)
        return {"blockers": blockers, "libs": libs, "used": used, "uses": uses, "sets": sets, "control": control, "count": size}

    for sid, s in inv["suites"].items():
        fixture = {"name": "suite-setup-teardown", "file": sid, "setup": s["setup"], "teardown": s["teardown"], "body": []}
        parent_inits = [i for i in inv["suites"] if i.endswith("__init__.robot") and i != sid and
                        (os.path.dirname(i) == "" or sid.startswith(os.path.dirname(i) + "/"))]
        s_cont = proj.closure(sid, fixture, f"{sid}::[suite]")
        for i in parent_inits:
            p = inv["suites"][i]
            s_cont += proj.closure(i, {"name": "suite-setup-teardown", "file": i, "setup": p["setup"], "teardown": p["teardown"], "body": []}, f"{i}::[suite]")
        s_sum = summarize(sid, s_cont)
        s_points = points(proj, sid, s_cont)
        opens = any(norm(k) in OPENERS for _, k in s_sum["libs"])
        written, own_open = {}, False
        rows = []
        for tid in s["tests"]:
            t = inv["tests"][tid]
            cont = proj.closure(sid, t, tid)
            x = summarize(sid, cont)
            for k in x["used"]:
                usage.setdefault(k, set()).add(tid)
            own_open |= any(norm(k) in OPENERS for _, k in x["libs"])
            used_vars = sorted((f, v["name"], v["value"]) for n in (x["uses"] | s_sum["uses"]) for f, v in var_names.get(n, []))
            closure_hash = sha([_strip_lines(c) for c in [*_once(cont), *_once(s_cont)]] + [[f, n, v] for f, n, v in used_vars])
            own = points(proj, sid, cont)
            tests[tid] = {"suite": sid, "source_hash": closure_hash, "user_keywords": x["used"],
                          "library_keywords": [{"target": a, "name": b, "calls": n} for (a, b), n in sorted(x["libs"].items())],
                          "variables": sorted({n for _, n, _ in used_vars}), "assertions": own, "suite_assertions": s_points,
                          "blockers": x["blockers"] + s_sum["blockers"],
                          "teardown_required": teardown_needed(proj, sid, t),
                          "score": x["count"] + 3 * x["control"] + 10 * len(x["blockers"])}
            rows.append((tid, x))
        evidence = []
        for i, (tid, x) in enumerate(rows):
            for v in x["sets"]:
                written.setdefault(v, tid)
            for v in sorted(x["uses"]):
                if v in written and written[v] != tid:
                    evidence.append({"variable": labels.get(v, v), "set_by": written[v], "used_by": tid})
        suites[sid] = {"tests": s["tests"], "teardown_required": any(teardown_needed(proj, i, {"name": "suite", "file": i, "teardown": inv["suites"][i]["teardown"]})
                                                                    for i in (sid, *parent_inits)), "order_dependent": bool(evidence), "order_evidence": evidence,
                       "shared_browser": opens and not own_open and bool(s["tests"]),
                       "blocked_tests": [t for t in s["tests"] if tests[t]["blockers"]],
                       "score": sum(tests[t]["score"] for t in s["tests"]),
                       "import_problems": len([p for p in proj.problems if p["file"] in proj.scope(sid)[0]])}
        suites[sid]["complexity"] = "low" if suites[sid]["score"] < 40 else "medium" if suites[sid]["score"] < 120 else "high"

    active = [s for s in suites if suites[s]["tests"]]
    order = sorted(active, key=lambda s: (len(suites[s]["blocked_tests"]) > 0, suites[s]["order_dependent"], suites[s]["score"], s))
    safe = [s for s in order if not suites[s]["blocked_tests"] and not suites[s]["order_dependent"]]
    # The pilot must exercise shared keywords; otherwise it proves nothing about the architecture.
    useful = lambda s: any(tests[t]["user_keywords"] and any(p["kind"] == "assert" for p in tests[t]["assertions"]) for t in suites[s]["tests"])
    in_browser = lambda s: any(k["target"] in UI_LIBRARIES for t in suites[s]["tests"] for k in tests[t]["library_keywords"])
    pilot = next((s for s in safe if useful(s) and in_browser(s)), next((s for s in safe if useful(s)), safe[0] if safe else None))
    bodies = {}
    for kid, k in inv["keywords"].items():
        bodies.setdefault(sha(_strip_lines({x: k[x] for x in ("arguments", "setup", "teardown", "body")})), []).append(kid)
    done, shared = set(), []

    def visit(k, trail=()):
        if k in done or k in trail or k not in inv["keywords"]:
            return
        for d in sorted(kw_edges.get(k, ())):
            visit(d, (*trail, k))
        if k not in done:
            done.add(k)
            shared.append(k)
    for k in sorted(usage, key=lambda k: (-len(usage[k]), k)):
        visit(k)
    unused = sorted(set(inv["keywords"]) - set(kw_edges))
    return {
        "schema": 1, "tests": tests, "suites": suites, "import_problems": _dedupe(proj.problems),
        "import_cycles": scc({f: set(t["resources"]) for f, t in proj.targets.items()}), "keyword_cycles": scc(kw_edges),
        "duplicate_keywords": sorted(sorted(v) for v in bodies.values() if len(v) > 1),
        "keyword_usage": {k: sorted(v) for k, v in sorted(usage.items())}, "unused_keywords": unused,
        "shared_keyword_order": shared, "migration_order": order,
        "pilot_suite": pilot,
        "edges": {"file_imports": {f: t["resources"] for f, t in proj.targets.items()},
                  "libraries": {f: [x[0] for x in t["libraries"]] for f, t in proj.targets.items()},
                  "keyword_calls": {k: sorted(v) for k, v in sorted(kw_edges.items()) if v}}}


def _once(containers):
    """Each container one time, whatever the values it receives."""
    return list({cid: c for cid, c, *_ in containers}.values())


def _strings(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, (list, tuple)):
        for x in o:
            yield from _strings(x)
    elif isinstance(o, dict):
        for x in o.values():
            yield from _strings(x)


def _dedupe(items):
    out = []
    for i in items:
        if i not in out:
            out.append(i)
    return out
