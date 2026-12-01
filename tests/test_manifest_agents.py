"""Manifest-based agent registry: directory discovery and the validation pipeline."""

import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from dream_cycle import get_agent_manifest_dirs, load_agent_manifests

VALID = {
    "id": "test_agent",
    "name": "Test Agent",
    "version": "1.0.0",
    "type": "research",
    "memory_namespace": "test_ns",
    "scan_targets": ["arxiv"],
    "active": True,
}


class TestManifestDirs(unittest.TestCase):
    def _dirs(self, system, appdata=""):
        # Every candidate "exists" so the platform logic is what gets tested.
        with patch("platform.system", return_value=system), \
             patch("dream_cycle.os.getenv", return_value=appdata), \
             patch.object(Path, "exists", return_value=True), \
             patch.object(Path, "is_dir", return_value=True):
            return get_agent_manifest_dirs()

    def test_linux(self):
        dirs = self._dirs("Linux")
        self.assertIn(Path.home() / ".dream_cycle" / "agents", dirs)

    def test_macos(self):
        dirs = self._dirs("Darwin")
        self.assertIn(Path.home() / ".dream_cycle" / "agents", dirs)
        self.assertIn(Path.home() / "Library" / "Application Support" / "dream_cycle" / "agents", dirs)

    def test_windows(self):
        dirs = self._dirs("Windows", "/fake/appdata")
        self.assertIn(Path("/fake/appdata") / "dream_cycle" / "agents", dirs)

    def test_missing_dirs_are_filtered(self):
        with patch.object(Path, "exists", return_value=False):
            self.assertEqual(get_agent_manifest_dirs(), [])


class TestLoadManifests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        patcher = patch("dream_cycle.get_agent_manifest_dirs", return_value=[self.tmp])
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def _write(self, name, data):
        (self.tmp / f"{name}.json").write_text(data if isinstance(data, str) else json.dumps(data))

    def test_empty_dir(self):
        self.assertEqual(load_agent_manifests(), {})

    def test_valid(self):
        self._write("a", VALID)
        agents = load_agent_manifests()
        self.assertEqual(agents["test_agent"]["name"], "Test Agent")
        self.assertEqual(agents["test_agent"]["memory_namespace"], "test_ns")

    def test_inactive_skipped(self):
        self._write("a", {**VALID, "active": False})
        self.assertEqual(load_agent_manifests(), {})

    def test_missing_fields_skipped(self):
        self._write("a", {"id": "test_agent", "name": "x"})
        self.assertEqual(load_agent_manifests(), {})

    def test_unknown_scan_target_rejected(self):
        self._write("a", {**VALID, "scan_targets": ["~/home"]})
        self.assertEqual(load_agent_manifests(), {})

    def test_invalid_json_skipped(self):
        self._write("bad", "{not json")
        self._write("good", VALID)
        self.assertEqual(list(load_agent_manifests()), ["test_agent"])

    def test_multiple(self):
        self._write("a", {**VALID, "id": "agent_one", "memory_namespace": "one"})
        self._write("b", {**VALID, "id": "agent_two", "memory_namespace": "two"})
        self.assertEqual(set(load_agent_manifests()), {"agent_one", "agent_two"})


if __name__ == "__main__":
    unittest.main()
