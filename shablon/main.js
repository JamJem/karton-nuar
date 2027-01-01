'use strict';
const Q = new URLSearchParams(location.search), FPS = 24, NS = +Q.get('n') || 24;
const jpg = () => new Promise(r => cv.toBlob(r, 'image/jpeg', .97));
function drawAt(t) {
  let k = SCENES.findIndex(s => t < s.t1); if (k < 0) k = SCENES.length - 1; const s = SCENES[k];
  if (!s.o) { for (const z of SCENES) z.o = z === s ? z.o : null; s.o = s.make(); }
  const lt = t - s.t0, tq = Math.floor(lt*12 + 1e-4)/12, v = s.o(lt, tq, s.t1 - s.t0);
  render(v, NS, Math.floor(t*6 + 1e-4), Math.floor(t*12));
}
(async () => {
  const gi = gl.getExtension('WEBGL_debug_renderer_info'), gpu = gi ? gl.getParameter(gi.UNMASKED_RENDERER_WEBGL) : '?'; await log((/swiftshader|basic render|llvmpipe/i.test(gpu) ? 'ВНИМАНИЕ, рисует процессор, а не видеокарта: ' : 'видеокарта: ') + gpu);
  for (const n in FILM.scenes) if (!SCENES.some(s => s.name === n)) throw new Error('scenes.js: нет сцены «' + n + '» из film.json');
  if (Q.get('video')) { const a = Math.round((+Q.get('from') || 0)*FPS), b = Math.round((+Q.get('to') || SCENES.at(-1).t1)*FPS); for (let i = a; i < b; i++) { drawAt(i/FPS); await fetch('/frame', { method: 'POST', body: await jpg() }); } }
  else for (const t of Q.get('t').split(',')) { drawAt(+t); await fetch('/frame?name=' + (+t).toFixed(2).padStart(6, '0') + '.jpg', { method: 'POST', body: await jpg() }); }
  const e = gl.getError(); if (e) await log('gl error ' + e); await fetch('/done', { method: 'POST' });
})();
