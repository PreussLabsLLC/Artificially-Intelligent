import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from agents import personality as sheets
from agents.chat import Handler, reply


class ProfileTest(unittest.TestCase):
    def test_editor_access(self):
        handler = Mock()
        handler.connection.getsockname.return_value = ("127.0.0.1", 8765)
        handler.headers.get.return_value = "127.0.0.1:8765"
        handler.client_address = ("127.0.0.1", 5555)
        self.assertTrue(Handler.editor_allowed(handler))
        handler.client_address = ("192.168.1.8", 5555)
        self.assertFalse(Handler.editor_allowed(handler))

        for ip in ("192.168.37.223", "10.0.0.5", "172.16.1.1"):
            handler.connection.getsockname.return_value = (ip, 8765)
            handler.headers.get.return_value = f"{ip}:8765"
            self.assertTrue(Handler.editor_allowed(handler))
            handler.headers.get.return_value = "other.example:8765"
            self.assertFalse(Handler.editor_allowed(handler))
        handler.headers.get.return_value = "172.16.1.1:8765"
        handler.client_address = ("203.0.113.2", 5555)
        self.assertFalse(Handler.editor_allowed(handler))

    def test_save_and_restore(self):
        with TemporaryDirectory() as folder, patch.object(sheets, "FOLDER", Path(folder)):
            original = sheets.DEFAULTS["Walter"]
            changed = dict(original, Sarcasm=0, Motivation="Open a bakery")
            sheets.save_profile("Walter", changed)
            self.assertEqual(sheets.profiles()["Walter"], changed)
            provider = Mock()
            provider.generate.return_value = '{"line":"Two loaves."}'
            reply(provider, "Walter", [{"speaker":"Viewer", "line":"Hello"}])
            prompt = provider.generate.call_args.args[1]
            self.assertIn("Open a bakery", prompt)
            self.assertIn("be literal", prompt)
            sheets.save_profile("Walter", original)
            self.assertEqual(sheets.profiles(), sheets.DEFAULTS)

    def test_validation(self):
        for value in [True, 101, -1, None, "20"]:
            with self.assertRaises(ValueError):
                sheets.check("Chip", dict(sheets.DEFAULTS["Chip"], Empathy=value))
        with self.assertRaises(ValueError):
            sheets.check("../Chip", sheets.DEFAULTS["Chip"])

    def test_director(self):
        provider = Mock()
        provider.generate.side_effect = ['{"speaker":"Susan","tactic":"Ask about rent"}',
                                         '{"line":"What about rent?"}']
        report = {}
        reply(provider, "Everyone", [{"speaker":"Viewer","line":"Hello"}], sheets.DEFAULTS, report)
        self.assertEqual(report["phase"], "Opening")
        self.assertIn("Ask about rent", provider.generate.call_args.args[3])
