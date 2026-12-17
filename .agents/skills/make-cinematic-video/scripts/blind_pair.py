"""Make an anonymous still or matched silent CFR pair for a fresh reviewer.
Only hand out the two files inside pair/. Keep the mapping outside their context.
"""
import argparse
import re
import secrets
import subprocess
import sys
from pathlib import Path

from timeline import locate, need, write_new


def stills(sources, out):
    from PIL import Image, ImageOps

    size = None
    for label, path, _ in sources:
        with Image.open(path) as original:
            need(not getattr(original, "is_animated", False), "Supply a single frame")
            im = ImageOps.exif_transpose(original)
            need(im.mode in ("RGB", "L") or
                 (im.mode == "RGBA" and im.getextrema()[3] == (255, 255)),
                 "Flatten transparencies and export ordinary sRGB stills first")
            need(size is None or im.size == size, "Match framing and pixel dimensions first")
            size = im.size
            pixels = im.convert("RGB")
            pixels.info.clear()
            pixels.save(out / f"{label}.png")


def clips(sources, out, args):
    ff = locate(args.ffmpeg)
    review = Path(__file__).resolve().with_name("review.py")
    geometry = None
    for label, path, start in sources:
        dest = out / f"{label}.mp4"
        subprocess.run([sys.executable, "-B", str(review), "clip", str(path), str(dest),
                        "--start", str(start), "--count", str(args.count), "--fps", args.fps,
                        "--width", str(args.width), "--silent", "--no-chapters", "--ffmpeg", ff],
                       check=True, stdout=subprocess.DEVNULL)
        probe = subprocess.run([ff, "-hide_banner", "-i", str(dest)],
                               stderr=subprocess.PIPE).stderr.decode(errors="replace")
        match = re.search(r"Video:[^\n]*?\b(\d{2,6}x\d{2,6})\b", probe)
        need(match and (geometry is None or match[1] == geometry),
             "Check the output dimensions and match aspect ratios before comparing")
        geometry = match[1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("first", type=Path)
    p.add_argument("second", type=Path)
    p.add_argument("out", type=Path, help="New private directory for this round")
    p.add_argument("--count", type=int, help="Video mode: number of frames per excerpt")
    p.add_argument("--starts", type=int, nargs=2, default=(0, 0), help="Start frames in input order")
    p.add_argument("--fps", default="24", help="Both inputs must have this constant frame rate")
    p.add_argument("--width", type=int, default=960, help="Even width for each video")
    p.add_argument("--ffmpeg")
    args = p.parse_args()
    try:
        items = list(zip((args.first, args.second), args.starts))
        need(all(path.is_file() for path, _ in items), "Missing source")
        need(not args.first.samefile(args.second) or args.starts[0] != args.starts[1],
             "Supply distinct images, videos or excerpts")
        need(args.count is not None or not any(args.starts), "Video excerpts require --count")
        need(args.count is None or (args.count > 0 and min(args.starts) >= 0
             and args.width >= 16 and args.width % 2 == 0), "Invalid frame range or width")
        if secrets.randbelow(2):
            items.reverse()
        sources = [(label, path, start) for label, (path, start) in zip("AB", items)]
        args.out.mkdir(parents=True, exist_ok=False)
        pair = args.out / "pair"
        pair.mkdir()
        if args.count is None:
            stills(sources, pair)
        else:
            clips(sources, pair, args)
        write_new(args.out / "key.json", {k: dict(source=str(path.resolve()), start=start)
                                          for k, path, start in sources})
        print("Ready. Give the reviewer only the two files in pair/.")
    except (ValueError, OSError, ImportError, subprocess.CalledProcessError) as exc:
        p.exit(1, f"blind_pair: {exc}. Do not use incomplete output.\n")


if __name__ == "__main__":
    main()
