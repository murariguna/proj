import hashlib
import json
import sys
from pathlib import Path


LOG_PATH = (
    sys.argv[1] if len(sys.argv) > 1
    else "logs/security_audit.jsonl"
)

GENESIS_HASH = "0" * 64


def canonical_json(data):
    return json.dumps(
        data,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False
    )


def get_log_files(path):
    active = Path(path)
    prefix = active.name + "."

    archives = [
        candidate
        for candidate in active.parent.glob(prefix + "*")
        if candidate.is_file()
        and candidate.name[len(prefix):].isdigit()
    ]

    archives.sort(
        key=lambda p: int(p.name[len(prefix):])
    )

    for expected, archive in enumerate(archives, start=1):
        actual = int(archive.name[len(prefix):])

        if actual != expected:
            raise ValueError(
                f"Missing or unexpected archive: {archive}"
            )

    if active.is_file():
        archives.append(active)

    return archives


def verify_log(path):
    previous_hash = GENESIS_HASH
    entries_checked = 0

    try:
        files = get_log_files(path)

        if not files:
            print(f"Log file not found: {path}")
            return False

        for log_path in files:
            print(f"Verifying: {log_path}")

            with log_path.open(
                "r", encoding="utf-8"
            ) as log_file:

                for line_number, line in enumerate(
                    log_file, start=1
                ):
                    if not line.strip():
                        continue

                    location = f"{log_path}:{line_number}"

                    try:
                        entry = json.loads(line)
                    except json.JSONDecodeError:
                        print(
                            f"TAMPERING DETECTED: "
                            f"invalid JSON at {location}"
                        )
                        return False

                    if not isinstance(entry, dict):
                        print(
                            f"TAMPERING DETECTED: "
                            f"invalid record at {location}"
                        )
                        return False

                    stored_hash = entry.pop(
                        "entry_hash", None
                    )

                    if stored_hash is None:
                        print(
                            f"TAMPERING DETECTED: "
                            f"missing hash at {location}"
                        )
                        return False

                    if entry.get(
                        "previous_hash"
                    ) != previous_hash:
                        print(
                            f"TAMPERING DETECTED: "
                            f"broken chain at {location}"
                        )
                        return False

                    calculated_hash = hashlib.sha256(
                        canonical_json(entry).encode("utf-8")
                    ).hexdigest()

                    if calculated_hash != stored_hash:
                        print(
                            f"TAMPERING DETECTED: "
                            f"hash mismatch at {location}"
                        )
                        return False

                    previous_hash = stored_hash
                    entries_checked += 1

    except (OSError, ValueError) as error:
        print(f"AUDIT VERIFICATION FAILED: {error}")
        return False

    if entries_checked == 0:
        print("AUDIT VERIFICATION FAILED: No records")
        return False

    print("AUDIT LOG VERIFICATION PASSED")
    print(f"Files checked: {len(files)}")
    print(f"Entries checked: {entries_checked}")
    print(f"Final hash: {previous_hash}")

    return True


if __name__ == "__main__":
    sys.exit(0 if verify_log(LOG_PATH) else 1)
