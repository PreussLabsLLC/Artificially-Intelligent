"""Exercise scene-plan motion with the production rigs, without loading models."""
from itertools import groupby
from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
from render_scene_plan import FPS, RATE, actors, frame_states, idle_track
from export_web_episode import scene_layers


class IdleTests(unittest.TestCase):
    def test_blink_spacing_and_gesture_envelopes(self):
        count = FPS * 90
        track = list(idle_track([], count))
        self.assertEqual(track, list(idle_track([], count)))
        self.assertEqual(len(track), count)
        blinks, moves = zip(*track)
        self.assertEqual(set(blinks), {None, "Walter", "Susan", "Kyle"})
        self.assertEqual({name for name, _ in moves}, {None, "Walter", "Susan", "Kyle", "Chip"})
        for name, samples in groupby(blinks):
            if name:
                self.assertEqual(len(list(samples)), 3)
        for i, (blink, (name, level)) in enumerate(track):
            if blink:
                self.assertNotEqual(blink, name)
                self.assertTrue(set(blinks[i:i+10]) <= {None, blink})
            self.assertLessEqual(abs(level - moves[i-1][1]), 1)

    def test_respect_dialogue_and_scripted_business(self):
        cue = dict(speaker="Susan", acting={"Walter": "stare"},
                   start_sample=0, end_sample=RATE*30)
        for blink, (moving, _) in idle_track([cue], FPS*30):
            self.assertTrue({blink, moving}.isdisjoint({"Susan", "Walter"}))

    def test_movement_changes_only_the_selected_rig(self):
        rest = (None, (None, 0))
        for name in ("Kyle", "Walter", "Susan", "Chip"):
            cast = {name: 400}
            neutral = actors(cast, None, "X", {}, rest)
            moving = (None, (name, 5))
            self.assertNotEqual(neutral, actors(cast, None, "X", {}, moving))
            self.assertEqual(neutral, actors(cast, None, "X", {}, (None, ("other", 5))))
            self.assertEqual(actors(cast, name, "A", {}, rest),
                             actors(cast, name, "A", {}, moving))

    def test_web_and_video_share_rigs(self):
        cast = {"Susan": 135, "Walter": 355, "Kyle": 565, "Chip": 800}
        plan = dict(scenes=[dict(set="office", cast=cast)], cards={"a": ["Test", "", ""]}, title="Title")
        timeline = [dict(scene=0, card="a", start_sample=0, end_sample=RATE*10)]
        layers = scene_layers(plan, {"timeline": timeline}, FPS*10)
        for state, frame in zip(frame_states(timeline, FPS*10), layers, strict=True):
            svg = actors(cast, None, "X", {}, state[5])
            self.assertEqual(svg, "".join(frame[2:6]))
            ElementTree.fromstring("<svg>" + svg + "</svg>")
