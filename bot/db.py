import json
import os
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone

PENDING = "pending"
ACCEPTED = "accepted"
REJECTED = "rejected"


@dataclass
class Application:
    id: int
    user_id: int
    username: str | None
    full_name: str
    answers: dict[str, str]
    status: str
    topic_id: int | None
    message_id: int | None
    created_at: str
    reviewer: str | None


class Database:
    def __init__(self, path: str) -> None:
        directory = os.path.dirname(path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS applications (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                username    TEXT,
                full_name   TEXT NOT NULL,
                answers     TEXT NOT NULL,
                status      TEXT NOT NULL,
                topic_id    INTEGER,
                message_id  INTEGER,
                created_at  TEXT NOT NULL,
                reviewer    TEXT
            )
            """
        )
        self.conn.commit()

    @staticmethod
    def _row(row: sqlite3.Row | None) -> Application | None:
        if row is None:
            return None
        data = dict(row)
        data["answers"] = json.loads(data["answers"])
        return Application(**data)

    def get(self, app_id: int) -> Application | None:
        return self._row(self.conn.execute("SELECT * FROM applications WHERE id = ?", (app_id,)).fetchone())

    def pending_for_user(self, user_id: int) -> Application | None:
        return self._row(
            self.conn.execute(
                "SELECT * FROM applications WHERE user_id = ? AND status = ? ORDER BY id DESC LIMIT 1",
                (user_id, PENDING),
            ).fetchone()
        )

    def create(self, user_id: int, username: str | None, full_name: str, answers: dict[str, str]) -> Application:
        now = datetime.now(timezone.utc).strftime("%d.%m.%Y %H:%M UTC")
        cur = self.conn.execute(
            "INSERT INTO applications (user_id, username, full_name, answers, status, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, username, full_name, json.dumps(answers, ensure_ascii=False), PENDING, now),
        )
        self.conn.commit()
        return self.get(cur.lastrowid)

    def delete(self, app_id: int) -> None:
        self.conn.execute("DELETE FROM applications WHERE id = ?", (app_id,))
        self.conn.commit()

    def set_group_refs(self, app_id: int, topic_id: int | None, message_id: int) -> None:
        self.conn.execute(
            "UPDATE applications SET topic_id = ?, message_id = ? WHERE id = ?", (topic_id, message_id, app_id)
        )
        self.conn.commit()

    def set_status(self, app_id: int, status: str, reviewer: str) -> bool:
        """Меняет статус только у заявки на рассмотрении. False — если её уже кто-то обработал."""
        cur = self.conn.execute(
            "UPDATE applications SET status = ?, reviewer = ? WHERE id = ? AND status = ?",
            (status, reviewer, app_id, PENDING),
        )
        self.conn.commit()
        return cur.rowcount == 1
