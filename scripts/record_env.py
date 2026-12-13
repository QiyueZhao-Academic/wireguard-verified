"""Record the machine and tool versions behind a verification run.

Writes results/environment.json.  `make verify` calls this before the first
prover starts, so the file always describes the machine that produced
results/raw/.

Usage
    python3 scripts/record_env.py --timeout 300 --mem-kb 2800000
    python3 scripts/record_env.py --print        # show what would be recorded
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results" / "environment.json"


def _run(cmd: list[str]) -> str:
    if shutil.which(cmd[0]) is None:
        return ""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        return (r.stdout + r.stderr).strip()
    except Exception:
        return ""


def os_name() -> str:
    if platform.system() == "Darwin":
        # sw_vers reports the real product version.  platform.mac_ver() can
        # report a compatibility version (10.16, 16.0) when Python was built
        # against an older SDK than the running system.
        name = _run(["sw_vers", "-productName"]) or "macOS"
        ver = _run(["sw_vers", "-productVersion"]) or platform.mac_ver()[0]
        return f"{name} {ver}".strip()
    try:
        for line in Path("/etc/os-release").read_text().splitlines():
            if line.startswith("PRETTY_NAME="):
                return line.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    return f"{platform.system()} {platform.release()}"


def cpu_name() -> str:
    if platform.system() == "Darwin":
        s = _run(["sysctl", "-n", "machdep.cpu.brand_string"])
        if s:
            return s.splitlines()[0].strip()
    else:
        try:
            for line in Path("/proc/cpuinfo").read_text().splitlines():
                if line.lower().startswith("model name"):
                    return line.split(":", 1)[1].strip()
        except OSError:
            pass
    return platform.processor() or platform.machine()


def memory_gb() -> float | None:
    if platform.system() == "Darwin":
        s = _run(["sysctl", "-n", "hw.memsize"])
        if s.isdigit():
            return int(s) / 2**30
    else:
        try:
            for line in Path("/proc/meminfo").read_text().splitlines():
                if line.startswith("MemTotal:"):
                    return int(line.split()[1]) / 2**20
        except (OSError, ValueError):
            pass
    return None


def tool_versions() -> dict:
    v = {"proverif": None, "tamarin": None, "maude": None}
    m = re.search(r"Proverif\s+(\d+\.\d+\w*)", _run(["proverif", "-help"]))
    if m:
        v["proverif"] = m.group(1)
    m = re.search(r"tamarin-prover\s+(\d+\.\d+(?:\.\d+)?)",
                  _run(["tamarin-prover", "--version"]))
    if m:
        v["tamarin"] = m.group(1)
    out = _run(["maude", "--version"])
    if out:
        v["maude"] = out.splitlines()[0].strip()
    return v


def collect(timeout: int | None, mem_kb: int | None) -> dict:
    mem = memory_gb()
    return {
        "schema": 1,
        "started_epoch": int(time.time()),
        "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "date": time.strftime("%Y-%m-%d"),
        "system": platform.system(),
        "os": os_name(),
        "arch": platform.machine(),
        "cpu": cpu_name(),
        "logical_cores": os.cpu_count(),
        "memory_gb": None if mem is None else round(mem, 1),
        "python": platform.python_version(),
        "timeout_s": timeout,
        "mem_kb": mem_kb,
        "mem_cap_enforced": platform.system() != "Darwin" and bool(mem_kb),
        "versions": tool_versions(),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--timeout", type=int, default=None)
    ap.add_argument("--mem-kb", type=int, default=None)
    ap.add_argument("--print", action="store_true",
                    help="print the record instead of writing it")
    args = ap.parse_args()

    env = collect(args.timeout, args.mem_kb)
    if args.print:
        print(json.dumps(env, indent=2))
        return 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(env, indent=2) + "\n")
    v = env["versions"]
    mem = f"{env['memory_gb']:g} GB" if env["memory_gb"] else "memory unknown"
    print(f"  environment      {env['os']}, {env['cpu']}, {mem}")
    print(f"                   ProVerif {v['proverif'] or '-'}, "
          f"Tamarin {v['tamarin'] or '-'}, Maude {v['maude'] or '-'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
