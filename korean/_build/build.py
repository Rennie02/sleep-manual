"""Generate per-sentence ElevenLabs audio, join each track with short gaps, and build index.html."""
import json, os, subprocess, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
SEG = os.path.join(HERE, "seg")
KEY = open(os.path.join(HERE, ".key")).read().strip()
VOICE = sys.argv[1] if len(sys.argv) > 1 else None
MODEL = "eleven_multilingual_v2"
GAP = 0.6  # seconds of silence between sentences
LEAD = 0.3

os.makedirs(OUT, exist_ok=True)
os.makedirs(SEG, exist_ok=True)


def tts(text, path):
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return
    body = json.dumps({
        "text": text, "model_id": MODEL, "language_code": "ko",
        "voice_settings": {"stability": 0.5, "similarity_boost": 0.8, "style": 0.2, "use_speaker_boost": True},
    }).encode()
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE}?output_format=mp3_44100_128",
        data=body, headers={"xi-api-key": KEY, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r, open(path, "wb") as f:
        f.write(r.read())


def to_wav(src, dst):
    # trim leading/trailing silence so gaps are even
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af",
                    "silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                    "silenceremove=start_periods=1:start_threshold=-45dB,areverse",
                    "-ar", "44100", "-ac", "1", dst], check=True)


def dur(path):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", path]).decode().strip())


script = json.load(open(os.path.join(HERE, "script.json")))
tracks = []
for tr in script:
    parts, t, cues = [], LEAD, []
    lead = os.path.join(SEG, f"sil_{LEAD}.wav")
    gap = os.path.join(SEG, f"sil_{GAP}.wav")
    for p, d in ((lead, LEAD), (gap, GAP)):
        if not os.path.exists(p):
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                            "anullsrc=r=44100:cl=mono", "-t", str(d), p], check=True)
    parts.append(lead)
    for i, c in enumerate(tr["cues"]):
        mp3 = os.path.join(SEG, f"{tr['id']}_{i:02d}.mp3")
        wav = mp3[:-4] + ".wav"
        tts(c["ko"], mp3)
        to_wav(mp3, wav)
        d = dur(wav)
        cues.append({**c, "start": round(t, 3), "end": round(t + d, 3)})
        t += d + GAP
        parts += [wav, gap]
    lst = os.path.join(SEG, f"{tr['id']}.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    mp3out = os.path.join(OUT, f"{tr['id']}.mp3")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c:a", "libmp3lame", "-b:a", "96k", mp3out], check=True)
    tracks.append({"id": tr["id"], "tab": tr["tab"], "title": tr["title"], "subtitle": tr["subtitle"],
                   "audio": f"{tr['id']}.mp3", "length": round(dur(mp3out)), "cues": cues})
    print(tr["id"], round(dur(mp3out), 1), "s")

html = open(os.path.join(HERE, "template.html")).read().replace(
    "__TRACKS__", json.dumps(tracks, ensure_ascii=False))
open(os.path.join(OUT, "index.html"), "w").write(html)
print("built", os.path.join(OUT, "index.html"))
