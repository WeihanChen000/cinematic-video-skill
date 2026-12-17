"""Check the public release notes, or refresh the README with --write."""
import argparse
from datetime import date
import hashlib
from html import escape
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
NOTES = ".agents/skills/make-cinematic-video/references/updates.md"
START = "<!-- skill-history -->"
END = "<!-- /skill-history -->"


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def inventory():
    files = sorted(p for p in (ROOT / ".agents/skills").rglob("*")
                   if p.is_file() and p.suffix in {".md", ".json", ".cjs", ".py", ".yaml"})
    return digest("".join(p.relative_to(ROOT).as_posix() + "\0" + digest(p.read_text("utf-8"))
                          for p in files if p != ROOT / NOTES))


def refresh(write=False):
    path = ROOT / "README.md"
    readme = path.read_text("utf-8")
    notes = (ROOT / NOTES).read_text("utf-8").strip()
    records = notes.split("\n## ")[1:]
    if not records or readme.count(START) != 1 or readme.count(END) != 1:
        raise ValueError("Missing dated notes or README markers")
    entries = []
    seen = set()
    for item in records:
        heading, _, body = item.strip().partition("\n\n")
        day, _, title = heading.partition(" · ")
        stamp = date.fromisoformat(day)
        if (stamp.isoformat() != day or not title.strip() or heading in seen or not body.strip()
                or "\n" in body.strip() or (entries and day > entries[-1][0])):
            raise ValueError("Expected unique, newest-first dates, titles and one paragraph per change")
        seen.add(heading)
        entries.append((day, title, body.strip()))
    prefix, rest = readme.split(START)
    old, suffix = rest.split(END)
    previous = re.search(r"<!-- snapshot ([0-9a-f]{64}) ([0-9a-f]{64}) -->", old)
    content_id = inventory()
    history = [item.strip() for item in records]
    history_id = digest("\n## ".join(history))
    if previous:
        old_content, old_notes = previous.groups()
        if content_id != old_content or history_id != old_notes:
            if not any(digest("\n## ".join(history[i:])) == old_notes for i in range(1, len(history))):
                raise ValueError("Add a new entry above the existing history before releasing changes.")
    elif old.strip():
        raise ValueError("Damaged release marker")
    day, title, body = entries[0]
    lines = [START, f"<!-- snapshot {content_id} {history_id} -->", "",
             f"**最近更新　{day}**　·　**{escape(title)}**", "", escape(body), "",
             "<details>", f"<summary><strong>展开全部 {len(entries)} 条更新记录</strong></summary>", ""]
    last_day = None
    for day, title, body in entries:
        if day != last_day:
            lines += ["", "#### " + day, ""]
            last_day = day
        lines += [f"- **{escape(title)}**　{escape(body)}"]
    lines += ["", f"[单独打开更新记录]({NOTES})", "", "</details>", "", END]
    result = prefix + "\n".join(lines) + suffix
    if result != readme:
        if not write:
            raise ValueError("Update the README with python -B tests/release_history.py --write")
        path.write_text(result, encoding="utf-8", newline="\n")
    print(f"{len(entries)} checked updates. Latest: {entries[0][0]}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Regenerate the release section in README.md")
    try:
        refresh(parser.parse_args().write)
    except (ValueError, OSError) as error:
        parser.error(str(error))
