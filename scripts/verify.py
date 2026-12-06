"""Run tests/coverage and sanitize machine identifiers in the committed JUnit report."""

import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
result = subprocess.run(
    [
        sys.executable,
        "-m",
        "pytest",
        "-q",
        "--cov=maison",
        "--cov-branch",
        "--cov-report=json:results/coverage.json",
        "--cov-report=term-missing",
        "--junitxml=results/tests.xml",
    ],
    cwd=ROOT,
)
report = ROOT / "results/tests.xml"
if report.exists():
    tree = ET.parse(report)
    for node in tree.iter("testsuite"):
        node.attrib.pop("hostname", None)
    tree.write(report, encoding="utf-8", xml_declaration=True)
raise SystemExit(result.returncode)
