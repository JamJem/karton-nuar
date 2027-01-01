// Рисование на картоне: вырезанные формы, гуашь, тушь, штриховка. Координаты в единицах сцены, y вниз.
'use strict';
const TAU = Math.PI * 2;
const VERT = new URLSearchParams(location.search).get('v') === '1'; // вертикальная версия 9:16
function rng(s) { return () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const C = { ink:'#1d1a2c', night:'#222a52', deep:'#173c48', teal:'#2c6a70', kraft:'#b98b5b', kraftD:'#8a6039', cream:'#f3e6ca', red:'#c93f2c', ochre:'#dd9f38', sage:'#7c9470', rose:'#d88a82', plum:'#4d3058', lilac:'#8f7fb5', sky:'#6f9fb0', skin:'#eec6a0', brown:'#5d4433', dark:'#2a2233' };
const hex = h => [1,3,5].map(i => parseInt(h.slice(i, i+2), 16));
const mixc = (a, b, t) => { const p = hex(a), q = hex(b); return '#' + p.map((v, i) => Math.round(v + (q[i]-v)*t).toString(16).padStart(2, '0')).join(''); };
const rgba = (h, a) => `rgba(${hex(h)},${a})`;
const rot = (p, a, cx = 0, cy = 0) => p.map(([x, y]) => [cx + (x-cx)*Math.cos(a) - (y-cy)*Math.sin(a), cy + (x-cx)*Math.sin(a) + (y-cy)*Math.cos(a)]);
const shift = (p, dx, dy) => p.map(([x, y]) => [x+dx, y+dy]);

// --- формы (списки точек). Мало граней = вырезано ножницами ---
const ell = (x, y, rx, ry = rx, n = 26, a0 = 0, a1 = TAU) => Array.from({ length: n + (a1-a0 < TAU-.01 ? 1 : 0) }, (_, i) => { const a = a0 + (a1-a0)*i/n; return [x + Math.cos(a)*rx, y + Math.sin(a)*ry]; });
const rect = (x, y, w, h) => [[x,y],[x+w,y],[x+w,y+h],[x,y+h]];
function spl(p, n = 5, closed = true) { // сглаживание через точки
  const o = [], L = p.length, g = i => closed ? p[(i+L)%L] : p[Math.max(0, Math.min(L-1, i))];
  for (let i = 0; i < (closed ? L : L-1); i++) { const a = g(i-1), b = g(i), c = g(i+1), d = g(i+2); for (let k = 0; k < n; k++) { const t = k/n, t2 = t*t, t3 = t2*t; o.push([0,1].map(j => .5*(2*b[j] + (c[j]-a[j])*t + (2*a[j]-5*b[j]+4*c[j]-d[j])*t2 + (3*b[j]-a[j]-3*c[j]+d[j])*t3))); } }
  if (!closed) o.push(p[L-1]); return o;
}
function rough(p, R, amp = .012, step = .28) { // неровный рез
  const o = []; for (let i = 0; i < p.length; i++) { const a = p[i], b = p[(i+1)%p.length], d = Math.hypot(b[0]-a[0], b[1]-a[1]), n = Math.max(1, Math.round(d/step)); for (let k = 0; k < n; k++) o.push([a[0]+(b[0]-a[0])*k/n + (R()-.5)*2*amp, a[1]+(b[1]-a[1])*k/n + (R()-.5)*2*amp]); } return o;
}
function trace(c, p) { c.beginPath(); p.forEach((q, i) => i ? c.lineTo(q[0], q[1]) : c.moveTo(q[0], q[1])); c.closePath(); }
const bbox = p => { const x = p.map(q => q[0]), y = p.map(q => q[1]); return [Math.min(...x), Math.min(...y), Math.max(...x), Math.max(...y)]; };

// зерно бумаги
const GRAIN = (() => { const c = new OffscreenCanvas(512, 512), x = c.getContext('2d'), R = rng(99), d = x.createImageData(512, 512);
  for (let i = 0; i < d.data.length; i += 4) { const v = 128 + (R()-.5)*70; d.data[i] = d.data[i+1] = d.data[i+2] = v; d.data[i+3] = 255; } x.putImageData(d, 0, 0);
  for (let i = 0; i < 900; i++) { const a = R()*TAU, l = 6+R()*22, px = R()*512, py = R()*512; x.strokeStyle = R() < .5 ? 'rgba(255,255,255,.16)' : 'rgba(0,0,0,.16)'; x.lineWidth = .6+R(); x.beginPath(); x.moveTo(px, py); x.quadraticCurveTo(px+Math.cos(a)*l*.5+R()*6, py+Math.sin(a)*l*.5, px+Math.cos(a)*l, py+Math.sin(a)*l); x.stroke(); }
  return c; })();

// вырезанный лист: цвет, светлая кромка среза, гуашевые разводы, зерно, тень от соседнего листа
function cut(c, p, col, o = {}) {
  const R = c.R, q = o.clean ? p : rough(p, R, o.amp ?? .012, o.step ?? .28), [x0, y0, x1, y1] = bbox(q), w = x1-x0, h = y1-y0, m = Math.max(w, h);
  c.save(); trace(c, q);
  if (o.sh) { c.shadowColor = 'rgba(15,8,25,.55)'; c.shadowBlur = .09*c.ppu*o.sh; c.shadowOffsetX = .025*c.ppu*o.sh; c.shadowOffsetY = .05*c.ppu*o.sh; }
  c.fillStyle = col; c.fill(); c.shadowColor = 'transparent'; c.clip();
  const n = o.mott ?? 12; for (let i = 0; i < n; i++) { const gx = x0+R()*w, gy = y0+R()*h, r = m*(.12+R()*.3), g = c.createRadialGradient(gx, gy, 0, gx, gy, r), k = R() < .5 ? '255,240,210' : '30,10,45'; g.addColorStop(0, `rgba(${k},${.05+R()*.09})`); g.addColorStop(1, `rgba(${k},0)`); c.fillStyle = g; c.fillRect(x0, y0, w, h); }
  const bs = o.brush ?? Math.min(90, 8 + w*h*1.1); // сухая кисть: пучок тонких волосков
  for (let i = 0; i < bs; i++) { const by = y0+R()*h, bx = x0+(R()*1.2-.2)*w, bl = Math.min(3.2, w*(.25+R()*.5)), bw = Math.min(.22, m*.07), k = 5+R()*6|0, lt = R() < .55, dy = (R()-.5)*bw*2; for (let j = 0; j < k; j++) { c.strokeStyle = lt ? `rgba(255,243,220,${.03+R()*.07})` : `rgba(22,6,44,${.03+R()*.08})`; c.lineWidth = bw*(.05+R()*.13); const yy = by+(j/k-.5)*bw, s0 = R()*bl*.2; c.beginPath(); c.moveTo(bx+s0, yy); c.quadraticCurveTo(bx+bl*.5, yy+dy, bx+bl*(.8+R()*.2), yy+dy*.6); c.stroke(); } }
  const sh = o.shade ?? .22, lg = c.createLinearGradient(x0, y0, x0+w*.35, y1); lg.addColorStop(0, `rgba(255,244,220,${sh*.55})`); lg.addColorStop(.45, 'rgba(255,244,220,0)'); lg.addColorStop(1, `rgba(25,5,45,${sh})`); c.fillStyle = lg; c.fillRect(x0, y0, w, h);
  c.globalCompositeOperation = 'overlay'; c.globalAlpha = o.grain ?? .5; c.save(); const pt = c.createPattern(GRAIN, 'repeat'); c.scale(1/150, 1/150); c.fillStyle = pt; c.fillRect(x0*150, y0*150, w*150, h*150); c.restore(); c.globalAlpha = 1; c.globalCompositeOperation = 'source-over';
  const rm = o.rim ?? .02; if (rm > 0) { c.strokeStyle = o.rimCol || 'rgba(255,243,218,.75)'; c.lineWidth = rm*2; trace(c, rough(q, R, rm*.35, 9)); c.stroke(); }
  c.restore(); return q;
}
// тушь: линия живой толщины
function ink(c, p, w = .03, col = C.ink, o = {}) {
  const J = c.J, s = o.raw ? p : spl(p, 7, false), n = s.length; c.save(); c.strokeStyle = col; const ph = J()*9, j = o.j ?? w*.35;
  for (let pass = 0; pass < (o.pass ?? 2); pass++) { c.globalAlpha = (o.a ?? 1)*(pass ? .55 : .95); let px, py; for (let i = 0; i < n; i++) { const t = i/(n-1 || 1), tp = o.flat ? 1 : .35+.65*Math.sin(Math.PI*Math.min(1, Math.max(0, t*.92+.04))), x = s[i][0]+(J()-.5)*j, y = s[i][1]+(J()-.5)*j; if (i) { c.lineWidth = w*tp*(.8+.3*Math.sin(i*.7+ph)); c.beginPath(); c.moveTo(px, py); c.lineTo(x, y); c.stroke(); } px = x; py = y; } }
  c.restore();
}
const loop = p => [...p, p[0], p[1]];
// карандашная штриховка внутри формы
function hatch(c, p, o = {}) {
  const [x0, y0, x1, y1] = o.box || bbox(p), J = c.R, a = o.ang ?? -.8, g = o.gap ?? .07, cx = (x0+x1)/2, cy = (y0+y1)/2, r = Math.hypot(x1-x0, y1-y0)/2;
  c.save(); trace(c, p); c.clip(); if (o.box) { c.beginPath(); c.rect(x0, y0, x1-x0, y1-y0); c.clip(); } c.translate(cx, cy); c.rotate(a); c.strokeStyle = o.col || C.ink;
  for (let y = -r; y < r; y += g*(.75+J()*.5)) { c.globalAlpha = (o.a ?? .3)*(.5+J()*.6); c.lineWidth = (o.w ?? .014)*(.7+J()*.6); const s = -r+J()*r*.25, e = r-J()*r*.25; c.beginPath(); c.moveTo(s, y); c.quadraticCurveTo(0, y+(J()-.5)*g*.7, e, y+(J()-.5)*g*.6); c.stroke(); }
  c.restore();
}
function dots(c, p, o = {}) { const [x0, y0, x1, y1] = bbox(p), R = c.R; c.save(); trace(c, p); c.clip(); for (let i = 0; i < (o.n ?? 40); i++) { c.globalAlpha = (o.a ?? .5)*(.5+R()*.5); c.fillStyle = o.col || C.cream; c.beginPath(); c.arc(x0+R()*(x1-x0), y0+R()*(y1-y0), (o.r ?? .03)*(.4+R()), 0, 7); c.fill(); } c.restore(); }
// гофра: там, где верхний слой картона оторван
function corr(c, p, o = {}) {
  const [x0, y0, x1, y1] = bbox(p); cut(c, p, o.col || '#a87a4c', { rim: 0, mott: 8, ...o }); c.save(); trace(c, p); c.clip();
  const g = o.gap ?? .1; for (let x = x0; x < x1; x += g) { const k = c.createLinearGradient(x, 0, x+g, 0); k.addColorStop(0, 'rgba(50,25,10,.5)'); k.addColorStop(.45, 'rgba(255,225,170,.3)'); k.addColorStop(1, 'rgba(50,25,10,.45)'); c.fillStyle = k; c.fillRect(x, y0, g, y1-y0); } c.restore();
}
function torn(p, R, amp = .06) { return rough(p, R, amp, .12); }
function brad(c, x, y, r = .055) { const g = c.createRadialGradient(x-r*.35, y-r*.4, 0, x, y, r); g.addColorStop(0, '#ffeeb0'); g.addColorStop(.5, '#cf9a3f'); g.addColorStop(1, '#6d4414'); c.save(); c.shadowColor = 'rgba(0,0,0,.6)'; c.shadowBlur = 4; c.shadowOffsetY = 2; c.fillStyle = g; c.beginPath(); c.arc(x, y, r, 0, 7); c.fill(); c.restore(); }
function hole(c, p) { c.save(); c.globalCompositeOperation = 'destination-out'; trace(c, p); c.fill(); c.restore(); }
const star = (x, y, r, k = .42, n = 5, a = -Math.PI/2) => Array.from({ length: n*2 }, (_, i) => { const q = a + i*Math.PI/n, s = i%2 ? r*k : r; return [x+Math.cos(q)*s, y+Math.sin(q)*s]; });

// --- свечение ---
const glowP = (r, col, em = 1, sq = 1) => piece([-r, -r*sq, r, r*sq], c => { const g = c.createRadialGradient(0, 0, 0, 0, 0, r); g.addColorStop(0, rgba(col, .9)); g.addColorStop(.25, rgba(col, .38)); g.addColorStop(.6, rgba(col, .09)); g.addColorStop(1, rgba(col, 0)); c.save(); c.scale(1, sq); c.fillStyle = g; c.fillRect(-r, -r, r*2, r*2); c.restore(); }, { ppu: 60, glow: true, em, th: 0 });
const coneP = (w0, w1, h, col, em = .5) => piece([-w1*1.1, 0, w1*1.1, h], c => { c.filter = 'blur(9px)'; const g = c.createLinearGradient(0, 0, 0, h); g.addColorStop(0, rgba(col, .75)); g.addColorStop(1, rgba(col, 0)); c.fillStyle = g; trace(c, [[-w0,.05],[w0,.05],[w1,h],[-w1,h]]); c.fill(); }, { ppu: 60, glow: true, em, th: 0 });

// --- глаз из слоёв: белок, радужка, веки за рамкой с прорезью ---
const almond = (w, h, n = 12) => [...Array.from({ length: n+1 }, (_, i) => { const t = i/n; return [-w + 2*w*t, -h*Math.pow(Math.sin(Math.PI*t), .85)]; }), ...Array.from({ length: n-1 }, (_, i) => { const t = 1-(i+1)/n; return [-w + 2*w*t, h*.85*Math.pow(Math.sin(Math.PI*t), .85)]; })];
function mkEye(w, h, o = {}) {
  const iris = o.iris || C.ochre, lid = o.lid || C.plum, r = h*.72;
  const ball = piece([-w*1.05, -h*1.1, w*1.05, h*1.1], c => { cut(c, rect(-w*1.04, -h*1.08, w*2.08, h*2.16), o.white || '#f4ead2', { rim: 0 }); for (let i = 0; i < 12; i++) { const s = i%2 ? 1 : -1, y = (c.R()-.5)*h; ink(c, [[s*w*.95, y], [s*w*(.75), y+(c.R()-.5)*h*.3], [s*w*.55, y+(c.R()-.5)*h*.4]], w*.018, '#c0503f', { a: .7 }); } }, { th: .03, ppu: o.ppu || 140 });
  const ir = piece([-r*1.1, -r*1.1, r*1.1, r*1.1], c => { cut(c, ell(0, 0, r, r, 22), iris, { rim: .02, sh: 1 }); for (let i = 0; i < 26; i++) { const a = i/26*TAU; ink(c, [[Math.cos(a)*r*.45, Math.sin(a)*r*.45], [Math.cos(a+.05)*r*.92, Math.sin(a+.05)*r*.92]], r*.05, i%3 ? C.ink : C.cream, { a: .55, pass: 1 }); } cut(c, ell(0, 0, r*.46, r*.46, 16), '#120e1c', { rim: 0, sh: 1 }); cut(c, ell(-r*.2, -r*.24, r*.13, r*.1, 9), '#fffaf0', { rim: 0 }); }, { th: .05, ppu: o.ppu || 140 });
  const L = s => piece([-w*1.15, s < 0 ? -h*1.5 : -h*.12, w*1.15, s < 0 ? h*.12 : h*1.5], c => { const e = almond(w*1.1, h*.1, 10).slice(0, 11).map(([x, y]) => [x, -s*Math.abs(y)*.0]); const p = s < 0 ? [[-w*.72,-h*1.22],[w*.72,-h*1.22],[w*1.12,-h*.45],[w*1.12,0],...spl([[w*1.12,0],[w*.5,h*.05],[-w*.5,h*.05],[-w*1.12,0]], 4, false)] : [[-w*1.12,0],...spl([[-w*1.12,0],[-w*.5,-h*.04],[w*.5,-h*.04],[w*1.12,0]], 4, false),[w*1.12,h*.45],[w*.72,h*1.22],[-w*.72,h*1.22],[-w*1.12,h*.45]]; cut(c, p, lid, { rim: .015 }); hatch(c, p, { ang: .1, gap: h*.13, a: .35 }); if (s < 0) ink(c, [[-w*1.05, -h*.02], [0, h*.02], [w*1.05, -h*.02]], h*.1, C.ink, { flat: true }); }, { th: .03, ppu: o.ppu || 140 });
  const up = L(-1), dn = L(1); ball.z = -.3; ir.z = -.22; up.z = -.14; dn.z = -.15;
  const g = group(ball, ir, up, dn); g.ir = ir;
  g.open = k => { up.y = h*(-.12 + 1.15*k) - h*.0; dn.y = h*(-.12 - .85*k); }; g.look = (x, y) => { ir.x = x*w*.42; ir.y = y*h*.28; }; g.open(0); return g;
}
