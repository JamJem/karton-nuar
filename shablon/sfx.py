#!/usr/bin/env python3
"""Новый живой звук (ElevenLabs, 20 символов за секунду). Общая коллекция — в zvuki/ скила karton-nuar.
Запуск: python3 sfx.py <имя> <секунды 0.5–22> "описание по-английски" [--loop]   → sfx/<имя>.mp3"""
import json, sys, urllib.request
from pathlib import Path
[s.reconfigure(encoding='utf-8', errors='replace') for s in (sys.stdout, sys.stderr)]
if len(sys.argv) < 4: raise SystemExit(__doc__)
n, d, t = sys.argv[1], float(sys.argv[2]), sys.argv[3]; out = Path(__file__).resolve().parent/'sfx'; out.mkdir(exist_ok=True); b = {'text': t, 'duration_seconds': d, 'prompt_influence': .55}
if '--loop' in sys.argv: b.update(loop=True, model_id='eleven_text_to_sound_v2')
r = urllib.request.Request('https://api.elevenlabs.io/v1/sound-generation?output_format=mp3_44100_128', data=json.dumps(b).encode(), headers={'xi-api-key': (Path.home()/'.config/elevenlabs/api_key').read_text(encoding='utf-8-sig').strip(), 'Content-Type': 'application/json'})
with urllib.request.urlopen(r, timeout=180) as x: (out/f'{n}.mp3').write_bytes(x.read()); print(n, 'готов, символов:', x.headers.get('character-cost'))
