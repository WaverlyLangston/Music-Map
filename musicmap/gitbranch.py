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


def wait_for_run(run_id: str, deadline: float) -> dict:
    """Step `after:<run id>`: hold this job until an earlier Actions run is finished, then take its results. For jobs that
    read the same site and must not run side by side. One-time and inside a started job: nothing is scheduled."""
    import time

    import requests
    assert run_id.isdigit(), run_id
    st = None
    while time.time() < deadline - 3 * 3600:
        try:
            st = requests.get(f"https://api.github.com/repos/WaverlyLangston/Music-Map/actions/runs/{run_id}", timeout=30,
                              headers={"Accept": "application/vnd.github+json"}).json().get("status")
        except (requests.RequestException, ValueError):
            st = None
        if st == "completed":
            b = run_branch()
            r = subprocess.run(["git", "pull", "-q", "--rebase", "-X", "theirs", "origin", b], cwd=str(config.ROOT), capture_output=True, text=True)
            if r.returncode:
                raise SystemExit(f"after:{run_id}: could not take the results: {r.stderr[:300]}")
            return {"after": run_id, "status": st}
        time.sleep(180)
    raise SystemExit(f"after:{run_id}: still not finished; this job stops so that the two never overlap")
