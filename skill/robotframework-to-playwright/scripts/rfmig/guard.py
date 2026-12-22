"""Decide, before anything runs, which hosts a suite can reach."""
import re
from pathlib import Path

from .analysis import VAR, Project, parameters
from .common import UsageError, norm
from .model import container_steps, walk_steps

URL = re.compile(r"\b(?:https?|wss?)://([^/\s:?#\"']+|\[[^\]]+\])", re.I)
NAVIGATION = {"goto", "openbrowser", "newpage", "createwebdriver", "connecttobrowser", "get", "post", "put", "patch", "delete", "head", "options"}


def is_loopback(host):
    h = host.lower().strip("[]")
    return h == "localhost" or h.endswith(".localhost") or h == "::1" or re.fullmatch(r"127(\.\d+){3}", h) is not None


def check_hosts(inv, root, suites, env, variables, approved, only=None):
    """Return {'hosts': [...]} or raise. `variables` are Robot NAME:value overrides, `only` the tests that will run."""
    overrides = dict(v.split(":", 1) for v in variables)
    proj = Project(inv, Path(root).resolve(), env, overrides)
    hosts, unknown = set(), set()

    def look(text, file, local=()):
        value = proj.expand(text, file) if VAR.search(text) else text
        if value is None:
            known = [h for h in URL.findall(proj.expand(text, file, partial=True)) if not re.search(r"[$%{}]", h)]
            if known:                      # only the path is unknown
                hosts.update(h.split("@")[-1].lower() for h in known)
                return None
            missing = [norm(v) for v in VAR.findall(text)]
            if any(m not in local for m in missing) and text.strip().startswith(("${", "%{", "http", "ws")):
                return text
            return None
        hosts.update(h.split("@")[-1].lower() for h in URL.findall(value))
        return None

    for v in overrides.values():
        hosts.update(h.lower() for h in URL.findall(v))
    for sid in suites:
        s = inv["suites"][sid]
        for f in proj.scope(sid)[0]:
            for v in inv["files"][f]["variables"]:
                for x in v["value"]:
                    look(f"${{{v['name'].strip('$@&{}= ')}}}" if len(v["value"]) == 1 else x, f)
        starts = [(t, inv["tests"][t]) for t in s["tests"] if only is None or t in only]
        starts.append((f"{sid}::[suite]", {"name": "suite", "file": sid, "setup": s["setup"], "teardown": s["teardown"], "body": []}))
        for cid, c in starts:
            reached, locals_ = proj.closure(sid, c, cid), set()
            for here, k, f, _, binding in reached:
                local = {n for _, n, _ in parameters(k)}
                for st in walk_steps(container_steps(k)):
                    local |= {norm(re.sub(r"[$@&{}=]", "", a)) for a in (st.get("assign") or []) if isinstance(a, str)}
                locals_ |= local
                for call in proj.calls(sid, f, container_steps(k), False, here, binding):
                    nav = call["kind"] == "library" and norm(call["target"][1]) in NAVIGATION
                    given = call["bound"] if call["via"] else call["args"]
                    for i, a in enumerate(given):
                        a = a.split("=", 1)[1] if re.match(r"^(url|remote_url|wsEndpoint)=", a) else a
                        problem = look(str(a), f, locals_ if call["via"] else local)
                        if problem and nav and (i == 0 or "remote" in given[i]):
                            unknown.add(f"{problem} ({f}:{call['line']})")
    if unknown:
        raise UsageError("cannot determine the host of: " + ", ".join(sorted(unknown)) + "; pass --variable NAME:value or set the environment")
    refused = sorted(h for h in hosts if not is_loopback(h) and h not in {x.lower() for x in approved})
    if refused:
        raise UsageError(f"not approved to run against: {', '.join(refused)}. Ask the user, then record it with manifest.py approve-host")
    return {"hosts": sorted(hosts)}
