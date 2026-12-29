import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest

from pantheon.core.memory import MemoryStore


def test_pending_preserves_first_text_and_metadata(tmp_path):
    store = MemoryStore(tmp_path / "memory.sqlite")
    first = store.suggest("Release   broke!", kind="project", reason="initial")
    assert first["content"] == "Release   broke!"
    for variant in ("Release broke", "release broke", " Release\nbroke! ", "“RELEASE broke。”"):
        assert store.suggest(variant, role="global") == first
    assert store.suggest("release broke", role="all") == first
    athena = store.suggest("Release broke", role="athena")
    assert store.suggest("release broke!", role="Athena") == athena
    assert store.suggest("release broke", role="apollo")["id"] not in {first["id"], athena["id"]}
    assert len(store.suggestions()) == 3


def test_saved_match_wins_in_same_scope_only(tmp_path):
    store = MemoryStore(tmp_path / "memory.sqlite")
    saved = store.add("Release broke!", role="global", tags=["keep"])
    result = store.suggest("release  BROKE")
    assert result["status"] == "saved" and result["id"] == saved["id"]
    assert store.suggestions() == []
    pending = store.suggest("release broke", role="hermes")
    manual = store.add("Release broke.", role="hermes")
    assert store.suggest("RELEASE broke!", role="hermes")["id"] == manual["id"]
    assert store.suggestions() == []
    with pytest.raises(KeyError):
        store.accept_suggestion(pending["id"])
    assert store.get(saved["id"]) == saved
    assert store.stats()["count"] == 2


def test_meaningful_symbols_versions_and_repetitions_are_distinct(tmp_path):
    store = MemoryStore(tmp_path / "memory.sqlite")
    variants = ("C", "C#", "C++", "3.11", "3.12", "A", "A A", "A+B", "A B", "!", "?")
    assert len({store.suggest(text)["id"] for text in variants}) == len(variants)
    first = store.suggest("版本更新。")
    assert store.suggest("版本更新！") == first
    assert store.ignore_suggestion(first["id"])
    assert store.suggest("版本更新")["id"] != first["id"]


def test_legacy_pending_merge_preserves_history_and_saved_rows(tmp_path):
    db = tmp_path / "memory.sqlite"
    store = MemoryStore(db)
    saved = store.add("Already saved!", tags=["original"])
    with sqlite3.connect(db) as conn:
        conn.execute("DELETE FROM memory_settings WHERE key = 'suggestion_dedup_v1'")
        conn.execute("UPDATE memories SET role = 'global' WHERE id = ?", (saved["id"],))
        before = conn.execute("SELECT * FROM memories").fetchall()
        conn.executemany(
            "INSERT INTO memory_suggestions(id, content, role, status, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, 10)",
            [
                ("later", "release broke", "", "pending", 2),
                ("first", "Release broke!", "global", "pending", 1),
                ("other", "Release broke!", "athena", "pending", 3),
                ("manual", "already  saved", "", "pending", 4),
                ("history", "release broke.", "", "saved", 0),
            ],
        )
    upgraded = MemoryStore(db)
    assert upgraded.stats()["pending_suggestions"] == 2
    assert {s["id"] for s in upgraded.suggestions()} == {"first", "other"}
    assert upgraded.suggest("Release  broke.")["id"] == "first"
    assert upgraded.suggest("ALREADY SAVED")["id"] == saved["id"]
    assert {s["id"] for s in upgraded.suggestions(status="ignored")} == {"later", "manual"}
    assert upgraded.get_suggestion("history")["status"] == "saved"
    assert MemoryStore(db).suggestions() == upgraded.suggestions()
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT * FROM memories").fetchall() == before


def test_concurrent_suggestions_share_a_single_pending_id(tmp_path):
    db = tmp_path / "memory.sqlite"
    MemoryStore(db).settings()
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = pool.map(lambda text: MemoryStore(db).suggest(text), ["Release broke", "RELEASE broke!"] * 4)
        assert len({result["id"] for result in results}) == 1
    assert len(MemoryStore(db).suggestions()) == 1


def test_accept_after_manual_save_reuses_original_and_cannot_replay(tmp_path):
    store = MemoryStore(tmp_path / "memory.sqlite")
    pending = store.suggest("release broke!", role="athena")
    store.add("Release broke")
    manual = store.add("Release broke", role="athena", tags=["keep"])
    item, accepted = store.accept_suggestion(pending["id"])
    assert item == manual
    assert accepted["status"] == "saved"
    with pytest.raises(KeyError):
        store.accept_suggestion(pending["id"])
    assert store.stats()["count"] == 2


def test_failed_accept_rolls_back(tmp_path):
    store = MemoryStore(tmp_path / "memory.sqlite")
    pending = store.suggest("Release broke")
    with sqlite3.connect(store.db_path) as conn:
        conn.execute(
            "CREATE TRIGGER block_save BEFORE INSERT ON memories "
            "BEGIN SELECT RAISE(ABORT, 'blocked'); END"
        )
    with pytest.raises(sqlite3.IntegrityError):
        store.accept_suggestion(pending["id"])
    assert store.suggestions() == [pending]
