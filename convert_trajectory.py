#!/usr/bin/env python3
"""Manually convert a Claude Code session to a Harbor trajectory.

Usage:
    python convert_trajectory.py <job_dir>

Examples:
    python convert_trajectory.py jobs/2026-04-02__02-38-37
    python convert_trajectory.py jobs/2026-04-02__02-38-37/crack-7z-hash__4VEhRwJ
"""

import sys
import json
import glob
from pathlib import Path

from harbor.agents.installed.claude_code import ClaudeCode


def convert(job_dir: Path):
    # Accept either the top-level job dir or the trial dir directly
    if (job_dir / "agent").exists():
        trial_dirs = [job_dir]
    else:
        trial_dirs = [p.parent for p in job_dir.glob("*/agent") if (p.parent / "agent").exists()]

    if not trial_dirs:
        print(f"No trial directories with 'agent/' found under {job_dir}")
        sys.exit(1)

    for trial_dir in sorted(trial_dirs):
        logs_dir = trial_dir / "agent"
        print(f"\nProcessing: {trial_dir.name}")

        # Try to read model name from result.json if available
        model_name = "unknown"
        result_path = trial_dir.parent / "result.json"
        if result_path.exists():
            try:
                result = json.loads(result_path.read_text())
                model_name = result.get("model", model_name)
            except Exception:
                pass

        agent = ClaudeCode.__new__(ClaudeCode)
        agent.logs_dir = logs_dir
        agent.model_name = model_name

        session_dir = agent._get_session_dir()
        if not session_dir:
            print(f"  No session directory found in {logs_dir}")
            continue

        print(f"  Session dir: {session_dir}")

        try:
            trajectory = agent._convert_events_to_trajectory(session_dir)
        except Exception as exc:
            print(f"  Error converting trajectory: {exc}")
            continue

        if not trajectory:
            print("  No trajectory produced (empty session?)")
            continue

        out = logs_dir / "trajectory.json"
        with open(out, "w", encoding="utf-8") as f:
            json.dump(trajectory.to_json_dict(), f, indent=2, ensure_ascii=False)
        print(f"  Written to {out}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    job_dir = Path(sys.argv[1])
    if not job_dir.exists():
        print(f"Path does not exist: {job_dir}")
        sys.exit(1)

    convert(job_dir)
