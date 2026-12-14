"""Story 4 VO on Gemini TTS: one job = one key (alexdemunerr/tools/gemkey.py), US supproxy. python3 gtts.py MODEL VOICE OUT.wav"""
import os, sys, json, base64, random, requests
sys.path.insert(0, '/root/workspace/alexdemunerr/tools'); import gemkey
DIRECT = ("Read this as a gripping, cinematic documentary narrator. Low, confident and a little ominous, like you know the secret "
          "the casino doesn't want told. Real tension. Punch the numbers. Short dramatic pauses at the ellipses. "
          "A quiet, knowing payoff on the last line. Keep a fast, punchy pace with no long gaps: the whole read must take about one minute.")
FAST = ("Read this as a gripping documentary narrator: low, confident, a little ominous, punching the numbers. "
        "Brisk pace, about 160 words per minute, like a fast YouTube explainer. Keep the pauses between sentences short, "
        "only a quick breath. No long dramatic gaps anywhere except one short beat before the very last three words. "
        "The whole read must take under sixty-two seconds.")
if os.environ.get('VO_FAST'): DIRECT = FAST
def run(model, voice, out, text):
    job = f's04:vo:{model}:{voice}:' + os.environ.get('VO_JOB', '')
    L = open('/root/.config/supproxy/sticky-us-50.txt').read().split(); random.shuffle(L)
    for line in L[:12]:
        h, p, u, pw = line.split(':')[:4]; px = {'https': f'http://{u}:{pw}@{h}:{p}'}
        try: requests.get('https://generativelanguage.googleapis.com/', proxies=px, timeout=20); break
        except Exception: continue
    else: return 'FAIL no proxy (no key used)'
    i, key = gemkey.take(job)
    try:
        r = requests.post(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent', params={'key': key}, proxies=px, timeout=300,
            json={"contents": [{"parts": [{"text": DIRECT + "\n\n" + text}]}], "generationConfig": {"responseModalities": ["AUDIO"],
                  "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}})
        if not r.ok: gemkey.mark(i, job, f'fail {r.status_code}'); return f'FAIL key#{i} {r.status_code} {r.text[:200]}'
        J = r.json()
        if 'content' not in J['candidates'][0]: gemkey.mark(i, job, 'no content'); return f'FAIL key#{i} no content: ' + json.dumps(J)[:400]
        part = J['candidates'][0]['content']['parts'][0]['inlineData']; b = base64.b64decode(part['data'])
        if b[:4] != b'RIFF':      # raw PCM s16le 24 kHz -> wav
            import wave; w = wave.open(out, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(b); w.close()
        else: open(out, 'wb').write(b)
        gemkey.mark(i, job, 'ok'); return f'OK key#{i} {part.get("mimeType")} {out}'
    except Exception as e:
        gemkey.mark(i, job, f'error {str(e)[:80]}'); return f'FAIL key#{i} ' + str(e)[:200].replace(key, '<key>').split('?key=')[0]
if __name__ == '__main__':
    print(run(sys.argv[1], sys.argv[2], sys.argv[3], open('/root/workspace/blender-shorts/s04-casino/script.txt').read().strip()))
