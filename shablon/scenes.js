// Сцены фильма. Порядок и длительность — в film.json. Этот файл — рабочий пример: замени сцены своими.
// make() строит декорации один раз и возвращает (t, q, D): t — плавное время для камеры, q — время «через кадр» для кукол, D — длина сцены.
// Вернуть: roots, cam {e,c,ap,focus}, key (прожектор), sky (заливка), pts (лампы, до 6), fog, ex, fade, cap (титры).
'use strict';

scene('улица', () => {
  const sky = nightSky(56, 34); sky.at(0, 4, -22); const moon = mkMoon(2.2); moon.at(-4.2, 7.2, -18); const cl1 = cloud(5.5, '#4a5590'); cl1.at(5.5, 7.6, -15);
  const houses = [-13,-8.6,-4.4,0,4.4,8.8,13].map((x, i) => { const b = bldg(3.6+hsh(i), 6.5+hsh(i, 2)*3, ['#3a4680','#4b4a86','#2f4d74','#514072'][i%4], { seed: 100+i, lit: .3, ppu: 80 }); b.at(x, -4.6, -6-hsh(i, 3)*3); return b; });
  const ground = piece([-18,-.3,18,5], c => corr(c, rect(-18, 0, 36, 5), { col: '#5a5460' }), { ppu: 50, th: .2 }); ground.at(0, -3.9, .5);
  const h = mkHelper(), l = mkLantern(); h.armF.f.add(l); l.at(0, -.62, .1); const sh = mkShade(); sh.root.at(VERT ? 1.9 : 3.4, -3.9, -2.5); const rain = rainSheet(26, 220, .9, 1); rain.z = 2.5;
  const cp = caption(['ПРОБНЫЙ КАДР'], { size: .74, y: -3.5, v: [['ПРОБНЫЙ', 'КАДР'], .9, -4.8] }); // v — строки, размер и высота для 9:16
  return (t, q) => {
    const w = sg(q, .2, 2.9); h.root.at(lp(-7, -1.2, w), -3.8, 1); if (w < 1) h.walk(q*1.7); else h.idle(q);
    h.face(q > 3.7 ? 'scared' : q%2.3 > 2.15 ? 'blink' : 'calm', .9, 0); l.rz = -(h.armF.rz+h.armF.f.rz)+Math.sin(q*3)*.1; // сначала взгляд, потом тело
    sh.idle(q); sh.lit(q < 3.2 ? 0 : q < 3.3 ? 1 : q < 3.42 ? .1 : 1); rain.y = rainY(q, 13)+2; cl1.x = 5.5+Math.sin(q*.35)*.5; cp.show(q, 1.2, 4.2);
    const k = io(sg(t, 0, 4.6));
    return { roots: [sky, moon, cl1, ...houses, ground, h.root, sh.root, rain], cap: cp,
      cam: VERT ? vc(lp(-.6, .4, k), lp(.6, -.4, k), 0, lp(8.4, 6.8, k)) : { e: [lp(-.8, .8, k), lp(.8, 0, k), lp(20, 15, k)], c: [lp(-.8, .8, k), lp(.7, -.2, k), 0], ap: .11, focus: lp(19, 14, k) },
      key: { p: [-9, 12, 13], c: [0, 0, -2], col: [.75, .85, 1.2], ang: 42, size: 1.1 }, sky: { col: [.07, .09, .18], r: 20 }, pts: [{ p: [h.root.x-.4, -2.6, 2], r: 2, col: [1.8, 1.05, .35] }],
      fog: { c: [.022, .028, .06], s: 16, d: .035 }, fade: Math.min(sg(t, 0, .5), 1-sg(t, 4.6, 4.95)) };
  };
});

scene('контора', () => {
  const set = office(), d = mkDetective(), h = mkHelper(), bd = cork(5, 3.6); bd.at(3.6, 1.2, -2.15); const cd = card('clock', '#c9953f'), pn = pin(C.red);
  return (t, q) => {
    d.root.at(.9, -3.6, .2); d.root.sx = -1; d.idle(q); if (speaks(q+5)) d.talk(q); h.root.at(-2.0, -3.6, 1); h.idle(q, 2); h.face(q > 4.3 ? 'scared' : q%2.6 > 2.45 ? 'blink' : 'calm', q > 4 ? -.9 : .8, -.5);
    const k = sg(q, .5, 1.05), e = o3(k); cd.vis = k > 0; cd.at(lp(-4, 3.6, e), lp(-3, 1.2, e)+Math.sin(k*Math.PI), lp(5, -1.95, e)); cd.rz = lp(2.4, -.05, e); cd.ry = lp(-5, 0, e); pn.vis = q > 1.05; pn.at(3.6, 2.35, -1.8);
    const z = io(sg(t, 1.2, 5));
    return { roots: [...set, bd, cd, pn, d.root, h.root], cam: VERT ? vc(lp(0, -.6, z), -.4, .5, lp(7.4, 5.6, z)) : { e: [lp(.8, -.5, z), .1, lp(18, 12.5, z)], c: [lp(.8, -.5, z), lp(0, -.6, z), 0], ap: .11, focus: lp(17.5, 12, z) },
      key: { p: [2, 8, 9], c: [0, -.5, -1], col: [1.9, 1.5, .95], ang: 36, size: .8 }, sky: { col: [.06, .075, .12], r: 16 }, pts: [], fog: { c: [.02, .02, .04], s: 30, d: 0 }, fade: t > 5.3 ? 0 : sg(t, 0, .12) };
  };
});

scene('название', () => {
  const sky = nightSky(48, 28); sky.at(0, 2, -12); const moon = mkMoon(2.7); moon.at(0, VERT ? 4.2 : 2.9, -7); const tt = title('НАЗВАНИЕ', { w: VERT ? 7.6 : 13, y: -1.4 }), yr = yarn(60, '#8e1a15', .06);
  return (t, q) => {
    tt.drop(q, .3); yr.set(u => [lp(-7.6, 7.6, u), -1.4-tt.size*.8+Math.sin(u*9+q*.5)*.15, .7], io(sg(q, 1.6, 2.9))); moon.eye.open(io(sg(q, 2.8, 3.4))); moon.eye.look(0, lp(-1, 0, io(sg(q, 3.8, 4))));
    return { roots: [sky, moon, ...tt.nodes, yr], cam: VERT ? vc(0, .4, 0, 9, .1) : { e: [0, .2, 19.5], c: [0, 0, 0], ap: .1, focus: 19 }, key: { p: [-7, 9, 14], c: [0, 0, -1], col: [.9, .9, 1], ang: 42, size: 1.1 }, sky: { col: [.07, .085, .17], r: 16 }, pts: [{ p: [0, moon.y, -5.2], r: 3, col: [.7, .56, .28] }], fog: { c: [.035, .045, .12], s: 18, d: .04 }, fade: t > 4.6 ? 0 : sg(t, 0, .5) };
  };
});
