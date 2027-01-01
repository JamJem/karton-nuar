#!/usr/bin/env python3
"""Делает встроенные инструменты кодом, без чужих записей: python3 noty/sintez.py → noty/<программа>.ogg и noty.json.
Каждый файл — ноты подряд через 3 полутона; раскладка — в noty.json."""
import json, subprocess
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfilt
H = Path(__file__).resolve().parent; SR = 48000; REL = 1.6; R = np.random.default_rng(3); TAU = 2*np.pi
lp = lambda x, f: sosfilt(butter(2, min(f, 20000), 'low', fs=SR, output='sos'), x)
bp = lambda x, a, b: sosfilt(butter(2, [a, b], 'band', fs=SR, output='sos'), x)

def udar(f, t, parts, hit=0, hf=3000): # удар или щипок: обертоны (множитель, громкость, затухание в секунду)
    x = sum(a*np.sin(TAU*f*m*t+R.random()*TAU)*np.exp(-k*t) for m, a, k in parts if f*m < 18000)
    return x*np.minimum(1, t/.002)+hit*lp(R.standard_normal(len(t)), hf)*np.exp(-t*70)
def struna(f, t, n, tilt, k, hit=.05, ine=0., pos=.2): # струна: чем выше обертон, тем быстрее гаснет; pos — место щипка
    return udar(f, t, [(m*np.sqrt(1+ine*m*m), abs(np.sin(np.pi*m*pos))/m**tilt, k*(1+.35*m)) for m in range(1, n+1)], hit)
def smychok(f, t, n, bright, voices=5, vib=.0035): # группа смычковых: несколько чуть расстроенных голосов с вибрато
    x = np.zeros(len(t))
    for _ in range(voices):
        ph = TAU*f*(1+R.normal()*.0022)*(t+vib*np.sin(TAU*(4.8+R.random())*t+R.random()*TAU)/(TAU*5)); p0 = R.random(n+1)*TAU
        x += sum(np.sin(m*ph+p0[m])/m*np.exp(-f*m/bright) for m in range(1, n+1) if f*m < 14000)
    return (x+.25*bp(R.standard_normal(len(t)), 1500, 5000))*np.minimum(1, t/.09)

def ton(p, f, t):
    if p == 0: return struna(f, t, 14, 1.15, .28+f/900, .12, .0004, .13) # пианино
    if p == 8: return udar(f, t, [(1, 1, 2.6), (4, .28, 6), (9.6, .06, 14)], .05, 6000) # челеста
    if p == 10: return udar(f, t, [(1, 1, 1.9), (2.01, .18, 3), (6.27, .22, 9), (9.1, .05, 16)], .09, 8000) # шкатулка
    if p == 11: return udar(f, t, [(1, 1, .9), (4, .22, 2.6), (10.1, .04, 9)], .03)*(1-.28*(.5+.5*np.sin(TAU*5.2*t))) # вибрафон
    if p == 32: return struna(f, t, 9, 1.5, .75, .18, 0, .3) # контрабас щипком
    if p == 42: return lp(smychok(f, t, 24, 1500, 3), 3200) # виолончель
    if p == 44: return smychok(f, t, 18, 2600)*(.45+.55*np.abs(np.sin(TAU*6.5*t+.35*np.sin(TAU*.7*t)))) # тремоло
    if p == 45: return struna(f, t, 10, 1.3, 4.2, .12, 0, .27) # пиццикато
    if p == 46: return struna(f, t, 12, 1.5, .8+f/1800, .04, 0, .4) # арфа
    if p == 47: return udar(f, t, [(1, 1, 1.5), (1.5, .55, 2.2), (1.98, .35, 3), (2.44, .2, 4), (.5, .25, 7)], .5, 900) # литавры
    if p == 48: return smychok(f, t, 20, 2600, 6) # струнные
    if p == 71: return lp(sum(a*np.sin(TAU*f*m*(t+.0012*np.sin(TAU*4.6*t)/(TAU*4.6))) for m, a in ((1, 1), (2, .05), (3, .42), (4, .05), (5, .22), (7, .1), (9, .05)))+.03*R.standard_normal(len(t)), 5000)*np.minimum(1, t/.05) # кларнет
def shchetka(n, t):
    if n == 38: return bp(R.standard_normal(len(t)), 900, 7000)*(np.exp(-t*13)+.35*np.exp(-((t-.09)/.05)**2)) # барабан
    return sum(np.sin(TAU*f*t+R.random()*6)*np.exp(-t*(2+i*.3)) for i, f in enumerate((3120, 4270, 5390, 6830, 8210, 9640)))*.3+bp(R.standard_normal(len(t)), 5000, 14000)*np.exp(-t*4)*.8 # тарелка

# программа: (низ, верх, секунды звучания, тянется ли звук, громкость)
P = {0: (24, 96, 4, 0, .111), 8: (60, 102, 2.5, 0, .141), 10: (57, 99, 3, 0, .161), 11: (51, 87, 4, 0, .174), 32: (24, 54, 3, 0, .211), 42: (24, 57, 9, 1, .1), 44: (48, 93, 7, 1, .085), 45: (33, 90, 1.5, 0, .182), 46: (48, 99, 3, 0, .223), 47: (24, 54, 3, 0, .228), 48: (48, 90, 9, 1, .088), 71: (48, 90, 4, 1, .125)}
def zapis(g, ns, d, fn, gain, sus):
    xs, meta, at = [], [], 0
    for n in ns:
        s = d[n] if isinstance(d, dict) else d; t = np.arange(int((s+REL)*SR))/SR; x = fn(n, t); x = x/np.abs(x).max()*.9
        k = int(s*SR); x[k:] *= np.exp(-np.arange(len(x)-k)/SR*9); x[-960:] *= np.linspace(1, 0, 960); xs.append(x); meta.append([n, at, len(x), s]); at += len(x)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'libopus', '-b:a', '64k', str(H/f'{g}.ogg')], input=np.concatenate(xs).astype(np.float32).tobytes(), check=True)
    return dict(gain=gain/.9, sustain=bool(sus), notes=meta)
if __name__ == '__main__':
    M = {str(p): zapis(p, range(a, b+1, 3), d, lambda n, t, p=p: ton(p, 440*2**((n-69)/12), t), g, s) for p, (a, b, d, s, g) in P.items()}
    M['dr'] = zapis('dr', (38, 51), {38: 1.0, 51: 1.5}, shchetka, .106, 0)
    (H/'noty.json').write_text(json.dumps(M)); print('инструментов:', len(M))
