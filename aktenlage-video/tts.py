# Narration with ElevenLabs when ELEVENLABS_API_KEY (and optionally ELEVENLABS_VOICE_ID) is in the environment;
# the key is never written to this repo. Without a key it drafts the narration with the macOS voice "Daniel".
#   python3 tts.py  ->  assets/vo/v*.wav + vo.json
import json, os, subprocess, urllib.request
KEY = os.environ.get("ELEVENLABS_API_KEY"); VOICE = os.environ.get("ELEVENLABS_VOICE_ID", "XrExE9yKIg1WjnnlVkGX")
FF = "/opt/homebrew/bin/ffmpeg"; D = os.path.dirname(os.path.abspath(__file__)); V = f"{D}/assets/vo"
L = json.load(open(f"{D}/lines.json"))
keys = list(L); out = {}
for i, k in enumerate(keys):
    body = {"text": L[k], "model_id": "eleven_multilingual_v2",
            "voice_settings": {"stability": 0.45, "similarity_boost": 0.8, "style": 0.25, "use_speaker_boost": True, "speed": 1.06},
            "previous_text": L[keys[i - 1]] if i else None, "next_text": L[keys[i + 1]] if i + 1 < len(keys) else None}
    if not KEY:  # draft voice, same trimming and format as below
        subprocess.run(["say", "-v", "Daniel", "-r", "178", "-o", f"{V}/{k}.aiff", L[k]], check=True)
        subprocess.run([FF, "-y", "-loglevel", "error", "-i", f"{V}/{k}.aiff", "-af",
            "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse",
            "-ar", "48000", f"{V}/{k}.wav"], check=True)
        os.remove(f"{V}/{k}.aiff")
        d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f"{V}/{k}.wav"]))
        out[k] = {"text": L[k], "dur": round(d, 2)}
        continue
    req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE}?output_format=mp3_44100_128",
        data=json.dumps(body).encode(), headers={"xi-api-key": KEY, "Content-Type": "application/json", "Accept": "audio/mpeg"})
    open(f"{V}/{k}.mp3", "wb").write(urllib.request.urlopen(req, timeout=60).read())
    subprocess.run([FF, "-y", "-loglevel", "error", "-i", f"{V}/{k}.mp3", "-af",
        "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse",
        "-ar", "48000", f"{V}/{k}.wav"], check=True)
    os.remove(f"{V}/{k}.mp3")
    d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f"{V}/{k}.wav"]))
    out[k] = {"text": L[k], "dur": round(d, 2)}
json.dump(out, open(f"{V}/vo.json", "w"), indent=1)
print({k: v["dur"] for k, v in out.items()})
