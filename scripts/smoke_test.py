#!/usr/bin/env python3
"""Run CLI and live API smoke tests against bundled skill scripts.

Uses Python standard library only. Pass `--skip-live` to run offline CLI checks only.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys
import time
from collections.abc import Callable
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / "skills"


def run_cmd(cmd: list[str], timeout: int = 25) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


def run_json_smoke(
    name: str,
    script: pathlib.Path,
    args: list[str],
    validator: Callable[[Any], bool],
    attempts: int = 2,
) -> tuple[bool, str]:
    last_err = "unknown error"
    for attempt in range(1, attempts + 1):
        try:
            proc = run_cmd([sys.executable, str(script), *args], timeout=30)
        except subprocess.TimeoutExpired:
            last_err = f"timed out on attempt {attempt}/{attempts}"
            continue

        if proc.returncode != 0:
            last_err = f"exit {proc.returncode}: {proc.stderr.strip() or proc.stdout.strip()[:200]}"
        else:
            try:
                data = json.loads(proc.stdout)
            except json.JSONDecodeError as exc:
                last_err = f"invalid JSON ({exc}): {proc.stdout[:200]!r}"
            else:
                if validator(data):
                    return True, f"PASS: {name}"
                last_err = f"unexpected JSON shape: {type(data).__name__}"

        if attempt < attempts:
            time.sleep(2)

    return False, f"FAIL: {name} -> {last_err}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Run smoke tests for daily-skill scripts")
    parser.add_argument(
        "--skip-live",
        action="store_true",
        help="Only run offline `--help` checks without calling external APIs",
    )
    opts = parser.parse_args()

    failures: list[str] = []

    py_scripts = sorted(SKILLS_DIR.glob("*/scripts/*.py"))
    if not py_scripts:
        print("FAIL: no Python scripts found under skills/*/scripts/", file=sys.stderr)
        return 1

    for script in py_scripts:
        rel = script.relative_to(REPO_ROOT)
        proc = run_cmd([sys.executable, str(script), "--help"], timeout=15)
        if proc.returncode == 0:
            print(f"PASS: {rel} --help")
        else:
            msg = f"FAIL: {rel} --help -> exit {proc.returncode}: {proc.stderr.strip()}"
            print(msg, file=sys.stderr)
            failures.append(msg)

    if opts.skip_live:
        print("Skipping live API smoke tests (--skip-live).")
        return 1 if failures else 0

    live_checks: list[tuple[str, pathlib.Path, list[str], Callable[[Any], bool]]] = [
        (
            "hk-transport MTR TWL CEN",
            SKILLS_DIR / "hk-transport" / "scripts" / "hk_transport.py",
            ["mtr", "TWL", "CEN"],
            lambda d: isinstance(d, dict) and d.get("line") == "TWL" and d.get("station") == "CEN",
        ),
        (
            "hk-parking HKSTP vacancy",
            SKILLS_DIR / "hk-parking" / "scripts" / "hk_parking.py",
            ["hkstp"],
            lambda d: isinstance(d, dict) and isinstance(d.get("value"), list),
        ),
        (
            "sushiro-scraper list-stores",
            SKILLS_DIR / "sushiro-scraper" / "scripts" / "sushiro.py",
            ["list-stores"],
            lambda d: isinstance(d, list) and len(d) > 0,
        ),
    ]

    for name, script, args, validator in live_checks:
        if not script.is_file():
            print(f"SKIP: {name} ({script.relative_to(REPO_ROOT)} not present on this branch)")
            continue
        ok, message = run_json_smoke(name, script, args, validator)
        stream = sys.stdout if ok else sys.stderr
        print(message, file=stream)
        if not ok:
            failures.append(message)

    if failures:
        print(f"\nSmoke tests failed ({len(failures)} failure(s)).", file=sys.stderr)
        return 1

    print("\nAll smoke tests passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
