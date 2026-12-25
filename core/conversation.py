"""In-memory conversation history management."""

from __future__ import annotations

from collections import deque
from typing import Iterable, Optional
from typing import TYPE_CHECKING
import datetime as dt
import uuid

if TYPE_CHECKING:
    from core.memory.database import MemoryDatabase


class ConversationManager:
    VALID_ROLES = {"system", "user", "assistant", "tool"}

    def __init__(
        self,
        max_history: int = 20,
        database: Optional["MemoryDatabase"] = None,
        session_id: Optional[str] = None,
    ) -> None:
        self.max_history = max(2, int(max_history))
        self._messages: deque[dict[str, str]] = deque(
            maxlen=self.max_history
        )
        self.database = database
        self.session_id = session_id or str(uuid.uuid4())

    def add_message(
        self,
        role: str,
        content: str,
        provider: Optional[str] = None,
    ) -> dict[str, str]:
        normalized_role = str(role).strip().lower()
        normalized_content = str(content).strip()
        if normalized_role not in self.VALID_ROLES:
            raise ValueError("Invalid conversation role")
        if not normalized_content:
            raise ValueError("Conversation content cannot be empty")
        message = {
            "role": normalized_role,
            "content": normalized_content,
        }
        self._messages.append(message)
        if self.database is not None:
            self.database.execute(
                """INSERT INTO conversation_history
                   (session_id,role,content,provider,timestamp)
                   VALUES (?,?,?,?,?)""",
                (
                    self.session_id,
                    normalized_role,
                    normalized_content,
                    provider,
                    dt.datetime.now(dt.timezone.utc).isoformat(),
                ),
            )
            self.database.connection.commit()
        return message

    def get_messages(self) -> list[dict[str, str]]:
        return [dict(message) for message in self._messages]

    def clear(self) -> None:
        self._messages.clear()
        if self.database is not None:
            with self.database.connection:
                self.database.execute(
                    "DELETE FROM conversation_history WHERE session_id=?",
                    (self.session_id,),
                )

    def clear_all_history(self) -> int:
        if self.database is None:
            self.clear()
            return 0
        row = self.database.execute(
            "SELECT COUNT(*) AS count FROM conversation_history"
        ).fetchone()
        count = int(row["count"])
        with self.database.connection:
            self.database.execute("DELETE FROM conversation_history")
        self.clear()
        return count

    def recent_history(self, limit: int = 20) -> list[dict[str, str]]:
        if self.database is None:
            return self.get_messages()[-limit:]
        rows = self.database.execute(
            """SELECT role, content, provider, timestamp
               FROM conversation_history
               WHERE session_id=?
               ORDER BY id DESC LIMIT ?""",
            (self.session_id, max(1, int(limit))),
        ).fetchall()
        return [
            {"role": row["role"], "content": row["content"], "provider": row["provider"]}
            for row in reversed(rows)
        ]

    def load_messages(self, messages: Iterable[dict[str, str]]) -> None:
        self.clear()
        for message in messages:
            if not isinstance(message, dict):
                continue
            self.add_message(
                str(message.get("role", "")),
                str(message.get("content", "")),
            )
