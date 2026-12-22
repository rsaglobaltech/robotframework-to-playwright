#!/usr/bin/env python3
"""Report what this machine can do: parse, run Robot Framework, run Playwright. Changes nothing."""
import argparse
import json
import shutil
import subprocess
import sys
from importlib import metadata, util
from pathlib import Path


def version(cmd):
    exe = shutil.which(cmd[0])
    if not exe:
        return None
    try:
        p = subprocess.run([exe, *cmd[1:]], capture_output=True, encoding="utf-8", errors="replace", timeout=20)
        return (p.stdout or p.stderr).strip().splitlines()[0]
    except (subprocess.SubprocessError, IndexError, OSError):
        return None


def package(name):
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--target", help="Playwright project directory, if it exists")
    a = ap.parse_args()
    t = Path(a.target) if a.target else None
    has = lambda n: bool(t and (t / "node_modules" / n).exists())
    rf = package("robotframework")
    out = {"python": sys.version.split()[0], "robotframework": rf, "seleniumlibrary": package("robotframework-seleniumlibrary"),
           "browser_library": package("robotframework-browser"), "node": version(["node", "--version"]), "npm": version(["npm", "--version"]),
           "playwright_installed_in_target": has("@playwright/test/cli.js"), "typescript_installed_in_target": has("typescript/bin/tsc")}
    supported = bool(rf) and tuple(int(x) for x in rf.split(".")[:2] if x.isdigit()) >= (6, 1)
    out["can"] = {"analyze": supported and util.find_spec("robot") is not None,
                  "run_original_selenium": supported and bool(out["seleniumlibrary"]), "run_original_browser": supported and bool(out["browser_library"]),
                  "run_migrated": has("@playwright/test/cli.js") and has("typescript/bin/tsc")}
    print(json.dumps(out, indent=2))
    if not supported:
        print("error: robotframework 6.1 or newer is needed; run the scripts with the Python environment of the Robot project", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
