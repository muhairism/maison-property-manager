"""Exercise the documented CLI in independent Python processes."""

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_cli(tmp_path, command, host="127.0.0.1"):
    config = tmp_path / "config.json"
    config.write_text(
        json.dumps(
            {
                "database": str(tmp_path / "cli.sqlite3"),
                "as_of": "2026-12-06",
                "host": host,
                "port": 5055,
            }
        )
    )
    env = {k: v for k, v in os.environ.items() if not k.startswith("MAISON_")}
    return subprocess.run(
        [sys.executable, "-m", "maison", command, "--config", str(config)],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=10,
    )


def test_cli_seed_is_repeatable(tmp_path):
    first = run_cli(tmp_path, "seed")
    assert first.returncode == 0 and "imported" in first.stdout
    second = run_cli(tmp_path, "seed")
    assert second.returncode == 0 and "retained" in second.stdout


def test_cli_rejects_network_exposure(tmp_path):
    result = run_cli(tmp_path, "serve", "0.0.0.0")
    assert result.returncode == 2 and "loopback" in result.stderr
