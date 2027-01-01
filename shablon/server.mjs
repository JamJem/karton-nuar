// node server.mjs stills "1.0,5.5,..." <папка> [проходы]   — отдельные кадры
// VERT=1 перед командой — вертикальная версия 9:16
// node server.mjs video <выход.mp4> [проходы] [от] [до]     — весь ролик без звука
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import os from 'node:os'; import { spawn, spawnSync } from 'node:child_process'; import { fileURLToPath } from 'node:url';
const dir = path.dirname(fileURLToPath(import.meta.url)), [mode, a, b, c, d] = process.argv.slice(2);
let q, ff, out; if (mode === 'stills') { out = b; fs.mkdirSync(out, { recursive: true }); q = `t=${a}&n=${c || 24}`; } else { q = `video=1&n=${b || 48}&from=${c || 0}&to=${d || 0}`; ff = spawn('ffmpeg', ['-v','error','-y','-f','image2pipe','-c:v','mjpeg','-r','24','-i','-','-c:v','libx264','-preset','medium','-crf','19','-pix_fmt','yuv420p','-color_range','tv', a], { stdio: ['pipe','inherit','inherit'] }); }
if (process.env.VERT) q += '&v=1';
const CHROME = [process.env.CHROME, ...(process.platform === 'darwin' ? ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'] : process.platform === 'win32' ? [process.env.PROGRAMFILES, process.env['PROGRAMFILES(X86)'], process.env.LOCALAPPDATA].filter(Boolean).flatMap(d => [path.join(d, 'Google/Chrome/Application/chrome.exe'), path.join(d, 'Microsoft/Edge/Application/msedge.exe')]) : ['/usr/bin/google-chrome', '/usr/bin/chromium'])].find(p => p && fs.existsSync(p));
if (!CHROME) { console.log('ОШИБКА: не найден Chrome. Установи его или укажи путь в переменной CHROME'); process.exit(1); }
const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'karton-')); let chrome, done = 0; const t0 = Date.now();
const stop = code => { if (chrome && process.platform === 'win32') spawnSync('taskkill', ['/PID', String(chrome.pid), '/T', '/F'], { stdio: 'ignore' }); else chrome?.kill('SIGKILL'); const fin = () => setTimeout(() => { try { fs.rmSync(prof, { recursive: true, force: true, maxRetries: 10, retryDelay: 200 }); } catch {} process.exit(code); }, 400); if (ff) { ff.stdin.end(); ff.on('close', fin); } else fin(); };
const srv = http.createServer((rq, rs) => {
  const u = new URL(rq.url, 'http://x');
  if (rq.method === 'POST') { const ch = []; rq.on('data', x => ch.push(x)); rq.on('end', async () => { const buf = Buffer.concat(ch);
    if (u.pathname === '/log') { console.log(buf.toString()); if (buf.toString().startsWith('ОШИБКА')) stop(1); }
    else if (u.pathname === '/done') { console.log(`кадров ${done}, ${((Date.now()-t0)/1000).toFixed(0)} с`); rs.end(); return stop(0); }
    else if (ff) { if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r)); if (++done % 120 === 0) console.log(done, ((Date.now()-t0)/1000).toFixed(0) + ' с'); }
    else { fs.writeFileSync(path.join(out, u.searchParams.get('name')), buf); done++; } rs.end(); }); return; }
  if (u.pathname === '/film.js') { const film = JSON.parse(fs.readFileSync(path.join(dir, 'film.json'), 'utf8')), vf = path.join(dir, 'voice', 'times.json'), vo = fs.existsSync(vf) ? JSON.parse(fs.readFileSync(vf, 'utf8')).map((d, i) => [film.lines[i]?.t ?? 0, (film.lines[i]?.t ?? 0) + d.sec]) : []; rs.setHeader('Content-Type', 'text/javascript'); return rs.end(`const FILM=${JSON.stringify(film)},VO=${JSON.stringify(vo)};`); }
  const f = path.join(dir, u.pathname === '/' ? 'index.html' : path.basename(u.pathname)); if (!fs.existsSync(f)) { rs.statusCode = 404; return rs.end(); }
  rs.setHeader('Content-Type', f.endsWith('.js') ? 'text/javascript' : 'text/html'); rs.end(fs.readFileSync(f));
}).listen(0, '127.0.0.1', () => { chrome = spawn(CHROME, ['--headless=new', ...(process.platform === 'darwin' ? ['--use-angle=metal'] : ['--force_high_performance_gpu','--ignore-gpu-blocklist']),'--no-first-run','--no-default-browser-check','--disable-extensions','--disable-background-timer-throttling','--disable-renderer-backgrounding',`--user-data-dir=${prof}`,`http://127.0.0.1:${srv.address().port}/?${q}`], { stdio: 'ignore' }); });
