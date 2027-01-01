#!/usr/bin/env python3
"""Новый ролик: python3 novyy.py <имя латиницей> [--primer vitrina]
Создаёт папку <имя> там, откуда запущена команда. С --primer берёт готовый ролик из primery/ вместо пустого шаблона."""
import json, re, shutil, sys
from pathlib import Path
[s.reconfigure(encoding='utf-8', errors='replace') for s in (sys.stdout, sys.stderr)]
S = Path(__file__).resolve().parent; a = sys.argv[1:]; primer = None
if '--primer' in a:
    i = a.index('--primer'); primer = S/'primery'/(a[i+1] if i+1 < len(a) else '-'); del a[i:i+2]
    if not (primer/'film.json').exists(): raise SystemExit('Такого примера нет. Есть: '+', '.join(p.name for p in (S/'primery').iterdir() if p.is_dir()))
if len(a) != 1 or not re.fullmatch(r'[a-z0-9-]+', a[0]): raise SystemExit(__doc__)
d = Path.cwd()/a[0]
if d.exists(): raise SystemExit(f'Папка уже есть: {d}')
shutil.copytree(S/'shablon', d, ignore=shutil.ignore_patterns('voice', 'sfx', '__pycache__', '*.mp4'))
if primer:
    for p in primer.iterdir():
        if p.is_file(): shutil.copy(p, d/p.name)
f = json.loads((d/'film.json').read_text(encoding='utf-8')); f = {'name': a[0], 'skil': str(S), **{k: v for k, v in f.items() if k != 'name'}}
(d/'film.json').write_text(json.dumps(f, ensure_ascii=False, indent=2)+'\n', encoding='utf-8'); print('Создано:', d)
