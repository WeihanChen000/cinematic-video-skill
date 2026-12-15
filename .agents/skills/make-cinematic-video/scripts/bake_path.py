"""Bake a fixed-lens Z-up blockout to integer frames and audit center visibility.

Usage: python -B bake_path.py input.json NEW_DIRECTORY
Optional plan keys: ease (linear or smooth), watch (IDs, default all),
occluders (IDs of opaque, axis-aligned boxes, default none).
"""
import argparse
import csv
import json
import math
from pathlib import Path

NEAR = 0.01


def require(ok, message):
    if not ok:
        raise ValueError(message)


def number(x):
    return type(x) in (int, float) and math.isfinite(x)


def vector(v):
    return isinstance(v, list) and len(v) == 3 and all(map(number, v))


def bake(rows, name, count, smooth, camera=False):
    require(isinstance(rows, list) and rows, f"{name}: missing keyframes")
    last = -1
    for row in rows:
        require(isinstance(row, list) and len(row) == (3 if camera else 2)
                and all(map(vector, row[1:])), f"{name}: malformed keyframe")
        f = row[0]
        require(type(f) is int and last < f < count and (last >= 0 or f == 0),
                f"{name}: start at 0, then use increasing frame numbers below {count}")
        last = f
    require(not camera or last == count - 1, "Key the last camera frame")
    if len(rows) == 1:
        return rows  # Static objects need no additional keys.
    result = []
    for start, end in zip(rows, rows[1:]):
        result.append(start)
        for f in range(start[0] + 1, end[0]):
            t = (f - start[0]) / (end[0] - start[0])
            if smooth:
                t = t * t * (3 - 2 * t)
            result.append([f] + [[(1 - t) * a + t * b for a, b in zip(p, q)]
                                 for p, q in zip(start[1:], end[1:])])
    result.extend([f, *rows[-1][1:]] for f in range(last, count))
    return result


def axes(eye, aim, frame):
    x, y, z = (a - b for a, b in zip(aim, eye))
    length, flat = math.hypot(x, y, z), math.hypot(x, y)
    require(math.isfinite(length) and length > 0.015 and flat > 0.005 * length,
            f"Frame {frame}: camera coincides with aim or risks a vertical flip")
    # TRACK_NEGATIVE_Z / UP_Y. Right = forward cross world Z.
    forward = (x / length, y / length, z / length)
    right = (y / flat, -x / flat, 0)
    up = (right[1] * forward[2], -right[0] * forward[2], flat / length)
    return forward, right, up


def prepare(plan):
    fps, count, size, lens = (plan[key] for key in ("fps", "frames", "size", "lens"))
    require(type(fps) is int and 1 <= fps <= 240, "fps must be an integer in 1..240")
    require(type(count) is int and 2 <= count <= 1048575, "Invalid frame count")
    require(isinstance(size, list) and len(size) == 2
            and all(type(n) is int and 16 <= n <= 8192 and n % 2 == 0 for n in size),
            "Use two even pixel dimensions in 16..8192")
    require(number(lens) and 1 <= lens <= 400, "Expected lens in 1..400 mm")
    ease = plan.get("ease", "linear")
    require(ease in ("linear", "smooth"), "ease must be linear or smooth")
    require(isinstance(plan["objects"], list), "objects must be an array")
    objects = {}
    for obj in plan["objects"]:
        key = obj["id"]
        require(isinstance(key, str) and key.strip() and len(key.encode()) <= 60
                and key not in ("Camera", "Look", "Key") and key not in objects,
                f"Invalid, reserved or duplicate object ID: {key!r}")
        require(obj["shape"] in ("box", "cylinder", "sphere"), f"{key}: unknown shape")
        require(vector(obj["size"]) and min(obj["size"]) > 0, f"{key}: invalid dimensions")
        rgb = obj.get("rgb", [0.55] * 3)
        require(vector(rgb) and all(0 <= x <= 1 for x in rgb), f"{key}: invalid rgb")
        objects[key] = obj
    watch = plan.get("watch", list(objects))
    blockers = plan.get("occluders", [])
    for name, ids in (("watch", watch), ("occluders", blockers)):
        require(isinstance(ids, list) and all(isinstance(k, str) and k in objects for k in ids)
                and len(set(ids)) == len(ids), f"{name} must list unique known object IDs")
    require(all(objects[k]["shape"] == "box" for k in blockers), "Only boxes can occlude")
    camera = bake(plan["camera"], "camera", count, ease == "smooth", camera=True)
    for frame, eye, aim in camera:
        axes(eye, aim, frame)
    for key, obj in objects.items():
        obj["keys"] = bake(obj["keys"], key, count, ease == "smooth")
    shot = dict(fps=fps, frames=count, size=size, lens=lens, camera=camera,
                objects=list(objects.values()))
    return shot, objects, watch, blockers


def entry(eye, ray, center, size, near):
    """Intersect eye + t * ray with three box slabs, clipped to the target segment."""
    lo, hi = near, 1.0
    for p, d, c, width in zip(eye, ray, center, size):
        a, b = c - p - width / 2, c - p + width / 2
        if d == 0:
            if not a <= 0 <= b:
                return math.inf
        else:
            lo, hi = max(lo, min(a / d, b / d)), min(hi, max(a / d, b / d))
            if lo > hi:
                return math.inf
    return lo


def project(key, eye, basis, scales, centers, boxes):
    ray = [p - e for p, e in zip(centers[key], eye)]
    depth, x, y = (sum(a * b for a, b in zip(ray, axis)) for axis in basis)
    if depth < NEAR:
        return "", "", depth, "behind"
    u, v = 0.5 + scales[0] * x / depth, 0.5 - scales[1] * y / depth
    if not (0 <= u <= 1 and 0 <= v <= 1):
        return u, v, depth, "outside"
    distance, status = 1.0, "visible"
    for name, size in boxes.items():
        if name != key:
            t = entry(eye, ray, centers[name], size, NEAR / depth)
            if t < distance:
                distance, status = t, f"blocked:{name}"
    return u, v, depth, status


def report(file, shot, objects, watch, blockers):
    writer = csv.writer(file)
    writer.writerow(["frame", "time", "id", "u", "v", "depth", "status", "camera_speed_m_s"])
    # Blender AUTO with square pixels and a 36 mm sensor on the longer edge.
    size, fps = shot["size"], shot["fps"]
    scales = [shot["lens"] * max(size) / (36 * n) for n in size]
    boxes = {k: objects[k]["size"] for k in blockers}
    runs = {k: [] for k in watch}
    previous = shot["camera"][0][1]
    for f, eye, aim in shot["camera"]:
        basis = axes(eye, aim, f)
        speed = math.dist(previous, eye) * fps
        previous = eye
        centers = {k: o["keys"][f if len(o["keys"]) > 1 else 0][1] for k, o in objects.items()}
        for key in watch:
            u, v, depth, state = project(key, eye, basis, scales, centers, boxes)
            writer.writerow([f, f / fps, key, u, v, depth, state, speed])
            spans = runs[key]
            if spans and spans[-1][2] == state:
                spans[-1][1] = f
            else:
                spans.append([f, f, state])
    for key, spans in runs.items():
        print(key, " | ".join(f"{a}-{b} {state}" for a, b, state in spans))


def write_audit(out, shot, objects, watch, blockers):
    """Store the exact integer-frame path used for the visibility report."""
    with (out / "shot.json").open("x", encoding="utf-8") as file:
        json.dump(shot, file, allow_nan=False, separators=(",", ":"))
    with (out / "report.csv").open("x", encoding="utf-8-sig", newline="") as file:
        report(file, shot, objects, watch, blockers)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("out", type=Path, help="New output directory")
    args = parser.parse_args()
    try:
        plan = json.loads(args.plan.read_text(encoding="utf-8-sig"))
        shot, objects, watch, blockers = prepare(plan)
        args.out.mkdir(parents=True, exist_ok=False)
        write_audit(args.out, shot, objects, watch, blockers)
    except (KeyError, TypeError, ValueError, OverflowError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
