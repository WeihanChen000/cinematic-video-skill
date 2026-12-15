"""CFR edit list, source fingerprints and lossless frame-sequence handoff to FFmpeg."""
import argparse, hashlib, json, os, re, shutil, subprocess, sys, wave
from pathlib import Path
from fractions import Fraction

def need(ok, message):
    if not ok:
        raise ValueError(message)

def integer(v, low=0):
    return type(v) is int and v >= low

def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))

def write_new(path, obj):
    with Path(path).open("x", encoding="utf8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write("\n")

def digest(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

def locate(binary=None):
    name = binary or os.environ.get("FFMPEG") or shutil.which("ffmpeg")
    if not name:
        try:
            import imageio_ffmpeg
            name = imageio_ffmpeg.get_ffmpeg_exe()
        except ImportError:
            raise ValueError("Set FFMPEG or --ffmpeg to an available executable")
    return name

def init(path, fps, size, rate):
    w, h = map(int, size.lower().split("x"))
    n = round(Fraction(str(fps)) * 2)
    need(n > 0 and w > 0 and h > 0 and w%2==0 and h%2==0 and rate>0, "Check size, fps and rate")
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for i, label in enumerate(("wide","detail")):
        rows.append(dict(id=label, start=i*n, frames=n, local=0,
            pattern="frames/"+label+"/{frame:06d}.png", sources=["scene.html"],
            params={"camera":label,"samples":4,"shutter":0.4}, depends=[],
            action="Replace with subject, camera and edit anchor"))
    write_new(path,dict(fps=fps,size=[w,h],rate=rate,frames=2*n,locked=[],
        mix=None,mix_inputs=[],shots=rows))
    print("Template only. Edit shots and declare actual input files before planning.")

def frame_file(root, shot, n):
    return root/shot["pattern"].format(frame=n)

def fingerprint(root, paths, cache):
    need(isinstance(paths, list),"Expected a list of input files")
    result = {}
    for item in paths:
        need(isinstance(item,str) and item, "Invalid input path")
        p = (root/item).resolve()
        need(p.is_file(),f"Missing declared input: {item}")
        if p not in cache:
            with p.open("rb") as src:
                cache[p] = hashlib.file_digest(src,"sha256").hexdigest() if hasattr(hashlib,"file_digest") else hashlib.sha256(src.read()).hexdigest()
        result[item] = cache[p]
    return result

def build(path, old=None, check=False):
    m, root = read(path), path.resolve().parent
    fps, rate, size = Fraction(str(m["fps"])), m["rate"], m["size"]
    need(fps>0 and integer(rate,1) and integer(m["frames"],1),"Rate and lengths must be positive")
    need(len(size)==2 and all(integer(x,2) and x%2==0 for x in size),"Use positive even [width,height]")
    def sample(i): return round(Fraction(i*rate,1)/fps)
    shots = m["shots"]
    need(isinstance(shots,list) and shots, "Empty edit")
    cache, records, lookup, pos = {}, {}, {}, 0
    for s in shots:
        key=s["id"]
        need(isinstance(key,str) and key and key not in lookup, f"Duplicate/empty shot {key}")
        need(integer(s["start"]) and s["start"]==pos, f"Gap or overlap at {key}: expected start {pos}, got {s['start']}")
        first, n = s["local"], s["frames"]
        need(integer(n,1) and integer(first),f"Invalid frame range for {key}")
        need(re.fullmatch(r"[^{}]*\{frame(?::0?[1-9][0-9]?d)?\}[^{}]*\.(?:png|jpeg|jpg)",s["pattern"],re.I), f"Bad sequence pattern at {key}")
        need(isinstance(s.get("depends",[]),list),f"Invalid dependencies at {key}")
        need(s["sources"],f"Declare the rendering sources for {key}")
        files=fingerprint(root,s["sources"],cache)
        if check:
            for f in range(first,first+n):
                p=frame_file(root,s,f)
                need(p.is_file() and p.stat().st_size>0,f"Missing or empty frame: {p}")
        records[key]=dict(start=pos,stop=pos+n,local=first,pattern=s["pattern"],
            audio=[sample(pos),sample(pos+n)],samples=sample(pos+n)-sample(pos),
            probes=sorted(set([first,first+min(1,n-1),first+(n-1)//2,first+max(0,n-2),first+n-1])),
            files=files)
        lookup[key]=s
        pos+=n
    need(m["frames"]==pos, f"Total is {pos}, expected {m['frames']}")
    order, visiting = [],set()
    def sign(k):
        need(k in lookup, f"Unknown dependency {k}")
        r=records[k]
        if "sig" in r: return r["sig"]
        need(k not in visiting, f"Cyclic dependency at {k}")
        visiting.add(k)
        s=lookup[k]
        upstream=[(d,sign(d)) for d in s.get("depends",[])]
        visiting.remove(k)
        r["sig"]=digest([str(fps),size,r["files"],s.get("params",{}),s["pattern"],s["local"],s["frames"],upstream,
                        s["start"] if s.get("global_clock") else None])
        order.append(k)
        return r["sig"]
    for key in records: sign(key)
    base=read(old) if old else {}
    oldrows=base.get("shots",{})
    stale=[k for k in order if records[k]["sig"]!=oldrows.get(k,{}).get("sig")]
    moved=[k for k in order if k in oldrows and records[k]["start"]!=oldrows[k]["start"]]
    dropped=[k for k in oldrows if k not in records]
    mixin=fingerprint(root,m.get("mix_inputs",[]),cache)
    mix=m.get("mix")
    mixfile=root/mix if mix else None
    if mix and (check or mixfile.exists()):
        with wave.open(str(mixfile),"rb") as track:
            need(track.getframerate()==rate and track.getnframes()==sample(pos),f"Expected {sample(pos)} sample frames at {rate} Hz per channel")
            need(track.getnchannels() in (1,2),"Use mono or stereo PCM")
            if check:
                remain=sample(pos)
                while remain:
                    part=min(remain,65536)
                    need(len(track.readframes(part))==part*track.getsampwidth()*track.getnchannels(),"Truncated PCM")
                    remain-=part
    mixsig=digest([mixin,mix,rate,str(fps),[(k,r["start"],r["stop"]) for k,r in records.items()]])
    plan=dict(fps=str(fps),rate=rate,size=size,frames=pos,seconds=round(float(pos/fps),7),samples=sample(pos),
        seams=[s["start"] for s in shots[1:]],order=order,render=stale,moved=moved,removed=dropped,
        mix_signature=mixsig,review_mix=bool(mix and mixsig!=base.get("mix_signature")),shots=records)
    return m,plan

def assemble(path, out, ffmpeg, crf):
    m, p = build(path,check=True)
    root=path.resolve().parent
    need(out.suffix.lower()==".mp4" and not out.exists(),"Choose a new .mp4 file")
    codecs={"png" if s["pattern"].lower().endswith(".png") else "mjpeg" for s in m["shots"]}
    need(len(codecs)==1,"Use one image format per master")
    codec=codecs.pop()
    # Verify dimensions at decode, including a change in size within a shot.
    width,height=p["size"]
    try:
        from PIL import Image
    except ImportError:
        raise ValueError("For assembly use Python with Pillow, or use the existing project assembler")
    for s in m["shots"]:
        for n in range(s["local"],s["local"]+s["frames"]):
            src=frame_file(root,s,n)
            with Image.open(src) as im:
                need(im.size==(width,height) and im.format==("PNG" if codec=="png" else "JPEG"),f"Check dimensions/encoding: {src}")
                has_alpha="A" in im.getbands() or "transparency" in im.info
                im.verify()
            if has_alpha:
                with Image.open(src) as rgba:
                    need(rgba.convert("RGBA").getchannel("A").getextrema()==(255,255),f"Composite alpha before assembly: {src}")
    tmp=out.with_name(out.stem+".incomplete.mp4")
    need(not tmp.exists(),f"Check incomplete export: {tmp}")
    args=[locate(ffmpeg),"-nostdin","-v","error","-xerror","-n","-f","image2pipe","-framerate",p["fps"],"-c:v",codec,"-i","pipe:0"]
    if m.get("mix"):
        args+=["-i",str(root/m["mix"]),"-map","0:v","-map","1:a","-c:a","aac","-b:a","256k"]
    vf="scale=in_range=full:out_range=tv:out_color_matrix=bt709"+(":in_color_matrix=bt601" if codec=="mjpeg" else "")+",format=yuv420p,setsar=1"
    args+=["-vf",vf,"-c:v","libx264","-preset","medium","-crf",str(crf),"-color_primaries","bt709","-color_trc","bt709","-colorspace","bt709","-movflags","+faststart",str(tmp)]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
        with proc.stdin as pipe:
            for s in m["shots"]:
                for n in range(s["local"],s["local"]+s["frames"]):
                    pipe.write(frame_file(root,s,n).read_bytes())
        need(proc.wait()==0,"FFmpeg failed, inspect incomplete output")
    need(not out.exists(), "Target now exists")
    tmp.rename(out)
    print("Encoded",out,"Verify with check_cut.py before delivery")

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest="op",required=True)
    for verb in ("init","plan","assemble"):
        a=sub.add_parser(verb)
        a.add_argument("manifest",type=Path)
        if verb=="init":
            a.add_argument("--fps",default="24")
            a.add_argument("--rate",default=48000,type=int)
            a.add_argument("--size",default="1920x1080")
        if verb=="plan":
            a.add_argument("--baseline",type=Path)
            a.add_argument("--save",type=Path)
            a.add_argument("--check-frames",action="store_true")
        if verb=="assemble":
            a.add_argument("output",type=Path)
            a.add_argument("--ffmpeg")
            a.add_argument("--crf",default=17,type=float)
    a=ap.parse_args()
    if a.op=="init": init(a.manifest,a.fps,a.size,a.rate)
    elif a.op=="assemble": assemble(a.manifest,a.output,a.ffmpeg,a.crf)
    else:
        _,p=build(a.manifest,a.baseline,a.check_frames)
        if a.save: write_new(a.save,p)
        print(json.dumps({k:v for k,v in p.items() if k!="shots"},ensure_ascii=False))
        for k,r in p["shots"].items():
            print(f"{k}  [{r['start']},{r['stop']})  local probes {r['probes']}  audio {r['audio']}")
if __name__=="__main__":
    try: main()
    except (ValueError, KeyError, TypeError, OSError, EOFError, ZeroDivisionError, wave.Error) as exc:
        sys.exit(f"timeline: {exc}")
