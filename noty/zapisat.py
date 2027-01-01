#!/usr/bin/env python3
"""Только на Mac, по желанию: записывает живые инструменты macOS в noty/svoi/, шаблон сам возьмёт их вместо встроенных.
Записи — для своих роликов, в репозиторий они не попадают. Нужны команды разработчика: xcode-select --install. Запуск: python3 noty/zapisat.py"""
import json, subprocess, tempfile
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; O = H/'svoi'; O.mkdir(exist_ok=True); SR = 48000; REL = 1.6
# программа: (низ, верх, секунды звучания, тянется ли звук)
P = {0: (24, 96, 4, 0), 8: (60, 102, 2.5, 0), 10: (57, 99, 3, 0), 11: (51, 87, 4, 0), 32: (24, 54, 3, 0), 42: (24, 57, 9, 1), 44: (48, 93, 7, 1), 45: (33, 90, 1.5, 0), 46: (48, 99, 3, 0), 47: (24, 54, 3, 0), 48: (48, 90, 9, 1), 71: (48, 90, 4, 1)}
DR = {38: 1.0, 51: 1.5} # щётки: барабан и тарелка
with tempfile.TemporaryDirectory() as t:
    t = Path(t); qs = [dict(p=p, n=n, v=90, d=d, bank=121, f=f'{p}_{n}') for p, (a, b, d, _) in P.items() for n in range(a, b+1, 3)]+[dict(p=40, n=n, v=90, d=d, bank=120, f=f'dr_{n}') for n, d in DR.items()]
    (t/'l.json').write_text(json.dumps(qs)); subprocess.run(['swiftc', '-O', str(H/'notes.swift'), '-o', str(t/'notes')], check=True, stderr=subprocess.DEVNULL); subprocess.run([str(t/'notes'), str(t/'l.json'), str(t)], check=True); meta = {}
    for g in [*map(str, P), 'dr']:
        ks = sorted((q for q in qs if (q['f'].split('_')[0] == g)), key=lambda q: q['n']); xs = [np.fromfile(t/q['f'], np.float32) for q in ks]; ln = [len(x) for x in xs]; a = np.concatenate(xs); k = .9/np.abs(a).max()
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'libopus', '-b:a', '112k', str(O/f'{g}.ogg')], input=(a*k).astype(np.float32).tobytes(), check=True)
        meta[g] = dict(gain=float(1/k), sustain=bool(P[int(g)][3]) if g != 'dr' else False, notes=[[q['n'], int(sum(ln[:i])), ln[i], q['d']] for i, q in enumerate(ks)])
    (O/'noty.json').write_text(json.dumps(meta)); print('записано', len(qs), 'нот')
