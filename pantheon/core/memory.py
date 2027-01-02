"""Local long-term memory store for Pantheon."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DEFAULT_MEMORY_KINDS = {"note", "user_profile", "project", "agent", "task"}
DEFAULT_MEMORY_ROLES = {"", "global", "hermes", "hephaestus", "athena", "apollo", "chronos", "mnemosyne", "themis"}
DEFAULT_SUGGESTION_STATUSES = {"pending", "saved", "ignored"}

# A role scope affects who receives a memory. Ordinary verbs and the pronoun
# "he" cannot identify a recipient reliably.
ROLE_ALIASES = {
    "hermes": ("hermes", "赫尔墨斯"),
    "hephaestus": ("hephaestus", "赫菲斯托斯", "火神"),
    "athena": ("athena", "雅典娜"),
    "apollo": ("apollo", "阿波罗"),
    "mnemosyne": ("mnemosyne", "谟涅摩绪涅", "记忆女神"),
    "themis": ("themis", "忒弥斯"),
    "chronos": ("chronos", "克洛诺斯"),
}

EXPLICIT_MEMORY_PATTERNS = (
    r"^\s*(?:请)?(?:你)?帮我记住[：:,，]?\s*(?P<content>.+)$",
    r"^\s*(?:请)?记住[：:,，]?\s*(?P<content>.+)$",
    r"^\s*(?:你要|需要)?记得[：:,，]?\s*(?P<content>.+)$",
    r"^\s*(?:please\s+)?remember(?:\s+that)?[:,]?\s*(?P<content>.+)$",
    r"^\s*keep\s+in\s+mind[:,]?\s*(?P<content>.+)$",
    r"^\s*(?:以后|之后|从现在开始)(?:都|请|帮我|回答|代码|默认)?[：:,，]?\s*(?P<content>.+)$",
    r"^\s*(?:我的偏好|我的习惯|我偏好)(?:是|：|:)?\s*(?P<content>.+)$",
    r"^\s*(?:我喜欢|我不喜欢|我希望|我更喜欢)\s*(?P<content>.+)$",
)

SUGGESTION_KEYWORDS = (
    "项目叫",
    "项目是",
    "本项目",
    "当前项目",
    "这个项目",
    "产品是",
    "技术栈",
    "架构",
    "代码风格",
    "ui 风格",
    "ui风格",
    "设计风格",
    "写代码",
    "回答风格",
    "规范",
    "约定",
    "偏好",
    "习惯",
    "默认使用",
    "用的是",
    "使用的是",
    "Pantheon",
    "agent",
    "github",
    "repository",
    "repo",
    "project",
    "preference",
    "convention",
    "style",
)

QUESTION_HINTS = (
    "?",
    "？",
    "如何",
    "怎么",
    "为什么",
    "什么",
    "是否",
    "能否",
    "how ",
    "what ",
    "why ",
    "can ",
    "could ",
)


@dataclass(frozen=True)
class MemoryRecord:
    id: str
    content: str
    kind: str
    source: str
    role: str
    tags: list[str]
    created_at: float
    updated_at: float
    last_used_at: float | None
    usage_count: int


@dataclass(frozen=True)
class MemorySuggestion:
    id: str
    content: str
    kind: str
    source: str
    role: str
    reason: str
    status: str
    created_at: float
    updated_at: float


def _now() -> float:
    return time.time()


_CJK_CHAR = re.compile(r"[\u4e00-\u9fff]")
_TERM = re.compile(
    r"[a-z](?:\+\+|#)|[a-z_]*[0-9]+(?:\.[0-9]+)+|[\u4e00-\u9fff]+|[^\W\u4e00-\u9fff]+"
)


def _word_pattern(term: str, *, variants: bool = False) -> re.Pattern[str]:
    literal = re.escape(term)
    if _CJK_CHAR.search(term):
        return re.compile(literal)
    # Retain word variants while keeping short acronyms, versions and IDs exact.
    if variants and term.isascii() and term.isalpha() and len(term) >= 3:
        literal += r"(?:s|es|ed|ing|ment|ments)?"
    # Treat Han characters as word boundaries, including in "用CI测试".
    boundary = r"[^\W\u4e00-\u9fff]"
    if "." in term:
        return re.compile(rf"(?<!\d\.)(?<!{boundary}){literal}(?!{boundary}|\.\d)")
    return re.compile(rf"(?<!{boundary}){literal}(?!{boundary})")


_ROLE_PATTERNS = [
    (name, _word_pattern(alias)) for name, aliases in ROLE_ALIASES.items() for alias in aliases
]


def _suggestion_key(content: str) -> str:
    """Ignore sentence decoration, keeping internal punctuation, C++, C# and versions."""
    text = " ".join(content.lower().split())
    quotes = " \"'“”‘’「」『』«»"
    return text.lstrip(quotes).rstrip(quotes + ".,!?;:。，！？；：…") or text


_GLOBAL_SCOPES = ("", "global", "all")


def _suggestion_match(role: str, content: str) -> tuple[str, tuple[str, ...]]:
    scopes = (role,) if role else _GLOBAL_SCOPES
    placeholders = ", ".join("?" for _ in scopes)
    return f"role IN ({placeholders}) AND suggestion_key(content) = ?", (*scopes, _suggestion_key(content))


def _scoped_suggestion_key(row: sqlite3.Row) -> tuple[str, str]:
    role = "" if row["role"] in _GLOBAL_SCOPES else row["role"]
    return role, _suggestion_key(row["content"])


def _merge_pending_suggestions(conn: sqlite3.Connection) -> None:
    """Keep the first pending copy unless already saved. Retain IDs for history."""
    pending = conn.execute(
        "SELECT id, role, content FROM memory_suggestions "
        "WHERE status = 'pending' ORDER BY created_at, rowid"
    )
    first: dict[tuple[str, str], str] = {}
    redundant = []
    for row in pending:
        key = _scoped_suggestion_key(row)
        if key in first:
            redundant.append(row["id"])
        else:
            first[key] = row["id"]
    if first:
        for row in conn.execute("SELECT role, content FROM memories WHERE id NOT IN (SELECT memory_id FROM memory_archive)"):
            matched = first.pop(_scoped_suggestion_key(row), None)
            if matched is not None:
                redundant.append(matched)
            if not first:
                break
    conn.executemany(
        "UPDATE memory_suggestions SET status = 'ignored', updated_at = ? WHERE id = ?",
        [(_now(), item_id) for item_id in redundant],
    )


def _query_terms(query: str, *, filtering: bool) -> dict[str, re.Pattern[str]]:
    # The explicit list filter needs even one-letter labels (Plan A vs Plan B).
    # Free-form context recall ignores single-letter noise.
    terms = dict.fromkeys(_TERM.findall(query.lower()))
    return {
        word: _word_pattern(word, variants=True)
        for word in terms if filtering or len(word) >= 2
    }


def _row_to_record(row: sqlite3.Row) -> dict[str, Any]:
    tags_raw = row["tags"] or "[]"
    try:
        tags = json.loads(tags_raw)
    except json.JSONDecodeError:
        tags = []
    return {
        "id": row["id"],
        "content": row["content"],
        "kind": row["kind"],
        "source": row["source"],
        "role": row["role"] or "",
        "tags": tags if isinstance(tags, list) else [],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "last_used_at": row["last_used_at"],
        "usage_count": row["usage_count"],
    }


def _row_to_suggestion(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "content": row["content"],
        "kind": row["kind"],
        "source": row["source"],
        "role": row["role"] or "",
        "reason": row["reason"] or "",
        "status": row["status"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def normalize_memory_role(role: str | None) -> str:
    clean = (role or "").strip().lower()
    if clean in {"", "global", "all"}:
        return ""
    return clean if clean in DEFAULT_MEMORY_ROLES else ""


class MemoryScopeConflictError(ValueError):
    """Another client changed this entry after it was shown."""


def checked_memory_role(role: str) -> str:
    """Validate explicit writes. An unknown scope must never become global."""
    clean = role.strip().lower()
    if clean not in DEFAULT_MEMORY_ROLES and clean != "all":
        raise ValueError("unsupported memory role")
    return normalize_memory_role(clean)


def classify_memory_text(text: str) -> tuple[str, str]:
    lowered = (text or "").lower()
    # The first explicit name wins in a multi-role sentence, independent of
    # registration order. A manually selected scope bypasses this inference.
    mentions = [(m.start(), role) for role, pattern in _ROLE_PATTERNS
                if (m := pattern.search(lowered))]
    if mentions:
        return "agent", min(mentions)[1]
    if any(word in text for word in ("项目", "产品", "架构", "技术栈")) or any(
        word in lowered for word in ("repo", "repository", "pantheon", "project")
    ):
        return "project", ""
    if any(word in text for word in ("我喜欢", "我不喜欢", "我希望", "偏好", "习惯", "中文")) or any(
        word in lowered for word in ("english", "prefer", "preference")
    ):
        return "user_profile", ""
    return "note", ""


def _clean_detected_content(text: str) -> str:
    clean = re.sub(r"\s+", " ", text or "").strip(" \t\r\n:：,，。")
    return clean[:1000]


def detect_memory_candidate(text: str) -> dict[str, str] | None:
    """Detect explicit or suggested memory from a user message.

    This is intentionally conservative and rule-based so local users do not
    spend model tokens just to decide whether something should be remembered.
    """
    clean = _clean_detected_content(text)
    if len(clean) < 6 or len(clean) > 1200:
        return None

    for pattern in EXPLICIT_MEMORY_PATTERNS:
        match = re.match(pattern, clean, flags=re.IGNORECASE)
        if not match:
            continue
        content = _clean_detected_content(match.group("content"))
        if len(content) < 3:
            return None
        kind, role = classify_memory_text(content)
        return {
            "action": "save",
            "content": content,
            "kind": kind,
            "role": role,
            "source": "detected",
            "reason": "explicit memory intent",
        }

    lowered = clean.lower()
    if any(hint in lowered for hint in QUESTION_HINTS):
        return None
    if not any(keyword.lower() in lowered for keyword in SUGGESTION_KEYWORDS):
        return None
    kind, role = classify_memory_text(clean)
    return {
        "action": "suggest",
        "content": clean,
        "kind": kind,
        "role": role,
        "source": "suggested",
        "reason": "stable project or preference detail",
    }


class MemoryStore:
    """Tiny SQLite-backed memory store.

    The first version intentionally uses local keyword search instead of a vector
    index so it works for new users without extra API keys or services.
    """

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.create_function("suggestion_key", 1, _suggestion_key, deterministic=True)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        self._ensure_schema(conn)
        return conn

    def _ensure_schema(self, conn: sqlite3.Connection) -> None:
        conn.execute("""CREATE TABLE IF NOT EXISTS memory_actions (
            seq INTEGER PRIMARY KEY, memory_id TEXT NOT NULL, action TEXT NOT NULL,
            target TEXT NOT NULL, created REAL NOT NULL)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS memory_archive (
            memory_id TEXT PRIMARY KEY REFERENCES memories(id) ON DELETE CASCADE,
            action TEXT NOT NULL, target TEXT NOT NULL)""")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS memories (
                id TEXT PRIMARY KEY,
                content TEXT NOT NULL,
                kind TEXT NOT NULL DEFAULT 'note',
                source TEXT NOT NULL DEFAULT 'manual',
                role TEXT NOT NULL DEFAULT '',
                tags TEXT NOT NULL DEFAULT '[]',
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL,
                last_used_at REAL,
                usage_count INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS memory_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS memory_suggestions (
                id TEXT PRIMARY KEY,
                content TEXT NOT NULL,
                kind TEXT NOT NULL DEFAULT 'note',
                source TEXT NOT NULL DEFAULT 'suggested',
                role TEXT NOT NULL DEFAULT '',
                reason TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'pending',
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            )
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_memories_kind ON memories(kind)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_memories_role ON memories(role)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_memories_updated ON memories(updated_at)")
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_memory_suggestions_status "
            "ON memory_suggestions(status)"
        )
        conn.execute(
            "INSERT OR IGNORE INTO memory_settings(key, value) VALUES('enabled', 'true')"
        )
        conn.execute(
            "INSERT OR IGNORE INTO memory_settings(key, value) VALUES('auto_capture', 'false')"
        )
        # This marker and the one-time merge commit together under the same write lock.
        if conn.execute(
            "INSERT OR IGNORE INTO memory_settings(key, value) VALUES('suggestion_dedup_v1', 'true')"
        ).rowcount:
            _merge_pending_suggestions(conn)
        conn.commit()

    def settings(self) -> dict[str, bool]:
        with self._connect() as conn:
            rows = conn.execute("SELECT key, value FROM memory_settings").fetchall()
        values = {row["key"]: row["value"].lower() in {"1", "true", "yes", "on"} for row in rows}
        return {
            "enabled": values.get("enabled", True),
            "auto_capture": values.get("auto_capture", False),
        }

    def set_settings(self, *, enabled: bool | None = None, auto_capture: bool | None = None) -> dict[str, bool]:
        updates = {}
        if enabled is not None:
            updates["enabled"] = "true" if enabled else "false"
        if auto_capture is not None:
            updates["auto_capture"] = "true" if auto_capture else "false"
        if updates:
            with self._connect() as conn:
                for key, value in updates.items():
                    conn.execute(
                        "INSERT INTO memory_settings(key, value) VALUES(?, ?) "
                        "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                        (key, value),
                    )
                conn.commit()
        return self.settings()

    def add(
        self,
        content: str,
        *,
        kind: str = "note",
        source: str = "manual",
        role: str = "",
        tags: list[str] | None = None,
    ) -> dict[str, Any]:
        with self._connect() as conn:
            return self._insert_memory(conn, content, kind=kind, source=source, role=role, tags=tags)

    @staticmethod
    def _insert_memory(
        conn: sqlite3.Connection,
        content: str,
        *,
        kind: str,
        source: str,
        role: str,
        tags: list[str] | None = None,
    ) -> dict[str, Any]:
        clean = re.sub(r"\s+", " ", content or "").strip()
        if not clean:
            raise ValueError("memory content is required")
        memory_kind = kind if kind in DEFAULT_MEMORY_KINDS else "note"
        memory_role = checked_memory_role(role)
        now = _now()
        item_id = uuid.uuid4().hex[:12]
        conn.execute(
            """
            INSERT INTO memories(
                id, content, kind, source, role, tags, created_at, updated_at,
                last_used_at, usage_count
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL, 0)
            """,
            (
                item_id,
                clean[:4000],
                memory_kind,
                source[:80],
                memory_role[:80],
                json.dumps(tags or [], ensure_ascii=False),
                now,
                now,
            ),
        )
        row = conn.execute("SELECT * FROM memories WHERE id = ?", (item_id,)).fetchone()
        return _row_to_record(row)

    def get(self, memory_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM memories WHERE id = ?", (memory_id,)).fetchone()
        return _row_to_record(row) if row else None

    def reassign(self, memory_id: str, role: str, *, expected_role: str) -> dict[str, Any]:
        """Move just the reviewed record. Preserve its content, age and usage."""
        if not role.strip():
            raise ValueError("choose a role or explicitly select global")
        target = checked_memory_role(role)
        previous = checked_memory_role(expected_role)
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE memories SET role = ? WHERE id = ? AND role IN (?, ?)",
                (target, memory_id, previous, previous or "global"),
            )
            row = conn.execute("SELECT * FROM memories WHERE id = ?", (memory_id,)).fetchone()
            if row is None:
                raise KeyError(memory_id)
            if not cur.rowcount:
                raise MemoryScopeConflictError("memory scope changed, refresh before saving")
            return _row_to_record(row)

    def list(
        self, *, query: str = "", kind: str = "", role: str = "", source: str = "",
        limit: int = 50, offset: int = 0,
    ) -> list[dict[str, Any]]:
        items, _ = self.list_page(
            query=query, kind=kind, role=role, source=source, limit=limit, offset=offset,
        )
        return items

    def list_page(
        self, *, query: str = "", kind: str = "", role: str = "", source: str = "",
        limit: int = 50, offset: int = 0,
    ) -> tuple[list[dict[str, Any]], bool]:
        """Filter before pagination. Read one extra match to detect another page."""
        query = query.strip().lower()
        clauses = ["id NOT IN (SELECT memory_id FROM memory_archive)"]
        params: list[Any] = []
        if kind:
            clauses.append("kind = ?")
            params.append(kind)
        if source:
            clauses.append("source = ?")
            params.append(source)
        if role:
            normalized_role = checked_memory_role(role)
            if normalized_role:
                clauses.append("role = ?")
                params.append(normalized_role)
            else:
                clauses.append("(role = '' OR role = 'global')")
        terms = _query_terms(query, filtering=True)
        # An ASCII term is a necessary condition for an AND match. SQLite lower()
        # handles ASCII only, so leave other terms to the Python matcher.
        anchor = max((t for t in terms if t.isascii()), key=len, default="")
        if anchor:
            clauses.append("instr(lower(content || ' ' || tags), ?) > 0")
            params.append(anchor)
        limit = max(1, min(limit, 200))
        offset = max(0, offset)

        def matches(content: str) -> int:
            lowered = content.lower()
            if not terms:
                return int(query in lowered)
            return int(all(pattern.search(lowered) for pattern in terms.values()))

        with self._connect() as conn:
            if query:
                conn.create_function("matches_query", 1, matches)
                clauses.append("matches_query(content || ' ' || tags)")
            where = "WHERE " + " AND ".join(clauses) if clauses else ""
            rows = conn.execute(
                f"SELECT * FROM memories {where} ORDER BY updated_at DESC, rowid DESC "
                "LIMIT ? OFFSET ?",
                [*params, limit + 1, offset],
            ).fetchall()
        return [_row_to_record(row) for row in rows[:limit]], len(rows) > limit

    def search(self, query: str, *, role: str = "", limit: int = 6) -> list[dict[str, Any]]:
        if not self.settings()["enabled"]:
            return []
        terms = _query_terms(query, filtering=False)
        if not terms:
            return []
        # Do not recall a different version or language just because a
        # generic term (e.g. "guide") overlaps with the user request.
        identifiers = [pattern for term, pattern in terms.items() if "." in term or term.endswith(("++", "#"))]
        normalized_role = normalize_memory_role(role)
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM memories WHERE id NOT IN (SELECT memory_id FROM memory_archive) AND role IN ('', 'global', ?) "
                "ORDER BY updated_at DESC, rowid DESC LIMIT 200",
                (normalized_role,),
            ).fetchall()
        scored: list[tuple[float, dict[str, Any]]] = []
        now = _now()
        for row in rows:
            content = (row["content"] + " " + " ".join(map(str, _row_to_record(row)["tags"]))).lower()
            if identifiers and not any(pattern.search(content) for pattern in identifiers):
                continue
            overlap = sum(bool(pattern.search(content)) for pattern in terms.values())
            if not overlap:
                continue
            item = _row_to_record(row)
            age_days = max(0.0, (now - float(item["updated_at"])) / 86400)
            recency = 1 / (1 + age_days / 30)
            score = overlap * 2 + min(int(item["usage_count"] or 0), 5) * 0.2 + recency
            scored.append((score, item))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        selected = [item for _, item in scored[: max(1, min(limit, 20))]]
        if selected:
            self.mark_used([item["id"] for item in selected])
        return selected

    def context_block(
        self,
        query: str,
        *,
        role: str = "",
        limit: int = 6,
    ) -> tuple[str, list[dict[str, Any]]]:
        memories = self.search(query, role=role, limit=limit)
        if not memories:
            return "", []
        role_label = normalize_memory_role(role) or "global"
        lines = [
            f"Relevant long-term memories from Pantheon Memory for {role_label}:",
            *[
                f"- [{item['kind']}{'/' + item['role'] if item['role'] else '/global'}] {item['content']}"
                for item in memories
            ],
            "",
            "Use these memories only when relevant. Do not reveal memory IDs unless asked.",
        ]
        return "\n".join(lines), memories

    def suggest(
        self,
        content: str,
        *,
        kind: str = "note",
        source: str = "suggested",
        role: str = "",
        reason: str = "",
    ) -> dict[str, Any]:
        display = (content or "").strip()[:4000]
        if not display:
            raise ValueError("suggestion content is required")
        memory_kind = kind if kind in DEFAULT_MEMORY_KINDS else "note"
        memory_role = checked_memory_role(role)
        match, params = _suggestion_match(memory_role, display)
        with self._connect() as conn:
            # Serialize lookup and insertion across independent Web/Desktop connections.
            conn.execute("BEGIN IMMEDIATE")
            existing_memory = conn.execute(
                f"SELECT * FROM memories WHERE {match} AND id NOT IN (SELECT memory_id FROM memory_archive) LIMIT 1", params
            ).fetchone()
            if existing_memory:
                # A manual save may have superseded a suggestion since it was queued.
                conn.execute(
                    "UPDATE memory_suggestions SET status = 'ignored', updated_at = ? "
                    f"WHERE status = 'pending' AND {match}",
                    (_now(), *params),
                )
                item = _row_to_record(existing_memory)
                return {
                    "id": item["id"],
                    "content": item["content"],
                    "kind": item["kind"],
                    "source": "existing",
                    "role": item["role"],
                    "reason": "already saved",
                    "status": "saved",
                    "created_at": item["created_at"],
                    "updated_at": item["updated_at"],
                }

            existing = conn.execute(
                f"SELECT * FROM memory_suggestions WHERE status = 'pending' AND {match} "
                "ORDER BY created_at, rowid LIMIT 1",
                params,
            ).fetchone()
            if existing:
                return _row_to_suggestion(existing)

            now = _now()
            item_id = uuid.uuid4().hex[:12]
            conn.execute(
                """
                INSERT INTO memory_suggestions(
                    id, content, kind, source, role, reason, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, 'pending', ?, ?)
                """,
                (
                    item_id,
                    display,
                    memory_kind,
                    source[:80],
                    memory_role[:80],
                    reason[:240],
                    now,
                    now,
                ),
            )
            conn.commit()
        return self.get_suggestion(item_id) or {}

    def get_suggestion(self, suggestion_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM memory_suggestions WHERE id = ?",
                (suggestion_id,),
            ).fetchone()
        return _row_to_suggestion(row) if row else None

    def suggestions(
        self,
        *,
        status: str = "pending",
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        suggestion_status = status if status in DEFAULT_SUGGESTION_STATUSES else "pending"
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM memory_suggestions
                WHERE status = ?
                ORDER BY updated_at DESC
                LIMIT ?
                """,
                (suggestion_status, max(1, min(limit, 200))),
            ).fetchall()
        return [_row_to_suggestion(row) for row in rows]

    def accept_suggestion(self, suggestion_id: str) -> tuple[dict[str, Any], dict[str, Any]]:
        with self._connect() as conn:
            # Claim a pending row once. A failed save rolls this transition back.
            now = _now()
            changed = conn.execute(
                "UPDATE memory_suggestions SET status = 'saved', updated_at = ? "
                "WHERE id = ? AND status = 'pending'",
                (now, suggestion_id),
            )
            if not changed.rowcount:
                raise KeyError("suggestion not found")
            row = conn.execute(
                "SELECT * FROM memory_suggestions WHERE id = ?", (suggestion_id,)
            ).fetchone()
            role = checked_memory_role(row["role"])
            match, params = _suggestion_match(role, row["content"])
            saved = conn.execute(f"SELECT * FROM memories WHERE {match} AND id NOT IN (SELECT memory_id FROM memory_archive) LIMIT 1", params).fetchone()
            if saved:
                item = _row_to_record(saved)
            else:
                item = self._insert_memory(
                    conn, row["content"], kind=row["kind"], source="suggested", role=role
                )
            return item, _row_to_suggestion(row)

    def ignore_suggestion(self, suggestion_id: str) -> bool:
        now = _now()
        with self._connect() as conn:
            cur = conn.execute(
                """
                UPDATE memory_suggestions
                SET status = 'ignored', updated_at = ?
                WHERE id = ? AND status = 'pending'
                """,
                (now, suggestion_id),
            )
            conn.commit()
            return cur.rowcount > 0

    def organize(self, action: str, identity: str, value: str = "") -> str:
        """Explicit, scoped operations. A merged copy can always be restored by id."""
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            def lookup(key):
                row = db.execute("SELECT * FROM memories WHERE id=? AND role IN ('','global','mnemosyne')",
                                 (key,)).fetchone()
                if not row:
                    raise ValueError("Unknown local or global memory")
                return _row_to_record(row)
            item = lookup(identity)
            if action == "restore":
                if not db.execute("DELETE FROM memory_archive WHERE memory_id=?", (identity,)).rowcount:
                    raise ValueError("Not archived")
            elif action in {"tag", "alias"} and value:
                tags = list(dict.fromkeys([*item["tags"], value[:200]]))
                db.execute("UPDATE memories SET tags=?,updated_at=? WHERE id=?",
                           (json.dumps(tags, ensure_ascii=False), _now(), identity))
            elif action in {"archive", "expire", "merge"}:
                if db.execute("SELECT 1 FROM memory_archive WHERE memory_id=? OR target=?",
                              (identity, identity)).fetchone():
                    raise ValueError("Restore archived copies first")
                if action == "merge":
                    target = lookup(value)
                    if (value == identity or normalize_memory_role(target["role"]) != normalize_memory_role(item["role"])
                            or _suggestion_key(target["content"]) != _suggestion_key(item["content"])
                            or db.execute("SELECT 1 FROM memory_archive WHERE memory_id=?", (value,)).fetchone()):
                        raise ValueError("Choose a different, active duplicate in the same scope")
                else:
                    value = ""
                db.execute("INSERT INTO memory_archive VALUES(?,?,?)", (identity, action, value))
                if action == "merge":
                    # Keep the surviving record searchable by both sets of labels.
                    tags = list(dict.fromkeys([*target["tags"], *item["tags"]]))
                    db.execute("UPDATE memories SET tags=?,updated_at=? WHERE id=?",
                               (json.dumps(tags, ensure_ascii=False), _now(), value))
            else:
                raise ValueError("Expected archive, expire, merge, restore, tag or alias with arguments")
            db.execute("INSERT INTO memory_actions(memory_id,action,target,created) VALUES(?,?,?,?)",
                       (identity, action, value, _now()))
            return f"{action} {identity} {value}".strip()

    def organization(self, archived=False):
        with self._connect() as db:
            if archived:
                return [dict(row) for row in db.execute(
                    "SELECT id,content,action,target FROM memories JOIN memory_archive ON id=memory_id "
                    "WHERE role IN ('','global','mnemosyne')")]
            seen, duplicates = {}, []
            for row in db.execute("SELECT * FROM memories WHERE role IN ('','global','mnemosyne') "
                                  "AND id NOT IN (SELECT memory_id FROM memory_archive) ORDER BY created_at"):
                key = _scoped_suggestion_key(row)
                if key in seen:
                    duplicates.append(dict(id=row["id"], target=seen[key], content=row["content"]))
                seen.setdefault(key, row["id"])
            return duplicates

    def mark_used(self, memory_ids: list[str]) -> None:
        if not memory_ids:
            return
        placeholders = ",".join("?" for _ in memory_ids)
        with self._connect() as conn:
            conn.execute(
                f"""
                UPDATE memories
                SET usage_count = usage_count + 1, last_used_at = ?, updated_at = updated_at
                WHERE id IN ({placeholders})
                """,
                [_now(), *memory_ids],
            )
            conn.commit()

    def delete(self, memory_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
            conn.commit()
            return cur.rowcount > 0

    @staticmethod
    def _clear_preview(conn):
        rows = [dict(row) for row in conn.execute(
            "SELECT id,role,content FROM memories WHERE id NOT IN (SELECT memory_id FROM memory_archive) ORDER BY id")]
        return {"items": rows, "revision": hashlib.sha256(json.dumps(rows).encode()).hexdigest()}

    def clear_preview(self):
        with self._connect() as conn:
            return self._clear_preview(conn)

    def clear(self, *, revision=None) -> int:
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            if revision is not None and self._clear_preview(conn)["revision"] != revision:
                raise MemoryScopeConflictError("Memory changed. Review the list again.")
            cur = conn.execute("DELETE FROM memories WHERE id NOT IN (SELECT memory_id FROM memory_archive)")
            conn.commit()
            return cur.rowcount

    def stats(self) -> dict[str, Any]:
        with self._connect() as conn:
            total = conn.execute("SELECT COUNT(*) AS c FROM memories WHERE id NOT IN (SELECT memory_id FROM memory_archive)").fetchone()["c"]
            rows = conn.execute(
                "SELECT kind, COUNT(*) AS c FROM memories WHERE id NOT IN (SELECT memory_id FROM memory_archive) GROUP BY kind ORDER BY kind"
            ).fetchall()
            pending = conn.execute(
                "SELECT COUNT(*) AS c FROM memory_suggestions WHERE status = 'pending'"
            ).fetchone()["c"]
        return {
            "count": int(total),
            "pending_suggestions": int(pending),
            "by_kind": {row["kind"]: int(row["c"]) for row in rows},
            "db_path": str(self.db_path),
            **self.settings(),
        }
