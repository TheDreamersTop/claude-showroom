import sys, os, soundfile as sf
from kokoro_onnx import Kokoro
sys.path.insert(0, os.path.dirname(__file__))
import script
T = '/home/pmli/workspace/claude-showroom/tools'
OUT = os.path.join(os.path.dirname(__file__), '..', 'audio', 'vo')
os.makedirs(OUT, exist_ok=True)
k = Kokoro(os.path.join(T, 'kokoro-v1.0.onnx'), os.path.join(T, 'voices-v1.0.bin'))
voice = sys.argv[1] if len(sys.argv) > 1 else script.V
keys = sys.argv[2:]
import hashlib, json
cache_f = os.path.join(OUT, 'cache.json')
cache = json.load(open(cache_f)) if os.path.exists(cache_f) else {}
for key, text, _ in script.LINES:
    if keys and key not in keys: continue
    h = hashlib.md5((voice + text).encode()).hexdigest()
    p = os.path.join(OUT, key + '.wav')
    if cache.get(key) == h and os.path.exists(p): continue
    s, sr = k.create(text, voice=voice, speed=0.92, lang='en-us')
    sf.write(p, s, sr); cache[key] = h
    print(key, round(len(s) / sr, 2), flush=True)
json.dump(cache, open(cache_f, 'w'))
