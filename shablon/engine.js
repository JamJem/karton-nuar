// Движок картонного театра: вырезанные карточки с толщиной, мягкие тени, затенение в щелях и глубина резкости.
// Каждый кадр складывается из N проходов со сдвигом света, объектива и пикселя.
'use strict';
// Настроение задаёт film.json → look: noir (тёмный, холодные тени, зерно) или svetlyy (тёплый, насыщенный)
const LOOK = { noir: { ex: .86, sat: .74, con: .45, split: 1, vig: 1.25, grain: .04 }, svetlyy: { ex: 1, sat: 1.0, con: 0, split: 0, vig: .75, grain: .022 } }[FILM.look] || (() => { throw new Error('film.json: look должен быть noir или svetlyy'); })();
const W = VERT ? 1080 : 1920, H = VERT ? 1920 : 1080;
const cv = document.getElementById('c'); cv.width = W; cv.height = H;
const gl = cv.getContext('webgl2', { antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
gl.getExtension('EXT_color_buffer_float'); gl.getExtension('OES_texture_float_linear');
const ANI = gl.getExtension('EXT_texture_filter_anisotropic');

// ---------- матрицы (по столбцам) ----------
const M4 = {
  id: () => [1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1],
  mul(a, b) { const o = new Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c*4+r] = a[r]*b[c*4] + a[4+r]*b[c*4+1] + a[8+r]*b[c*4+2] + a[12+r]*b[c*4+3]; return o; },
  trs(n) {
    const cx = Math.cos(n.rx), sx = Math.sin(n.rx), cy = Math.cos(n.ry), sy = Math.sin(n.ry), cz = Math.cos(n.rz), sz = Math.sin(n.rz);
    // T * Rz * Ry * Rx * S
    const r00 = cz*cy, r01 = cz*sy*sx - sz*cx, r02 = cz*sy*cx + sz*sx;
    const r10 = sz*cy, r11 = sz*sy*sx + cz*cx, r12 = sz*sy*cx - cz*sx;
    const r20 = -sy, r21 = cy*sx, r22 = cy*cx;
    return [r00*n.sx, r10*n.sx, r20*n.sx, 0, r01*n.sy, r11*n.sy, r21*n.sy, 0, r02, r12, r22, 0, n.x, n.y, n.z, 1];
  },
  persp(f, as, n, fr) { const t = 1/Math.tan(f/2); return [t/as,0,0,0, 0,t,0,0, 0,0,(fr+n)/(n-fr),-1, 0,0,2*fr*n/(n-fr),0]; },
  ortho(s, n, f) { return [1/s,0,0,0, 0,1/s,0,0, 0,0,-2/(f-n),0, 0,0,-(f+n)/(f-n),1]; },
  look(e, c, up = [0,1,0]) {
    const z = V.nrm(V.sub(e, c)), x = V.nrm(V.cross(up, z)), y = V.cross(z, x);
    return [x[0],y[0],z[0],0, x[1],y[1],z[1],0, x[2],y[2],z[2],0, -V.dot(x,e),-V.dot(y,e),-V.dot(z,e),1];
  },
};
const V = {
  sub: (a, b) => [a[0]-b[0], a[1]-b[1], a[2]-b[2]], add: (a, b) => [a[0]+b[0], a[1]+b[1], a[2]+b[2]],
  mul: (a, s) => [a[0]*s, a[1]*s, a[2]*s], dot: (a, b) => a[0]*b[0] + a[1]*b[1] + a[2]*b[2],
  cross: (a, b) => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]],
  len: a => Math.hypot(...a), nrm: a => { const l = Math.hypot(...a) || 1; return [a[0]/l, a[1]/l, a[2]/l]; },
  mix: (a, b, t) => a.map((v, i) => v + (b[i] - v) * t),
};

// ---------- узлы сцены ----------
class Node {
  constructor(o = {}) { Object.assign(this, { x:0, y:0, z:0, rx:0, ry:0, rz:0, sx:1, sy:1, vis:true, kids:[], em:0, tint:[1,1,1], a:1 }, o); }
  add(...k) { for (const c of k) { c.par = this; this.kids.push(c); } return this; }
  at(x, y, z = this.z) { this.x = x; this.y = y; this.z = z; return this; }
  scale(s) { this.sx = s; this.sy = s; return this; }
}
function texOf(canvas) {
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, canvas);
  gl.generateMipmap(gl.TEXTURE_2D);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  if (ANI) gl.texParameterf(gl.TEXTURE_2D, ANI.TEXTURE_MAX_ANISOTROPY_EXT, 8);
  return t;
}
let SEED = 1;
// Карточка: b = [x0,y0,x1,y1] в единицах сцены (y вниз), (0,0) — точка вращения.
function piece(b, draw, o = {}) {
  const ppu = o.ppu || 140, w = b[2]-b[0], h = b[3]-b[1], nv = o.boil || 1, tex = [], seed = o.seed || SEED++;
  for (let v = 0; v < nv; v++) {
    const c = new OffscreenCanvas(Math.max(2, Math.ceil(w*ppu)), Math.max(2, Math.ceil(h*ppu)));
    const x = c.getContext('2d'); x.scale(c.width/w, c.height/h); x.translate(-b[0], -b[1]);
    x.ppu = ppu; x.R = rng(seed*7919 + 13); x.J = rng(seed*104729 + v*31 + 7); x.lineCap = x.lineJoin = 'round';
    draw(x); tex.push(texOf(c));
  }
  let back = null;
  if (o.back) { const c = new OffscreenCanvas(Math.ceil(w*ppu), Math.ceil(h*ppu)), x = c.getContext('2d'); x.scale(ppu, ppu); x.translate(-b[0], -b[1]); x.ppu = ppu; x.R = rng(seed+5); x.J = rng(seed+6); x.lineCap = x.lineJoin = 'round'; o.back(x); back = texOf(c); }
  return new Node({ rect: [b[0], b[1], w, h], tex, back, th: o.th ?? 0.07, side: o.side || [0.62,0.43,0.26], em: o.em || 0, glow: !!o.glow, off: Math.floor(seed*3.7) });
}
const group = (...k) => new Node().add(...k);

// ---------- шейдеры ----------
function prog(vs, fs) {
  const p = gl.createProgram();
  for (const [t, s] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
    const sh = gl.createShader(t); gl.shaderSource(sh, '#version 300 es\nprecision highp float;precision highp sampler2DShadow;\n' + s); gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(sh));
    gl.attachShader(p, sh);
  }
  gl.bindAttribLocation(p, 0, 'aP'); gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
  const u = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
  for (let i = 0; i < n; i++) { const nm = gl.getActiveUniform(p, i).name.replace('[0]', ''); u[nm] = gl.getUniformLocation(p, nm); }
  return { p, u };
}
const VS = `in vec2 aP; uniform mat4 uM,uVP; uniform vec4 uRect; uniform float uTh,uN;
out vec2 uv,lp; out vec3 P,N,T,B; out float vK;
void main(){ float k=uN>1.5?float(gl_InstanceID)/(uN-1.):0.; vec2 q=uRect.xy+aP*uRect.zw; vK=k; uv=aP; lp=q;
 vec4 w=uM*vec4(q.x,-q.y,-k*uTh,1.); P=w.xyz; T=normalize(uM[0].xyz); B=normalize(uM[1].xyz); N=normalize(uM[2].xyz); gl_Position=uVP*w; }`;
const FS_SH = `in vec2 uv; uniform sampler2D uT; void main(){ if(texture(uT,uv).a<.5) discard; }`;
const FS = `in vec2 uv,lp; in vec3 P,N,T,B; in float vK; out vec4 o;
uniform sampler2D uT,uBk,uNz; uniform sampler2DShadow uS1,uS2; uniform mat4 uL1,uL2;
uniform vec3 uKp,uKd,uKc,uSd,uSc,uCam,uFogC,uTint,uSide; uniform vec2 uKa,uFog; uniform float uEm,uFlip,uHasBk,uMode,uA;
uniform vec4 uPp[6]; uniform vec3 uPc[6];
vec3 lin(vec3 c){return pow(c,vec3(2.2));}
float sh(sampler2DShadow s,mat4 m,vec3 p){ vec4 q=m*vec4(p,1.); vec3 c=q.xyz/q.w*.5+.5; if(any(lessThan(c,vec3(0.)))||any(greaterThan(c,vec3(1.)))) return 1.; return texture(s,vec3(c.xy,c.z)); }
void main(){
 vec4 t=texture(uT,uv);
 if(uMode>.5){ // свечение и титры: без обрезки
   vec3 c=t.a>0.?t.rgb/t.a:vec3(0.); o=vec4(lin(c)*uTint*uEm*t.a*uA,uMode>1.5?t.a*uA:0.); return; }
 if(t.a<.5) discard;
 vec3 col=lin(t.rgb/t.a)*uTint; float em=uEm;
 bool bk=(gl_FrontFacing?-1.:1.)*uFlip<0.;
 vec3 n=N; 
 if(bk){ n=-N; vec4 b=texture(uBk,uv); col=uHasBk>.5&&b.a>.3?lin(b.rgb/b.a):uSide*(.8+.12*sin(lp.x*70.)); em=0.; }
 else if(vK>.01){ float f=vK>.15&&vK<.85?.55+.45*sin((lp.x+lp.y)*60.):1.1; col=uSide*f; em=0.; }
 vec2 d=texture(uNz,lp*.31).rg-.5; n=normalize(n+(T*d.x+B*d.y)*.9);
 vec3 L=uKp-P; float dl=length(L); L/=dl; vec3 Nb=bk?-N:N; vec3 Po=P+Nb*.015;
 float cone=smoothstep(uKa.y,uKa.x,dot(-L,uKd));
 vec3 c=col*uKc*max(dot(n,L),0.)*cone*sh(uS1,uL1,Po);
 c+=col*uSc*2.*max(dot(n,uSd),0.)*sh(uS2,uL2,Po+Nb*.02);
 for(int i=0;i<6;i++){ if(uPp[i].w<=0.) continue; vec3 l=uPp[i].xyz-P; float d2=dot(l,l); c+=col*uPc[i]*(.35+.65*max(dot(n,normalize(l)),0.))/(1.+pow(d2/(uPp[i].w*uPp[i].w),1.5)); }
 c+=col*em;
 float fd=max(0.,distance(uCam,P)-uFog.x); c=mix(c,uFogC,(1.-exp(-fd*uFog.y))*(em>0.?.35:1.));
 o=vec4(c,1.);
}`;
const VQ = `in vec2 aP; out vec2 uv; void main(){ uv=aP; gl_Position=vec4(aP*2.-1.,0.,1.); }`;
const pMain = prog(VS, FS), pSh = prog(VS, FS_SH);
const pAdd = prog(VQ, `in vec2 uv; out vec4 o; uniform sampler2D uT; uniform float uW; void main(){ o=vec4(min(texture(uT,uv).rgb,vec3(6.))*uW,1.); }`);
const pPost = prog(VQ, `in vec2 uv; out vec4 o; uniform sampler2D uT; uniform float uEx,uBl,uFade,uSeed,uSat,uWhite,uCon,uSpl,uVig,uGr;
 float h(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233))+uSeed)*43758.5453); }
 void main(){ vec3 c=texture(uT,uv).rgb; vec3 b=vec3(0.); for(int i=2;i<7;i++) b+=textureLod(uT,uv,float(i)).rgb*.2; c=mix(c,b,.06)+max(b-.45,0.)*uBl;
 c*=uEx; c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14); float l=dot(c,vec3(.3,.6,.1)); c=mix(vec3(l),c,uSat);
 c=mix(c,c*c*(3.-2.*c),uCon); l=dot(c,vec3(.3,.6,.1)); c*=mix(vec3(1.),mix(vec3(.80,.95,1.12),vec3(1.06,1.,.9),smoothstep(.05,.6,l)),uSpl); vec2 q=uv-.5; c*=1.-dot(q,q)*uVig; c=pow(clamp(c,0.,1.),vec3(1./2.2)); c+= (h(gl_FragCoord.xy)-.5)*uGr; c=mix(c,vec3(.95,.91,.82),uWhite); o=vec4(c*uFade,1.); }`);

const quad = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, quad);
gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0,0,1,0,0,1,1,1]), gl.STATIC_DRAW);
gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);

function target(w, h, mip) {
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
  gl.texStorage2D(gl.TEXTURE_2D, mip ? 8 : 1, gl.RGBA16F, w, h);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
  const d = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, d); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, w, h);
  gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, d);
  return { t, f };
}
function shadowMap(s) {
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.DEPTH_COMPONENT24, s, s);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, t, 0);
  gl.drawBuffers([gl.NONE]); gl.readBuffer(gl.NONE); return { t, f, s };
}
const RT = target(W, H), ACC = target(W, H, true), S1 = shadowMap(2048), S2 = shadowMap(1536);

// карта неровностей бумаги
const NZ = (() => {
  const s = 512, R = rng(4242), h = new Float32Array(s*s);
  for (let o = 0; o < 5; o++) { const g = 8 << o, a = 1 / (1 + o*.55), v = Array.from({ length: g*g }, () => R());
    for (let y = 0; y < s; y++) for (let x = 0; x < s; x++) { const fx = x/s*g, fy = y/s*g, ix = fx|0, iy = fy|0, tx = fx-ix, ty = fy-iy, q = (a,b) => v[(b%g)*g+(a%g)];
      const sx = tx*tx*(3-2*tx), sy = ty*ty*(3-2*ty); h[y*s+x] += a*((q(ix,iy)*(1-sx)+q(ix+1,iy)*sx)*(1-sy)+(q(ix,iy+1)*(1-sx)+q(ix+1,iy+1)*sx)*sy); } }
  for (let i = 0; i < 2600; i++) { let x = R()*s, y = R()*s, a = R()*6.28, v = (R()-.4)*.5; for (let k = 0; k < 22; k++) { h[((y|0)&511)*s+((x|0)&511)] += v; x += Math.cos(a); y += Math.sin(a); a += (R()-.5)*.3; x = (x+s)%s; y = (y+s)%s; } }
  const d = new Uint8Array(s*s*4); for (let y = 0; y < s; y++) for (let x = 0; x < s; x++) { const i = y*s+x, gx = h[y*s+((x+1)&511)]-h[i], gy = h[((y+1)&511)*s+x]-h[i]; d[i*4] = Math.max(0, Math.min(255, 128-gx*210)); d[i*4+1] = Math.max(0, Math.min(255, 128+gy*210)); d[i*4+3] = 255; }
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, s, s, 0, gl.RGBA, gl.UNSIGNED_BYTE, d); gl.generateMipmap(gl.TEXTURE_2D);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); return t;
})();

function flatten(n, m, out, boil) {
  if (!n.vis) return;
  const w = M4.mul(m, M4.trs(n));
  if (n.tex) { const det = (w[0]*w[5]-w[1]*w[4])*w[10] - (w[0]*w[6]-w[2]*w[4])*w[9] + (w[1]*w[6]-w[2]*w[5])*w[8]; out.push({ n, m: new Float32Array(w), flip: Math.sign(det) || 1, t: n.tex[(boil + n.off) % n.tex.length] }); }
  for (const k of n.kids) flatten(k, w, out, boil);
}
const SHELLS = 6;
function drawList(list, pr, full) {
  const u = pr.u; let lt = null;
  for (const it of list) {
    const n = it.n;
    gl.uniformMatrix4fv(u.uM, false, it.m); gl.uniform4fv(u.uRect, n.rect); gl.uniform1f(u.uTh, n.th); const ns = n.th > 0.001 && !n.glow ? SHELLS : 1; gl.uniform1f(u.uN, ns);
    if (it.t !== lt) { gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, it.t); lt = it.t; }
    if (full) { gl.uniform1f(u.uEm, n.em); gl.uniform1f(u.uA, n.a); gl.uniform1f(u.uFlip, it.flip); gl.uniform3fv(u.uTint, n.tint); gl.uniform3fv(u.uSide, n.side); gl.uniform1f(u.uHasBk, n.back ? 1 : 0);
      if (n.back) { gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, n.back); } }
    gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, ns);
  }
}
const g8 = (() => { let g = 1.5; for (let i = 0; i < 40; i++) g = Math.pow(1+g, 1/9); return Array.from({ length: 8 }, (_, i) => Math.pow(1/g, i+1)); })();
const disk = (a, b) => { const r = Math.sqrt(a), t = b*Math.PI*2; return [r*Math.cos(t), r*Math.sin(t)]; };

// v: { roots, cap, cam:{e,c,fov,focus,ap,up}, key:{p,c,col,ang,size}, sky:{col,axis}, pts:[{p,r,col}], fog:{c,s,d}, ex, bl, fade, sat, white }
function render(v, NS, boil, seed) {
  const all = [], cap = []; for (const r of v.roots) flatten(r, M4.id(), all, boil);
  if (v.cap) flatten(v.cap, M4.id(), cap, boil);
  const solid = all.filter(i => !i.n.glow), caster = solid.filter(i => !i.n.nosh), glow = all.filter(i => i.n.glow);
  const { e, c, fov = 26, ap = .12 } = v.cam, f = fov*Math.PI/180, focus = v.cam.focus ?? V.len(V.sub(e, c));
  const fw = V.nrm(V.sub(c, e)), rt = V.nrm(V.cross(fw, v.cam.up || [0,1,0])), up = V.cross(rt, fw), hh = Math.tan(f/2);
  gl.bindFramebuffer(gl.FRAMEBUFFER, ACC.f); gl.viewport(0, 0, W, H); gl.clearColor(0,0,0,0); gl.clear(gl.COLOR_BUFFER_BIT);
  for (let i = 0; i < NS; i++) {
    const q = g8.map((a, k) => (.5 + a*(i+1) + k*.137) % 1);
    const ld = disk(q[2], q[3]), kd = disk(q[4], q[5]);
    // ключевой свет
    const K = v.key, kf = V.nrm(V.sub(K.c, K.p)), kr = V.nrm(V.cross(kf, [0.01,1,0])), ku = V.cross(kr, kf);
    const kp = V.add(K.p, V.add(V.mul(kr, kd[0]*K.size), V.mul(ku, kd[1]*K.size)));
    const L1 = M4.mul(M4.persp(Math.min(2.6, K.ang*2.15*Math.PI/180), 1, 1.5, 70), M4.look(kp, K.c, [0.01,1,0]));
    // рассеянный свет со случайного направления — мягкое затенение в щелях
    const ax = V.nrm(v.sky.axis || [0,.45,1]), z = q[6], a = q[7]*Math.PI*2, sr = Math.sqrt(1-z*z); const tx = V.nrm(V.cross(ax, [0,1,.01])), ty = V.cross(ax, tx);
    const sd = V.nrm(V.add(V.mul(ax, z+.02), V.add(V.mul(tx, sr*Math.cos(a)), V.mul(ty, sr*Math.sin(a)))));
    const sc = v.sky.c || c, L2 = M4.mul(M4.ortho(v.sky.r || 14, 1, 80), M4.look(V.add(sc, V.mul(sd, 40)), sc, [0.01,1,0.02]));
    gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.disable(gl.BLEND);
    gl.useProgram(pSh.p); gl.uniform1i(pSh.u.uT, 0);
    for (const [S, L] of [[S1, L1], [S2, L2]]) { gl.bindFramebuffer(gl.FRAMEBUFFER, S.f); gl.viewport(0, 0, S.s, S.s); gl.clear(gl.DEPTH_BUFFER_BIT); gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(1.5, 2); gl.uniformMatrix4fv(pSh.u.uVP, false, new Float32Array(L)); drawList(caster, pSh, false); }
    gl.disable(gl.POLYGON_OFFSET_FILL);
    // камера со сдвигом по зрачку
    const eo = V.add(e, V.add(V.mul(rt, ld[0]*ap), V.mul(up, ld[1]*ap))), fp = V.add(e, V.mul(fw, focus));
    const Pm = M4.persp(f, W/H, .3, 120); const jx = (q[0]-.5)*2/W, jy = (q[1]-.5)*2/H;
    // сдвиг проекции вместо поворота, чтобы плоскость резкости осталась на месте
    const view = M4.look(eo, V.add(eo, fw), up); Pm[8] = -ld[0]*ap/(focus*hh*W/H)*-1*-1 + jx; Pm[9] = -ld[1]*ap/(focus*hh) + jy;
    const VP = M4.mul(Pm, view), u = pMain.u;
    gl.bindFramebuffer(gl.FRAMEBUFFER, RT.f); gl.viewport(0, 0, W, H); gl.clearColor(...v.fog.c, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.useProgram(pMain.p); gl.uniformMatrix4fv(u.uVP, false, new Float32Array(VP)); gl.uniformMatrix4fv(u.uL1, false, new Float32Array(L1)); gl.uniformMatrix4fv(u.uL2, false, new Float32Array(L2));
    gl.uniform1i(u.uT, 0); gl.uniform1i(u.uBk, 1); gl.uniform1i(u.uNz, 2); gl.uniform1i(u.uS1, 3); gl.uniform1i(u.uS2, 4);
    gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, NZ); gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, S1.t); gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, S2.t);
    gl.uniform3fv(u.uKp, kp); gl.uniform3fv(u.uKd, kf); gl.uniform3fv(u.uKc, K.col); const ca = Math.cos(K.ang*Math.PI/180); gl.uniform2f(u.uKa, Math.cos(K.ang*(K.soft ?? .55)*Math.PI/180), ca);
    gl.uniform3fv(u.uSd, sd); gl.uniform3fv(u.uSc, v.sky.col); gl.uniform3fv(u.uCam, e); gl.uniform3fv(u.uFogC, v.fog.c); gl.uniform2f(u.uFog, v.fog.s, v.fog.d);
    const pp = new Float32Array(24), pc = new Float32Array(18); (v.pts || []).slice(0, 6).forEach((l, k) => { pp.set([...l.p, l.r], k*4); pc.set(l.col, k*3); }); gl.uniform4fv(u.uPp, pp); gl.uniform3fv(u.uPc, pc);
    gl.uniform1f(u.uMode, 0); drawList(solid, pMain, true);
    gl.enable(gl.BLEND); gl.depthMask(false);
    if (glow.length) { gl.uniform1f(u.uMode, 1); gl.blendFunc(gl.ONE, gl.ONE); drawList(glow, pMain, true); }
    if (cap.length) { // титры: своя неподвижная камера 16×9
      const cp = M4.persp(VERT ? 2*Math.atan(8/19.49) : 26*Math.PI/180, W/H, 1, 60); cp[8] = jx; cp[9] = jy; gl.uniformMatrix4fv(u.uVP, false, new Float32Array(M4.mul(cp, M4.look([0,0,19.49], [0,0,0]))));
      gl.disable(gl.DEPTH_TEST); gl.uniform1f(u.uMode, 2); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); drawList(cap, pMain, true); }
    gl.disable(gl.DEPTH_TEST); gl.depthMask(true);
    gl.bindFramebuffer(gl.FRAMEBUFFER, ACC.f); gl.useProgram(pAdd.p); gl.blendFunc(gl.ONE, gl.ONE); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, RT.t); gl.uniform1i(pAdd.u.uT, 0); gl.uniform1f(pAdd.u.uW, 1/NS); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }
  gl.disable(gl.BLEND); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.useProgram(pPost.p); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, ACC.t); gl.generateMipmap(gl.TEXTURE_2D);
  const u = pPost.u; gl.uniform1i(u.uT, 0); gl.uniform1f(u.uEx, (v.ex ?? .9)*LOOK.ex); gl.uniform1f(u.uBl, v.bl ?? .5); gl.uniform1f(u.uFade, v.fade ?? 1); gl.uniform1f(u.uSeed, (seed*1.37) % 50); gl.uniform1f(u.uSat, v.sat ?? LOOK.sat); gl.uniform1f(u.uCon, LOOK.con); gl.uniform1f(u.uSpl, LOOK.split); gl.uniform1f(u.uVig, LOOK.vig); gl.uniform1f(u.uGr, LOOK.grain); gl.uniform1f(u.uWhite, v.white ?? 0);
  gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
}
