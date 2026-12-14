import unittest
import tempfile
from pathlib import Path

from replay_store import ReplayStore


class TestPersistentReplay(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp.name) / "replay.db"
        self.store = ReplayStore(self.db_path)
        self.key_id = "test-key"

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()

    def accept(self, timestamp, link=0, system=1,
               component=1, key=None):
        return self.store.accept(
            self.key_id if key is None else key,
            link,
            system,
            component,
            timestamp
        )

    def test_first_timestamp_accepted(self):
        self.assertTrue(self.accept(100))

    def test_duplicate_timestamp_rejected(self):
        self.assertTrue(self.accept(100))
        self.assertFalse(self.accept(100))

    def test_older_timestamp_rejected(self):
        self.assertTrue(self.accept(100))
        self.assertFalse(self.accept(99))

    def test_newer_timestamp_accepted(self):
        self.assertTrue(self.accept(100))
        self.assertTrue(self.accept(101))

    def test_replay_rejected_after_restart(self):
        self.assertTrue(self.accept(100))

        self.store.close()
        self.store = ReplayStore(self.db_path)

        self.assertFalse(self.accept(100))
        self.assertFalse(self.accept(99))
        self.assertTrue(self.accept(101))

    def test_system_isolation(self):
        self.assertTrue(self.accept(100, system=1))
        self.assertTrue(self.accept(100, system=2))

    def test_component_isolation(self):
        self.assertTrue(self.accept(100, component=1))
        self.assertTrue(self.accept(100, component=2))

    def test_link_isolation(self):
        self.assertTrue(self.accept(100, link=0))
        self.assertTrue(self.accept(100, link=1))

    def test_key_isolation(self):
        self.assertTrue(self.accept(100, key="key-a"))
        self.assertTrue(self.accept(100, key="key-b"))

    def test_rejected_timestamp_does_not_reset_state(self):
        self.assertTrue(self.accept(100))
        self.assertFalse(self.accept(50))
        self.assertFalse(self.accept(99))
        self.assertTrue(self.accept(101))


if __name__ == "__main__":
    unittest.main(verbosity=2)
