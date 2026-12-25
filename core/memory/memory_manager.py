from __future__ import annotations

import datetime as dt
from typing import Iterable, Optional

from core.memory.database import MemoryDatabase
from core.memory.models import MemoryRecord


class MemoryManager:
    def __init__(self, database: MemoryDatabase) -> None:
        self.database = database

    @staticmethod
    def _now() -> str:
        return dt.datetime.now(dt.timezone.utc).isoformat()

    def save_memory(
        self,
        category: str,
        key: str,
        value: str,
        source: str = "explicit",
        confidence: float = 0.9,
        importance: float = 0.7,
    ) -> Optional[MemoryRecord]:
        category = category.strip().lower()
        key = key.strip().lower()
        value = value.strip()
        if not category or not key or not value:
            raise ValueError("Memory category, key and value are required")
        now = self._now()
        with self.database.connection:
            existing = self.database.execute(
                "SELECT id, value FROM memories WHERE category=? AND key=?",
                (category, key),
            ).fetchone()
            if existing:
                if str(existing["value"]) == value:
                    return self.get_memory(int(existing["id"]))
                self.database.execute(
                    """UPDATE memories SET value=?, source=?, confidence=?, importance=?,
                       updated_at=?, is_active=1 WHERE id=?""",
                    (value, source, float(confidence), float(importance), now, existing["id"]),
                )
                memory_id = int(existing["id"])
                action = "updated"
            else:
                cursor = self.database.execute(
                    """INSERT INTO memories
                       (category,key,value,source,confidence,importance,created_at,updated_at,is_active)
                       VALUES (?,?,?,?,?,?,?,?,1)""",
                    (category, key, value, source, float(confidence), float(importance), now, now),
                )
                memory_id = int(cursor.lastrowid)
                action = "created"
            self.database.execute(
                "INSERT INTO memory_audit(memory_id,action,timestamp) VALUES (?,?,?)",
                (memory_id, action, now),
            )
        return self.get_memory(memory_id)

    def get_memory(self, memory_id: int) -> Optional[MemoryRecord]:
        row = self.database.execute(
            "SELECT * FROM memories WHERE id=?",
            (int(memory_id),),
        ).fetchone()
        if row:
            return self._row(row)
        return None

    def search_memories(self, query: str, category: Optional[str] = None, limit: int = 20) -> list[MemoryRecord]:
        terms = str(query).lower().strip()
        sql = "SELECT * FROM memories WHERE is_active=1"
        params: list[object] = []
        if category:
            sql += " AND category=?"
            params.append(category)
        if terms:
            sql += " AND (lower(key) LIKE ? OR lower(value) LIKE ? OR lower(category) LIKE ?)"
            needle = f"%{terms}%"
            params.extend([needle, needle, needle])
        sql += " ORDER BY updated_at DESC LIMIT ?"
        params.append(max(1, int(limit)))
        return [self._row(row) for row in self.database.execute(sql, tuple(params)).fetchall()]

    def update_memory(self, memory_id: int, **fields: object) -> Optional[MemoryRecord]:
        existing = self.get_memory(int(memory_id))
        if existing is None:
            return None
        allowed = {"category", "key", "value", "source", "confidence", "importance"}
        updates = {key: value for key, value in fields.items() if key in allowed}
        if not updates:
            return existing
        set_clause = ", ".join(f"{key}=?" for key in updates)
        params = list(updates.values()) + [self._now(), int(memory_id)]
        with self.database.connection:
            self.database.execute(
                f"UPDATE memories SET {set_clause}, updated_at=?, is_active=1 WHERE id=?",
                tuple(params),
            )
            self.database.execute(
                "INSERT INTO memory_audit(memory_id,action,timestamp) VALUES (?,?,?)",
                (int(memory_id), "updated", self._now()),
            )
        return self.get_memory(int(memory_id))

    def delete_memory(self, memory_id: int) -> bool:
        existing = self.get_memory(int(memory_id))
        if existing is None:
            return False
        with self.database.connection:
            self.database.execute("DELETE FROM memories WHERE id=?", (int(memory_id),))
            self.database.execute(
                "INSERT INTO memory_audit(memory_id,action,timestamp) VALUES (?,?,?)",
                (int(memory_id), "deleted", self._now()),
            )
        return True

    def deactivate_memory(self, memory_id: int) -> bool:
        existing = self.get_memory(int(memory_id))
        if existing is None:
            return False
        with self.database.connection:
            self.database.execute(
                "UPDATE memories SET is_active=0, updated_at=? WHERE id=?",
                (self._now(), int(memory_id)),
            )
            self.database.execute(
                "INSERT INTO memory_audit(memory_id,action,timestamp) VALUES (?,?,?)",
                (int(memory_id), "deactivated", self._now()),
            )
        return True

    def list_memories(self, category: Optional[str] = None, active_only: bool = True) -> list[MemoryRecord]:
        sql = "SELECT * FROM memories"
        params: list[object] = []
        clauses = []
        if category:
            clauses.append("category=?")
            params.append(category)
        if active_only:
            clauses.append("is_active=1")
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY updated_at DESC"
        return [self._row(row) for row in self.database.execute(sql, tuple(params)).fetchall()]

    def clear_memories(self) -> int:
        rows = self.database.execute("SELECT COUNT(*) AS count FROM memories").fetchone()
        count = int(rows["count"])
        with self.database.connection:
            self.database.execute("DELETE FROM memories")
            self.database.execute("DELETE FROM memory_audit")
        return count

    def get_preferences(self) -> dict[str, str]:
        rows = self.database.execute(
            "SELECT preference_key, preference_value FROM user_preferences"
        ).fetchall()
        return {row["preference_key"]: row["preference_value"] for row in rows}

    def update_preference(self, key: str, value: str) -> None:
        now = self._now()
        with self.database.connection:
            self.database.execute(
                """INSERT INTO user_preferences(preference_key,preference_value,updated_at)
                   VALUES (?,?,?)
                   ON CONFLICT(preference_key) DO UPDATE SET
                   preference_value=excluded.preference_value, updated_at=excluded.updated_at""",
                (key.strip(), value.strip(), now),
            )

    @staticmethod
    def _row(row: object) -> MemoryRecord:
        return MemoryRecord(
            id=int(row["id"]),
            category=str(row["category"]),
            key=str(row["key"]),
            value=str(row["value"]),
            source=str(row["source"]),
            confidence=float(row["confidence"]),
            importance=float(row["importance"]),
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
            last_accessed_at=row["last_accessed_at"],
            access_count=int(row["access_count"]),
            is_active=bool(row["is_active"]),
        )
