"""Operating system commands that the original tests can run. Nobody may be surprised by a `pkill chrome` in a setup."""
import ast
import os
import re
from pathlib import Path

from .analysis import Given, Project
from .common import UsageError, norm, sha
from .model import container_steps

COMMANDS = {("OperatingSystem", "run"), ("OperatingSystem", "runandreturnrc"), ("OperatingSystem", "runandreturnrcandoutput"),
            ("Process", "runprocess"), ("Process", "startprocess")}
REMOTE = {"executecommand", "startcommand"}                    # SSHLibrary, which the analysis does not know
IN_PYTHON = re.compile(r"\bos\s*\.\s*(system|popen|exec\w*|spawn\w*|kill)\b|\bsubprocess\b|\bshutil\s*\.\s*rmtree\b")


def is_command(call):
    """`call` as given by Project.calls."""
    if call["kind"] == "library":
        lib, kw = call["target"]
        return (lib, norm(kw)) in COMMANDS or (lib == "BuiltIn" and norm(kw) == "evaluate" and bool(IN_PYTHON.search(" ".join(call["bound"]))))
    return call["kind"] in ("unresolved-keyword", "server-keyword") and norm(call["name"]).split(".")[-1] in REMOTE


def runs_command(name, args):
    """The same question before names are resolved, to know which keywords receive a command as an argument."""
    n = norm(name).split(".")[-1]
    return n in REMOTE or n in {k for _, k in COMMANDS} or (n == "evaluate" and bool(IN_PYTHON.search(" ".join(args))))


def list_commands(inv, root, sids, only=None):
    """Commands of the chosen tests and their suite fixtures: [{text, file, line, keyword, hash}]."""
    proj = Project(inv, Path(root).resolve(), sinks=runs_command)
    found = {}
    for sid in sids:
        inits = [i for i in inv["suites"] if i.endswith("__init__.robot") and i != sid and
                 (os.path.dirname(i) == "" or sid.startswith(os.path.dirname(i) + "/"))]
        starts = [(sid, t, inv["tests"][t]) for t in inv["suites"][sid]["tests"] if only is None or t in only]
        for s in [sid, *inits]:
            fixture = {"name": "suite", "file": s, "setup": inv["suites"][s]["setup"], "teardown": inv["suites"][s]["teardown"], "body": []}
            starts.append((s, f"{s}::[suite]", fixture))
        for suite, cid, container in starts:
            for here, c, file, guarded, binding in proj.closure(suite, container, cid):
                for call in proj.calls(suite, file, container_steps(c), guarded, here, binding):
                    if not is_command(call):
                        continue
                    text = " ".join(str(a) for a in call["bound"] if not re.match(r"^(stdout|stderr|alias|output_encoding)=", a))
                    origin = next((a.origin for a in call["bound"] if isinstance(a, Given) and a.origin), None)
                    where = (origin[1], origin[2]) if origin else (call["file"], call["line"])
                    found.setdefault((text, where[0]), {"text": text, "file": where[0], "line": where[1], "keyword": call["name"], "hash": sha([text, where[0]])})
    return sorted(found.values(), key=lambda x: (x["file"], x["line"], x["text"]))


def describe(commands, red):
    return "\n".join(f"  {c['file']}:{c['line']}: {red.text(c['text'])}" for c in commands)


def check_commands(man, inv, sids, only, red):
    """Raise when a command that can run has no approval."""
    approved = {c["hash"] for c in man.data.get("approved_commands", [])}
    new = [c for c in list_commands(inv, man.source_root, sids, only) if c["hash"] not in approved]
    if new:
        raise UsageError(f"these tests can run {len(new)} system commands that nobody approved:\n{describe(new, red)}\nShow them to the user. If they agree, record it "
                         "with manifest.py approve-commands; if a command could harm this machine, run the original in a container and pass it with --robot")


def python_warnings(inv, root, sids):
    """Places in the project's Python code, as reached from these suites, that start processes or install packages."""
    root = Path(root).resolve()
    proj, out, seen = Project(inv, root), [], set()
    files = {f for s in sids for f in proj.scope(s)[0]}
    stack = []
    for f in files:
        for i in inv["files"][f]["imports"]:
            if i["type"] != "RESOURCE":
                name = proj.expand(i["name"], f)
                if name:
                    stack.append((proj.path(f).parent, name if name.endswith(".py") else name.replace(".", "/") + ".py"))
    while stack:
        base, name = stack.pop()
        path = next((p.resolve() for p in (base / name, root / name, *[f / name for f in proj.folders]) if p.is_file()), None)
        home = next((d for d in (root, *proj.folders) if path and d in path.parents), None)
        if home is None or path in seen:
            continue
        seen.add(path)
        text = path.read_text(encoding="utf-8", errors="replace")
        try:
            tree = ast.parse(text)
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)) and home != root:
                continue                # what an installed package imports is not the project's code
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or "", *[f"{node.module}.{a.name}" if node.module else a.name for a in node.names]]
                stack += [(path.parent, n.replace(".", "/") + ".py") for n in names if n]
            elif isinstance(node, ast.Call):
                called = ast.unparse(node.func)
                if IN_PYTHON.search(called) or re.fullmatch(r"(pip|pip\._internal)(\.\w+)*\.?main", called):
                    out.append(f"{path.relative_to(home).as_posix()}:{node.lineno}: {called}")
    return sorted(set(out))
