#!/usr/bin/env python3
"""Делает 44 встроенных звука кодом: python3 zvuki/sintez.py [имена через запятую] → zvuki/<имя>.ogg
Звуки простые, «театральные». Живые, по описаниям из spisok.json, делает zhivye.py."""
import subprocess, sys
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfilt
H = Path(__file__).resolve().parent; SR = 48000; TAU = 2*np.pi; R = np.random.default_rng(7)
T = lambda d: np.arange(int(d*SR))/SR
def bp(x, a, b): return sosfilt(butter(2, [a, min(b, 22000)], 'band', fs=SR, output='sos'), x)
sh = lambda d, a, b: (lambda x: x/np.abs(x).max())(bp(R.standard_normal(int(d*SR)), a, b)) # шум в полосе
ex = lambda d, k, at=.002: np.minimum(1, T(d)/at)*np.exp(-T(d)*k) # удар и затухание
gb = lambda d, c, w: np.exp(-((T(d)-c)/w)**2) # мягкий горб
def glis(d, *pts): f = np.interp(T(d), *zip(*pts)); return np.sin(TAU*np.cumsum(f)/SR) # тон по точкам (секунда, герц)
def mody(d, *m): return sum(a*np.sin(TAU*f*T(d)+i)*np.exp(-k*T(d)) for i, (f, a, k) in enumerate(m)) # звон: (герц, громкость, затухание)
def sb(d, *xs): # сложить звуки: (секунда, звук, громкость)
    y = np.zeros(int(d*SR))
    for t, x, g in xs: i = int(t*SR); x = x[:max(0, len(y)-i)]; y[i:i+len(x)] += x*g
    return y
medl = lambda d, f, lo=0.: lo+(1-lo)*(.5+.5*np.interp(T(d), np.arange(0, d+1/f, 1/f), R.uniform(-1, 1, len(np.arange(0, d+1/f, 1/f))))) # случайное колыхание
shag = lambda f=150, b=1.: sb(.25, (0, mody(.25, (f, 1, 38), (f*2.3, .5, 55), (f*5.1, .2, 90)), 1), (0, sh(.25, 900, 5000)*ex(.25, 110), .5*b), (.045, sh(.2, 1500, 6000)*ex(.2, 130), .25*b))
kaplya = lambda f: glis(.09, (0, f), (.09, f*1.9))*ex(.09, 45)
gong = lambda d, f, k: mody(d, (f, 1, k), (f*2.76, .5, k*1.8), (f*5.4, .3, k*3), (f*8.9, .15, k*5))
tik = lambda f=2600: mody(.06, (f, 1, 130), (f*1.7, .5, 170))+sh(.06, 2000, 9000)*ex(.06, 200)*.6
tresk = lambda d, n, a, b, k=300: sb(d, *((R.random()*d*.97, sh(.03, a, b)*ex(.03, k), R.uniform(.2, 1)) for _ in range(n)))
skrip = lambda d, f0, f1, sp: bp(np.sign(glis(d, (0, sp), (d*.5, sp*1.7), (d, sp*.8)))*R.uniform(.7, 1, int(d*SR)), f0, f1)*gb(d, d*.5, d*.3)
vdoh = lambda d, a, b: sh(d, a, b)*gb(d, d*.27, d*.14)+sh(d, a*.7, b*.7)*gb(d, d*.7, d*.15)*.8
glaz = lambda c: sb(.3, (0, glis(.12, (0, c), (.12, c*2.2))*ex(.12, 25), 1), (.02, sh(.2, 500, 3000)*ex(.2, 30), .4))

Z = {
 'rain': lambda: sh(10, 900, 9000)*medl(10, 2, .8)*.35+tresk(10, 2600, 1800, 9000, 350)*.5+sh(10, 150, 600)*.18,
 'thunder': lambda: sb(5, (0, sh(.5, 300, 6000)*ex(.5, 9), 1), (.05, sh(4.9, 28, 170)*np.exp(-T(4.9)*.75)*medl(4.9, 5, .25), 2.2), (.1, sh(1.5, 100, 900)*ex(1.5, 3)*medl(1.5, 14, .1), .8)),
 'blow': lambda: sb(2, (0, mody(.6, (62, 1, 11), (110, .6, 18))+sh(.6, 80, 700)*ex(.6, 22), 1), (.55, mody(.8, (48, 1, 8), (90, .6, 12))+sh(.8, 60, 400)*ex(.8, 14), 1), (.72, shag(85), .5)),
 'bulb': lambda: sb(1.5, (0, sh(.2, 500, 9000)*ex(.2, 45), 1), *((.08+R.random()*.7, mody(.2, (R.uniform(3000, 8000), 1, 30)), R.uniform(.05, .3)) for _ in range(26))),
 'lamp': lambda: sb(1.5, (0, tik(1700), 1), (.11, tik(1300), .8), (.2, np.sign(glis(1.2, (0, 100), (1.2, 100)))*(medl(1.2, 18) > .55)*np.exp(-T(1.2)*2.2), .12)),
 'card': lambda: sh(.8, 1200, 9000)*gb(.8, .3, .11)*np.interp(T(.8), [0, .3, .8], [.4, 1, .5])+sb(.8, (.42, sh(.1, 700, 5000)*ex(.1, 70), .5)),
 'pin': lambda: sb(.6, (0, mody(.3, (240, 1, 42), (610, .6, 60), (1350, .3, 90)), 1), (0, sh(.1, 800, 5000)*ex(.1, 120), .5)),
 'yarn': lambda: sb(.9, (0, sh(.4, 900, 5000)*gb(.4, .25, .1), .5), (.34, mody(.5, (330, 1, 9), (660, .5, 13), (990, .3, 18)), 1)),
 'lantern': lambda: sb(2, *((i*.09, gong(1.5, f, 3), .4) for i, f in enumerate((1175, 1480, 1760, 2350))), (0, sh(2, 200, 1400)*gb(2, .35, .25), .6)),
 'steps': lambda: sb(3, *((.1+i*.48, shag(R.uniform(135, 175)), R.uniform(.85, 1)) for i in range(6))),
 'snore': lambda: sh(3.5, 110, 900)*(.5+.5*np.sign(np.sin(TAU*27*T(3.5))))*gb(3.5, .95, .5)+sh(3.5, 500, 2500)*gb(3.5, 2.5, .5)*.35,
 'bubble': lambda: sb(3, *((.1+i*.11, kaplya(300*1.055**i), .3+.02*i) for i in range(24)), (0, sh(3, 1500, 7000)*gb(3, 2.1, .6), .25)),
 'tunnel': lambda: sum(sh(3.5, a, a*2.2)*gb(3.5, c, .9) for a, c in ((200, .6), (500, 1.5), (1100, 2.4), (2300, 3.2)))*(.7+.3*np.sin(TAU*5*T(3.5))),
 'clocks': lambda: sb(8, *((o+k*p, tik(f), g) for o, p, f, g in ((0, .5, 2400, 1), (.17, .4, 3300, .5), (.31, 1., 1500, 1), (.08, .25, 4200, .3), (.44, .8, 2000, .6)) for k in range(int((8-o)/p)))),
 'pick': lambda: gong(1, 2300, 7)+sb(1, (0, tik(3000), .6)),
 'clunk': lambda: sb(1.2, (0, mody(1, (130, 1, 12), (415, .7, 15), (1020, .4, 20), (2210, .2, 28)), 1), (0, sh(.2, 300, 4000)*ex(.2, 50), .7), (.19, tik(1800), .5)),
 'works': lambda: sb(5, *((i*.083, tik(R.uniform(1700, 2600)), R.uniform(.5, 1)) for i in range(59)), *((i*.5, mody(.3, (190, 1, 20), (520, .5, 30)), .8) for i in range(10)), (0, sh(5, 200, 900), .12)),
 'cuckoo': lambda: sb(3, (0, shag(300), .6), *((.5+k*1.1+a, glis(d, (0, f), (d, f*.99))*np.sin(np.pi*T(d)/d)**.5+sh(d, 600, 1800)*.06, 1) for k in (0, 1) for a, d, f in ((0, .22, 740), (.34, .4, 587)))),
 'spring': lambda: np.sin(TAU*np.cumsum(260+190*np.exp(-T(1)*2)*np.sin(TAU*13*T(1)))/SR)*ex(1, 4),
 'curtain': lambda: sh(2, 300, 3500)*gb(2, .9, .5)*medl(2, 22, .5)+tresk(2, 60, 2000, 7000, 200)*gb(2, .9, .6)*.5,
 'sea': lambda: sh(10, 150, 2200)*(.35+.65*(.5+.5*np.sin(TAU*.3*T(10)-1.5))**2)+sh(10, 2000, 7000)*(.5+.5*np.sin(TAU*.3*T(10)-2.1))**5*.35,
 'flip': lambda: sb(.8, (0, sh(.4, 200, 2500)*gb(.4, .17, .07), .8), (.24, sh(.3, 120, 1500)*ex(.3, 28)+mody(.3, (105, 1, 25)), 1)),
 'splash': lambda: sb(1.6, (0, mody(.3, (75, 1, 18))+sh(.3, 100, 900)*ex(.3, 20), .9), (.03, sh(1.5, 500, 7000)*ex(1.5, 4.5, .03), 1), *((.25+R.random(), kaplya(R.uniform(500, 1500)), .25) for _ in range(22))),
 'fish': lambda: sb(1.2, (0, kaplya(500), .6), (.02, sh(.4, 900, 8000)*ex(.4, 13), .6), (.6, sh(.5, 700, 7000)*ex(.5, 11), .9), (.62, kaplya(380), .6)),
 'eye': lambda: skrip(2.5, 90, 900, 21)+sh(2.5, 50, 220)*gb(2.5, 1.3, .7)*.6,
 'whisper': lambda: sum(sh(10, a, a*1.7)*medl(10, 7)**3 for a in (1100, 1800, 2600, 3600, 5000))*.6+sh(10, 35, 110)*.5,
 'heart': lambda: sb(4, *((k+a, mody(.35, (f, 1, 16), (f*1.8, .4, 24)), g) for k in np.arange(0, 4, 1.) for a, f, g in ((.05, 52, 1), (.33, 62, .7)))),
 'blink': lambda: sb(2, *((.05+i*.26+R.random()*.05, glaz(R.uniform(260, 600)), R.uniform(.6, 1)) for i in range(7))),
 'run': lambda: sb(5, *((.05+i*.2, shag(R.uniform(165, 215), 1.2), R.uniform(.85, 1)) for i in range(24))),
 'grab': lambda: sh(.7, 1000, 9000)*gb(.7, .16, .06)+sb(.7, (.17, tresk(.3, 50, 2000, 9000), .6)),
 'hands': lambda: sb(1.8, (0, sh(1, 250, 3000)*np.interp(T(1), [0, .85, 1], [0, 1, 0])**2, 1), (.85, mody(.9, (50, 1, 7), (88, .5, 11))+sh(.9, 60, 900)*ex(.9, 14), 1.2)),
 'tear': lambda: (sh(2, 1200, 9000)*.35+tresk(2, 900, 1500, 10000, 260))*np.interp(T(2), [0, .1, 1.3, 1.6, 2], [0, .7, 1, .1, 0]),
 'night': lambda: sh(8, 150, 700)*medl(8, .7, .4)*.5+np.sin(TAU*4300*T(8))*(np.sin(TAU*31*T(8)) > 0)*(np.sin(TAU*1.25*T(8)) > .35)*.035,
 'meow': lambda: (lambda v: bp(v, 500, 1500)+.6*bp(v, 1800, 3800))(sum(np.sin(m*np.unwrap(np.angle(np.exp(1j*TAU*np.cumsum(np.interp(T(1.2), [0, .25, .6, 1.2], [480, 720, 640, 420]))/SR))))/m for m in range(1, 9)))*np.interp(T(1.2), [0, .08, .6, .95, 1.2], [0, .8, 1, .2, 0]),
 'knock': lambda: sb(.7, (0, mody(.4, (310, 1, 26), (790, .5, 38), (1500, .2, 60)), 1), (0, sh(.1, 700, 3500)*ex(.1, 130), .3)),
 'drone': lambda: sum(np.sin(TAU*f*T(10)+i)*medl(10, .5, .3)*a for i, (f, a) in enumerate(((36.7, 1), (55, .7), (55.6, .6), (73.4, .4), (77.8, .3), (110.3, .14))))+sh(10, 30, 130)*.4+sh(10, 300, 420)*medl(10, .8)*.12,
 'breath': lambda: vdoh(2.5, 500, 4200)*medl(2.5, 30, .6),
 'riser': lambda: (sh(4, 300, 4000)*.5+sum(glis(4, (0, f), (4, f*1.9)) for f in (147, 156, 220, 311))*.25*(.7+.3*np.sin(TAU*9*T(4))))*(T(4)/3.95)**2.6*(T(4) < 3.95),
 'sting': lambda: sb(2, (0, mody(2, (41, 1, 2.4), (61, .6, 3)), 1), (0, sh(2, 60, 1500)*ex(2, 7), .9), (0, sum(np.sign(glis(2, (0, f), (2, f*.985))) for f in (73.4, 77.8, 110, 116.5))*ex(2, 2.6, .01), .1)),
 'flick': lambda: np.sign(np.sin(TAU*100*T(1)))*(medl(1, 26) > .5)*np.exp(-T(1)*2.5)*.35+tresk(1, 34, 2500, 9000, 400)*np.exp(-T(1)*3),
 'creak': lambda: skrip(2, 250, 1900, 34)+skrip(2, 700, 2600, 47)*.4,
 'cloth': lambda: sh(1, 500, 5000)*medl(1, 24)**2*gb(1, .45, .24),
 'stop': lambda: sb(1.2, (0, tik(1900), .4), (.16, mody(1, (95, 1, 9), (340, .7, 12), (870, .4, 17), (1930, .2, 24)), 1), (.16, sh(.1, 500, 5000)*ex(.1, 80), .7)),
 'ring': lambda: (np.sin(TAU*6200*T(4))+.5*np.sin(TAU*6213*T(4)))*np.minimum(1, T(4)/.1)*np.exp(-T(4)*.9),
}
if __name__ == '__main__':
    for n in (sys.argv[1].split(',') if len(sys.argv) > 1 else Z):
        x = Z[n](); x = x/np.abs(x).max()*.8; k = int(.01*SR); x[-k:] *= np.linspace(1, 0, k); assert np.isfinite(x).all(), n
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'libopus', '-b:a', '64k', str(H/f'{n}.ogg')], input=x.astype(np.float32).tobytes(), check=True)
    print('звуков:', len(list(H.glob('*.ogg'))))
