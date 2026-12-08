#!/usr/bin/env python3
"""Run a test command in many time zones and at many clock times, and report which tests fail where.

  python tzmatrix.py --cmd "python3 -m pytest -q" --now 2026-03-06T10:00 2026-03-06T23:30

Each run gets TZ=<zone>. With --now, the clock is also set to that local wall time in
that zone: automatically for Python (sitecustomize shim) and Node (--require shim); other
runtimes get FAKE_NOW in the environment to wire into their own test clock.

Exit status: 0 if every run passed, 1 if any failed, 2 on a setup problem.
Standard library only. Needs Linux, macOS, WSL or CI: on native Windows, Python and most
runtimes ignore IANA TZ values, so the runs would all happen in your own zone.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CLOCK_DIR = os.path.join(HERE, "clock")

DEFAULT_ZONES = [
    "UTC",
    "Pacific/Honolulu",     # UTC-10, no DST
    "America/Los_Angeles",  # UTC-8/-7, US DST
    "America/New_York",     # UTC-5/-4, US DST
    "Europe/London",        # UTC+0/+1, EU DST (different dates from US)
    "Asia/Kolkata",         # UTC+5:30, half-hour offset, no DST
    "Australia/Sydney",     # UTC+10/+11, southern-hemisphere DST
    "Pacific/Auckland",     # UTC+12/+13, date line side
]

# Failing test names, per runner output format
FAIL_PATTERNS = [
    re.compile(r"^(?:FAIL|ERROR): (\w+) \(([\w.]+)\)", re.M),          # unittest
    re.compile(r"^(?:FAILED|ERROR) (\S+::\S+)", re.M),                 # pytest
    re.compile(r"^\s*not ok \d+ - (.+)$", re.M),                       # node --test (TAP)
    re.compile(r"^\s*✖ (.+?)(?: \(\d+(?:\.\d+)?m?s\))?$", re.M),        # node --test (spec)
    re.compile(r"^\s*[✕×] (.+?)(?: \(\d+ ?m?s\))?$", re.M),            # jest / vitest
    re.compile(r"^\s*--- FAIL: (\S+)", re.M),                           # go test
    re.compile(r"^rspec \./\S+ # (.+)$", re.M),                         # rspec
]
SKIP_NAMES = re.compile(r"^(tests? \d+|\d+ tests?)$|failing tests:", re.I)


def failing_tests(output):
    names = []
    for pat in FAIL_PATTERNS:
        for m in pat.finditer(output):
            if pat.groups == 1:
                name = m.group(1)
            else:  # unittest: "test_x (mod.Class)" or, since 3.11, "test_x (mod.Class.test_x)"
                parts = m.group(2).split(".")
                if len(parts) > 1 and parts[-1] == m.group(1):
                    parts = parts[:-1]
                name = f"{parts[-1]}.{m.group(1)}"
            name = name.strip()
            if name and not SKIP_NAMES.search(name) and name not in names:
                names.append(name)
    return names


def check_zones(zones):
    """Make sure the OS actually applies each TZ value (a typo or missing tz database
    would otherwise silently run everything in UTC)."""
    try:
        from zoneinfo import ZoneInfo
        from datetime import datetime
    except ImportError:
        return []
    problems = []
    now = time.time()
    for z in zones:
        try:
            want = datetime.fromtimestamp(now, ZoneInfo(z)).strftime("%z")
        except Exception:
            problems.append(f"{z}: unknown time zone name")
            continue
        got = subprocess.run(
            [sys.executable, "-c", "import time; print(time.strftime('%z'))"],
            env={**os.environ, "TZ": z}, capture_output=True, text=True,
        ).stdout.strip()
        if got != want:
            problems.append(f"{z}: expected offset {want}, the OS gave {got or 'nothing'}")
    return problems


def run_cell(cmd, zone, now, timeout):
    env = dict(os.environ)
    env["TZ"] = zone
    env.pop("FAKE_NOW", None)
    if now:
        env["FAKE_NOW"] = now
        env["PYTHONPATH"] = CLOCK_DIR + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
        shim = os.path.join(CLOCK_DIR, "fake-now.cjs")
        env["NODE_OPTIONS"] = (env.get("NODE_OPTIONS", "") + f' --require "{shim}"').strip()
    env.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    started = time.time()
    try:
        p = subprocess.run(cmd, shell=True, env=env, capture_output=True, text=True,
                           timeout=timeout, encoding="utf-8", errors="replace")
        out, code = p.stdout + p.stderr, p.returncode
    except subprocess.TimeoutExpired as e:
        out = ((e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or ""))
        out, code = out + f"\n[timed out after {timeout}s]", -1
    fails = failing_tests(out) if code != 0 else []
    return {"zone": zone, "now": now, "exit": code, "passed": code == 0, "failing": fails,
            "seconds": round(time.time() - started, 2), "tail": "\n".join(out.strip().splitlines()[-25:])}


def print_report(cmd, zones, nows, cells):
    cols = nows or ["real clock"]
    print(f"Test command: {cmd}")
    print(f"{len(zones)} time zones x {len(cols)} clock time(s) = {len(cells)} runs\n")
    zw = max(len(z) for z in zones) + 2
    cw = max(12, *(len(c) + 2 for c in cols))
    print(" " * zw + "".join(c.rjust(cw) for c in cols))
    by = {(c["zone"], c["now"]): c for c in cells}
    for z in zones:
        row = z.ljust(zw)
        for n in (nows or [None]):
            c = by[(z, n)]
            if c["passed"]:
                txt = "ok"
            elif c["failing"]:
                txt = f"{len(c['failing'])} failing"
            else:
                txt = f"FAIL (exit {c['exit']})"
            row += txt.rjust(cw)
        print(row)

    failed = [c for c in cells if not c["passed"]]
    print()
    if not failed:
        print(f"All {len(cells)} runs passed.")
        return
    print(f"{len(failed)} of {len(cells)} runs failed.\n")
    where = {}
    for c in failed:
        for t in c["failing"] or ["(test names not recognised: see output below)"]:
            where.setdefault(t, []).append(c)
    print("Which tests fail where:")
    for t, cs in sorted(where.items(), key=lambda kv: -len(kv[1])):
        places = []
        for z in sorted({c["zone"] for c in cs}, key=zones.index):
            times = [c["now"] for c in cs if c["zone"] == z and c["now"]]
            if nows and len(times) < len(nows):
                same_day = len({n[:10] for n in nows}) == 1
                z += " at " + ", ".join(n[11:] if same_day else n for n in sorted(times))
            places.append(z)
        print(f"  {t}")
        print(f"      fails in {len(cs)} run(s): {', '.join(places)}")
    first = failed[0]
    print(f"\nOutput of the first failing run ({first['zone']}" + (f", {first['now']}" if first["now"] else "") + "):")
    print("  " + first["tail"].replace("\n", "\n  "))


def fail_setup(msg):
    print(msg, file=sys.stderr)
    sys.exit(2)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cmd", required=True, help="test command, run through the shell")
    ap.add_argument("--zones", nargs="+", default=DEFAULT_ZONES, help="IANA zone names (default: 8 zones)")
    ap.add_argument("--add-zones", nargs="+", default=[], help="extra zones on top of the default list, e.g. your own")
    ap.add_argument("--now", nargs="+", default=[], help="local wall times like 2026-03-06T23:30; each runs in every zone")
    ap.add_argument("--timeout", type=int, default=600, help="seconds per run (default 600)")
    ap.add_argument("--json", action="store_true", help="print the results as JSON")
    ap.add_argument("--force", action="store_true", help="run even on native Windows")
    a = ap.parse_args()

    if os.name == "nt" and not a.force:
        fail_setup("Native Windows ignores IANA TZ values for Python and most runtimes, so every run would use "
                 "your own zone.\nRun this in WSL (wsl python3 ...), a Linux container, or CI. --force runs anyway.")
    for n in a.now:
        if not re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$", n):
            fail_setup(f"--now {n!r}: use local wall time like 2026-03-06T23:30 (no offset; it is read in each zone)")
    zones = a.zones + [z for z in a.add_zones if z not in a.zones]
    problems = check_zones(zones)
    if problems:
        fail_setup("These time zones would not be applied:\n  " + "\n  ".join(problems))

    cells = [run_cell(a.cmd, z, n, a.timeout) for z in zones for n in (a.now or [None])]
    if a.json:
        print(json.dumps({"cmd": a.cmd, "zones": zones, "now": a.now, "runs": cells}, indent=2))
    else:
        print_report(a.cmd, zones, a.now, cells)
    sys.exit(0 if all(c["passed"] for c in cells) else 1)


if __name__ == "__main__":
    main()
