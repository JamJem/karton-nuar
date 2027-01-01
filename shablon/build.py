#!/usr/bin/env python3
"""Сборка ролика.
  python3 build.py proverka                 всё ли установлено на этом компьютере (на Windows вместо python3 — py)
  python3 build.py kadry 1.5,6,9 [--vert]   лист отдельных кадров (секунды) — дёшево, для проверки сцен
  python3 build.py lenta 5 8 [--vert]       лист движения от 5 до 8 с, 8 кадров в секунду
  python3 build.py zvuk                     голос (только новые фразы), музыка, проверка слов и громкости
  python3 build.py final [--shirokiy|--vert] [--n 48]   рендер, склейка, проверка; без флага — оба формата"""
import json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True; [s.reconfigure(encoding='utf-8', errors='replace', line_buffering=True) for s in (sys.stdout, sys.stderr)]; HERE = Path(__file__).resolve().parent; FILM = json.loads((HERE/'film.json').read_text(encoding='utf-8')); DUR = sum(FILM['scenes'].values()); NAME = FILM['name']; TMP = Path(tempfile.gettempdir())/f'karton-{NAME}'; TMP.mkdir(exist_ok=True)
run = lambda *a, **k: subprocess.run([str(x) for x in a], check=True, cwd=HERE, **k); out = lambda *a: subprocess.run([str(x) for x in a], capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=HERE)
if sys.platform == 'win32': import ctypes; ctypes.windll.kernel32.SetThreadExecutionState(0x80000001) # не засыпать, пока идёт сборка
AWAKE = ['caffeinate', '-i'] if sys.platform == 'darwin' else []
def stills(times, vert, n=16):
    from PIL import Image
    d = TMP/'st'; shutil.rmtree(d, ignore_errors=True); run('node', 'server.mjs', 'stills', ','.join(f'{t:.2f}' for t in times), d, n, env={**os.environ, **({'VERT': '1'} if vert else {})})
    fs = sorted(d.glob('*.jpg')); cols = min(len(fs), 6 if vert else 3 if len(fs) <= 9 else 5); w = 1920//cols; h = w*16//9 if vert else w*9//16; s = Image.new('RGB', (w*cols, h*((len(fs)+cols-1)//cols)))
    for i, f in enumerate(fs): s.paste(Image.open(f).resize((w, h), Image.LANCZOS), (i % cols*w, i//cols*h))
    p = TMP/'list.jpg'; s.save(p, quality=88); print('лист кадров:', p)
def audio():
    run(sys.executable, '-B', 'voice.py'); wav = TMP/'a.wav'; run(sys.executable, '-B', 'audio.py', wav); mp3 = TMP/'a.mp3'; run('ffmpeg', '-v', 'error', '-y', '-i', wav, '-b:a', '128k', mp3)
    e = out('ffmpeg', '-hide_banner', '-i', wav, '-af', 'ebur128=peak=true', '-f', 'null', '-').stderr.split('Summary')[-1]; print('громкость', re.search(r'I:\s+(\S+)', e)[1], 'LUFS (норма −14…−17), размах', re.search(r'LRA:\s+(\S+)', e)[1], ', пик', re.search(r'Peak:\s+(\S+)', e)[1], 'дБ')
    import voice
    if FILM['lines'] and voice.KEY:
        got = voice.heard(mp3); want = ' '.join(l['text'] for l in FILM['lines']); ok = voice.clean(want, got); print('слова поверх музыки:', 'совпали' if ok else f'РАСХОДЯТСЯ\n  надо: {want}\n  есть: {got}')
    return wav
def final(vert, wav, n):
    v, o = TMP/('v9.mp4' if vert else 'v16.mp4'), HERE/f"{NAME}{'-reels' if vert else ''}.mp4"; run(*AWAKE, 'node', 'server.mjs', 'video', v, n, env={**os.environ, **({'VERT': '1'} if vert else {})})
    run('ffmpeg', '-v', 'error', '-y', '-i', v, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '22', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', o)
    err = out('ffmpeg', '-v', 'error', '-i', o, '-f', 'null', '-').stderr; d = float(out('ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', o).stdout); sheet = TMP/f"itog{'-reels' if vert else ''}.jpg"
    c = 10 if vert else 6; k = max(1, DUR/(c*5)); run('ffmpeg', '-v', 'error', '-y', '-i', o, '-vf', f'fps=1/{k},scale={1920//c}:-1,tile={c}x5', '-frames:v', '1', sheet); v.unlink()
    print(f"{'ГОТОВО' if not err and abs(d-DUR) < .2 else 'ОШИБКА'}: {o.name}, {d:.1f} с, {o.stat().st_size/1e6:.0f} МБ; лист: {sheet}"); return not err and abs(d-DUR) < .2
def check():
    win = sys.platform == 'win32'; bad = []
    for n, w, m in (('node', 'OpenJS.NodeJS.LTS', 'node'), ('ffmpeg', 'Gyan.FFmpeg', 'ffmpeg'), ('ffprobe', 'Gyan.FFmpeg', 'ffmpeg')):
        ok = shutil.which(n); print('есть' if ok else 'НЕТ ', n); ok or bad.append(f'winget install {w}' if win else f'brew install {m}')
    for m, pk in (('numpy', 'numpy'), ('scipy', 'scipy'), ('PIL', 'pillow')):
        try: __import__(m); print('есть', pk)
        except ImportError: print('НЕТ ', pk); bad.append(f"{'py' if win else 'python3'} -m pip install {pk}")
    k = Path.home()/'.config/elevenlabs/api_key'; print('есть' if k.exists() else 'НЕТ ', 'ключ ElevenLabs', '' if k.exists() else f'(нужен только для голоса и живых звуков; положи его в {k})')
    if bad: print('\nУстановить, затем открыть терминал заново:', *dict.fromkeys(bad), sep='\n  '); return 1
    import time; t = time.time(); stills([DUR*.3], False, 48); stills([DUR*(i+.5)/12 for i in range(12)], False, 48); print(f'12 кадров полного качества за {time.time()-t:.0f} с. Всё готово к работе.'); return 0
a = sys.argv[1:]; vert = '--vert' in a; cmd = a[0] if a else ''
if cmd == 'proverka': sys.exit(check())
elif cmd == 'kadry': stills([float(x) for x in a[1].split(',')], vert)
elif cmd == 'lenta': t0, t1 = float(a[1]), float(a[2]); stills([t0+i/8 for i in range(int((t1-t0)*8))], vert, 6)
elif cmd == 'zvuk': audio()
elif cmd == 'final': w = audio(); n = a[a.index('--n')+1] if '--n' in a else 48; ok = [final(f, w, n) for f in ([True] if vert else [False] if '--shirokiy' in a else [True, False])]; sys.exit(0 if all(ok) else 1)
else: print(__doc__)
