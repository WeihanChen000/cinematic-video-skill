"""Compare two timings of the same vertical shot. Python 3.10+, stdlib only."""
from __future__ import annotations

import argparse
import copy
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / ".agents" / "skills" / "make-cinematic-video"


def audit(folder: Path, label: str, plan: dict) -> int:
    source = folder / (label + ".json")
    source.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    destination = folder / label
    subprocess.run([sys.executable, "-B", str(SKILL / "scripts/bake_path.py"),
                    str(source), str(destination)], check=True)
    with (destination / "report.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = [row for row in csv.DictReader(f) if row["id"] == "Face"]
    if len(rows) != plan["frames"]:
        raise ValueError(f"Expected one Face sample per frame in {label}")
    first = next((row for row in rows if row["status"] == "visible"), None)
    if first is None:
        raise ValueError(f"Face center never visible in {label}")
    frame = int(first["frame"])
    print(f"{label}: first visible center at frame {frame} ({frame / plan['fps']:.3f}s)")
    return frame


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, nargs="?", help="New folder, defaults to a fresh take in demo-output")
    args = parser.parse_args()
    if args.out is None:
        parent = Path.cwd() / "demo-output"
        parent.mkdir(exist_ok=True)
        out = Path(tempfile.mkdtemp(prefix="take-", dir=parent))
    else:
        out = args.out.resolve()
        out.mkdir(parents=True, exist_ok=False)
    a = json.loads((SKILL / "references/reveal.json").read_text(encoding="utf-8-sig"))
    b = copy.deepcopy(a)
    # B holds the opening pose for 24 frames, then travels to the same final mark.
    b["camera"] = [a["camera"][0], [24, *a["camera"][0][1:]], a["camera"][-1]]
    first_a = audit(out, "A", a)
    first_b = audit(out, "B", b)
    print(f"Difference: {first_b - first_a} frames. Center only. Check silhouettes in playback.")
    print(f"Plans, camera paths and reports: {out}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"Demo failed: {error}") from error
