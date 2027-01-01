"""Звук: записанные инструменты из noty/, живые звуки из zvuki/ и голос. В audio.py: from zvuk import * … svesti().
Время — секунды от начала фильма; T['сцена'] — начало сцены, DUR — конец.
Инструменты: box cel bass pizz vib clar timp harp strg(n,d,a) trem(n,d,a) piano(n,d) obox — играть через play(звук, t, громкость, панорама, эхо), seq, chord, cluster, gliss.
Живые звуки: hit(имя, t, громкость, панорама, эхо, rate=, lo=, hi=, rev=), amb(имя, от, до, громкость, shape=), walk('steps'|'run', от, до, шагов_в_секунду, громкость), shade(t) — появление силуэта."""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
[s.reconfigure(encoding='utf-8', errors='replace') for s in (sys.stdout, sys.stderr)]
HERE = Path(__file__).resolve().parent; FILM = json.loads((HERE/'film.json').read_text(encoding='utf-8')); T, DUR = {}, 0.
for _n, _d in FILM['scenes'].items(): T[_n] = DUR; DUR += _d
SR = 48000; N = int(SR*DUR); R = np.random.default_rng(5)
SKILL = next((p for p in [*HERE.parents, Path(FILM.get('skil') or HERE), Path.home()/'.claude/skills/karton-nuar'] if (p/'noty/noty.json').exists()), None)
if SKILL is None: raise SystemExit('Не найдена папка скила karton-nuar. Укажи путь к ней в film.json: "skil": "…"')
def sound(n): # сначала sfx/ ролика, потом живые звуки, потом встроенные
    for q in [HERE/f'sfx/{n}.mp3', SKILL/f'zvuki/zhivye/{n}.mp3', SKILL/f'zvuki/{n}.ogg']:
        if q.exists(): return q
    raise SystemExit(f'Нет звука «{n}». Создай его: python3 sfx.py {n} <секунды> "описание по-английски"')
MUS, FX, WET = np.zeros((N, 2)), np.zeros((N, 2)), np.zeros((N, 2))
NOTE = {n: i for i, n in enumerate("C C# D D# E F F# G G# A A# B".split())}
mid = lambda n: n if isinstance(n, int) else NOTE[n[:-1]]+12*(int(n[-1])+1)
tt = lambda d: np.arange(int(d*SR))/SR
def filt(x, lo=None, hi=None, o=2):
    if lo: x = sosfilt(butter(o, lo, 'high', fs=SR, output='sos'), x)
    if hi: x = sosfilt(butter(o, hi, 'low', fs=SR, output='sos'), x)
    return x
def put(x, t, g=1., pan=0., rv=.25, bus=None):
    bus = FX if bus is None else bus; i = int(t*SR)
    if i < 0: x, i = x[-i:], 0
    x = x[:max(0, N-i)]
    if not len(x): return
    s = np.stack([x*np.sqrt((1-pan)/2), x*np.sqrt((1+pan)/2)], 1)*g*1.414; bus[i:i+len(x)] += s; WET[i:i+len(x)] += s*rv
# ---------- инструменты (noty/ скила; noty/svoi — записанные на своём Mac, если есть) ----------
NOTY = next(q for q in (SKILL/'noty/svoi', SKILL/'noty') if (q/'noty.json').exists())
META, BANK = json.loads((NOTY/'noty.json').read_text(encoding='utf-8')), {}
def note(p, n, d, v=90, bank=121): # программа, нота, секунды, сила
    g = 'dr' if bank == 120 else str(p)
    if g not in META: raise SystemExit(f'Нет инструмента {p}. Записать новый можно на Mac: noty/zapisat.py')
    if g not in BANK: BANK[g] = np.frombuffer(subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(NOTY/f'{g}.ogg'), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-']), np.float32).astype(float)*META[g]['gain']
    k, a, L, hold = min(META[g]['notes'], key=lambda q: abs(q[0]-n)); rate = 2**((n-k)/12) if g != 'dr' else 1; x = BANK[g][a:a+L]; x = np.interp(np.arange(0, L-1, rate), np.arange(L), x)
    off = int(min(d, hold/rate)*SR); rel = int((.35 if META[g]['sustain'] else .3)*SR); y = x[:off+rel].copy(); m = len(y)-off
    if m > 0: y[off:] *= np.linspace(1, 0, m)**1.6
    return np.concatenate([y, np.zeros(max(0, int((d+1.6)*SR)-len(y)))])*(v/90)**1.3
def ramp(x, a, r=.05): x = x.copy(); k = int(a*SR); x[:k] *= np.linspace(0, 1, k)**1.3; k = int(r*SR); x[-k:] *= np.linspace(1, 0, k); return x
vel = lambda: int(R.choice([76, 88, 100]))
def play(fn, t, g, pan=0, rv=.4): put(fn, t+(R.random()-.5)*.018, g*(.88+R.random()*.24), pan, rv, MUS)
box = lambda n, d=1.6: note(10, mid(n), d, vel())*6+note(8, mid(n), d, vel())*2.2
cel = lambda n, d=1.2: note(8, mid(n), d, vel())*7
bass = lambda n, d=.8: note(32, mid(n), d, vel())*4.2
pizz = lambda n, d=.4: note(45, mid(n), d, vel())*4.6
vib = lambda n, d=2.2: note(11, mid(n), d, vel())*5.5
clar = lambda n, d: note(71, mid(n), d)*5
timp = lambda n, d=1.2: note(47, mid(n), d, 105)*3.6
harp = lambda n, d=1.4: note(46, mid(n), d, vel())*5
def strg(n, d, a=.5, hi=4200): p = 48 if mid(n) >= 52 else 42; return filt(ramp(note(p, mid(n), d), a), None, hi)*(5.2 if p == 48 else 6)
trem = lambda n, d, a=.3: ramp(note(44, mid(n), d, 100), a)*5.5
brush = lambda k, d=.3: note(40, k, d, vel(), 120)*8
def seq(fn, t0, beat, notes, g, pan=0, rv=.5):
    t = t0
    for n, b in notes:
        if n: play(fn(n, b*beat+.04) if fn in (clar, strg) else fn(n), t, g, pan, rv)
        t += b*beat
def chord(fn, t, names, g, spread=.5, rv=.5, **k):
    for j, n in enumerate(names.split('+')): play(fn(n, **k), t+j*.008, g, (j-1)*spread, rv)
def gliss(t, g=.1, up=True, fn=harp):
    sc = "D5 F5 A5 C#6 D6 F6 A6 D7".split()
    for i, n in enumerate(sc if up else sc[::-1]): put(fn(n), t+i*.05, g*(.7+i*.05), (-1)**i*.4, .8, MUS)
# ---------- живые звуки ----------
CACHE = {}
def fx(n, rate=1., lo=None, hi=None, rev=False):
    if n not in CACHE:
        x = np.frombuffer(subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(sound(n)), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-']), np.float32).astype(float); x = x-x.mean()
        w = 2400; e = np.sqrt((x[:len(x)//w*w].reshape(-1, w)**2).mean(1)); x = x*(.2/np.sort(e)[-max(1, len(e)//12):].mean()); pk = np.abs(x).max(); CACHE[n] = x/max(1, pk/.95)
    x = CACHE[n]; x = x[::-1] if rev else x
    if rate != 1: x = np.interp(np.arange(0, len(x)-1, rate), np.arange(len(x)), x)
    return filt(x, lo, hi) if lo or hi else x
def hit(n, t, g=1., pan=0, rv=.2, **k): x = fx(n, **k).copy(); m = min(len(x), int(.01*SR)); x[:m] *= np.linspace(0, 1, m); m = min(len(x), int(.06*SR)); x[-m:] *= np.linspace(1, 0, m); put(x, t, g, pan, rv)
def amb(n, a, b, g, fi=.4, fo=.4, rv=.05, shape=None, **k): # фон: петля с наложением, стерео из двух мест записи
    x = fx(n, **k); L = int((b-a)*SR); c = int(.4*SR); y = x.copy()
    while len(y) < L*1.6: f = np.linspace(0, 1, c); y = np.concatenate([y[:-c], y[-c:]*np.sqrt(1-f)+x[:c]*np.sqrt(f), x[c:]])
    s = np.stack([y[:L], y[int(L*.5):int(L*.5)+L]], 1)*g; e = np.ones(L); k1, k2 = int(fi*SR), int(fo*SR); e[:k1] = np.linspace(0, 1, k1); e[-k2:] = np.linspace(1, 0, k2); s *= e[:, None]
    if shape is not None: s *= np.interp(np.linspace(0, 1, L), *shape)[:, None]
    i = int(a*SR); FX[i:i+L] += s[:N-i]; WET[i:i+L] += s[:N-i]*rv
def slices(n): # отдельные шаги из записи
    x = fx(n); w = 480; e = np.sqrt((x[:len(x)//w*w].reshape(-1, w)**2).mean(1)); o, last = [], -99
    for i in range(1, len(e)):
        if e[i] > e.max()*.3 and e[i] > e[i-1]*1.5 and i-last > 14: o.append(i); last = i
    r = []
    for i in o: s = x[max(0, i-1)*w:(i+17)*w].copy(); s[-960:] *= np.linspace(1, 0, len(s[-960:])); r.append(s)
    return r
def walk(n, t0, t1, rate, g, p0=0, p1=0, skip=()):
    S, t, i = slices(n), t0, 0
    while t < t1:
        if not any(a < t < b for a, b in skip): put(S[i % len(S)], t, g*(.8+R.random()*.35), p0+(p1-p0)*(t-t0)/(t1-t0), .2)
        t += 1/rate; i += 1
def pop(t, f, pan): d = tt(.15); put(np.sin(2*np.pi*f*(d+d*d*3))*np.exp(-d*24), t, .2, pan, .4)


piano = lambda n, d=2.5: note(0, mid(n), d, vel())*4.2
def wow(x, depth=.0035, rate=.9): n = np.arange(len(x)); return np.interp(n+depth*SR*np.sin(2*np.pi*rate*n/SR)/(2*np.pi*rate), n, x)*.98 # плывущая плёнка
obox = lambda n, d=2.2: wow(note(10, mid(n)-1, d, 80)*6+note(10, mid(n)-1, d, 76)[::1]*.0, .006, 1.3)
def cluster(t, names, g, d, a=.3): [play(trem(n, d, a), t, g, (i % 2*2-1)*.5, .7) for i, n in enumerate(names.split('+'))]
def shade(t, g=1., soft=False): # силуэт появился
    hit('flick', t-.12, .35*g, .1, .2); play(piano('D1', 3), t, .55*g, 0, .6); play(piano('D#2', 3), t, .28*g, -.2, .6); cluster(t, 'D4+D#4+A4', .13*g, 1.6, .02); None if soft else hit('sting', t-.02, .5*g, 0, .4, hi=1800)
piano = lambda n, d=2.5: note(0, mid(n), d, vel())*4.2
def wow(x, depth=.0035, rate=.9): n = np.arange(len(x)); return np.interp(n+depth*SR*np.sin(2*np.pi*rate*n/SR)/(2*np.pi*rate), n, x)*.98 # плывущая плёнка
obox = lambda n, d=2.2: wow(note(10, mid(n)-1, d, 80)*6, .006, 1.3) # расстроенная музыкальная шкатулка
def cluster(t, names, g, d, a=.3): [play(trem(n, d, a), t, g, (i % 2*2-1)*.5, .7) for i, n in enumerate(names.split('+'))]
def shade(t, g=1., soft=False): # силуэт появился
    hit('flick', t-.12, .35*g, .1, .2); play(piano('D1', 3), t, .55*g, 0, .6); play(piano('D#2', 3), t, .28*g, -.2, .6); cluster(t, 'D4+D#4+A4', .13*g, 1.6, .02); None if soft else hit('sting', t-.02, .5*g, 0, .4, hi=1800)
nz = lambda d: R.standard_normal(int(d*SR))
def conv(x, d, dec, lo, hi): ir = np.stack([filt(nz(d), lo, hi), filt(nz(d), lo, hi)], 1)*np.exp(-tt(d)*dec)[:, None]; ir /= np.sqrt((ir**2).sum(0)); return np.stack([fftconvolve(x[:, c] if x.ndim > 1 else x, ir[:, c])[:N] for c in (0, 1)], 1)

def svesti(aut=None, cut=None):
    """aut — рисунок громкости [(секунда, уровень)…], голос он не трогает; cut — секунда резкого обрыва в тишину."""
    dark = FILM['look'] == 'noir'; wet = conv(WET, 3.4, 1.9, 120, 3800)*.9 if dark else conv(WET, 2.2, 2.9, 200, 5500)*.85
    tf = HERE/'voice/times.json'; tm = json.loads(tf.read_text(encoding='utf-8')) if tf.exists() else []; vo, far, gate = np.zeros((N, 2)), np.zeros(N), np.zeros(N); pt = FILM['voice'].get('pitch', 1)
    for k, ln in enumerate(FILM['lines'][:len(tm)]):
        wh = ln.get('whisper'); eq = 'highpass=f=90,equalizer=f=2600:t=q:w=1.2:g=2' if wh else 'highpass=f=55,equalizer=f=120:t=q:w=.9:g=3.5,equalizer=f=2800:t=q:w=1.2:g=1.5'
        raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(HERE/f'voice/{k:02d}.wav'), '-af', f'asetrate={48000*pt:.0f},aresample=48000,atempo={1/pt:.4f},{eq},deesser=i=0.5:m=0.6:f=0.5,acompressor=threshold=-24dB:ratio=3.5:attack=5:release=140', '-ar', str(SR), '-ac', '1', '-f', 'f32le', '-'])
        x = np.frombuffer(raw, np.float32).astype(float); x *= (.115 if wh else .13)/np.sqrt((x[np.abs(x) > .02]**2).mean()); i = int(ln['t']*SR); x = x[:N-i]; L = len(x)
        if wh: s2 = np.interp(np.arange(0, L-1, .9), np.arange(L), x)*.3; vo[i:i+L] += np.stack([x*1.12, x*.8], 1); j = i+int(.06*SR); s2 = s2[:max(0, N-j)]; vo[j:j+len(s2), 1] += s2; far[i:i+L] += x*.5
        else: vo[i:i+L] += x[:, None]; far[i:i+L] += x
        gate[max(0, i-int(.12*SR)):i+L+int(.15*SR)] = 1
    h = np.hanning(int(.35*SR)); g = fftconvolve(gate, h/h.sum(), 'same')[:, None]; au = np.interp(np.arange(N)/SR, *zip(*aut))[:, None] if aut else 1
    mix = (MUS*.85*(1-.55*g)+FX*(1-.5*g)+wet*(1-.5*g))*au+(vo+.1*conv(far, .4, 12, 200, 4500)+(.11*conv(far, 2.6, 2.4, 150, 2600) if dark else 0))*2.0
    mix *= .75/np.percentile(np.abs(mix), 99.9); mix = np.where(np.abs(mix) < .7, mix, np.sign(mix)*(.7+.28*np.tanh((np.abs(mix)-.7)/.28)))
    if cut: i = int(cut*SR); mix[i-240:i] *= np.linspace(1, 0, 240)[:, None]; mix[i:] = 0
    else: k = int(min(1.2, DUR*.1)*SR); mix[-k:] *= (np.linspace(1, 0, k)**1.4)[:, None]
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', 'volume=-1.5dB,alimiter=limit=0.87:level=false', '-ar', str(SR), sys.argv[1]], input=mix.astype(np.float32).tobytes(), check=True)
