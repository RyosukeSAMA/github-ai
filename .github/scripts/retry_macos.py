"""Retry up to twice when GitHub could not assign a hosted macOS runner."""

import json
import os
import subprocess
import time

DELAYS = {1: 30, 2: 90}
MAC_JOBS = {
    ".github/workflows/ci.yml": {"macos-install", "Core runtime (macos-15)"},
    ".github/workflows/desktop.yml": {"Native build (macos-15)"},
}
NO_RUNNER = "the job was not acquired by runner of type hosted even after multiple attempts"


def api(path, *, method="GET"):
    endpoint = f"repos/{os.environ['GITHUB_REPOSITORY']}/{path}"
    data = subprocess.check_output(["gh", "api", "--method", method, endpoint], text=True)
    return json.loads(data) if data.strip() else None


def capacity_failure(job, allowed):
    if not (
        job["name"] in allowed
        and job["labels"] == ["macos-15"]
        and job["status"] == "completed"
        and job["conclusion"] in ("cancelled", "failure")
        and job["steps"] == []
        and not job["runner_id"]
        and not job["runner_name"]
    ):
        return False
    annotations = api(f"check-runs/{int(job['id'])}/annotations")
    return any(
        entry["annotation_level"] == "failure"
        and entry["message"].strip().rstrip(".").casefold() == NO_RUNNER
        for entry in annotations
    )


def retry(run_id, attempt):
    if attempt not in DELAYS:
        print("Retry limit reached.")
        return
    path = f"actions/runs/{run_id}"
    run = api(path)
    allowed = MAC_JOBS.get(run["path"])
    if not allowed or run["run_attempt"] != attempt or run["conclusion"] != "failure":
        print("Run is no longer eligible.")
        return

    result = api(f"{path}/attempts/{attempt}/jobs?per_page=100")
    jobs = result["jobs"]
    if len(jobs) != result["total_count"]:
        print("Incomplete job list. Skipping retry.")
        return
    failed = [j for j in jobs if j["conclusion"] != "success"]
    if not failed or not all(capacity_failure(j, allowed) for j in failed):
        print("No isolated macOS capacity failure. Leaving the run unchanged.")
        return

    # Avoid colliding with a manual retry or a duplicate completion event.
    time.sleep(DELAYS[attempt])
    latest = api(path)
    if latest["run_attempt"] != attempt or latest["conclusion"] != "failure":
        print("Another attempt has already started.")
        return
    if len(failed) == 1:
        endpoint = f"actions/jobs/{int(failed[0]['id'])}/rerun"
    else:
        # GitHub accepts only one rerun per run at a time. Both macOS jobs can time out.
        endpoint = f"{path}/rerun-failed-jobs"
    api(endpoint, method="POST")
    print(f"Requested attempt {attempt + 1} for run {run_id} after {len(failed)} allocation timeout(s).")


if __name__ == "__main__":
    retry(int(os.environ["SOURCE_RUN"]), int(os.environ["SOURCE_ATTEMPT"]))
