#!/usr/bin/env python3
"""Decode a cut with FFmpeg 5.1+ and emit JSON. Frame 0 is the first picture.

Only the first real video and first audio track are checked. Each seam is the
first incoming frame. A jump is the mean absolute change in 8-bit luma from
the previous frame at 160x90. Jumps and holds are review cues, never failures.
Audio drift over one picture fails. Peak readings use decoded samples in dBFS.
"""
import argparse
from collections import deque
from fractions import Fraction
from heapq import nlargest
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess


def ffmpeg_binary(binary):
    binary = binary or os.getenv("FFMPEG") or shutil.which("ffmpeg")
    if binary:
        return binary
    try:
        import imageio_ffmpeg
    except ImportError:
        raise ValueError("Install FFmpeg or imageio-ffmpeg, or use --ffmpeg PATH")
    return imageio_ffmpeg.get_ffmpeg_exe()


def review(diffs, seams):
    # Group consecutive near-identical pictures into inclusive frame ranges.
    runs = []
    start = 0
    for i in range(1, len(diffs) + 1):
        if i == len(diffs) or diffs[i] > 0.15:
            if i - start > 1:
                runs.append({"first": start, "last": i - 1, "frames": i - start})
            start = i
    top = nlargest(8, range(1, len(diffs)), key=diffs.__getitem__)
    diffs[0] = None
    return {
        "metric": "160x90 mean absolute luma change vs previous frame, 0-255",
        "jumps": [{"frame": i, "delta": diffs[i]} for i in top if diffs[i] > 0.15],
        "holds": nlargest(8, runs, key=lambda row: row["frames"]),
        "seams": {s: {i: diffs[i] for i in range(max(0, s - 2), min(len(diffs), s + 3))}
                  for s in seams},
    }


def decode(cmd, filters, errors):
    # showinfo and ashowinfo print fragmented lines. Separate passes prevent
    # their messages from interleaving. Each track is decoded once.
    tail = deque(maxlen=5)
    with subprocess.Popen(cmd + filters + ["-f", "null", "-"], stderr=subprocess.PIPE,
                          text=True, encoding="utf-8", errors="replace") as proc:
        for line in proc.stderr:
            if re.match(r"^(?:\[[^\]]+\] )?\[(error|fatal|panic)\]", line):
                tail.append(line.strip()[:300])
            else:
                yield line
        status = proc.wait()
    if status or tail:
        errors.append(f"FFmpeg decode failed (exit {status})")
        errors.extend(tail)


def check(args, report):
    errors, warnings = report["errors"], report["warnings"]
    cmd = [ffmpeg_binary(args.ffmpeg), "-hide_banner", "-nostdin", "-nostats",
           "-loglevel", "level+info", "-xerror", "-copyts", "-i", str(args.video.resolve())]
    video = ["-map", "0:V:0", "-fps_mode", "passthrough", "-vf",
             "showinfo=checksum=0,scale=160:90:flags=area,format=yuv420p,"
             "signalstats,metadata=mode=print:key=lavfi.signalstats.YDIF"]
    pts, diffs, sizes = [], [], set()
    fps = tick = duration = None
    has_audio = False
    for line in decode(cmd, video, errors):
        if re.search(r"Stream #0:\d+[^\n]*?: Audio:", line):
            has_audio = True
        elif "[Parsed_showinfo_" in line:
            cfg = re.search(r"config in time_base:\s*(\d+/\d+), frame_rate:\s*(\d+/\d+)", line)
            if cfg:
                tick = float(Fraction(cfg[1]))
                fps = Fraction(cfg[2]) if not cfg[2].endswith("/0") else None
            frame = re.search(r"\bpts:\s*(-?\d+)\b.*?\bs:(\d+x\d+)", line)
            if frame:
                pts.append(int(frame[1]))
                sizes.add(frame[2])
                length = re.search(r"\bduration:\s*(\d+)", line)
                duration = int(length[1]) if length else None
        elif "[Parsed_metadata_" in line and "lavfi.signalstats.YDIF=" in line:
            diffs.append(float(line.rsplit("=", 1)[1]))
    if errors:
        return
    if not pts or len(diffs) != len(pts) or not tick or not fps or len(sizes) != 1:
        errors.append("Missing video, unknown frame rate, changing size or incomplete frame metrics")
        return

    size = sizes.pop()
    period = 1 / float(fps)
    start = pts[0] * tick
    end = pts[-1] * tick + (duration * tick if duration else period)
    phase = max(abs((p - pts[0]) * tick - i * period) for i, p in enumerate(pts))
    report["video"] = dict(frames=len(pts), size=size, fps=str(fps), start_s=round(start, 6),
                           end_s=round(end, 6), max_cadence_error_ms=round(phase * 1000, 3))
    for key, actual in (("frames", len(pts)), ("size", size), ("fps", fps)):
        expected = getattr(args, key)
        if expected is not None and expected != actual:
            errors.append(f"{key}: expected {expected}, got {actual}")
    if any(a >= b for a, b in zip(pts, pts[1:])):
        errors.append("Non-increasing video timestamps")
    if phase > max(tick * 1.01, period / 2):
        (errors if args.fps else warnings).append("Irregular video cadence, review timestamps")
    for seam in args.seams:
        if not 0 < seam < len(pts):
            errors.append(f"Invalid seam {seam}, expected an incoming frame in 1..{len(pts)-1}")
    report["review"] = review(diffs, args.seams)

    report["audio"] = None
    if not has_audio:
        if not args.silent:
            errors.append("No audio track (use --silent for a silent film)")
        return

    audio = ["-map", "0:a:0", "-c:a", "pcm_f32le", "-af",
             "asettb=1/sr,ashowinfo,astats=measure_overall=Peak_level+Number_of_samples:measure_perchannel=none"]
    peak = total = None
    rates = set()
    samples = first = offset = worst_gap = 0
    for line in decode(cmd, audio, errors):
        if "[Parsed_ashowinfo_" in line:
            frame = re.search(r"\bpts:\s*(-?\d+).*?\brate:(\d+) nb_samples:(\d+)", line)
            if frame:
                position, rate, count = map(int, frame.groups())
                rates.add(rate)
                if not samples:
                    first = position
                offset = position - first - samples
                worst_gap = max(worst_gap, abs(offset))
                samples += count
        elif "[Parsed_astats_" in line:
            if "Peak level dB:" in line:
                peak = float(line.split()[-1])
            if "Number of samples:" in line:
                total = int(float(line.split()[-1]))
    if not samples or samples != total:
        errors.append(f"Incomplete audio metrics ({samples} of {total} samples)")
        return
    if len(rates) != 1:
        errors.append("Audio sample rate changed during playback")
        return
    rate = rates.pop()
    if args.rate and rate != args.rate:
        errors.append(f"rate: expected {args.rate}, got {rate}")
    if peak is None or math.isnan(peak) or peak == math.inf:
        errors.append("Missing or invalid audio peak")
        peak = None
    elif peak == -math.inf:
        warnings.append("Audio track contains only silence")
        peak = None
    elif peak >= 0:
        warnings.append("Sample peak reaches or exceeds 0 dBFS, inspect for clipping")
    # Compare sample-count duration and the actual presentation timeline. AAC
    # padding is common, so allow up to one video frame of difference.
    a_start, a_end = first / rate, (first + samples) / rate
    report["audio"] = dict(rate=rate, samples_per_channel=samples, peak_dbfs=peak,
                           start_s=round(a_start, 6), end_s=round(a_end + offset / rate, 6))
    checks = dict(start=a_start - start, sample_end=a_end - end,
                  timestamp_end=a_end + offset / rate - end, max_audio_drift=worst_gap / rate)
    report["audio_minus_video_ms"] = {k: round(v * 1000, 3) for k, v in checks.items()}
    for key, delta in checks.items():
        if abs(delta) > period + 1e-9:
            errors.append(f"{key} exceeds one frame ({delta * 1000:+.3f} ms)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--fps", help="exact integer or fraction, e.g. 24000/1001")
    parser.add_argument("--frames", type=int)
    parser.add_argument("--size", help="WIDTHxHEIGHT")
    parser.add_argument("--rate", type=int, help="expected sample rate in Hz")
    parser.add_argument("--silent", action="store_true", help="allow a missing audio track")
    parser.add_argument("--seams", type=int, nargs="+", default=[], help="zero-based incoming frames")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--ffmpeg", help="binary path, overrides FFMPEG and PATH")
    args = parser.parse_args()
    report = dict(file=str(args.video), errors=[], warnings=[])
    try:
        if not args.video.is_file():
            raise ValueError("Input must be an existing video file")
        if args.fps is not None:
            args.fps = Fraction(args.fps)
        if any(x is not None and x <= 0 for x in (args.fps, args.frames, args.rate)):
            raise ValueError("Frame rate, frame count and sample rate must be positive")
        check(args, report)
    except (OSError, RuntimeError, ValueError, ArithmeticError) as exc:
        report["errors"].append(str(exc))
    report["ok"] = not report["errors"]
    if args.report:
        try:
            if args.report.resolve() == args.video.resolve() or (
                    args.video.exists() and args.report.exists() and args.report.samefile(args.video)):
                raise ValueError("The report must be separate from the video")
            with args.report.open("x", encoding="utf-8") as fp:
                fp.write(json.dumps(report, indent=2) + "\n")
        except (OSError, ValueError) as exc:
            report["errors"].append(f"Cannot write report: {exc}")
            report["ok"] = False
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
