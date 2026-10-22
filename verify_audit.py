import hashlib
import json
import sys

LOG_PATH = sys.argv[1] if len(sys.argv) > 1 else "logs/security_audit.jsonl"
GENESIS_HASH = "0" * 64


def canonical_json(data):
    return json.dumps(
        data,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False
    )


def verify_log(path):
    previous_hash = GENESIS_HASH
    entries_checked = 0

    try:
        with open(path, "r", encoding="utf-8") as log_file:
            for line_number, line in enumerate(log_file, start=1):
                if not line.strip():
                    continue

                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    print(f"TAMPERING DETECTED: invalid JSON on line {line_number}")
                    return False

                stored_hash = entry.pop("entry_hash", None)

                if stored_hash is None:
                    print(f"TAMPERING DETECTED: missing hash on line {line_number}")
                    return False

                if entry.get("previous_hash") != previous_hash:
                    print(f"TAMPERING DETECTED: broken hash chain on line {line_number}")
                    return False

                calculated_hash = hashlib.sha256(
                    canonical_json(entry).encode("utf-8")
                ).hexdigest()

                if calculated_hash != stored_hash:
                    print(f"TAMPERING DETECTED: entry hash mismatch on line {line_number}")
                    return False

                previous_hash = stored_hash
                entries_checked += 1

    except FileNotFoundError:
        print(f"Log file not found: {path}")
        return False

    print("AUDIT LOG VERIFICATION PASSED")
    print(f"Entries checked: {entries_checked}")
    print(f"Final hash: {previous_hash}")
    return True


if __name__ == "__main__":
    sys.exit(0 if verify_log(LOG_PATH) else 1)
