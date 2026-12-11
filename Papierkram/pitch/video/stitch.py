# Stitch the 2-minute pitch video from real slides, real app screenshots, short real app clips and the voice-over.
#   python3 stitch.py  ->  papierkram_2min.mp4
import json, subprocess, os
V = os.path.dirname(os.path.abspath(__file__)); B = f"{V}/build"; D = f"{V}/../deck"; A = f"{V}/assets"
FF = "/opt/homebrew/bin/ffmpeg"; FONT = "/System/Library/Fonts/SFNS.ttf"; MONO = "/System/Library/Fonts/SFNSMono.ttf"
vo = json.load(open(f"{A}/vo/vo.json"))
def dur(k): return vo[k]["dur"]
def ff(*a): subprocess.run([FF, "-y", "-loglevel", "error", *a], check=True)
PAPER = "0xF3EFE6"
# (name, kind, source, seconds, extra)
segs = [
 ("tom", "img", f"{D}/slide-03.png", 0.4 + dur("s01") + 0.4 + dur("s02") + 0.4, {}),
 ("cloud", "img", f"{D}/slide-02.png", 0.3 + dur("s03") + 0.3, {}),
 ("title", "img", f"{D}/slide-01.png", 0.3 + dur("s04") + 0.4, {}),
 ("drop", "clip", f"{A}/clips/drop.mp4", 0.3 + dur("s05") + 0.2, {"cap": "Tom drops the reminder. Read and filed on this laptop.", "label": "fast-forward · real time 16 s"}),
 ("card", "crop", f"{A}/img/dash-card.jpg", 0.2 + dur("s06") + 0.2, {"crop": (1000, 562, 560, 600), "cap": "Before he asks: Pay 63,08 €, checked against his bank statement"}),
 ("check", "crop", f"{A}/img/dash-checklist.jpg", 0.2 + dur("s07") + 0.2, {"crop": (1280, 720, 520, 110), "cap": "Blue Card appointment 12.01.2027: 4 of 7 documents ready"}),
 ("letter", "crop", f"{A}/img/dash-letter_de.jpg", 0.2 + dur("s08") + 0.2, {"crop": (1100, 619, 820, 560), "cap": "A German reply to his health insurer, explained in English"}),
 ("search", "clip", f"{A}/clips/search.mp4", 0.2 + dur("s09") + 0.3, {"cap": "Search: the right file in milliseconds"}),
 ("tiles", "fit", f"{A}/img/dash-tiles.png", 2.6, {"cap": "Everything filed, nothing stuck, what's due this week"}),
 ("listen", "bird", f"{A}/img/bird-listening.png", 0.2 + dur("s10") + 4.0, {"cap": "Tom: “What do I have to do before Christmas?”"}),
 ("answer", "bird", f"{A}/img/bird-answer.png", 8.7 + dur("s11") + 0.5, {"cap": "Answered out loud, from his own files. Offline."}),
 ("how", "img", f"{D}/slide-07.png", 0.3 + dur("s12") + 0.4, {}),
 ("tech", "img", f"{D}/slide-08.png", 0.3 + dur("s13") + 0.4, {}),
 ("close", "img", f"{D}/slide-09.png", 0.4 + dur("s14") + 0.6, {}),
]
# voice placement (segment name, offset in segment, file)
place = [("tom", 0.4, "s01"), ("tom", 0.8 + dur("s01"), "s02"), ("cloud", 0.3, "s03"), ("title", 0.3, "s04"), ("drop", 0.3, "s05"),
         ("card", 0.2, "s06"), ("check", 0.2, "s07"), ("letter", 0.2, "s08"), ("search", 0.2, "s09"), ("listen", 0.2, "s10"),
         ("listen", 0.2 + dur("s10") + 0.1, "tom_question"), ("answer", 0.1, "bird_answer"), ("answer", 8.7, "s11"),
         ("how", 0.3, "s12"), ("tech", 0.3, "s13"), ("close", 0.4, "s14")]
from PIL import Image, ImageDraw, ImageFont
def cap_png(name, text, label=None):
    im = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if text:
        d.rectangle([0, 960, 1920, 1080], fill=(26, 23, 20, 222))
        d.rectangle([50, 1013, 64, 1027], fill=(237, 28, 36, 255))
        d.text((84, 1020), text, font=ImageFont.truetype(FONT, 44), fill="white", anchor="lm")
    if label:
        f = ImageFont.truetype(MONO, 30); w = d.textlength(label, font=f)
        d.rounded_rectangle([1920 - w - 86, 32, 1920 - 46, 88], 10, fill=(255, 255, 255, 235))
        d.text((1920 - w - 66, 60), label, font=f, fill=(196, 22, 28, 255), anchor="lm")
    p = f"{B}/cap_{name}.png"; im.save(p); return p
os.makedirs(B, exist_ok=True)
starts, t = {}, 0.0
parts = []
for name, kind, src, secs, ex in segs:
    starts[name] = t; t += secs
    out = f"{B}/{name}.mp4"; fade = f"fade=t=in:st=0:d=0.25,fade=t=out:st={secs-0.25:.2f}:d=0.25"
    cap = cap_png(name, ex.get("cap"), ex.get("label")) if (ex.get("cap") or ex.get("label")) else None
    if kind == "img":
        vf = ["scale=1920:1080", "zoompan=z='min(1+0.0004*on,1.06)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1920x1080:fps=30"] + [fade]
        ff("-loop", "1", "-framerate", "30", "-t", f"{secs:.2f}", "-i", src, "-vf", ",".join(vf), "-r", "30", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-crf", "19", out)
    elif kind == "crop":
        w, h, x, y = ex["crop"]
        fc = f"[0]crop={w}:{h}:{x}:{y},scale=1920:1080:flags=lanczos[v];[v][1]overlay=0:0,{fade}"
        ff("-loop", "1", "-framerate", "30", "-t", f"{secs:.2f}", "-i", src, "-i", cap, "-filter_complex", fc, "-r", "30", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-crf", "19", out)
    elif kind == "clip":
        real = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src]))
        sp = max(1.0, real / secs)
        fc = f"[0]setpts=PTS/{sp:.3f},crop=1920:1080:0:0,tpad=stop_mode=clone:stop_duration=5[v];[v][1]overlay=0:0,{fade}"
        ff("-i", src, "-loop", "1", "-i", cap, "-t", f"{secs:.2f}", "-filter_complex", fc, "-r", "30", "-pix_fmt", "yuv420p", "-an", "-c:v", "libx264", "-crf", "19", out)
    elif kind == "fit":
        fc = f"[0]scale=1920:-2,crop=1920:1080:0:0[v];[v][1]overlay=0:0,{fade}"
        ff("-loop", "1", "-framerate", "30", "-t", f"{secs:.2f}", "-i", src, "-i", cap, "-filter_complex", fc, "-r", "30", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-crf", "19", out)
    elif kind == "bird":
        fc = f"color=c={PAPER}:s=1920x1080:d={secs:.2f}:r=30[bg];[0]scale=-1:'min(900,ih*1.6)'[b];[bg][b]overlay=(W-w)/2:(H-h)/2-60:shortest=1[v];[v][1]overlay=0:0,{fade}"
        ff("-loop", "1", "-framerate", "30", "-t", f"{secs:.2f}", "-i", src, "-i", cap, "-filter_complex", fc, "-r", "30", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-crf", "19", out)
    parts.append(out)
open(f"{B}/list.txt", "w").write("\n".join(f"file '{p}'" for p in parts))
ff("-f", "concat", "-safe", "0", "-i", f"{B}/list.txt", "-c", "copy", f"{B}/silent.mp4")
ins, fl = [], []
for i, (seg, off, k) in enumerate(place):
    ins += ["-i", f"{A}/vo/{k}.wav"]; ms = int((starts[seg] + off) * 1000)
    vol = "1.0" if k != "bird_answer" else "0.9"
    fl.append(f"[{i+1}:a]aresample=48000,aformat=channel_layouts=stereo,volume={vol},adelay={ms}|{ms}[a{i}]")
mix = ";".join(fl) + ";" + "".join(f"[a{i}]" for i in range(len(place))) + f"amix=inputs={len(place)}:normalize=0,apad,atrim=0:{t:.2f},loudnorm=I=-16:TP=-1.5[a]"
ff("-i", f"{B}/silent.mp4", *ins, "-filter_complex", mix, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", f"{V}/papierkram_2min.mp4")
json.dump({k: round(v, 2) for k, v in starts.items()} | {"total": round(t, 2)}, open(f"{V}/timeline.json", "w"), indent=1)
print("total", round(t, 1))
