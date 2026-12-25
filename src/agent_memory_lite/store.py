"""SQLite-backed long-term memory for AI agents.

Zero dependencies: Python standard library only (sqlite3, json, math).
One file on disk, or ``:memory:`` for tests and short-lived agents.
"""

from __future__ import annotations

import json
import math
import sqlite3
import time
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from .text import normalize, tokenize

_SCHEMA = """
CREATE TABLE IF NOT EXISTS memories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    text TEXT NOT NULL,
    normalized TEXT NOT NULL,
    tags TEXT NOT NULL DEFAULT '[]',
    importance REAL NOT NULL DEFAULT 0.5,
    metadata TEXT NOT NULL DEFAULT '{}',
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_memories_created ON memories(created_at);
"""


@dataclass
class Memory:
    id: int
    text: str
    tags: list[str] = field(default_factory=list)
    importance: float = 0.5
    metadata: dict = field(default_factory=dict)
    created_at: float = 0.0
    updated_at: float = 0.0
    score: float = 0.0  # only meaningful on search() results

    @property
    def created_iso(self) -> str:
        return datetime.fromtimestamp(self.created_at, tz=timezone.utc).isoformat()


def _row_to_memory(row: sqlite3.Row) -> Memory:
    return Memory(
        id=row["id"],
        text=row["text"],
        tags=json.loads(row["tags"]),
        importance=row["importance"],
        metadata=json.loads(row["metadata"]),
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


class MemoryStore:
    """A small, local-first memory store.

    >>> store = MemoryStore(":memory:")
    >>> mid = store.add("User prefers tea over coffee", tags=["preference"])
    >>> store.search("tea")[0].id == mid
    True
    """

    def __init__(self, path: str = "agent-memory.db") -> None:
        self.path = path
        self._conn = sqlite3.connect(path)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(_SCHEMA)
        self._conn.commit()

    # -- lifecycle -----------------------------------------------------
    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> "MemoryStore":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    # -- CRUD ----------------------------------------------------------
    def add(
        self,
        text: str,
        tags: list[str] | None = None,
        importance: float = 0.5,
        metadata: dict | None = None,
    ) -> int:
        if not isinstance(text, str) or not text.strip():
            raise ValueError("text must be a non-empty string")
        if not 0.0 <= importance <= 1.0:
            raise ValueError("importance must be between 0.0 and 1.0")
        clean_tags = sorted({normalize(t).strip() for t in (tags or []) if t.strip()})
        now = time.time()
        cur = self._conn.execute(
            "INSERT INTO memories (text, normalized, tags, importance,"
            " metadata, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                text,
                normalize(text),
                json.dumps(clean_tags, ensure_ascii=False),
                float(importance),
                json.dumps(metadata or {}, ensure_ascii=False),
                now,
                now,
            ),
        )
        self._conn.commit()
        return int(cur.lastrowid)

    def get(self, memory_id: int) -> Memory | None:
        row = self._conn.execute(
            "SELECT * FROM memories WHERE id = ?", (memory_id,)
        ).fetchone()
        return _row_to_memory(row) if row else None

    def delete(self, memory_id: int) -> bool:
        cur = self._conn.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
        self._conn.commit()
        return cur.rowcount > 0

    def count(self) -> int:
        return int(self._conn.execute("SELECT COUNT(*) FROM memories").fetchone()[0])

    def list_recent(self, limit: int = 20, tag: str | None = None) -> list[Memory]:
        rows = self._conn.execute(
            "SELECT * FROM memories ORDER BY created_at DESC, id DESC"
        ).fetchall()
        memories = [_row_to_memory(r) for r in rows]
        if tag is not None:
            wanted = normalize(tag).strip()
            memories = [m for m in memories if wanted in m.tags]
        return memories[:limit]

    # -- search --------------------------------------------------------
    def search(
        self,
        query: str,
        limit: int = 5,
        tag: str | None = None,
        min_score: float = 0.0,
    ) -> list[Memory]:
        """Keyword search with honest, documented scoring.

        relevance = sum over query terms of (1 + ln(term frequency))
                    divided by sqrt(memory length in tokens)
        score     = relevance * (0.7 + 0.3 * importance) * recency
        recency   = 1 / (1 + age_days / 30)   (a month-old memory keeps
                    half its weight; nothing ever drops to zero)

        This is keyword matching, not embeddings: synonyms do not match
        unless the same words appear. Persian/Arabic variants, ZWNJ,
        digits and case are normalized on both sides.
        """
        terms = tokenize(query)
        if not terms:
            return []
        wanted_tag = normalize(tag).strip() if tag is not None else None
        now = time.time()
        results: list[Memory] = []
        for row in self._conn.execute("SELECT * FROM memories").fetchall():
            memory = _row_to_memory(row)
            if wanted_tag is not None and wanted_tag not in memory.tags:
                continue
            tokens = tokenize(memory.text)
            if not tokens:
                continue
            counts = Counter(tokens)
            hits = [counts[t] for t in set(terms) if counts.get(t)]
            if not hits:
                continue
            relevance = sum(1.0 + math.log(c) for c in hits) / math.sqrt(len(tokens))
            age_days = max(0.0, (now - memory.created_at) / 86400.0)
            recency = 1.0 / (1.0 + age_days / 30.0)
            memory.score = relevance * (0.7 + 0.3 * memory.importance) * recency
            if memory.score >= min_score:
                results.append(memory)
        results.sort(key=lambda m: (m.score, m.created_at), reverse=True)
        return results[:limit]

    # -- forgetting ----------------------------------------------------
    def forget_older_than(self, days: float) -> int:
        """Delete memories older than ``days``; returns how many went."""
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).timestamp()
        cur = self._conn.execute(
            "DELETE FROM memories WHERE created_at < ?", (cutoff,)
        )
        self._conn.commit()
        return cur.rowcount

    def prune(self, max_items: int) -> int:
        """Keep at most ``max_items``; lowest importance (then oldest) go."""
        if max_items < 0:
            raise ValueError("max_items must be >= 0")
        excess = self.count() - max_items
        if excess <= 0:
            return 0
        rows = self._conn.execute(
            "SELECT id FROM memories ORDER BY importance ASC, created_at ASC"
            " LIMIT ?",
            (excess,),
        ).fetchall()
        self._conn.executemany(
            "DELETE FROM memories WHERE id = ?", [(r["id"],) for r in rows]
        )
        self._conn.commit()
        return len(rows)

    # -- export / import ----------------------------------------------
    def export_json(self) -> str:
        rows = self._conn.execute(
            "SELECT * FROM memories ORDER BY id ASC"
        ).fetchall()
        payload = [
            {
                "text": m.text,
                "tags": m.tags,
                "importance": m.importance,
                "metadata": m.metadata,
                "created_at": m.created_at,
            }
            for m in (_row_to_memory(r) for r in rows)
        ]
        return json.dumps(payload, ensure_ascii=False, indent=2)

    def import_json(self, payload: str) -> int:
        """Import an export_json() payload; returns memories added."""
        items = json.loads(payload)
        if not isinstance(items, list):
            raise ValueError("payload must be a JSON list")
        added = 0
        for item in items:
            memory_id = self.add(
                item["text"],
                tags=item.get("tags") or [],
                importance=float(item.get("importance", 0.5)),
                metadata=item.get("metadata") or {},
            )
            created = item.get("created_at")
            if created:
                self._conn.execute(
                    "UPDATE memories SET created_at = ?, updated_at = ?"
                    " WHERE id = ?",
                    (float(created), float(created), memory_id),
                )
                self._conn.commit()
            added += 1
        return added
