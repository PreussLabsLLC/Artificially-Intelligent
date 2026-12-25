import unittest
from unittest.mock import Mock, patch

from agents import episodes as ep


class EpisodesTest(unittest.TestCase):
    def setUp(self):
        self.draft = dict(id="S01E06", title="Test", premise="Printer fire",
                          cast=["Walter","Chip"], seconds=60, mode="interactive", turns=[])

    def test_limits_and_paths(self):
        self.assertEqual(ep.validate(self.draft), self.draft)
        for field, value in [("id","../abc"), ("cast",[]), ("cast",["Walter","Walter"]),
                             ("seconds",-1), ("turns",[{"speaker":"Susan","line":"No"}])]:
            with self.assertRaises(ValueError):
                ep.validate({**self.draft, field:value})
        for path in ["/cuts/../../agent.sh", "/cuts/S01E06-" + "a"*32 + "/render.log"]:
            with self.assertRaises(ValueError):
                ep.job_file(path)

    def test_direction_and_profiles(self):
        model = Mock()
        model.generate.side_effect = ['{"speaker":"Chip","tactic":"Audit the printer"}',
                                      '{"line":"Paper jam.,","gesture":"thinking"}']
        profiles = ep.personality.profiles()
        profiles["Chip"] = dict(profiles["Chip"], Motivation="Count beans")
        with patch.object(ep.personality,"profiles",return_value=profiles):
            result = ep.write(model, self.draft, "Offer a refund")
        self.assertEqual(result, dict(speaker="Chip",line="Paper jam.",gesture="thinking"))
        self.assertIn("Count beans",model.generate.call_args.args[1])
        self.assertIn("Offer a refund",model.generate.call_args.args[3])

    def test_writer_and_subtitles(self):
        model = Mock()
        model.generate.side_effect = ['{"speaker":"Walter","line":"Try water."}',
                                      '{"de":"Versuch Wasser.","es":"Prueba agua."}']
        self.draft["mode"]="writer"
        self.draft["turns"].append(ep.write(model,self.draft))
        script = ep.plan(model,self.draft,lambda _:None)
        self.assertEqual(script["scenes"][0]["dialogue"][0]["es"],"Prueba agua.")
        self.assertEqual(list(script["scenes"][0]["cast"]), self.draft["cast"])
        self.assertEqual([call.args[0] for call in model.generate.call_args_list],["Writer","Subtitles"])

    def test_render_guard(self):
        jobs = ep.Renders()
        with self.assertRaises(ValueError):
            jobs.start(self.draft)
        jobs.process = Mock()
        jobs.process.poll.return_value = None
        with self.assertRaises(ep.RenderBusy):
            jobs.start(self.draft)

    def test_silent_outro_reserves_final_hold(self):
        episode = ep.SEASON[5]
        self.draft.update(cast=list(ep.ACTIONS), premise=episode["premise"])
        self.assertEqual(ep.beat_for(self.draft, 11, 12), 2)
        self.draft["turns"] = [dict(speaker="Chip", line="Terms apply.", gesture="")]
        provider = Mock()
        provider.generate.return_value = '{"de":"Bedingungen gelten.","es":"Se aplican condiciones."}'
        script = ep.plan(provider, self.draft, lambda _:None)
        self.assertEqual(script["scenes"][-1]["tail_seconds"], 5)
        self.draft["premise"] = "An unrelated story"
        self.assertFalse(ep.silent_ending(self.draft))

    def test_reject_unlisted_cast_and_normalize(self):
        with self.assertRaises(ValueError):
            ep.line({"speaker":"Kyle", "line":"Hello"}, ["Walter"])
        self.assertEqual(ep.line(dict(speaker="Chip",line="Yes.,",gesture="stare"),["Chip"]),
                         dict(speaker="Chip",line="Yes.",gesture=""))

    def test_web_cut_paths_and_output(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory

        draft = {**self.draft, "turns": [{"speaker":"Walter", "line":"Coffee."}]}
        with TemporaryDirectory() as temp, patch.object(ep, "OUTPUT", Path(temp)), \
                patch.object(ep.subprocess, "Popen"):
            with self.assertRaises(ValueError):
                ep.Renders().start(draft, "../bad")
            for output in ("mp4", "web-build"):
                job = ep.Renders().start(draft, output)
                self.assertEqual(ep.output_format(Path(temp) / job), output)
            base = f"/cuts/{job}/"
            for name in ep.WEB_FILES:
                self.assertEqual(ep.job_file(base + "web-build/" + name + "?v=4"),
                                 Path(temp) / job / "web-build" / name)
            for name in ("web-build/../draft.json", "web-build/render.log", "episodeXmp4", "format"):
                with self.assertRaises(ValueError):
                    ep.job_file(base + name)
