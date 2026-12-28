"""Role scoping, retrieval and deliberate corrections to historical memory."""

import json

import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from pantheon.cli import app
from pantheon.core.memory import MemoryStore, detect_memory_candidate
from pantheon.core.paths import DataPaths
from pantheon.core.services import WorkspaceServices
from pantheon.web import create_app


@pytest.fixture(autouse=True)
def isolated_workspace(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PANTHEON_ALLOWED_HOSTS", "testserver")
    monkeypatch.setenv("PANTHEON_WORKSPACE", str(tmp_path))
    monkeypatch.setenv("PANTHEON_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("PANTHEON_STATE_MODE", "workspace")
    monkeypatch.setenv("PANTHEON_MODEL_DOCS_SYNC", "0")
    monkeypatch.delenv("PANTHEON_CONFIG", raising=False)


@pytest.mark.parametrize(
    ("text", "role"),
    [
        ("remember he prefers concise answers", ""),
        ("remember that the API routes should be consistent", ""),
        ("记住代码要避免过度设计", ""),
        ("记住Apollo先写文案，再请雅典娜做调研", "apollo"),
        ("remember Athena should review Hermes reports", "athena"),
        ("remember athena_tools is a repo", ""),
        ("remember Apollo said he prefers short titles", "apollo"),
        ("记住雅典娜分析代码时要引用来源", "athena"),
        ("记住阿波罗写文案前先做调研", "apollo"),
    ],
)
def test_names_take_priority_over_pronouns_and_topics(text, role):
    assert detect_memory_candidate(text)["role"] == role


@pytest.mark.parametrize("mode", ["iris", "chronos", "ROLE:IRIS", "role:unknown", "role:", " role:Chronos "])
def test_normalize_before_auto_capture_exclusion(tmp_path, mode):
    services = WorkspaceServices(DataPaths.for_workspace(tmp_path))
    services.memory.set_settings(auto_capture=True)
    services.capture_result("schedule or illustrate", {"content": "done"}, mode)
    assert services.memory.list() == []


@pytest.mark.parametrize(
    ("query", "wrong"),
    [
        ("Python 3.11", "Python 2.11"), ("C++ guide", "C# guide"), ("Plan A", "Plan B"),
        ("3.11", "3.11.1"), ("3.11", "1.3.11"), ("CI配置", "MacOSCI配置"),
        ("cat", "catalog"), ("C#", "C++"), ("CI", "CI_pipeline"),
    ],
)
def test_list_preserves_distinguishing_terms(tmp_path, query, wrong):
    store = MemoryStore(tmp_path / "memory.sqlite")
    store.add(wrong)
    wanted = store.add(query)
    assert [item["id"] for item in store.list(query=query)] == [wanted["id"]]


@pytest.mark.parametrize(
    ("query", "wrong"),
    [("Python 3.11", "Python 2.11"), ("C++ guide", "C# guide"), ("build v3.1", "build v3.11")],
)
def test_recall_respects_explicit_identifiers(tmp_path, query, wrong):
    store = MemoryStore(tmp_path / "memory.sqlite")
    store.add(wrong)
    wanted = store.add(query)
    assert [item["id"] for item in store.search(query)] == [wanted["id"]]


def test_global_option_is_honored():
    client = TestClient(create_app())
    response = client.post("/api/memory", json={
        "content": "Apollo 使用短标题", "source": "manual", "kind": "note", "role": "global",
    })
    assert response.status_code == 200
    assert response.json()["item"]["role"] == ""


def test_unrelated_roles_cannot_exhaust_recall_window(tmp_path):
    store = MemoryStore(tmp_path / "memory.sqlite")
    wanted = store.add("specialflag record", role="athena")
    for i in range(200):
        store.add(f"other record {i}", role="apollo")
    assert [i["id"] for i in store.search("specialflag", role="athena")] == [wanted["id"]]

def test_review_scopes_with_pagination_and_stale_write(tmp_path):
    store = MemoryStore(tmp_path / ".pantheon/memory.sqlite")
    note = store.add("deploy old note", role="athena")
    old = store.add("deployment summary", source="auto", kind="task", tags=["v1"])
    store.mark_used([old["id"]])
    old = store.get(old["id"])
    newer = store.add("deploy changes", source="auto", kind="task")
    store.add("deploy steps", source="manual")
    store.add("other", source="auto")
    client = TestClient(create_app())
    filters = {"source": "auto", "role": "global", "limit": 1, "query": "deploy"}
    first = client.get("/api/memory", params=filters).json()
    assert first["has_more"] and first["items"] == [newer]
    last = client.get("/api/memory", params={**filters, "offset": 1}).json()
    assert not last["has_more"] and last["items"] == [old]
    assert store.get(old["id"]) == old
    url = f"/api/memory/{old['id']}/role"
    change = {"expected_role": "global", "role": "athena"}
    updated = client.post(url, json=change)
    assert updated.status_code == 200
    assert updated.json()["item"] == {**old, "role": "athena"}
    assert client.post(url, json={**change, "role": "apollo"}).status_code == 409
    assert client.post(url, json={**change, "role": "typo"}).status_code == 400
    assert client.post(url, json={"role": "global"}).status_code == 422
    assert client.post("/api/memory/missing/role", json=change).status_code == 404
    assert not store.search("summary", role="apollo")
    assert store.search("summary", role="athena")[0]["id"] == old["id"]
    assert store.get(note["id"]) == note
    assert store.get(newer["id"]) == newer
    restored = client.post(url, json={"expected_role": "athena", "role": "global"})
    assert restored.json()["item"]["role"] == ""


def test_auto_capture_round_trip_and_invalid_scope(tmp_path):
    services = WorkspaceServices(DataPaths.for_workspace(tmp_path))
    services.memory.set_settings(auto_capture=True)
    services.capture_result("tulip", {"content": "red petals"}, " ROLE:Athena ")
    assert services.memory_context("tulip", "athena")[1][0]["role"] == "athena"
    assert not services.memory_context("tulip", "apollo")[1]
    client = TestClient(create_app())
    assert client.post("/api/memory", json={"content": "secret", "role": "athenna"}).status_code == 400
    assert client.get("/api/memory?role=athenna").status_code == 400
    assert services.memory.stats()["count"] == 1


def test_cli_corrects_one_legacy_summary(tmp_path):
    store = MemoryStore(tmp_path / ".pantheon/memory.sqlite")
    item = store.add("launch checklist", source="auto")
    runner = CliRunner()
    args = ["memory", "--reassign", item["id"], "--role", "apollo"]
    assert runner.invoke(app, args).exit_code != 0
    assert store.get(item["id"])["role"] == ""
    result = runner.invoke(app, [*args, "--from-role", "global"])
    assert result.exit_code == 0, result.output
    assert store.get(item["id"])["role"] == "apollo"
    assert runner.invoke(app, [*args, "--from-role", "global"]).exit_code != 0
    result = runner.invoke(app, ["memory", "--role", "apollo", "--source", "auto"])
    assert json.loads(result.output)["items"][0]["id"] == item["id"]
