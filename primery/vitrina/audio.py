#!/usr/bin/env python3
"""Партитура витрины: один мотив, в каждом мире — свой инструмент. Запуск: python3 audio.py <выход.wav>"""
from zvuk import *
T1, T2, T3, T4, T5, b = 1., 2.75, 4.5, 6.25, 8., .4375
MOT = ['D4', 'A4', 'G#4', 'A4', 'F4', 'A4', 'G#4', 'E4'] # мотив на четыре доли
def motif(fn, t0, g, pan=.25, up=0, n=8):
    for i, nt in enumerate(MOT[:n]): play(fn(nt[:-1]+str(int(nt[-1])+up)), t0+i*b/2, g*(1.25 if i % 2 == 0 else .9), pan*(-1)**i, .45)
def boom(t, nt='D2', g=1.): play(timp(nt), t, .75*g, 0, .5); play(bass(nt, 1.2), t, .6*g, 0, .3); play(piano('D1', 2), t, .45*g, 0, .5)
# темнота: фонарь
amb('rain', 0, T2+.15, .2, .15, .2, shape=([0, .1, .14, 1], [.35, .4, 1, .9])); amb('drone', 0, 9.85, .18, .2, .02)
hit('lantern', .08, .55, .3); hit('breath', .42, .35, -.1); seq(obox, .2, .22, [('D5', 1), ('A5', 1), ('G#5', 1)], .17, .1, .9); hit('riser', .1, .3, 0, .3)
# город
boom(T1); motif(harp, T1, .3, up=0); motif(pizz, T1, .2, -.3)
for i in range(7): hit('card', T1+.03+i*.055, .42-.02*i, (-1)**i*.5, .25, rate=.85+.06*i)
walk('steps', T1+.15, T2, 4.2, .4, -.1, .1); hit('thunder', T1+1.12, .75, -.2, .4); shade(T1+1.16, .55); hit('meow', T1+.62, .22, -.6, .4)
# часы
boom(T2, 'A1'); hit('clunk', T2, .7); amb('works', T2, T3+.1, .2, .05, .15); amb('clocks', T2+.1, T3+.05, .18, .05, .1); motif(cel, T2, .24, up=1); motif(pizz, T2, .3)
hit('spring', T2+.14, .4, .4); hit('cuckoo', T2+.9, .32, .4, .3); play(bass('D2', .8), T2+2*b, .5, 0, .3); walk('steps', T2+.2, T3-.1, 4.2, .36); [hit('pick', T2+.12+i*.06, .3, (-1)**i*.5) for i in range(5)]
# море
boom(T3, 'F2', .8); hit('splash', T3+.16, .7, 0, .3); amb('sea', T3-.05, T4+.12, .3, .1, .15); motif(vib, T3, .26, up=0); gliss(T3+.05, .1)
for i, (nt, d) in enumerate([('D4', 1), ('F4', 1), ('E4', 1), ('C#4', 1)]): play(clar(nt, d*b), T3+i*b, .16, .15, .6)
play(bass('A#1', .8), T3+2*b, .5, 0, .3); [hit('flip', T3+.55+i*.2, .36, (-.4, .4, 0)[i]) for i in range(3)]; hit('fish', T3+.6, .3, -.4); hit('fish', T3+.98, .3, .4); hit('eye', T3+.58, .3, -.3)
# коридор
boom(T4, 'D2', 1.15); hit('sting', T4, .4, 0, .4, hi=2200); cluster(T4+.1, 'D3+D#3+A3+G#4', .16, 1.55, .9); motif(lambda n: strg(n, .2, .02), T4, .2, up=-1); motif(piano, T4, .2, up=-1)
walk('run', T4+.3, 7.85, 6.2, .42); [hit('eye', T4+.3+i*.07, .28, (-1)**i*.5, .3, rate=.9+.05*i) for i in range(5)]; hit('heart', T4+.4, .5); hit('hands', T4+.6, .4, .3); hit('riser', 7.0, .5, 0, .3); hit('grab', 7.72, .95, 0, .3)
# коробка: щелчок лампы, шкатулка, титр, глаза
hit('lamp', 8.02, .8, .1, .3); hit('creak', 8.12, .3, .2); seq(obox, 8.2, b/2, [('D5', 1), ('A5', 1), ('G#5', 1), ('A5', 1), ('F5', 1)], .24, .15, .9)
for i in range(13): hit('knock', 8.5+i*.045, .36, -.6+i*.1, .3, rate=1.05-.03*i)
hit('pin', 9.1, .5); shade(9.38, .95)
svesti(aut=[(0, .55), (.88, .8), (.95, .35), (.99, 1.15), *[x for T in (T2, T3, T4) for x in ((T-.14, 1), (T-.05, .4), (T-.01, 1.2))], (7.6, 1.15), (7.9, 1.2), (7.94, .05), (8.0, .1), (8.03, .75), (9.2, .7), (9.34, .15), (9.38, 1.15), (9.9, 1.1)], cut=9.87)
