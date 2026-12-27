import json
import tempfile
import unittest
from pathlib import Path

from chess_app.services.settings_manager import Settings, load_settings, save_settings


class SettingsTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = Path(self.folder.name) / "settings.json"

    def tearDown(self):
        self.folder.cleanup()

    def test_roundtrip(self):
        save_settings(Settings(theme="forest", depth=22, engine_path="C:\\sf.exe"), self.path)
        loaded = load_settings(self.path)
        self.assertEqual((loaded.theme, loaded.depth, loaded.engine_path),
                         ("forest", 22, "C:\\sf.exe"))

    def test_bad_values_are_ignored_or_clamped(self):
        self.path.write_text(json.dumps({"theme": "pink", "depth": 999, "multipv": "x",
                                         "sounds": "False", "thresholds": {"good": 70},
                                         "ascii_pieces": True}), encoding="utf-8")
        s = load_settings(self.path)
        self.assertEqual((s.theme, s.depth, s.multipv, s.sounds), ("walnut", 40, 3, True))
        self.assertEqual((s.thresholds["good"], s.thresholds["mistake"]), (70, 200))

    def test_broken_or_missing_file(self):
        self.assertEqual(load_settings(self.path), Settings())
        self.path.write_text("[1, 2", encoding="utf-8")
        self.assertEqual(load_settings(self.path), Settings())


if __name__ == "__main__":
    unittest.main()
