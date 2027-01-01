#!/usr/bin/env python3
"""Голос по film.json (ElevenLabs, eleven_v3). Запуск: python3 voice.py — озвучит только новые и изменённые фразы.
Фразу проверяет расшифровка; если слова не совпали или фраза длиннее max, делает до трёх дублей и берёт лучший."""
import json, re, subprocess, sys, urllib.request
from pathlib import Path
[s.reconfigure(encoding='utf-8', errors='replace') for s in (sys.stdout, sys.stderr)]
HERE = Path(__file__).resolve().parent; FILM = json.loads((HERE/'film.json').read_text(encoding='utf-8')); OUT = HERE/'voice'; KF = Path.home()/'.config/elevenlabs/api_key'; KEY = KF.read_text(encoding='utf-8-sig').strip() if KF.exists() else ''
TRIM = 'silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse'
full = lambda ln: f"{ln.get('tone') or ('[whispers, tense]' if ln.get('whisper') else FILM['voice'].get('tone', ''))} {ln['text']}".strip()
def api(path, data, ctype='application/json'):
    with urllib.request.urlopen(urllib.request.Request('https://api.elevenlabs.io/v1/'+path, data=data, headers={'xi-api-key': KEY, 'Content-Type': ctype}), timeout=180) as r: return r.read(), int(r.headers.get('character-cost') or 0)
def heard(mp3):
    b = '----vo'; f = lambda n, v: f'--{b}\r\nContent-Disposition: form-data; name="{n}"\r\n\r\n{v}\r\n'
    d = (f('model_id', 'scribe_v1')+f('language_code', 'rus')+f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="a.mp3"\r\nContent-Type: audio/mpeg\r\n\r\n').encode()+mp3.read_bytes()+f'\r\n--{b}--\r\n'.encode()
    return re.sub(r'[\[(].*?[\])]', '', json.loads(api('speech-to-text', d, f'multipart/form-data; boundary={b}')[0])['text']).strip()
words = lambda s: re.findall(r'[а-яa-z0-9]+', re.sub(r'(.)\1', r'\1', s.lower().replace('ё', 'е')))
same = lambda a, b: a == b or (min(len(a), len(b)) >= 3 and (a.startswith(b) or b.startswith(a)))
clean = lambda want, got: len(words(want)) == len(words(got)) and all(map(same, words(want), words(got)))
sec = lambda p: float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(p)]))
def main():
    if FILM['lines'] and not KEY: print(f'Ключа ElevenLabs нет, ролик будет без голоса. Чтобы был голос, положи ключ в файл {KF}'); return
    OUT.mkdir(exist_ok=True); tf = OUT/'times.json'; old = json.loads(tf.read_text(encoding='utf-8')) if tf.exists() else []; new, spent, bad = [], 0, 0
    for i, ln in enumerate(FILM['lines']):
        say, wav = full(ln), OUT/f'{i:02d}.wav'; key = FILM['voice']['id']+'|'+say
        if i < len(old) and old[i]['key'] == key and wav.exists(): new.append(old[i]); continue
        best = None
        for k in range(3):
            d, c = api(f"text-to-speech/{FILM['voice']['id']}?output_format=mp3_44100_128", json.dumps({'text': say, 'model_id': 'eleven_v3', 'voice_settings': {'stability': .5}}).encode()); spent += c
            mp3, tw = OUT/'t.mp3', OUT/f't{k}.wav'; mp3.write_bytes(d); got = heard(mp3); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(mp3), '-af', TRIM, '-ar', '48000', '-ac', '1', str(tw)], check=True)
            s = sec(tw); ok = clean(ln['text'], got); over = max(0, s-ln.get('max', 99)); print(f"{i}: {s:.2f} с из {ln.get('max', '—')} · {'чисто' if ok else 'ОШИБКА'} · «{got}»", flush=True)
            if best is None or (ok, -over) > best[0]: best = ((ok, -over), tw, s)
            if ok and over < .3: break
        bad += not best[0][0]; best[1].replace(wav); [p.unlink() for p in OUT.glob('t*.*') if p != tf]; new.append({'key': key, 'sec': round(best[2], 2)}); tf.write_text(json.dumps(new+old[i+1:], ensure_ascii=False, indent=1), encoding='utf-8')
    tf.write_text(json.dumps(new, ensure_ascii=False, indent=1), encoding='utf-8'); print('символов потрачено:', spent)
    for a, b, x in zip(FILM['lines'], FILM['lines'][1:], new):
        if a['t']+x['sec'] > b['t']: print(f"НАЛОЖЕНИЕ: «{a['text']}» кончается в {a['t']+x['sec']:.1f} с, следующая начинается в {b['t']}")
    sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
