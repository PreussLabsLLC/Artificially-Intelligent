import json
import unittest
from agents.chat import GOALS, reply, validate


class Provider:
    def generate(self, name, system, history, context, options):
        self.context = context
        if name == "Director":
            return '{"speaker":"Walter"}'
        lines = {"Walter": "We need more coffee.", "Kyle": "Sell the machine!",
                 "Susan": "How much?", "Chip": "Purchase completed."}
        return json.dumps({"line": lines[name]})


class ChatTest(unittest.TestCase):
    def test_group_falls_back_without_repeating(self):
        turns = [{"speaker": "Viewer", "line": "How is work?"}]
        for _ in GOALS:
            turns.append(reply(Provider(), "Everyone", turns))
        self.assertEqual({t["speaker"] for t in turns[1:]}, set(GOALS))

    def test_direct_sessions(self):
        provider = Provider()
        for name in GOALS:
            result = reply(provider, name, [{"speaker": "Viewer", "line": "Pineapple"}])
            self.assertEqual(result["speaker"], name)
        reply(provider, "Chip", [{"speaker": "Viewer", "line": "Coffee"}])
        self.assertNotIn("Pineapple", provider.context)

    def test_bad_input(self):
        for target, line in [("Director", "hello"), ("Kyle", " "), ("Chip", "a"*501)]:
            with self.assertRaises(ValueError):
                validate(dict(target=target, turns=[dict(speaker="Viewer", line=line)]))

    def test_http_speech_opt_in_and_fallback(self):
        from io import BytesIO
        from unittest.mock import Mock
        from agents.chat import Handler

        handler = Mock()
        handler.path = "/turn"
        handler.connection.getsockname.return_value = ("127.0.0.1", 8765)
        handler.headers.get_content_type.return_value = "application/json"
        handler.server.provider = Provider()
        handler.server.studio.record.return_value = {"wav": "sample", "cues": []}

        def request(speech):
            body = json.dumps(dict(target="Chip", speech=speech,
                                   turns=[dict(speaker="Viewer", line="Hello")])).encode()
            handler.headers.get.side_effect = {
                "Origin": "http://127.0.0.1:8765", "Content-Length": str(len(body))
            }.get
            handler.rfile = BytesIO(body)
            handler.respond.reset_mock()
            Handler.do_POST(handler)
            return json.loads(handler.respond.call_args.args[0])

        self.assertNotIn("speech", request(False))
        handler.server.studio.record.assert_not_called()
        self.assertEqual(request(True)["speech"]["wav"], "sample")
        handler.server.studio.record.side_effect = RuntimeError()
        with self.assertLogs(level="WARNING"):
            self.assertNotIn("speech", request(True))

    def test_german_direction_and_cast(self):
        from agents import german
        from unittest.mock import patch

        class GermanProvider:
            def generate(self, name, system, history, context, options):
                self.direction = system
                return json.dumps({"line": "Das geht sich aus."})

        provider = GermanProvider()
        result = reply(provider, "Susan", [{"speaker": "Viewer", "line": "Zeit?"}], language="de")
        self.assertIn("Austrian German", provider.direction)
        self.assertEqual(result["line"], "Das geht sich aus.")
        with patch.object(german, "voices", return_value=[
                ("Anna", "de_DE"), ("Flo (German)", "de_DE"), ("Test", "de_AT")]):
            self.assertEqual(german.susan_voice(0)[0], "Test")
            self.assertEqual(german.susan_voice(1)[0], "Anna")
