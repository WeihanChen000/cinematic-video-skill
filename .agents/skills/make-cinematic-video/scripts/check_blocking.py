"""Check staged handoffs on a bake_path plan. This tests centers, not performance."""
import argparse
import json
from pathlib import Path

from bake_path import axes, prepare, project, require


def windows(plan, watch):
    beats = plan.get("handoffs")
    require(isinstance(beats, list) and beats, "Add a nonempty handoffs array to the original plan")
    for n, beat in enumerate(beats, 1):
        require(isinstance(beat, dict), f"#{n}: expected an object")
        require(set(beat) <= {"mode","from","to","cue","read","end","overlap","hidden","note"},
                f"#{n}: unknown handoff field")
        mode = beat["mode"]
        a, b = beat["from"], beat["to"]
        cue, read, end = beat["cue"], beat["read"], beat["end"]
        require(mode in ("shared", "look", "sound"), f"#{n}: expected shared, look or sound")
        require(isinstance(a, str) and a.strip() and a != b and b in watch
                and (mode == "sound" or a in watch), f"#{n}: check from, to and watch IDs")
        tag = f"#{n} {a} -> {b} ({mode})"
        require(all(type(t) is int for t in (cue, read, end))
                and 0 <= cue <= read < end <= plan["frames"],
                f"{tag}: require 0 <= cue <= read < end <= frames")
        overlap = beat.get("overlap", 1 if mode == "shared" else 0)
        require(type(overlap) is int and (1 <= overlap <= read - cue + 1
                if mode == "shared" else overlap == 0), f"{tag}: invalid overlap")
        first = read + 1 - overlap if mode == "shared" else read
        if mode != "sound":
            yield tag, a, cue, read + 1 if mode == "shared" else cue + 1, True
        if "hidden" in beat:
            span = beat["hidden"]
            require(isinstance(span, list) and len(span) == 2 and all(type(f) is int for f in span)
                    and 0 <= span[0] < span[1] <= first, f"{tag}: invalid hidden interval")
            yield tag, b, *span, False
        yield tag, b, first, end, True


def check(plan):
    shot, objects, watch, blockers = prepare(plan)
    boxes = {k: objects[k]["size"] for k in blockers}
    scales = [shot["lens"] * max(shot["size"]) / (36 * n) for n in shot["size"]]

    def status(key, frame):
        _, eye, aim = shot["camera"][frame]
        centers = {}
        for k in (key, *blockers):
            rows = objects[k]["keys"]
            centers[k] = rows[frame if len(rows) > 1 else 0][1]
        return project(key, eye, axes(eye, aim, frame), scales, centers, boxes)[3]

    errors = []
    for tag, key, start, end, visible in windows(plan, watch):
        expected = "visible" if visible else "hidden"
        for f in range(start, end):
            actual = status(key, f)
            if (actual == "visible") != visible:
                errors.append(f"{tag}: {key} expected {expected} in [{start},{end}), "
                              f"first mismatch frame {f} ({f / shot['fps']:.3f}s): {actual}")
                break
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path, help="Original plan including handoffs")
    args = parser.parse_args()
    try:
        plan = json.loads(args.plan.read_text(encoding="utf-8-sig"))
        errors = check(plan)
    except (KeyError, TypeError, ValueError, OverflowError, OSError) as exc:
        parser.error(f"Invalid plan or missing field: {exc}")
    if errors:
        for line in errors:
            print(line)
        return 1
    print(f"PASS: {len(plan['handoffs'])} handoffs, center visibility only. "
          "Review silhouettes, eyelines, timing and sound in playback.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
