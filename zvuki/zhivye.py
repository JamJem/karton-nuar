#!/usr/bin/env python3
"""Живые звуки вместо встроенных (ElevenLabs, 20 символов лимита за секунду звука, весь набор — около 2800).
  python3 zvuki/zhivye.py                 что уже есть и сколько стоит остальное; ничего не тратит
  python3 zvuki/zhivye.py rain,thunder    сделать выбранные
  python3 zvuki/zhivye.py vse             сделать все недостающие
Файлы попадают в zvuki/zhivye/, шаблон берёт их сам. По условиям ElevenLabs их можно вставлять в ролики,
но нельзя раздавать отдельными файлами, поэтому в репозиторий они не входят."""
import json, sys, urllib.request
from pathlib import Path
[s.reconfigure(encoding='utf-8', errors='replace') for s in (sys.stdout, sys.stderr)]
H = Path(__file__).resolve().parent; OUT = H/'zhivye'; KF = Path.home()/'.config/elevenlabs/api_key'
Z = json.loads((H/'spisok.json').read_text(encoding='utf-8')); net = [n for n in Z if not (OUT/f'{n}.mp3').exists()]; cena = lambda ns: round(sum(Z[n]['sek'] for n in ns)*20)
if len(sys.argv) < 2: print(__doc__, f'\n\nЕсть: {len(Z)-len(net)} из {len(Z)}. Остальные — около {cena(net)} символов: {", ".join(net)}'); sys.exit()
ns = net if sys.argv[1] == 'vse' else sys.argv[1].split(',')
if set(ns)-set(Z): raise SystemExit('Нет в spisok.json: '+', '.join(sorted(set(ns)-set(Z))))
if not KF.exists(): raise SystemExit(f'Нужен ключ ElevenLabs в файле {KF}')
key = KF.read_text(encoding='utf-8-sig').strip(); OUT.mkdir(exist_ok=True)
for n in ns:
    b = {'text': Z[n]['text'], 'duration_seconds': Z[n]['sek'], 'prompt_influence': .55, **({'loop': True, 'model_id': 'eleven_text_to_sound_v2'} if Z[n]['petlya'] else {})}
    r = urllib.request.Request('https://api.elevenlabs.io/v1/sound-generation?output_format=mp3_44100_128', data=json.dumps(b).encode(), headers={'xi-api-key': key, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(r, timeout=180) as x: (OUT/f'{n}.mp3').write_bytes(x.read()); print(n, 'готов, символов:', x.headers.get('character-cost'), flush=True)
