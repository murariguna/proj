import os
import sqlite3
from pathlib import Path


class ReplayStore:

    def __init__(self, db_path):
        self.path = Path(db_path)
        previous_umask = os.umask(0o077)

        try:
            self.path.parent.mkdir(
                mode=0o700,
                parents=True,
                exist_ok=True
            )

            self.conn = sqlite3.connect(
                str(self.path),
                timeout=5
            )

            self.path.chmod(0o600)

            self.conn.execute("PRAGMA journal_mode=WAL")
            self.conn.execute("PRAGMA synchronous=FULL")

        finally:
            os.umask(previous_umask)

        with self.conn:
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS replay_state (
                    key_id TEXT NOT NULL,
                    link_id INTEGER NOT NULL,
                    system_id INTEGER NOT NULL,
                    component_id INTEGER NOT NULL,
                    timestamp INTEGER NOT NULL,
                    PRIMARY KEY (
                        key_id,
                        link_id,
                        system_id,
                        component_id
                    )
                )
            """)

    def accept(self, key_id, link_id, system_id,
               component_id, timestamp):

        with self.conn:
            cursor = self.conn.execute("""
                INSERT INTO replay_state (
                    key_id, link_id, system_id,
                    component_id, timestamp
                )
                VALUES (?, ?, ?, ?, ?)

                ON CONFLICT (
                    key_id, link_id,
                    system_id, component_id
                )
                DO UPDATE SET
                    timestamp = excluded.timestamp
                WHERE excluded.timestamp >
                    replay_state.timestamp
            """, (
                key_id,
                link_id,
                system_id,
                component_id,
                timestamp
            ))

            accepted = cursor.rowcount == 1

        return accepted

    def close(self):
        self.conn.close()
