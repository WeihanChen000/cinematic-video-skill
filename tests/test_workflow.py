"""Run from the repository root with python -B -m unittest discover -s tests -v."""
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".agents" / "skills"
FILM = BASE / "make-cinematic-video"
CAMERA = BASE / "design-camera-motion"
TOOLS = FILM / "scripts"
FFMPEG = os.environ.get("FFMPEG") or shutil.which("ffmpeg")


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


class WorkflowTests(unittest.TestCase):
    """Test the public command-line interfaces in a fresh directory per test."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="camera check ")
        self.addCleanup(temporary.cleanup)
        self.work = Path(temporary.name)

    def save(self, name, data):
        path = self.work / name
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def execute(self, *args, failure=None):
        result = subprocess.run(
            [str(item) for item in args], cwd=self.work, capture_output=True,
            env={**os.environ, "PYTHONUTF8": "1"}, timeout=60,
            text=True, encoding="utf-8", errors="replace",
        )
        log = result.stdout + result.stderr
        if failure is None:
            self.assertEqual(result.returncode, 0, log)
        else:
            self.assertNotEqual(result.returncode, 0, log)
            self.assertIn(failure, log)
        return result.stdout

    def tool(self, name, *args, failure=None):
        return self.execute(sys.executable, "-B", TOOLS / name, *args, failure=failure)

    def test_reveal_frame_and_duration(self):
        self.tool(ROOT / "examples/try_camera.py", "takes")
        for label, start in [("A", 24), ("B", 48)]:
            path = self.work / "takes" / label
            with (path / "report.csv").open(encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual([int(r["frame"]) for r in rows], list(range(120)))
            self.assertEqual([r["status"] for r in rows],
                             ["blocked:Column"] * start + ["visible"] * (120 - start))
            self.assertEqual(float(rows[start]["time"]), start / 24)
            self.assertEqual(len(read(path / "shot.json")["camera"]), 120)

    def test_delayed_reveal_with_final_hold(self):
        self.tool("bake_path.py", ROOT / "examples/reveal-hold.json", "C")
        base = read(FILM / "references/reveal.json")
        shot = read(self.work / "C/shot.json")
        for frame in [0, -1]:
            self.assertEqual(shot["camera"][frame], base["camera"][frame])
        with (self.work / "C/report.csv").open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 120)
        self.assertEqual([int(r["frame"]) for r in rows if r["status"] == "visible"],
                         list(range(48, 120)))
        speeds = [float(row["camera_speed_m_s"]) for row in rows]
        self.assertAlmostEqual(max(speeds), 0.600945, places=5)
        self.assertGreater(speeds[107], 0)
        self.assertEqual(speeds[108:], [0.0] * 12)
        self.assertTrue(all(k[1:] == shot["camera"][-1][1:] for k in shot["camera"][107:]))

    def test_standalone_camera_matches(self):
        for folder in (FILM, CAMERA):
            self.tool(folder / "scripts/bake_path.py", folder / "references/reveal.json", folder.name)
        for asset in ("report.csv", "shot.json"):
            self.assertEqual((self.work / CAMERA.name / asset).read_bytes(),
                             (self.work / FILM.name / asset).read_bytes())

    def test_failed_camera_plan_is_not_written(self):
        plan = read(FILM / "references/reveal.json")
        plan["camera"][0][2] = plan["camera"][0][1]
        self.tool("bake_path.py", self.save("bad.json", plan), "out", failure="camera coincides")
        self.assertFalse((self.work / "out").exists())

    def test_no_overwrite(self):
        self.save("shot.json", {"saved": True})
        self.tool("bake_path.py", FILM / "references/reveal.json", ".", failure="error:")
        self.assertEqual(read(self.work / "shot.json"), {"saved": True})

    def test_relay(self):
        log = self.tool("check_blocking.py", FILM / "references/relay.json")
        self.assertIn("PASS: 2 handoffs", log)

    def test_premature_reveal_is_detected(self):
        plan = read(FILM / "references/relay.json")
        plan["handoffs"][1]["hidden"][1] = 55
        self.tool("check_blocking.py", self.save("early.json", plan),
                  failure="first mismatch frame 54")

    def test_overlap_has_one_owner(self):
        data = dict(fps=24, frames=120, rate=48000, handles=4, cuts=[60], max_seconds=3,
                    events=[dict(frame=60, action="change focus")])
        self.tool("segments.py", self.save("plan.json", data), "segments.json")
        parts = read(self.work / "segments.json")["segments"]
        self.assertEqual([p["reference"] for p in parts], [[0,64], [56,120]])
        self.assertEqual([p["keep"] for p in parts], [[0,60], [60,120]])
        self.assertEqual([p["events"][0]["handle"] for p in parts], ["after", None])
        self.assertEqual([p["keep_samples"] for p in parts], [[0,120000], [120000,240000]])

    def test_extra_handles_count_toward_time_limit(self):
        plan = dict(fps=24, frames=120, rate=48000, handles=4, cuts=[60], max_seconds="5/2")
        self.tool("segments.py", self.save("long.json", plan), "out.json",
                  failure="including handles")
        self.assertFalse((self.work / "out.json").exists())

    def test_timeline_hole_is_detected(self):
        self.tool("timeline.py", "init", "edit.json")
        self.save("scene.html", {})
        edit = read(self.work / "edit.json")
        edit["shots"][1]["start"] += 1
        self.tool("timeline.py", "plan", self.save("gap.json", edit), failure="Gap or overlap")

    def test_hold_across_beats_keeps_the_rebound_on_time(self):
        # Use the actual score shipped in the editing exercise.
        guide = (FILM / "references/impact.md").read_text(encoding="utf-8")
        score = json.loads(guide.split("~~~json\n", 1)[1].split("\n~~~", 1)[0])
        edit = dict(fps=24, rate=48000, frames=96, shots=[
            dict(id=f"shot-{start}", start=start, frames=count, local=0)
            for start, count in [(0, 12), (12, 12), (24, 12), (36, 60)]
        ])
        self.tool("cues.py", self.save("edit.json", edit),
                  self.save("score.json", score), "events.json")
        hold, rebound = read(self.work / "events.json")
        self.assertEqual((hold["frame"], hold["release_frame"]), (36, 72))
        self.assertEqual((hold["shot"], rebound["shot"]), ("shot-36", "shot-36"))
        self.assertEqual((rebound["frame"], rebound["local_frame"]), (72, 36))
        self.assertEqual((hold["end_sample"], rebound["sample"]), (144000, 144000))

    def test_tempo_change_and_audio_clock(self):
        self.tool("timeline.py", "init", "edit.json", "--fps", "24", "--rate", "48000")
        score = dict(tempo=[dict(beat=0, bpm=120), dict(beat=4, bpm=60)],
                     events=[dict(id="a", beat=4), dict(id="b", beat=5)])
        self.tool("cues.py", "edit.json", self.save("score.json", score), "events.json")
        events = read(self.work / "events.json")
        self.assertEqual([(e["frame"], e["sample"]) for e in events],
                         [(48,96000), (72,144000)])

    @unittest.skipUnless(FFMPEG, "Set FFMPEG or put ffmpeg on PATH to test video decoding")
    def test_video_checks_positive_and_negative(self):
        self.execute(FFMPEG, "-nostdin", "-v", "error", "-f", "lavfi", "-i",
                     "testsrc2=size=160x90:rate=24:duration=1", "-f", "lavfi", "-i",
                     "sine=frequency=440:sample_rate=48000:duration=1",
                     "-c:v", "ffv1", "-c:a", "pcm_s16le", "fixture.mkv")
        args = ["check_cut.py", "fixture.mkv", "--size", "160x90", "--fps", "24", "--rate", "48000"]
        report = json.loads(self.tool(*args, "--frames", "24"))
        self.assertTrue(report["ok"])
        self.assertEqual(report["audio"]["samples_per_channel"], 48000)
        self.tool(*args, "--frames", "25", failure="frames: expected 25, got 24")


if __name__ == "__main__":
    unittest.main()
