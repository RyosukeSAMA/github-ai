from __future__ import annotations

from pantheon.core.memory import MemoryStore, detect_memory_candidate
from pantheon.core.paths import DataPaths
from pantheon.core.services import WorkspaceServices


def test_memory_store_add_search_and_delete(tmp_path) -> None:
    store = MemoryStore(tmp_path / ".pantheon" / "memory.sqlite")

    item = store.add(
        "User prefers concise Chinese answers for Pantheon UI work.",
        kind="user_profile",
        source="manual",
        role="athena",
        tags=["ui"],
    )

    assert item["kind"] == "user_profile"
    assert item["source"] == "manual"
    assert item["role"] == "athena"
    assert store.stats()["count"] == 1

    matches = store.search("Chinese Pantheon UI", role="athena")
    assert [match["id"] for match in matches] == [item["id"]]

    context, context_items = store.context_block("Pantheon UI Chinese", role="athena")
    assert "Relevant long-term memories" in context
    assert context_items[0]["id"] == item["id"]

    assert store.delete(item["id"]) is True
    assert store.list() == []


def test_memory_store_settings_and_clear(tmp_path) -> None:
    store = MemoryStore(tmp_path / "memory.sqlite")

    assert store.settings() == {"enabled": True, "auto_capture": False}
    assert store.set_settings(enabled=False, auto_capture=True) == {
        "enabled": False,
        "auto_capture": True,
    }

    store.add("Keep this local project note.", kind="project")
    store.add("Keep this agent note.", kind="agent")

    assert store.search("project") == []
    assert store.clear() == 2
    assert store.stats()["count"] == 0


def test_detect_memory_candidate_direct_save_and_suggestion() -> None:
    direct = detect_memory_candidate("帮我记住，我喜欢中文回答")
    assert direct is not None
    assert direct["action"] == "save"
    assert direct["kind"] == "user_profile"
    assert direct["role"] == ""
    assert direct["content"] == "我喜欢中文回答"

    role_direct = detect_memory_candidate("Hephaestus 写代码时优先保持现有架构")
    assert role_direct is not None
    assert role_direct["action"] == "suggest"
    assert role_direct["kind"] == "agent"
    assert role_direct["role"] == "hephaestus"

    question = detect_memory_candidate("这个项目应该如何设计 memory 模块？")
    assert question is None


def test_memory_suggestion_lifecycle(tmp_path) -> None:
    store = MemoryStore(tmp_path / "memory.sqlite")

    suggestion = store.suggest(
        "当前项目叫 Pantheon，是神殿多 agent 协作系统。",
        kind="project",
        role="hermes",
        reason="stable project detail",
    )

    assert suggestion["status"] == "pending"
    assert suggestion["role"] == "hermes"
    assert store.stats()["pending_suggestions"] == 1

    item, saved = store.accept_suggestion(suggestion["id"])
    assert item["source"] == "suggested"
    assert item["role"] == "hermes"
    assert saved["status"] == "saved"
    assert store.suggestions() == []

    second = store.suggest("UI 风格偏简洁高级。", kind="project")
    assert store.ignore_suggestion(second["id"]) is True
    assert store.suggestions() == []


def test_memory_search_uses_global_and_role_scope(tmp_path) -> None:
    store = MemoryStore(tmp_path / "memory.sqlite")
    global_item = store.add("所有 agent 都应该优先中文回答。", kind="user_profile")
    hephaestus_item = store.add(
        "Hephaestus 写代码时优先保持现有架构。",
        kind="agent",
        role="hephaestus",
    )
    apollo_item = store.add("Apollo 文案要更有诗意。", kind="agent", role="apollo")

    hephaestus_matches = store.search("代码 agent 中文", role="hephaestus")
    hephaestus_ids = {item["id"] for item in hephaestus_matches}
    assert global_item["id"] in hephaestus_ids
    assert hephaestus_item["id"] in hephaestus_ids
    assert apollo_item["id"] not in hephaestus_ids


def test_explicit_remember_assigns_named_role_or_stays_global() -> None:
    athena = detect_memory_candidate("remember Athena should cite sources")
    apollo = detect_memory_candidate("remember Apollo writes the docs")
    chronos = detect_memory_candidate("remember Chronos sends the daily digest")
    global_note = detect_memory_candidate(
        "remember that the deploy script lives in scripts/ship.sh"
    )
    hephaestus = detect_memory_candidate(
        "remember Hephaestus should keep the existing architecture"
    )

    assert athena is not None
    assert athena["action"] == "save"
    assert athena["role"] == "athena"
    assert athena["kind"] == "agent"

    assert apollo is not None
    assert apollo["role"] == "apollo"

    assert chronos is not None
    assert chronos["role"] == "chronos"

    assert global_note is not None
    assert global_note["role"] == ""
    assert global_note["kind"] == "note"

    assert hephaestus is not None
    assert hephaestus["role"] == "hephaestus"


def test_auto_capture_scopes_single_role_results(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("PANTHEON_WORKSPACE", str(tmp_path))
    services = WorkspaceServices(DataPaths.for_workspace(tmp_path))

    assert services.memory.settings()["auto_capture"] is False
    services.capture_result("cite sources", {"content": "Athena cited two papers."}, "role:athena")
    assert services.memory.list() == []

    services.memory.set_settings(auto_capture=True)
    services.capture_result("cite sources", {"content": "Athena cited two papers."}, "role:athena")
    services.capture_result("write docs", {"content": "Apollo drafted the guide."}, "role:apollo")
    services.capture_result(
        "keep architecture",
        {"content": "Hephaestus preserved the current layout."},
        "role:hephaestus",
    )
    services.capture_result("route work", {"content": "Hermes split the task."}, "auto")
    services.capture_result("collaborate", {"content": "Several roles replied."}, "multi")
    services.capture_result("bare role", {"content": "Athena kept the citations."}, "athena")
    services.capture_result("schedule ping", {"content": "Chronos queued a reminder."}, "role:chronos")
    services.capture_result("draw icon", {"content": "Iris generated an image."}, "role:iris")

    items = {item["content"]: item["role"] for item in services.memory.list()}
    assert items["Task: cite sources Result: Athena cited two papers."] == "athena"
    assert items["Task: write docs Result: Apollo drafted the guide."] == "apollo"
    assert items["Task: keep architecture Result: Hephaestus preserved the current layout."] == (
        "hephaestus"
    )
    assert items["Task: route work Result: Hermes split the task."] == ""
    assert items["Task: collaborate Result: Several roles replied."] == ""
    assert items["Task: bare role Result: Athena kept the citations."] == "athena"
    assert "Task: schedule ping Result: Chronos queued a reminder." not in items
    assert "Task: draw icon Result: Iris generated an image." not in items


def test_memory_search_avoids_latin_substring_false_hits(tmp_path) -> None:
    store = MemoryStore(tmp_path / "memory.sqlite")
    concise = store.add("I prefer concise answers")
    pipeline = store.add("The deployment pipeline runs on GitHub Actions")
    chinese = store.add("用户喜欢简洁的回答")
    ci_note = store.add("CI must stay green before merge")

    ci_hits = {item["id"] for item in store.search("CI")}
    assert concise["id"] not in ci_hits
    assert ci_note["id"] in ci_hits

    brief_hits = {item["id"] for item in store.search("keep it brief")}
    assert pipeline["id"] not in brief_hits

    chinese_hits = {item["id"] for item in store.search("简洁的回答")}
    assert chinese["id"] in chinese_hits
    assert concise["id"] not in chinese_hits
    assert pipeline["id"] not in chinese_hits

    deploy_hits = {item["id"] for item in store.search("deploy")}
    assert pipeline["id"] in deploy_hits
    assert concise["id"] not in deploy_hits

    answer_hits = {item["id"] for item in store.search("answer")}
    assert concise["id"] in answer_hits
    assert pipeline["id"] not in answer_hits

    listed_ci = {item["id"] for item in store.list(query="CI")}
    assert concise["id"] not in listed_ci
    assert ci_note["id"] in listed_ci

    listed_deploy = {item["id"] for item in store.list(query="deploy")}
    assert pipeline["id"] in listed_deploy
    assert concise["id"] not in listed_deploy

    listed_chinese = {item["id"] for item in store.list(query="简洁的回答")}
    assert chinese["id"] in listed_chinese
    assert concise["id"] not in listed_chinese
