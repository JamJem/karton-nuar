#!/usr/bin/env python3
"""Партитура фильма (пример — замени своей). Запуск: python3 audio.py <выход.wav>"""
from zvuk import *
u, k, n = T['улица'], T['контора'], T['название']
amb('drone', 0, DUR-.4, .4, 1, .02)
amb('rain', u, k, .4, .5, .3); amb('rain', k, n, .12, .3, .3, hi=1100) # в помещении дождь глуше
seq(obox, u+.6, .6, [('D5', 1), ('A5', 1), ('G#5', 1), ('A5', 2)], .16, -.2, .9)
walk('steps', u+.3, u+2.9, 3.4, .45, -.7, -.1); shade(u+3.42, .7, True); hit('breath', u+4, .3, .4)
hit('lamp', k+.05, .4); hit('card', k+.5, .5, .2); hit('pin', k+1.05, .7, .3, rate=.8); hit('creak', k+3.7, .35, -.5)
for i, nt in enumerate(('D2', 'C#2', 'D2', 'A#1')): play(bass(nt, 1.1), k+.3+i*1.2, .42, 0, .35)
for i in range(8): hit('knock', n+.7+i*.12, .42, -.7+i*.2, .4, rate=.95-.035*i)
for i, nt in enumerate(('D4', 'A4', 'G#4', 'A4')): play(piano(nt), n+.7+i*.55, .26, 0, .9)
hit('eye', n+2.7, .7, 0, .5); hit('riser', n+2.9, .8, 0, .3)
svesti(aut=[(0, .8), (u+3.3, .7), (u+3.42, 1.2), (k, .7), (k+1.6, .5), (n-.2, .3), (n, .8), (n+4.5, 1.4)], cut=n+4.6)
