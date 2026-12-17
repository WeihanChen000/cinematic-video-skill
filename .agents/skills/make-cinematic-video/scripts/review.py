"""Extract context or generate aligned comparisons for constant-frame-rate videos."""
from pathlib import Path
from fractions import Fraction
import argparse, subprocess, sys, re
from timeline import locate, need

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=["strip","clip","ab","proxy"])
    p.add_argument("source",type=Path,help="new master")
    p.add_argument("output",type=Path)
    p.add_argument("--old",type=Path)
    p.add_argument("--start",type=int,default=0,help="inclusive new frame")
    p.add_argument("--old-start",type=int)
    p.add_argument("--count",type=int)
    p.add_argument("--fps",default="24")
    p.add_argument("--columns",type=int,default=4)
    p.add_argument("--width",type=int,help="pixel width per video, or per cell")
    p.add_argument("--silent",action="store_true")
    p.add_argument("--no-chapters",action="store_true",help="Omit source chapter tracks for anonymous comparisons")
    p.add_argument("--fade",action="store_true",help="apply short listening fades to the excerpt")
    p.add_argument("--ffmpeg")
    args=p.parse_args()
    mode,src,dst=args.mode,args.source,args.output
    ab=mode=="ab"
    need(src.is_file() and not dst.exists(),"Source must exist and target must be new")
    need(not ab or args.old and args.old.is_file(),"Supply --old for the left side")
    need(dst.suffix.lower() in ((".jpg",".png") if mode=="strip" else (".mp4",)), "strip takes PNG or JPG. Other modes take MP4.")
    fps=Fraction(args.fps)
    start=args.start
    old_start=args.old_start if args.old_start is not None else start
    count=args.count
    width=args.width or {"strip":384,"clip":1280,"ab":960,"proxy":1280}[mode]
    need(fps>0 and min(start,old_start)>=0 and width>=2 and width%2==0,"Check FPS/start/even width")
    need(mode=="proxy" or count and count>0,"Use --count in frames")
    need(mode!="proxy" or (start==0 and count is None),"proxy covers the whole cut")
    need(mode!="strip" or 0<args.columns<=12 and 0<count<=96 and width*args.columns<=12288,"Use a smaller contact sheet")
    ff=locate(args.ffmpeg)
    base=[ff,"-v","error","-xerror","-nostdin"]
    def data(path):
        pr=subprocess.run([ff,"-hide_banner","-i",str(path)],stderr=subprocess.PIPE)
        for line in pr.stderr.decode(errors="replace").splitlines():
            if "Video:" not in line or "attached pic" in line: continue
            size=re.search(r"\b(\d{2,6})x(\d{2,6})\b",line)
            rate=re.search(r"([\d.]+) fps",line)
            if size and rate:
                need(abs(float(rate[1])-float(fps))<0.01, "Supply --fps matching both CFR sources")
                return int(size[1]),int(size[2])
        raise ValueError("Cannot read video dimensions and rate")
    w,h=data(src)
    if ab:
        a,b=data(args.old)
        need(abs(w/h-a/b)<.002,"AB expects matching aspect ratios")
    if mode=="strip":
        need(count*width*width*h/w < 44000000,"Reduce sheet width or frame count")
    run=base+["-n","-i",str(src)]
    def select(n):
        return (f"trim=start_frame={n}:end_frame={n+count},setpts=PTS-STARTPTS," if count else "")+f"scale={width}:-2:flags=lanczos,setsar=1"
    filt=select(start)
    if mode=="strip":
        cols=min(count,args.columns)
        run+=["-vf",filt+f",tile={cols}x{(count+cols-1)//cols}:padding=2","-frames:v","1","-q:v","2","-update","1",str(dst)]
    else:
        if ab:
            run+=["-i",str(args.old),"-filter_complex",f"[0:v:0]{filt}[new];[1:v:0]{select(old_start)}[old];[old][new]hstack=shortest=1[v]","-map","[v]"]
        else:
            run+=["-map","0:v:0","-vf",filt]
        if not args.silent:
            run+=["-map","0:a:0","-c:a","aac","-b:a","160k" if mode=="proxy" else "256k"]
            if count:
                dur=float(count/fps)
                begin=float(start/fps)
                fade=min(.075,dur*.2)
                run+=["-af",f"atrim=start={begin:.9f}:duration={dur:.9f},asetpts=PTS-STARTPTS"+(f",afade=t=in:d={fade:.9f},afade=t=out:st={dur-fade:.9f}:d={fade:.9f}" if args.fade else "")]
        else: run+=["-an"]
        if args.no_chapters:
            run+=["-map_chapters","-1","-map_metadata:s","-1"]
        run+=["-c:v","libx264","-crf","22" if mode=="proxy" else "17","-preset","fast","-pix_fmt","yuv420p","-map_metadata","-1","-movflags","+faststart",str(dst)]
    # Count actual source frames for a strip, including a possible early EOF.
    if mode=="strip":
        log=subprocess.run(base+["-i",str(src),"-vf",f"trim=start_frame={start}:end_frame={start+count}","-progress","pipe:1","-nostats","-an","-f","null","-"],stdout=subprocess.PIPE,check=True)
        vals=re.findall(rb"(?m)^frame=(\d+)",log.stdout)
        need(vals and int(vals[-1])==count,"Requested strip extends beyond source")
    subprocess.run(run,check=True)
    need(dst.is_file() and dst.stat().st_size>0, "No output frames")
    if mode!="strip" and count:
        log=subprocess.run(base+["-i",str(dst),"-progress","pipe:1","-nostats","-an","-f","null","-"],stdout=subprocess.PIPE,check=True)
        vals=re.findall(rb"(?m)^frame=(\d+)",log.stdout)
        need(vals and int(vals[-1])==count,"Output incomplete; check source ranges and do not deliver")
    print("Saved",dst,"old left, new right, new soundtrack only" if ab and not args.silent else "")
if __name__=="__main__":
    try: main()
    except (ValueError,OSError,ZeroDivisionError,subprocess.CalledProcessError) as exc:
        sys.exit(f"review: {exc}")
