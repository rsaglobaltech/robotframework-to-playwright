"""Read a Robot Framework project with the official parsing API. Never imports project code."""
import ast
import re
from importlib import metadata
from pathlib import Path

from robot.api import TestSuite, get_init_model, get_model, get_resource_model
from robot.running import ResourceFile
from robot.version import VERSION as RF_VERSION

from .common import PACKAGE, SECRET_FIELD, SECRET_KEYWORDS, SECRET_NAME, TYPING_KEYWORDS, MASK, Redactor, UsageError, file_sha, norm, source_path, walk_files

UI_LIBRARIES = {"SeleniumLibrary", "Browser"}
CI_PATTERNS = [r"^\.github/workflows/.+\.ya?ml$", r"^\.gitlab-ci\.yml$", r"^(.*/)?Jenkinsfile[^/]*$", r"^azure-pipelines[^/]*\.yml$",
               r"^\.circleci/config\.yml$", r"^bitbucket-pipelines\.yml$", r"^\.travis\.yml$", r"^\.drone\.yml$"]
DEP_FILES = re.compile(r"^(requirements[^/]*\.txt|pyproject\.toml|setup\.cfg|setup\.py|Pipfile|poetry\.lock|uv\.lock|robot\.toml|tox\.ini)$")
CONTAINERS = {"FOR", "WHILE", "IF/ELSE ROOT", "IF", "ELSE IF", "ELSE", "TRY/EXCEPT ROOT", "TRY", "EXCEPT", "FINALLY", "GROUP"}


def step(item):
    """One body item as plain data; nested blocks keep their body."""
    kind = item.type
    out = {"type": kind, "line": getattr(item, "lineno", None)}
    if kind in ("KEYWORD", "SETUP", "TEARDOWN"):
        out.update(name=item.name, args=[_text(a) for a in item.args], assign=list(item.assign))
        return out
    loop_vars = "assign" if hasattr(item, "assign") else "variables"      # renamed in Robot Framework 7
    for attr in ("condition", "flavor", "limit", "patterns", "values", "name", "value", "scope", loop_vars):
        v = getattr(item, attr, None)
        if v:
            out["assign" if attr == "variables" else attr] = [str(x) for x in v] if isinstance(v, (list, tuple)) else str(v)
    if kind in CONTAINERS or hasattr(item, "body"):
        out["body"] = [step(b) for b in item.body]
    return out


def _text(arg):
    if isinstance(arg, tuple) and len(arg) == 2:      # named argument given as (name, value)
        return f"{arg[0]}={arg[1]}"
    return str(arg)


def _fixture(owner, which):
    if not getattr(owner, f"has_{which}", False):
        return None
    s = step(getattr(owner, which))
    s["type"] = which.upper()
    return s


def walk_steps(steps):
    for s in steps:
        if s:
            yield s
            yield from walk_steps(s.get("body", []))


def container_steps(c):
    """Setup, body and teardown in document order."""
    return [s for s in [c.get("setup"), *c.get("body", []), c.get("teardown")] if s]


def _errors(path, kind):
    model = {"init": get_init_model, "resource": get_resource_model}.get(kind, get_model)(str(path))
    found = []

    def visit(node):
        for e in getattr(node, "errors", ()) or ():
            found.append({"line": getattr(node, "lineno", None), "message": str(e)})
        for name in ("sections", "body", "header", "end", "orelse", "next"):
            child = getattr(node, name, None)
            for c in child if isinstance(child, list) else [child]:
                if c is not None and hasattr(c, "_fields"):
                    visit(c)
    visit(model)
    return found


def _resource_data(res, rel):
    imports = [{"type": i.type, "name": i.name, "args": [str(a) for a in i.args], "alias": i.alias, "line": i.lineno}
               for i in res.imports]
    variables = [{"name": v.name, "value": [str(x) for x in v.value], "line": v.lineno} for v in res.variables]
    keywords = {}
    for k in res.keywords:
        kid = f"{rel}::{k.name}"
        keywords[kid] = {"name": k.name, "file": rel, "line": k.lineno, "arguments": [str(a) for a in k.args],
                         "tags": [str(t) for t in k.tags], "doc": k.doc, "timeout": k.timeout and str(k.timeout),
                         "setup": _fixture(k, "setup"), "teardown": _fixture(k, "teardown"), "body": [step(b) for b in k.body]}
    return imports, variables, keywords


def _suites(suite):
    yield suite
    for s in suite.suites:
        yield from _suites(s)


def python_keywords(path, only=None):
    """Keyword names of a Python library file, or of one class in it, read with ast so the file is never executed."""
    try:
        tree = ast.parse(Path(path).read_text(encoding="utf-8"))
    except (OSError, SyntaxError, UnicodeDecodeError):
        return None
    names = []

    def scan(body):
        for n in body:
            if isinstance(n, ast.ClassDef):
                scan(n.body)
            elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                custom = None
                for d in n.decorator_list:
                    if isinstance(d, ast.Call) and getattr(d.func, "id", getattr(d.func, "attr", "")) == "keyword":
                        a = d.args[0] if d.args else next((k.value for k in d.keywords if k.arg == "name"), None)
                        custom = a.value if isinstance(a, ast.Constant) else None
                if custom or not n.name.startswith("_"):
                    names.append(custom or n.name.replace("_", " ").title())
    if only:
        cls = next((n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == only), None)
        if cls is None:
            return None
        parents = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name in {getattr(b, "id", "") for b in cls.bases}]
        scan([cls, *parents])
    else:
        scan(tree.body)
    return names


def imported_from(path, name):
    """The module that a Python file imports a name from, as (dots, module), or None."""
    try:
        tree = ast.parse(Path(path).read_text(encoding="utf-8"))
    except (OSError, SyntaxError, UnicodeDecodeError):
        return None
    return next(((n.level, n.module or "") for n in tree.body if isinstance(n, ast.ImportFrom) for a in n.names if (a.asname or a.name) == name), None)


def declared_versions(root):
    found = {}
    for p in walk_files(root):
        if DEP_FILES.match(p.name) and not p.name.endswith(".lock"):
            for m in re.finditer(r"^[\s\"']*(robotframework[\w-]*)(?:\[[^\]]*\])?\s*([=<>!~][^\"',;#\n]*(?:,[^\"';#\n]*)?)?",
                                 p.read_text(encoding="utf-8", errors="replace"), re.M | re.I):
                found.setdefault(m.group(1).lower(), (m.group(2) or "").strip())
    return found


def installed_versions():
    out = {"robotframework": RF_VERSION}
    for n in ("robotframework-seleniumlibrary", "robotframework-browser", "selenium"):
        try:
            out[n] = metadata.version(n)
        except metadata.PackageNotFoundError:
            pass
    return out


def load_project(root, folders=()):
    """Return (inventory, redactor). `folders` are package folders; only the files that the project imports are read from them. The inventory is NOT redacted; use redacted() before writing it."""
    root = Path(root).resolve()
    if not root.is_dir():
        raise UsageError(f"{root} is not a directory")
    folders = [Path(f).resolve() for f in folders]
    for f in folders:
        if not f.is_dir():
            raise UsageError(f"{f} is not a directory")
    files, suites, tests, keywords = {}, {}, {}, {}
    ci, deps, pw, arg_files, legacy = [], [], [], [], []
    robot_files = []
    for p in walk_files(root):
        rel = p.relative_to(root).as_posix()
        if any(re.match(c, rel) for c in CI_PATTERNS):
            ci.append(rel)
        if DEP_FILES.match(p.name):
            deps.append(rel)
        if re.match(r"playwright\.config\.[cm]?[jt]s$", p.name):
            pw.append(rel)
        if p.suffix in (".args", ".argfile") or p.name.endswith("arguments.txt"):
            arg_files.append(rel)
        if p.suffix in (".robot", ".resource"):
            robot_files.append((p, rel))
        elif p.suffix in (".tsv", ".rst", ".txt") and re.search(r"^\*{3}\s*(settings|test cases|keywords)", p.read_text(encoding="utf-8", errors="replace"), re.I | re.M):
            legacy.append(rel)
    if not robot_files:
        raise UsageError(f"no .robot or .resource files under {root}")

    has_tests = [p for p, _ in robot_files if p.suffix == ".robot" and re.search(r"^\*+\s*(test cases?|tasks?)", p.read_text(encoding="utf-8", errors="replace"), re.I | re.M)]
    if has_tests:
        found = list(_suites(TestSuite.from_file_system(str(root))))
        # Robot drops a file whose tests are all commented out, but its keywords and settings are still there.
        kept = {Path(s.source) for s in found if s.source}
        found += [TestSuite.from_model(get_model(str(p))) for p in has_tests if p not in kept and p.name != "__init__.robot"]
        for s in found:
            src = Path(s.source)
            if src.is_dir():
                src = next((src / n for n in ("__init__.robot",) if (src / n).exists()), None)
            if src is None:
                continue
            rel = src.relative_to(root).as_posix()
            is_init = src.name == "__init__.robot"
            imports, variables, kws = _resource_data(s.resource, rel)
            files[rel] = {"kind": "init" if is_init else "suite", "imports": imports, "variables": variables}
            keywords.update(kws)
            suites[rel] = {"name": s.full_name if hasattr(s, "full_name") else s.longname, "file": rel, "doc": s.doc, "metadata": dict(s.metadata),
                           "setup": _fixture(s, "setup"), "teardown": _fixture(s, "teardown"), "tests": []}
            for t in s.tests:
                tid = f"{rel}::{t.name}"
                if tid in tests:
                    tid += f" ({t.lineno})"
                suites[rel]["tests"].append(tid)
                tests[tid] = {"name": t.name, "file": rel, "line": t.lineno, "doc": t.doc, "tags": [str(x) for x in t.tags],
                              "template": t.template, "timeout": t.timeout and str(t.timeout), "setup": _fixture(t, "setup"),
                              "teardown": _fixture(t, "teardown"), "body": [step(b) for b in t.body]}
    def resource(p, rel):
        imports, variables, kws = _resource_data(ResourceFile.from_file_system(str(p)), rel)
        files[rel] = {"kind": "resource", "imports": imports, "variables": variables}
        keywords.update(kws)

    for p, rel in robot_files:
        if rel not in files:
            resource(p, rel)
    while folders:
        from .analysis import Project
        found = Project({"files": files, "keywords": keywords, "tests": tests, "suites": suites, "project": {"pythonpath": folders}}, root).not_read
        if not found:
            break
        for rel in sorted(found):
            p = source_path(root, folders, rel)
            resource(p, rel)
            robot_files.append((p, rel))
    for p, rel in robot_files:
        files[rel]["sha256"] = file_sha(p)
        files[rel]["errors"] = _errors(p, files[rel]["kind"])

    red = Redactor()
    for f in files.values():
        for v in f["variables"]:
            if SECRET_NAME.search(v["name"].strip("$@&{}")):
                hits = [red.add(x) for x in v["value"]]
                v["secret"] = any(hits)
            for item in v["value"]:
                red.add_json(item)
                k, sep, val = item.partition("=")
                if sep and v["name"].startswith("&") and SECRET_NAME.search(k):
                    red.add(val)
    for c in [*tests.values(), *keywords.values(), *suites.values()]:
        for s in walk_steps(container_steps(c)):
            args = s.get("args") or []
            kw = norm(s.get("name") or "").split(".")[-1]
            if kw in SECRET_KEYWORDS and len(args) > 1:
                red.add(args[1])
            elif kw in TYPING_KEYWORDS and len(args) > 1 and SECRET_FIELD.search(args[0]):
                red.add(args[1])
            for a in args:
                red.add_json(a)
                # password=..., token=... given as a named argument or dictionary item
                name, sep, value = a.partition("=")
                if sep and re.fullmatch(r"[\w-]+", name) and SECRET_NAME.search(name):
                    red.add(value)

    libs = sorted({i["name"] for f in files.values() for i in f["imports"] if i["type"] == "LIBRARY"})
    inventory = {
        "schema": 1,
        "project": {"name": root.name, "pythonpath": folders, "rf_version_used_to_parse": RF_VERSION, "declared_versions": declared_versions(root),
                    "installed_versions": installed_versions(), "libraries": libs, "ui_libraries": [x for x in libs if x in UI_LIBRARIES],
                    "ci_files": ci, "dependency_files": deps, "playwright_configs": pw, "argument_files": arg_files,
                    "legacy_format_files": legacy},
        "files": dict(sorted(files.items())), "suites": suites, "tests": tests, "keywords": keywords}
    return inventory, red


def redacted(inventory, red):
    out = red.scrub(inventory)
    out["project"]["pythonpath"] = [str(f) for f in out["project"]["pythonpath"]]
    for f in out["files"].values():
        for v in f["variables"]:
            if v.pop("secret", False):
                v["value"] = [MASK for _ in v["value"]]
    return out
