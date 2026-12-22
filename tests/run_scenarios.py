"""Run the tests that name one requirement: run_scenarios.py "@REQ-006" (specgate's bdd_cmd)."""
import re
import subprocess
import sys

ids = re.findall(r"REQ-(\d+)", " ".join(sys.argv[1:]))
if not ids:
    sys.exit("no REQ id given")
sys.exit(subprocess.call([sys.executable, "-m", "pytest", "-q", "-rA", "--tb=line", "-k", " or ".join(f"req_{i}_" for i in ids)]))
