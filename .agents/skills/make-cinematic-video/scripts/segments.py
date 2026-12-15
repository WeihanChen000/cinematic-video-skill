"""Plan overlapping whitebox references and gapless trims without rendering.

All intervals are zero-based [start, end). A trim is the portion to KEEP
within the reference. Seconds are exact rational strings. Sample positions
use the master clock, rounded to nearest (ties to even) at each boundary.
"""
import argparse
import json
from decimal import Decimal
from fractions import Fraction
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def ratio(value, label):
    try:
        if isinstance(value, bool):
            raise ValueError
        result = Fraction(str(value))
        if result <= 0:
            raise ValueError
        return result
    except (ValueError, ZeroDivisionError):
        raise ValueError(f"{label} must be a positive number or fraction") from None


def plan(data):
    require(isinstance(data, dict), "Input must be a JSON object")
    fps = ratio(data["fps"], "fps")
    limit = ratio(data["max_seconds"], "max_seconds")
    frames, rate, handles = data["frames"], data["rate"], data["handles"]
    for label, value, minimum in (("frames", frames, 1), ("rate", rate, 1),
                                  ("handles", handles, 0)):
        require(type(value) is int and value >= minimum, f"{label} must be an integer >= {minimum}")
    cuts = data["cuts"]
    require(isinstance(cuts, list) and all(type(k) is int for k in cuts),
            "cuts must be a list of integer frames")
    points = [0, *cuts, frames]
    require(all(a < b for a, b in zip(points, points[1:])),
            "cuts must be strictly increasing and inside (0, frames)")
    events = data.get("events", [])
    require(isinstance(events, list), "events must be a list")
    for i, event in enumerate(events):
        require(isinstance(event, dict) and type(event.get("frame")) is int
                and 0 <= event["frame"] < frames, f"events[{i}] needs a frame in [0, {frames})")
        require(isinstance(event.get("action"), str) and event["action"].strip(),
                f"events[{i}] needs a nonempty action")
    events = sorted(events, key=lambda e: e["frame"])

    def sample(frame):
        return round(frame * rate / fps)

    segments = []
    for index, (a, b) in enumerate(zip(points, points[1:]), 1):
        lo, hi = max(0, a - handles), min(frames, b + handles)
        duration = (hi - lo) / fps
        require(duration <= limit,
                f"Segment {index} reference [{lo}, {hi}) including handles is "
                f"{hi-lo} frames ({duration}s), above {limit}s. Adjust cuts or handles.")
        cues = []
        for event in events:
            f = event["frame"]
            if lo <= f < hi:
                cues.append(dict(frame=f, action=event["action"], local_frame=f-lo,
                                 local_seconds=str((f-lo) / fps), sample=sample(f),
                                 local_sample=sample(f)-sample(lo),
                                 handle="before" if f < a else "after" if f >= b else None))
        segments.append(dict(index=index, reference=[lo, hi], keep=[a, b], trim=[a-lo, b-lo],
                             reference_samples=[sample(lo), sample(hi)],
                             keep_samples=[sample(a), sample(b)],
                             trim_samples=[sample(a)-sample(lo), sample(b)-sample(lo)],
                             duration_seconds=str(duration), events=cues))
    return dict(fps=str(fps), frames=frames, rate=rate, samples=sample(frames),
                handles=handles, max_seconds=str(limit), segments=segments)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        result = plan(json.loads(args.input.read_text(encoding="utf-8-sig"), parse_float=Decimal))
        with args.output.open("x", encoding="utf-8") as target:
            json.dump(result, target, ensure_ascii=False, indent=2)
            target.write("\n")
        print(f"Planned {len(result['segments'])} segments for {result['frames']} master frames.")
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
