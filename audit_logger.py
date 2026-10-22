import hashlib
import json
import os
from datetime import datetime, timezone


class AuditLogger:
    def __init__(self, log_path="logs/security_audit.jsonl"):
        self.log_path = log_path
        self.previous_hash = "0" * 64

        os.makedirs(os.path.dirname(self.log_path), exist_ok=True)

        if os.path.exists(self.log_path) and os.path.getsize(self.log_path) > 0:
            self.previous_hash = self._get_last_hash()

    @staticmethod
    def _canonical_json(data):
        return json.dumps(
            data,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False
        )

    def _get_last_hash(self):
        with open(self.log_path, "r", encoding="utf-8") as log_file:
            last_line = None
            for line in log_file:
                if line.strip():
                    last_line = line

        if last_line is None:
            return "0" * 64

        last_entry = json.loads(last_line)
        return last_entry["entry_hash"]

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

        with open(self.log_path, "a", encoding="utf-8") as log_file:
            log_file.write(self._canonical_json(entry) + "\n")
            log_file.flush()
            os.fsync(log_file.fileno())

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
        details={"test": "Phase 6 initialization"}
    )

    print("Audit logger test entry written.")
    print(f"Log file: {logger.log_path}")
    print(f"Entry hash: {logger.previous_hash}")
