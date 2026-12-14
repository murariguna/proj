import json
import unittest
import tempfile
import contextlib
import io
from pathlib import Path

from audit_logger import AuditLogger
from verify_audit import verify_log, get_log_files


class TestAuditRotation(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "audit.jsonl"

        self.logger = AuditLogger(
            str(self.path),
            max_bytes=1024
        )

        for number in range(12):
            self.logger.log_event(
                event="ROTATION_TEST",
                details={"sequence": number}
            )

    def tearDown(self):
        self.temp.cleanup()

    def archives(self):
        return [
            path for path in get_log_files(self.path)
            if path != self.path
        ]

    def verify(self):
        with contextlib.redirect_stdout(io.StringIO()):
            return verify_log(str(self.path))

    def test_automatic_rotation(self):
        self.assertGreater(len(self.archives()), 0)

    def test_file_size_limit(self):
        for path in get_log_files(self.path):
            self.assertLessEqual(
                path.stat().st_size,
                1024
            )

    def test_cross_file_chain_valid(self):
        self.assertTrue(self.verify())

    def test_all_records_preserved(self):
        records = []

        for path in get_log_files(self.path):
            records.extend(
                json.loads(line)
                for line in path.read_text().splitlines()
            )

        sequences = [
            record["details"]["sequence"]
            for record in records
        ]

        self.assertEqual(sequences, list(range(12)))

    def test_restart_preserves_chain(self):
        previous_hash = self.logger.previous_hash

        restarted = AuditLogger(
            str(self.path),
            max_bytes=1024
        )

        self.assertEqual(
            restarted.previous_hash,
            previous_hash
        )

        restarted.log_event(event="RESTART_TEST")

        self.assertTrue(self.verify())

    def test_archived_record_tampering(self):
        archive = self.archives()[0]
        lines = archive.read_text().splitlines()

        record = json.loads(lines[0])
        record["event"] = "MODIFIED"
        lines[0] = json.dumps(record)

        archive.write_text("\n".join(lines) + "\n")

        self.assertFalse(self.verify())

    def test_missing_archive_detected(self):
        self.assertGreaterEqual(len(self.archives()), 2)
        self.archives()[0].unlink()

        self.assertFalse(self.verify())

    def test_recovery_without_active_file(self):
        previous_hash = self.logger.previous_hash

        self.logger._rotate_if_needed(1025)

        self.assertFalse(self.path.exists())

        restarted = AuditLogger(
            str(self.path),
            max_bytes=1024
        )

        self.assertEqual(
            restarted.previous_hash,
            previous_hash
        )

        restarted.log_event(event="RECOVERY_TEST")

        self.assertTrue(self.verify())


if __name__ == "__main__":
    unittest.main(verbosity=2)
