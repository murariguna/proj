import json
import unittest
import tempfile
import contextlib
import io
from pathlib import Path

from audit_logger import AuditLogger
from verify_audit import verify_log


class TestAuditIntegrity(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "audit.jsonl"
        self.logger = AuditLogger(str(self.path))

        for number in range(5):
            self.logger.log_event(
                event="SECURITY_TEST",
                message_type="HEARTBEAT",
                system_id=1,
                component_id=1,
                decision="ALLOW",
                details={"sequence": number}
            )

    def tearDown(self):
        self.temp.cleanup()

    def read_lines(self):
        return self.path.read_text(
            encoding="utf-8"
        ).splitlines()

    def write_lines(self, lines):
        self.path.write_text(
            "\n".join(lines) + "\n",
            encoding="utf-8"
        )

    def verify(self):
        with contextlib.redirect_stdout(io.StringIO()):
            return verify_log(str(self.path))

    def test_original_chain_valid(self):
        self.assertTrue(self.verify())

    def test_modified_record_detected(self):
        lines = self.read_lines()
        entry = json.loads(lines[2])
        entry["decision"] = "DROP"
        lines[2] = json.dumps(entry)
        self.write_lines(lines)

        self.assertFalse(self.verify())

    def test_middle_record_deletion_detected(self):
        lines = self.read_lines()
        del lines[2]
        self.write_lines(lines)

        self.assertFalse(self.verify())

    def test_record_reordering_detected(self):
        lines = self.read_lines()
        lines[1], lines[2] = lines[2], lines[1]
        self.write_lines(lines)

        self.assertFalse(self.verify())

    def test_invalid_json_detected(self):
        lines = self.read_lines()
        lines[2] = "CORRUPTED_RECORD"
        self.write_lines(lines)

        self.assertFalse(self.verify())

    def test_chain_continues_after_restart(self):
        previous_hash = self.logger.previous_hash

        restarted = AuditLogger(str(self.path))

        self.assertEqual(
            restarted.previous_hash,
            previous_hash
        )

        restarted.log_event(event="RESTART_TEST")

        self.assertEqual(len(self.read_lines()), 6)
        self.assertTrue(self.verify())


if __name__ == "__main__":
    unittest.main(verbosity=2)
