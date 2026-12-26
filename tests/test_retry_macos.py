"""Exercise the workflow against simulated GitHub responses without issuing requests."""

import importlib.util
from pathlib import Path

import pytest

source = Path(__file__).parents[1] / ".github/scripts/retry_macos.py"
spec = importlib.util.spec_from_file_location("retry_macos", source)
retry = importlib.util.module_from_spec(spec)
spec.loader.exec_module(retry)


@pytest.fixture
def scenario(monkeypatch):
    run = {"path": ".github/workflows/ci.yml", "run_attempt": 1, "conclusion": "failure"}
    job = {
        "name": "macos-install", "labels": ["macos-15"], "id": 123, "status": "completed",
        "conclusion": "cancelled", "runner_id": 0, "runner_name": "", "steps": [],
    }
    notes = [{
        "annotation_level": "failure",
        "message": "The job was not acquired by Runner of type hosted even after multiple attempts",
    }]
    jobs = [job, {"conclusion": "success"}]
    requests = []

    def api(path, *, method="GET"):
        if method == "POST":
            requests.append(path)
        elif path == "actions/runs/42":
            return run.copy()
        elif path == f"actions/runs/42/attempts/{run['run_attempt']}/jobs?per_page=100":
            return {"total_count": len(jobs), "jobs": jobs}
        elif path in ("check-runs/123/annotations", "check-runs/456/annotations"):
            return notes
        else:
            pytest.fail(f"Unexpected request {path}")

    monkeypatch.setattr(retry, "api", api)
    monkeypatch.setattr(retry.time, "sleep", lambda _: None)
    return run, job, notes, jobs, requests


@pytest.mark.parametrize("workflow,name,attempt", [
    ("ci", "macos-install", 1),
    ("ci", "Core runtime (macos-15)", 2),
    ("desktop", "Native build (macos-15)", 1),
])
def test_retry_only_the_unassigned_job(scenario, workflow, name, attempt):
    run, job, _, _, requests = scenario
    run.update(path=f".github/workflows/{workflow}.yml", run_attempt=attempt)
    job["name"] = name
    retry.retry(42, attempt)
    assert requests == ["actions/jobs/123/rerun"]


@pytest.mark.parametrize("change", [
    {"steps": [{"name": "Checkout"}]}, {"runner_id": 12}, {"runner_name": "assigned"},
    {"labels": ["windows-latest"]}, {"name": "other"}, {"conclusion": "timed_out"},
])
def test_no_retry_for_other_jobs_or_started_steps(scenario, change):
    _, job, _, _, requests = scenario
    job.update(change)
    retry.retry(42, 1)
    assert not requests


def test_no_retry_on_manual_cancel_or_unrelated_failure(scenario):
    run, _, notes, jobs, requests = scenario
    run["conclusion"] = "cancelled"
    retry.retry(42, 1)
    run["conclusion"] = "failure"
    jobs.append({"name": "web-e2e", "conclusion": "failure"})
    retry.retry(42, 1)
    jobs.pop()
    notes[0]["message"] = "The operation was canceled."
    retry.retry(42, 1)
    assert not requests


def test_concurrent_runner_timeouts_use_one_request(scenario):
    _, job, _, jobs, requests = scenario
    jobs.append(dict(job, id=456, name="Core runtime (macos-15)"))
    retry.retry(42, 1)
    assert requests == ["actions/runs/42/rerun-failed-jobs"]


def test_limit_and_concurrent_manual_retry(scenario, monkeypatch):
    run, _, _, _, requests = scenario
    run["run_attempt"] = 3
    retry.retry(42, 3)
    run["run_attempt"] = 1
    monkeypatch.setattr(retry.time, "sleep", lambda _: run.update(run_attempt=2))
    retry.retry(42, 1)
    assert not requests
