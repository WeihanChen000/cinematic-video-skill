"""Screen translating proxies at integer frames using world-axis bounding boxes.

python -B check_parts.py parts.json
Use a bake_path plan with material per object and optional envelope [minXYZ,maxXYZ].
contacts and allow_overlap contain [idA,idB,start,end] with end excluded.
Default tolerance_m is 0.0001 per axis. Edge and corner contact count.
Exit 0 = clear at this sampling, 1 = inspect flagged frames, 2 = invalid input.
No mesh, rotation, subframe or physical fit certification. All distances in metres.
"""
import argparse
from itertools import combinations
import json
from pathlib import Path

from bake_path import number, prepare, require, vector


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"Duplicate JSON field: {key}")
        result[key] = value
    return result


def fields(record, allowed, where):
    require(isinstance(record, dict), f"{where}: expected an object")
    extra = set(record) - set(allowed.split()) - {"meta"}
    require(not extra, f"{where}: unsupported fields {sorted(extra)}")
    require(isinstance(record.get("meta", {}), dict), f"{where}: meta must be an object")


def rules_for(plan, objects):
    rules = {}
    for kind in ("contacts", "allow_overlap"):
        rows = plan.get(kind, [])
        require(isinstance(rows, list), f"{kind}: expected an array")
        for row in rows:
            require(isinstance(row, list) and len(row) == 4, f"{kind}: use [idA,idB,start,end]")
            a, b, start, end = row
            require(all(isinstance(k, str) and k in objects for k in (a, b)) and a != b,
                    f"{kind}: expected two different known IDs in {row}")
            require(type(start) is type(end) is int and 0 <= start < end <= plan["frames"],
                    f"{kind}: invalid [start,end) in {row}")
            pair = tuple(sorted((a, b)))
            spans = rules.setdefault(pair, [])
            require(all(end <= lo or start >= hi for lo, hi, _ in spans),
                    f"{kind}: overlapping rules for {pair} in [{start},{end})")
            spans.append((start, end, kind))
    return rules


def inspect(plan):
    fields(plan, "fps frames size lens camera ease objects watch occluders "
           "contacts allow_overlap tolerance_m", "plan")
    tol = plan.get("tolerance_m", 0.0001)
    require(number(tol) and tol >= 0, "tolerance_m must be finite and nonnegative")
    require(isinstance(plan["objects"], list) and plan["objects"], "Expected at least one part")
    for i, obj in enumerate(plan["objects"]):
        fields(obj, "id shape size keys rgb material envelope", f"objects[{i}]")
        key = obj["id"]
        require(isinstance(obj.get("material"), str) and obj["material"].strip(),
                f"{key}: supply a nonempty material name")
        if "envelope" in obj:
            box = obj["envelope"]
            require(isinstance(box, list) and len(box) == 2 and all(map(vector, box))
                    and all(a < b for a, b in zip(*box)), f"{key}: invalid envelope [minXYZ,maxXYZ]")

    shot, objects, _, _ = prepare(plan)
    rules = rules_for(plan, objects)
    halves = {k: [n / 2 for n in obj["size"]] for k, obj in objects.items()}
    pairs = [(a, b, [u + v for u, v in zip(halves[a], halves[b])], rules.get((a, b), ()))
             for a, b in combinations(sorted(objects), 2)]
    issues = {}

    def flag(reason, ids, distance):
        key = (reason, *ids)
        if key not in issues:
            issues[key] = [frame, distance, 0]
        issues[key][2] += 1

    for frame in range(shot["frames"]):
        centers = {}
        for name, obj in objects.items():
            keys = obj["keys"]
            center = centers[name] = keys[frame if len(keys) > 1 else 0][1]
            if "envelope" in obj:
                low, high = obj["envelope"]
                excess = max(max(lo - c, c - hi) + h
                             for lo, hi, c, h in zip(low, high, center, halves[name]))
                if excess > tol:
                    flag("outside envelope", [name], excess)
        for a, b, (hx, hy, hz), spans in pairs:
            x, y, z = centers[a]
            u, v, w = centers[b]
            # Positive: largest axis gap. Negative: shortest separating translation.
            gap = max(abs(x - u) - hx, abs(y - v) - hy, abs(z - w) - hz)
            active = next((kind for lo, hi, kind in spans if lo <= frame < hi), None) if spans else None
            if gap < -tol and active != "allow_overlap":
                flag("overlap", [a, b], -gap)
            elif gap > tol and active == "contacts":
                flag("contact gap", [a, b], gap)

    print(f"AABB: {len(objects)} parts, {shot['frames']} integer frames, axis tolerance {tol:g} m")
    for (reason, *ids), (first, distance, count) in list(issues.items())[:20]:
        print(f"frame {first}: {reason} {' / '.join(ids)} {distance:.6g} m (affected frames: {count})")
    if len(issues) > 20:
        print(f"{len(issues) - 20} additional issue groups omitted")
    print("Inspect flagged proxies in the scene." if issues else "No proxy issues at sampled frames.")
    return int(bool(issues))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("plan", type=Path, help="UTF-8 parts JSON file")
    args = parser.parse_args()
    try:
        return inspect(json.loads(args.plan.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_fields))
    except (KeyError, TypeError, ValueError, OverflowError, OSError, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
