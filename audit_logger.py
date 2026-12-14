import hashlib
import json
import os
from pathlib import Path
from datetime import datetime, timezone


class AuditLogger:

    def __init__(
        self,
        log_path="logs/security_audit.jsonl",
        max_bytes=None
    ):
        self.log_path = str(log_path)
        self.path = Path(log_path)
        self.previous_hash = "0" * 64

        self.max_bytes = int(
            os.getenv(
                "UAV_AUDIT_MAX_BYTES",
                str(50 * 1024 * 1024)
            ) if max_bytes is None else max_bytes
        )

        if self.max_bytes <= 0:
            raise ValueError("Invalid audit rotation size")

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        archives = self._archives()

        if self.path.exists() and self.path.stat().st_size:
            self.previous_hash = self._get_last_hash(self.path)
        elif archives:
            self.previous_hash = self._get_last_hash(archives[-1])

    @staticmethod
    def _canonical_json(data):
        return json.dumps(
            data,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False
        )

    def _archives(self):
        prefix = self.path.name + "."

        archives = [
            candidate
            for candidate in self.path.parent.glob(prefix + "*")
            if candidate.is_file()
            and candidate.name[len(prefix):].isdigit()
        ]

        return sorted(
            archives,
            key=lambda p: int(p.name[len(prefix):])
        )

    def _sync_directory(self):
        directory_fd = os.open(
            str(self.path.parent),
            os.O_RDONLY | os.O_DIRECTORY
        )

        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)

    def _get_last_hash(self, path):
        with open(path, "rb") as log_file:
            log_file.seek(0, os.SEEK_END)
            position = log_file.tell()
            buffer = b""

            while position > 0:
                length = min(8192, position)
                position -= length

                log_file.seek(position)
                buffer = log_file.read(length) + buffer

                lines = buffer.rstrip().split(b"\n")

                if len(lines) > 1 or position == 0:
                    entry = json.loads(lines[-1])
                    return entry["entry_hash"]

        return "0" * 64

    def _rotate_if_needed(self, incoming_bytes):
        if not self.path.exists():
            return

        size = self.path.stat().st_size

        if size == 0:
            return

        if size + incoming_bytes <= self.max_bytes:
            return

        archives = self._archives()

        number = (
            int(archives[-1].name.rsplit(".", 1)[1]) + 1
            if archives else 1
        )

        archive = self.path.with_name(
            self.path.name + f".{number:08d}"
        )

        if archive.exists():
            raise FileExistsError(str(archive))

        self.path.rename(archive)
        self._sync_directory()

        print(f"[AUDIT] Rotated log: {archive}")

    def log_event(
        self,
        event,
        message_type="UNKNOWN",
        system_id=None,
        component_id=None,
        decision="INFO",
        details=None
    ):
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event": event,
            "message_type": message_type,
            "system_id": system_id,
            "component_id": component_id,
            "decision": decision,
            "details": details or {},
            "previous_hash": self.previous_hash
        }

        hash_input = self._canonical_json(entry).encode("utf-8")

        entry_hash = hashlib.sha256(hash_input).hexdigest()
        entry["entry_hash"] = entry_hash

        record = self._canonical_json(entry) + "\n"

        self._rotate_if_needed(
            len(record.encode("utf-8"))
        )

        new_file = not self.path.exists()

        fd = os.open(
            self.log_path,
            os.O_WRONLY | os.O_CREAT | os.O_APPEND,
            0o600
        )

        with os.fdopen(fd, "a", encoding="utf-8") as log_file:
            log_file.write(record)
            log_file.flush()
            os.fsync(log_file.fileno())

        if new_file:
            self._sync_directory()

        self.previous_hash = entry_hash

        return entry_hash


if __name__ == "__main__":
    logger = AuditLogger()

    logger.log_event(
        event="AUDIT_LOGGER_TEST",
        message_type="HEARTBEAT",
        system_id=99,
        component_id=1,
        decision="ALLOW",
        details={"test": "Audit logger initialization"}
    )

    print("Audit logger test entry written.")
    print(f"Log file: {logger.log_path}")
    print(f"Entry hash: {logger.previous_hash}")
