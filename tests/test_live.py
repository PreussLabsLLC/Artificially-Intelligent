import json
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from agents.live import Actor, GOALS, ROOT, direct, export
from engine.scene_plan import read_plan


class LiveTests(unittest.TestCase):
    def setUp(self):
        self.opts = SimpleNamespace(retries=1, words=12)
        self.model = Mock()
        self.actor = Actor("Walter", self.model, self.opts)

    def test_private_history_and_repair(self):
        self.model.generate.side_effect = ['{"speaker":"Kyle","line":"Wow!"}',
                                           '```json\n{"line":"It worked yesterday.","gesture":"jump"}\n```']
        turn = self.actor.speak("Private", [])
        self.assertEqual(turn["acting"], {})
        self.assertEqual(len(self.actor.history), 2)
        self.assertEqual(Actor("Kyle", self.model, self.opts).history, [])

    def test_bounded_failure(self):
        for raw in ("garbage", '{"line":"Kyle: speaking for another actor"}',
                    json.dumps({"line": "word " * 13}), '{"line":"Again."}'):
            self.model.reset_mock()
            self.model.generate.return_value = raw
            with self.assertRaises(ValueError):
                self.actor.speak("test", [{"line": "Again."}])
            self.assertEqual(self.model.generate.call_count, 2)
            self.assertEqual(self.actor.history, [])

    def test_director_limits(self):
        turns = []
        for name in GOALS:
            self.assertEqual(direct(self.model, self.opts, turns, "", 6-len(turns))[0], name)
            turns.append(dict(speaker=name))
        self.assertEqual(direct(self.model, self.opts, turns, "", 2)[0], "Susan")
        self.model.generate.return_value = "{}"
        name, goal = direct(self.model, self.opts, turns, "", 1)
        self.assertNotIn(name, ["Kyle", "Chip"])
        self.assertIn("button", goal)
        self.assertEqual(self.model.generate.call_count, 2)

    def test_director_rotation_and_finish(self):
        self.model.generate.return_value = '{"speaker":"Susan","objective":"sell it"}'
        for budget in range(6, 26):
            turns = []
            for remaining in range(budget, 0, -1):
                name, _ = direct(self.model, self.opts, turns, "", remaining)
                if turns:
                    self.assertNotEqual(name, turns[-1]["speaker"])
                turns.append({"speaker": name})
            self.assertEqual(turns[-2]["speaker"], "Susan")
            self.assertIn(turns[-1]["speaker"], {"Walter", "Chip"})
            counts = [sum(t["speaker"] == n for t in turns[:-2]) for n in GOALS]
            self.assertLessEqual(max(counts) - min(counts), 2)

    def test_closing_pair(self):
        self.model.generate.side_effect = ['{"line":"How much?"}',
                                           '{"line":"Cancel the trial whenever you like."}',
                                           '{"line":"Where is the button?"}',
                                           '{"line":"There is no button."}']
        pitch = Actor("Susan", self.model, self.opts).speak("pitch", [], remaining=2)
        result = self.actor.speak("callback", [pitch], remaining=1)
        self.assertEqual(result["line"], "There is no button.")
        self.assertEqual(self.model.generate.call_count, 4)

    def test_plan_round_trip(self):
        for take in ("mlx", "refined"):
            with self.subTest(take=take):
                self.check_take(take)
        for old in (ROOT / "episodes").glob("*-scenes.json"):
            read_plan(old)

    def check_take(self, take):
        path = ROOT / "pilots/S01E00" / take
        plan = read_plan(path / "S01E00-scenes.json")
        turns = json.loads((path / "transcript.json").read_text())
        self.assertEqual(set(GOALS), {t["speaker"] for t in turns})
        self.model.generate.side_effect = [json.dumps({k: t[k] for k in ("de","es")})
                                           for s in plan["scenes"] for t in s["dialogue"]]
        self.opts.seconds = 120
        self.assertEqual(export(self.model, self.opts, turns), plan)
