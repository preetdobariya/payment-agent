#!/usr/bin/env python3
"""Run pytest and write results to test_results.txt."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
out = ROOT / "test_results.txt"
result = subprocess.run(
    [sys.executable, "-m", "pytest", "tests/", "-v", "--tb=short"],
    cwd=ROOT,
    capture_output=True,
    text=True,
)
out.write_text(result.stdout + "\n" + result.stderr)
print(result.stdout)
if result.returncode != 0:
    print(result.stderr, file=sys.stderr)
sys.exit(result.returncode)
