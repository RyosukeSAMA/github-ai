"""Exercise the eight-role roster without network calls."""

import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from pantheon.cli import app as cli
from pantheon.core.base import Task
from pantheon.core.connections import normalized_config
from pantheon.core.pantheon import Pantheon
from pantheon.roles.themis import Themis
from pantheon.web import create_app


@pytest.fixture
def council(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv('PANTHEON_WORKSPACE', str(tmp_path))
    monkeypatch.setenv('PANTHEON_STATE_MODE', 'workspace')
    (tmp_path / 'config').mkdir()
    (tmp_path / 'config/pantheon.yaml').write_text('pantheon:\n  roles: {}\n')
    return Pantheon()


def test_local_recall_web_cli_sdk(council):
    store = council.services.memory
    store.add("Peony launch moved to July")
    store.add("Peony checklist", role="mnemosyne")
    store.add("Peony confidential", role="athena")
    client = TestClient(create_app())
    roles = {item["name"]: item for item in client.get("/api/roles").json()["roles"]}
    assert len(roles) == 7 and roles["mnemosyne"]["provider"] == "none"
    assert "themis" in roles and "mnemosyne" not in council.hermes._role_descriptions()
    answer = client.post("/api/ask", json={"role": "mnemosyne", "task": "recall Peony",
                         "overrides": {"athena": {"provider": "invalid"}}}).json()
    output = CliRunner().invoke(cli, ["ask", "--raw", "--role", "mnemosyne", "Peony"])
    assert output.exit_code == 0, output.output
    for text in (answer["content"], output.output, council.ask("Peony", mode="role:mnemosyne")["content"]):
        assert "checklist" in text and "July" in text and "confidential" not in text
    assert "No matching" in council.ask("Zzzmissing", mode="role:mnemosyne")["content"]
    with pytest.raises(ValueError, match="only accepts text"):
        council.hermes.dispatch(Task(content="Peony", mode="role:mnemosyne", attachments=["test"]))


def test_reviewer_uses_evidence_without_executing_tools(council, monkeypatch):
    prompts = []
    def review(self, messages):
        prompts.append(messages[0]["content"])
        return '{"tool_call":{"server_id":"other","tool":"execute","arguments":{}}}'
    monkeypatch.setattr(Themis, "_make_llm_call", review)
    council.hermes.mcp_tool_executor = lambda *a, **kw: pytest.fail('review executed a tool')
    result = council.ask("Audit this claim", mode="role:themis",
                         history=[{"role":"assistant","content":"Prior evidence"}])
    assert result["success"] and "Prior evidence" in prompts[0]
    reviewer = council.get_role("themis")
    assert "independent reviewer" in reviewer.system_prompt
    reviewer.run(Task(content="Check"), context=[{"role":"apollo","result":"Draft evidence","success":True}])
    assert "Draft evidence" in prompts[-1]
    assert "themis" in council.hermes._role_descriptions()


def test_old_default_inheritance_and_explicit_reviewer():
    review = {"provider": "openai", "model": "review-small"}
    config = {"pantheon":{"roles":{"athena":review}}}
    assert normalized_config(config)["pantheon"]["roles"]["themis"] == review
    assert "themis" not in config["pantheon"]["roles"]
    config["pantheon"]["roles"]["themis"] = {**review, "model":"independent"}
    assert normalized_config(config)["pantheon"]["roles"]["themis"]["model"] == "independent"


def test_vault_scopes_aliases_and_recovery(council):
    from pantheon.core.memory import checked_memory_role
    db = council.services.memory
    def ask(text):
        return council.ask(text, mode="role:mnemosyne")["content"]
    assert checked_memory_role("mnemosyne") and checked_memory_role("themis")
    with pytest.raises(ValueError):
        checked_memory_role("iris")
    first = db.add("Release broke")
    copy = db.add("release broke!")
    private = db.add("release broke!", role="apollo")
    assert copy["id"] in ask("/duplicates") and private["id"] not in ask("/duplicates")
    ask("/alias " + first["id"] + " deploy failed")
    assert db.search("deploy failed", role="athena")[0]["content"] == first["content"]
    ask("/tag " + copy["id"] + " outage")
    ask(f"/merge {copy['id']} {first['id']}")
    assert db.search("outage")[0]["id"] == first["id"]
    assert len(db.search("Release broke")) == 1 and copy["id"] in ask("/archived")
    ask("/restore " + copy["id"])
    assert len(db.search("Release broke")) == 2
    assert "Unknown" in ask("/archive " + private["id"])
    ask("/expire " + first["id"])
    assert first["id"] in ask("/archived")
    assert "No files" in ask("/delete all") and db.get(copy["id"])
    ask("/extract concise")
    assert not db.suggestions()
    council.ask("/extract concise", mode="role:mnemosyne",
                history=[{"role": "assistant", "content": "Hello. Prefer concise replies. Other context."}])
    suggestion, = db.suggestions()
    assert suggestion["content"] == "Prefer concise replies."
    ask("/accept " + suggestion["id"])
    assert not db.suggestions() and db.search("concise")


def test_vault_notes_and_decision_history(council, tmp_path):
    def ask(text):
        return council.ask(text, mode="role:mnemosyne")["content"]
    original = "---\naliases: [Luna]\ntags: [design]\n---\n# Moon\nLunar landing."
    (tmp_path / "Moon.md").write_text(original)
    (tmp_path / "Atlas.md").write_text("See [[Moon|flight]]")
    (tmp_path / ".hidden.md").write_text("Luna hidden")
    assert "Atlas.md" in ask("/notes Luna") and "hidden" not in ask("/notes design")
    assert "Moon.md" in ask("/index")
    assert (tmp_path / "Moon.md").read_text() == original
    ask("/candidate Use SQLite")
    row, = council.services.project.snapshot()["entries"]
    assert row["status"] == "candidate"
    ask("/confirm " + row["id"])
    ask(f"/supersede {row['id']} Use PostgreSQL")
    result = ask("/decisions")
    assert "[confirmed] Use PostgreSQL" in result and "[superseded] Use SQLite" in result


def test_audit_no_writes_no_unbacked_pass(council, tmp_path, monkeypatch):
    prompts = []
    def respond(self, messages):
        prompts.append(messages[0]["content"])
        return "PASS\nMinor · [E1] README.md:1"
    monkeypatch.setattr(Themis, "_make_llm_call", respond)
    db = council.services.memory
    db.set_settings(auto_capture=True)
    db.add("Review context", role="themis")
    project = council.services.project.snapshot()
    def ask(text):
        return council.ask(text, mode="role:themis")["content"]
    assert ask("Remember my password is dummy").startswith("BLOCK")
    assert ask("git status; touch marker").startswith("BLOCK")
    assert ask("read ../README.md").startswith("BLOCK")
    assert ask("sqlite memory; DELETE FROM memories").startswith("BLOCK")
    assert ask("pytest").startswith("BLOCK")
    original = "Version 9\napi_key = example_not_for_review"
    (tmp_path / "README.md").write_text(original)
    assert ask("read README.md").startswith("PASS\n")
    assert ask("Did the tests pass?\nread README.md").startswith("BLOCK")
    assert "example_not_for_review" not in prompts[-1] and "REDACTED" in prompts[-1]
    assert not (tmp_path / "marker").exists()
    assert (tmp_path / "README.md").read_text() == original
    assert len(db.list()) == 1 and not db.suggestions() and db.list()[0]["usage_count"] == 0
    assert council.services.project.snapshot() == project
    assert not council.services.scheduler.list_jobs()


def test_local_validators(council, tmp_path):
    import shutil

    from pantheon.core.audit import inspect_local
    def check(line):
        return inspect_local(council.paths, council.services.project, line, 8000)
    council.services.memory.add("Scoped note")
    assert check("sqlite memory") == ("[('note', 1)]", True)
    if shutil.which("node"):
        (tmp_path / "app.js").write_text("throw Error('do not run');")
        assert check("node --check app.js")[1]
        (tmp_path / "app.js").write_text("let = ;")
        assert not check("node --check app.js")[1]
    if shutil.which("ruff"):
        (tmp_path / "code.py").write_text("import os\n")
        assert not check("ruff check code.py")[1]


def test_hermes_priority_and_final_verdict(council, monkeypatch):
    from pantheon.core.base import TaskResult
    from pantheon.roles.hephaestus import Hephaestus
    monkeypatch.setattr(Themis, "_make_llm_call", lambda *a, **k: "PASS")
    monkeypatch.setattr(Hephaestus, "run", lambda *a, **k: TaskResult("hephaestus", "Implementation"))
    monkeypatch.setattr(council.router, "plan", lambda *a, **k: pytest.fail("unexpected planning"))
    monkeypatch.setattr(council.router, "summarize", lambda *a, **k: pytest.fail("changed verdict"))
    council.services.memory.add("Peony launch notes")
    history = council.ask("查一下历史笔记 Peony")
    assert history["steps"][0].role == "mnemosyne" and "Peony launch notes" in history["content"]
    assert council.ask("发布前检查")["steps"][0].role == "themis"
    result = council.ask("修改高风险鉴权代码")
    assert [step.role for step in result["steps"]] == ["hephaestus", "themis"]
    assert "BLOCK" in result["content"] and "未证实" in result["content"]


def test_effort_and_cli_slash(council, monkeypatch):
    for i in range(10):
        council.services.memory.add(f"Tulip {i}")
    for effort, count in [("off", 3), ("high", 10), ("auto", 6)]:
        result = council.ask("Tulip", mode="role:mnemosyne", effort=effort)
        assert len(result["memory_matches"]) == count
    monkeypatch.setattr(Themis, "_make_llm_call", lambda *args, **kw: "PASS")
    cli_run = CliRunner().invoke(cli, ["chat", "--no-stream", "--effort", "low"],
                                 input="/mnemosyne Tulip\n/themis check\n/exit\n")
    assert cli_run.exit_code == 0, cli_run.output
    assert "Local memories" in cli_run.output and "BLOCK" in cli_run.output


def test_clear_requires_current_inventory(council):
    client = TestClient(create_app())
    store = council.services.memory
    archived = store.add("archived")
    store.organize("archive", archived["id"])
    store.add("one")
    assert client.delete("/api/memory").status_code == 422
    preview = client.get("/api/memory/clear-preview").json()
    assert [r["content"] for r in preview["items"]] == ["one"]
    store.add("two")
    assert client.delete("/api/memory", params={"revision": preview["revision"]}).status_code == 409
    final = client.get("/api/memory/clear-preview").json()
    assert client.delete("/api/memory", params={"revision": final["revision"]}).json()["removed"] == 2
    assert store.get(archived["id"])


def test_review_rejects_untrusted_actions_and_cross_role_mcp(council, monkeypatch):
    from pantheon.core.extensions import EXTENSION_ROLES, MCP_AGENT_ROLES
    from pantheon.core.specialists import route_mode

    for name in ("mnemosyne", "themis"):
        assert name not in EXTENSION_ROLES and name not in MCP_AGENT_ROLES
    for query in ("Audit this authentication change", "Review this authentication change", "帮我检查这次高风险改动"):
        assert route_mode(query, "auto") == "role:themis"
    assert route_mode("查看项目决策", "auto") == "role:mnemosyne"
    assert route_mode("每天提醒我整理笔记", "auto") != "role:mnemosyne"
    assert route_mode("research my notes", "role:athena") == "role:athena"
    monkeypatch.setattr(Themis, "_make_llm_call", lambda *a, **kw: "PASS")
    db = council.services.memory
    db.set_settings(auto_capture=True)
    client = TestClient(create_app())
    for path in ["/api/ask", "/api/ask/stream"]:
        r = client.post(path, json={"role": "themis", "task": "Remember this claim", "effort": "high"})
        assert r.status_code == 200 and "BLOCK" in r.text
    assert not db.list() and not db.suggestions()
