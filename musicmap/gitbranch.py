"""The branch a run reads and writes: the one its Actions job was started from, else the one checked out here."""
import os
import subprocess

from . import config


def run_branch() -> str:
    b = os.environ.get("GITHUB_REF_NAME") or subprocess.run(
        ["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=str(config.ROOT), capture_output=True, text=True).stdout.strip()
    if not b or b == "HEAD":
        raise RuntimeError("no branch name: set GITHUB_REF_NAME or check out a branch")
    return b
