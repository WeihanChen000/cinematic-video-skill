"""Find a small number of relevant shooting ideas without opening Excel or going online."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import posixpath
import re
import sys
import unicodedata
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

NAME = "抖音选题记录表.xlsx"
SHEETS = {
    "技巧积累": ("技巧", "什么时候用", "具体做法", "怎么检查效果", "参考原片与时间"),
    "采风灵感库": ("原片", "类别", "值得借鉴的做法", "我的试拍方案", "原片里值得回看的片段"),
    "抖音选题": ("选题", "共鸣点", "开场", "转场设计", "结尾反转"),
    "配乐备选": ("曲目", "情绪", "适用场景", "试剪方法", "参考项目", "状态"),
}
GROUPS = [
    "方块人 mc mc风格 mc风 体素 方块角色 方块风 人像 写实脸 像素人 角色表演 方块 剧情",
    "反应 神态 表情 眉眼 眼神 视线 演戏 表演",
    "反差 反转 揭晓 揭示 拆穿 笑点",
    "同形 圆形 圆心 形状 图形 匹配剪辑",
    "转场 切换 同形 衔接 过渡",
    "镜头组接 组接 两短一长 长镜 快剪 节奏 短切",
    "换曲 换歌 切歌 转歌 接歌 音乐衔接",
    "音乐 配乐 歌曲 bgm 曲目 选曲 曲库",
    "撞击 冲击 重拍 爆点 硬切",
    "柔和 尾音 尾拍 淡入 回声 淡出",
    "打光 灯光 光影 逆光 侧后光",
    "白模 灰模 简模 模型",
    "毕业 怀旧 回忆 怀念 离别",
    "赛车 漂移 变形 拆解 机械",
    "海面 海浪 鲸 涟漪 水面",
    "琴盖 钢琴 琴音 琴键",
    "合唱 人声 副歌 齐唱",
]
SOUND = re.compile("换曲|换歌|配乐|音乐|音效|尾拍|回声|淡入|淡出|节拍|音轨|歌曲|合唱|副歌|独唱")
TRANSITION = re.compile("转场|组接|同形|切换|焦点|切到|衔接|短镜|换曲|过渡|拉远|接到|入海|穿越")
MODES = ("全部", "技巧", "转场", "声音", "配乐", "本地配乐", "选题", "参考")


def locate(explicit):
    override = explicit or os.getenv("CINEMATIC_REFERENCE_BOOK")
    if override:
        return Path(override).expanduser()
    book = Path.cwd() / NAME
    return book if book.is_file() else None


def music_root(book):
    return (book.resolve().parent if book else Path.cwd()) / "Music"


def local_file(path, root, minimum=0, maximum=250_000_000):
    # Only accept files under the expected shelf. Skip redirected directories and files.
    try:
        for item in (root, path.parent, path):
            if item.is_symlink() or getattr(item.lstat(), "st_file_attributes", 0) & 0x400:
                return False
        return path.is_file() and minimum < path.stat().st_size < maximum and path.resolve() == path
    except (OSError, RuntimeError):
        return False


def flatten(el):
    return "".join(t.text or "" for t in el.iterfind(".//{*}t")) if el is not None else ""


def local_clips(book, part, sheet, archive, xml):
    # Resolve only canonical numeric post IDs to existing local clips. No URL is opened.
    rel = posixpath.join(posixpath.dirname(part), "_rels", posixpath.basename(part) + ".rels")
    if rel not in archive.namelist():
        return {}
    targets = {r.get("Id"): r.get("Target", "") for r in xml(rel) if r.get("Type", "").endswith("/hyperlink")}
    directory = music_root(book) / "Douyin"
    results = {}
    for link in sheet.iterfind(".//{*}hyperlink"):
        ref = re.fullmatch(r"F(\d+)", link.get("ref", ""))
        rid = next((v for k, v in link.attrib.items() if k.endswith("}id")), "")
        post = re.fullmatch(r"https://www\.douyin\.com/video/(\d{15,22})/?", targets.get(rid, ""))
        if ref and post:
            for ext in ("m4a", "mp3", "flac", "ogg", "opus", "wav"):
                clip = directory / (post[1] + "." + ext)
                if local_file(clip, directory.parent, 1000):
                    results[ref[1]] = str(clip)
                    break
    return results


def rows(book):
    # Read cached text only. Ignore formulas and never follow links or evaluate cell contents.
    with ZipFile(book) as z:
        def xml(part):
            if z.getinfo(part).file_size > 24 * 1024 * 1024:
                raise ValueError("sheet too large")
            return ET.fromstring(z.read(part))
        shared = [flatten(si) for si in xml("xl/sharedStrings.xml")] if "xl/sharedStrings.xml" in z.namelist() else []
        targets = {r.get("Id"): r.get("Target") for r in xml("xl/_rels/workbook.xml.rels")
                   if r.get("TargetMode") != "External"}
        for sh in xml("xl/workbook.xml").findall(".//{*}sheet"):
            name = sh.get("name")
            if name not in SHEETS:
                continue
            key = next(v for k, v in sh.attrib.items() if k.endswith("}id"))
            part = posixpath.normpath(posixpath.join("xl", targets[key])).lstrip("/")
            if not part.startswith("xl/worksheets/"):
                continue
            header = {}
            sheet = xml(part)
            clips = local_clips(book, part, sheet, z, xml) if name == "配乐备选" else {}
            for row in sheet.iterfind(".//{*}sheetData/{*}row"):
                vals = {}
                for cell in row.findall("{*}c"):
                    col = re.sub(r"[0-9]+$", "", cell.get("r", ""))
                    kind = cell.get("t")
                    if cell.find("{*}f") is not None:
                        continue
                    val = cell.findtext("{*}v", "")
                    if kind == "s":
                        val = shared[int(val)]
                    elif kind == "inlineStr":
                        val = flatten(cell.find("{*}is"))
                    vals[col] = " ".join(val.split())
                if "编号" in vals.values() and SHEETS[name][0] in vals.values():
                    header = vals
                elif header:
                    rec = {label: vals.get(col, "") for col, label in header.items()
                           if label in ("编号", "作者", *SHEETS[name])}
                    if rec.get("编号") and rec.get(SHEETS[name][0]):
                        if row.get("r") in clips:
                            rec["试听"] = clips[row.get("r")]
                        yield name, rec


def norm(text):
    return unicodedata.normalize("NFKC", text).casefold().replace(" ", "")


def affinity(query, fields):
    # Direct matches in the title or use case outrank looser links in an example.
    terms = {query}
    for group in GROUPS:
        if query in group.split():
            terms.update(group.split())
    score = 0
    for i, value in enumerate(fields):
        weight = (8, 6, 4, 3, 2, 1)[min(i, 5)]
        if query in value:
            score = max(score, weight + 5)
        elif any(term in value for term in terms if term != query):
            score = max(score, weight)
    return score


def local_music(book):
    """A missing workbook must not hide a usable offline music shelf."""
    base = music_root(book)
    index = base / "index.json"
    result = {}
    try:
        if not local_file(index, base, maximum=2_000_001):
            return {}
        data = json.loads(index.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, list):
        return {}
    for m in data:
        try:
            ident = m["id"]
            if not re.fullmatch(r"M[0-9]+", ident) or not re.fullmatch(
                r"tracks/" + ident + r"\.(?:mp3|flac|ogg|opus|m4a|wav|aac)", m["file"]):
                continue
            track = base / m["file"]
            if not local_file(track, base, 1000):
                continue
            if not all(isinstance(m[key], str) for key in ("title", "artist", "group", "tip", "rights", "proof")):
                continue
            if not isinstance(m["tags"], list) or not re.fullmatch(r"[a-fA-F0-9]{64}", m["sha256"]):
                continue
            cue, start, length = map(float, (m["cue"], m["start"], m["duration"]))
            if not 0 <= start <= cue < length or length == float("inf"):
                continue
            rec = {"编号": ident, "曲目": m["title"] + " · " + m["artist"], "情绪": m["group"],
                   "适用场景": " ".join(m["tags"]), "试剪方法": f"源文件 {cue:.2f} 秒，{m['tip']}",
                   "状态": m["rights"], "参考项目": m["proof"], "试听": str(track), "校验": m["sha256"].lower()}
            cut = base / "cuts" / (ident + ".mp3")
            if local_file(cut, base, 1000):
                rec["精华"] = f"{cut}（落点 {cue - start:.2f} 秒）"
            result[ident] = rec
        except (KeyError, TypeError, ValueError, OverflowError, OSError, RuntimeError):
            continue
    return result


def verify_song(rec):
    if "校验" not in rec:
        return True
    h = hashlib.sha256()
    try:
        with open(rec["试听"], "rb") as fh:
            for chunk in iter(lambda: fh.read(262144), b""):
                h.update(chunk)
        return h.hexdigest() == rec["校验"]
    except OSError:
        return False


def recommend(book, words, limit):
    records = local_music(book)
    if book and book.is_file():
        try:
            for sheet, rec in rows(book):
                if sheet == "配乐备选" and rec.get("试听"):
                    records.setdefault(rec["编号"], rec)
        except (OSError, BadZipFile, ET.ParseError, ValueError, KeyError, IndexError, StopIteration, RuntimeError):
            pass
    words = [w for w in words if w not in {"配乐", "曲库", "bgm", "音乐", "歌曲", "本地", "选曲", "本地配乐"}]
    ranked = []
    for ident, rec in records.items():
        fields = [norm(rec.get(k, "")) for k in ("曲目", "适用场景", "情绪", "试剪方法")]
        tags = set(norm(t) for t in rec.get("适用场景", "").split())
        scores = [120 if w == norm(ident) else 25 if w in tags else 22 if w in fields[0] else
                  16 if w in fields[1] else 14 if w in fields[2] else affinity(w, fields) for w in words]
        if not words or any(scores):
            ranked.append((sum(scores) + 4 * sum(bool(x) for x in scores), rec))
    out, best = [], 0
    for score, rec in sorted(ranked, key=lambda item: item[0], reverse=True):
        if score < best * .62 or len(out) >= limit:
            break
        if not verify_song(rec):
            continue
        best = max(best, score)
        out.append("｜".join(x for x in [rec["编号"], rec["曲目"], rec.get("试剪方法", ""),
                   "源文件 " + rec["试听"], "精华 " + rec["精华"] if rec.get("精华") else "片段时间待复听",
                   rec.get("状态", "")] if x))
    return out


def select(book, words, mode, limit):
    results = []
    music_terms = {"配乐", "选曲", "音乐", "歌曲", "bgm", "曲目", "曲库"}
    want_songs = bool(set(words) & music_terms)
    generic = {"转场", "技巧", "参考", "选题"} | music_terms
    specific = [w for w in words if w not in generic]
    if mode == "全部" and set(words) & {"换曲", "换歌", "切歌", "转歌", "音乐衔接", "接歌"}:
        mode = "声音"
    if mode == "全部" and want_songs:
        mode = "配乐"
    if mode == "全部" and set(words) & {"转场", "匹配剪辑", "同形"} and not want_songs:
        mode = "转场"
    wanted = {"技巧": "技巧积累", "配乐": "配乐备选", "参考": "采风灵感库", "选题": "抖音选题"}
    shelf = local_music(book) if mode in ("配乐", "全部") else {}
    for sheet, rec in rows(book):
        if mode in wanted and sheet != wanted[mode]:
            continue
        keys = SHEETS[sheet]
        vals = [rec.get(k, "") for k in keys]
        ident = rec["编号"]
        text = " ".join(vals)
        if (sheet == "配乐备选" and mode == "全部" and not want_songs
                and not any(w == norm(ident) or w in norm(vals[0]) for w in words)):
            continue
        if mode == "声音" and (sheet == "配乐备选" or not SOUND.search(text)):
            continue
        if mode == "转场" and (sheet == "配乐备选" or
                            (sheet != "抖音选题" and not TRANSITION.search(" ".join(vals[:4])))):
            continue
        fields = [norm(v) for v in vals] + [norm(rec.get("作者", ""))]
        if sheet == "采风灵感库" and mode == "转场":
            fields[1:1] = [fields[3]]
        if sheet == "抖音选题":
            fields.append("选题")
        search = specific if mode == "配乐" or (specific and mode in ("声音", "转场")) else words
        scores = [100 if w == norm(ident) else affinity(w, fields) for w in search]
        score = sum(scores) + sum(s > 0 for s in scores) * 6
        if search and not score:
            continue
        if sheet == "配乐备选" and ident in shelf:
            item = shelf[ident]
            if norm(item["曲目"].split(" · ")[0]) in norm(vals[0]) and verify_song(item):
                rec["试听"] = item["试听"]
        if mode == "转场" and specific:
            if re.search("转场|同形|组接", " ".join(vals[:2])):
                score += 5
            if {"圆形", "同形", "圆心", "匹配剪辑"} & set(words) and re.search("圆|同形", text):
                score += 10
        if sheet == "抖音选题" and mode != "选题" and not ("选题" in words or norm(ident) in words):
            # A previous story is not a technique. Only reuse its transition when relevant.
            if mode != "转场" and not any(w in ("转场", "同形", "圆形") for w in words):
                continue
            vals = [vals[0], "转场构想", vals[3]]
        elif sheet == "采风灵感库":
            vals = [vals[0], vals[1], vals[4], vals[2], "试拍构想 " + vals[3]]
        elif sheet == "技巧积累":
            vals = [vals[0], vals[2], "验收 " + vals[3], vals[4]]
        elif sheet == "配乐备选":
            vals = [vals[0], vals[1], vals[2], "试剪 " + vals[3], vals[4], vals[5]]
        desc = "｜".join([ident] + [v[:112] for v in vals if v])
        if rec.get("试听"):
            desc += "｜试听 " + rec["试听"]
        results.append((score, sheet == "技巧积累", desc))
    results.sort(key=lambda item: item[:2], reverse=True)
    if not results:
        return []
    return [line for score, _, line in results[:limit] if score >= results[0][0] * 0.52]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("terms", nargs="*")
    parser.add_argument("--book")
    parser.add_argument("--kind", choices=MODES, default="全部")
    parser.add_argument("--limit", type=int, choices=(1, 2, 3), default=3)
    opt = parser.parse_args()
    words = list(dict.fromkeys(norm(t) for t in re.split(r"[\s,，、/]+", " ".join(opt.terms)) if t))
    if not words and opt.kind == "全部":
        parser.error("输入场景或动作关键词，或用 --kind 指定类别")
    try:
        book = locate(opt.book)
        if opt.kind == "本地配乐":
            hits = recommend(book, words, opt.limit)
            print("\n".join(hits) if hits else "没有合适且可核实的本地音频，按本片的动作定节奏。")
            return
        if not book or not book.is_file():
            print("未找到选题表。可用 --book 指定文件，或继续按简报创作。")
            return
        hits = select(book, words, opt.kind, opt.limit)
        print("\n".join(hits) if hits else "无匹配，按本片简报原创。")
    except (OSError, BadZipFile, ET.ParseError, ValueError, KeyError, IndexError, StopIteration, RuntimeError):
        print("选题表暂时无法读取，按本片简报继续。")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()

