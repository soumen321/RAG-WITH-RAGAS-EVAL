from __future__ import annotations

import sqlite3
import threading
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


class RBACService:
    def __init__(self, db_path: str | Path = "./rbac.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._local = threading.local()
        self._initialize_db()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def __del__(self):
        self.close()

    def close(self):
        conn = getattr(self._local, "conn", None)
        if conn is not None:
            conn.close()
            self._local.conn = None

    def _get_connection(self) -> sqlite3.Connection:
        conn = getattr(self._local, "conn", None)
        if conn is None:
            conn = sqlite3.connect(str(self.db_path), check_same_thread=True, timeout=30)
            conn.row_factory = sqlite3.Row
            self._local.conn = conn
        return conn

    def _initialize_db(self) -> None:
        with self._get_connection() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL,
                    role TEXT NOT NULL,
                    is_active INTEGER DEFAULT 1
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS permissions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role TEXT NOT NULL,
                    permission TEXT NOT NULL,
                    UNIQUE(role, permission)
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    token TEXT PRIMARY KEY,
                    username TEXT NOT NULL,
                    role TEXT NOT NULL,
                    expires_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS chat_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL,
                    role TEXT NOT NULL,
                    question TEXT NOT NULL,
                    answer TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

            default_roles = {
                "admin": ["admin", "read", "answer", "manage_users"],
                "manager": ["read", "answer", "review_reports"],
                "employee": ["read"],
            }

            for role, permissions in default_roles.items():
                for permission in permissions:
                    conn.execute(
                        "INSERT OR IGNORE INTO permissions(role, permission) VALUES (?, ?)",
                        (role, permission),
                    )

            seed_users = [
                ("admin", "admin123", "admin"),
                ("manager", "manager123", "manager"),
                ("employee", "employee123", "employee"),
            ]

            for username, password, role in seed_users:
                conn.execute(
                    "INSERT OR IGNORE INTO users(username, password, role) VALUES (?, ?, ?)",
                    (username, password, role),
                )

            conn.commit()

    def authenticate_user(self, username: str, password: str) -> bool:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT id FROM users WHERE username = ? AND password = ? AND is_active = 1",
                (username, password),
            ).fetchone()
            return row is not None

    def get_user_role(self, username: str) -> str | None:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT role FROM users WHERE username = ? AND is_active = 1",
                (username,),
            ).fetchone()
            return row["role"] if row else None

    def can_access(self, username: str, permission: str) -> bool:
        role = self.get_user_role(username)
        if not role:
            return False
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT 1 FROM permissions WHERE role = ? AND permission = ?",
                (role, permission),
            ).fetchone()
            return row is not None

    def issue_session(self, username: str, ttl_minutes: int = 60) -> str:
        role = self.get_user_role(username)
        if not role:
            raise ValueError("Unknown user")

        token = str(uuid.uuid4())
        expires_at = (datetime.now(timezone.utc) + timedelta(minutes=ttl_minutes)).isoformat()

        with self._get_connection() as conn:
            conn.execute(
                "INSERT INTO sessions(token, username, role, expires_at) VALUES (?, ?, ?, ?)",
                (token, username, role, expires_at),
            )
            conn.commit()

        return token

    def validate_session(self, token: str) -> dict[str, str] | None:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT username, role, expires_at FROM sessions WHERE token = ?",
                (token,),
            ).fetchone()

        if not row:
            return None

        expires_at = datetime.fromisoformat(row["expires_at"])
        if datetime.now(timezone.utc) > expires_at.replace(tzinfo=timezone.utc):
            with self._get_connection() as conn:
                conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
                conn.commit()
            return None

        return {
            "username": row["username"],
            "role": row["role"],
            "expires_at": row["expires_at"],
        }

    def list_users(self) -> list[dict[str, Any]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                "SELECT username, role, is_active FROM users ORDER BY username"
            ).fetchall()
            return [dict(row) for row in rows]

    def save_chat_turn(self, username: str, role: str, question: str, answer: str) -> None:
        if not question or not answer:
            return

        with self._get_connection() as conn:
            conn.execute(
                "INSERT INTO chat_history(username, role, question, answer) VALUES (?, ?, ?, ?)",
                (username, role, question.strip(), answer.strip()),
            )
            conn.commit()

    def get_chat_history(self, username: str, limit: int = 12) -> list[dict[str, str]]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT question, answer, created_at
                FROM chat_history
                WHERE username = ?
                ORDER BY created_at DESC, id DESC
                LIMIT ?
                """,
                (username, limit),
            ).fetchall()

        history = []
        for row in reversed(rows):
            history.append(
                {
                    "question": row["question"],
                    "answer": row["answer"],
                    "created_at": row["created_at"],
                }
            )
        return history

    def clear_chat_history(self, username: str) -> None:
        with self._get_connection() as conn:
            conn.execute("DELETE FROM chat_history WHERE username = ?", (username,))
            conn.commit()
