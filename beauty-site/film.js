/* Maison Lumière: "Bir Damla Işık"
   Scroll-driven film player. Real path-traced frames (film/p = portrait, film/l = 2.39:1) are blended
   on the GPU along pre-computed motion vectors, so the picture moves continuously at any scroll speed. */
{
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const BASE = window.ML_FILM_BASE || 'film/';
  const section = $('#film'), stage = $('.stage'), gate = $('.gate'), cv = $('#screen');
  // title letters glimmer in one by one, in no particular order
  $$('.big').forEach((el, n) => { const t = el.textContent; el.setAttribute('aria-label', t); el.textContent = ''; [...t].forEach((c, i) => { const s = document.createElement('span'); s.textContent = c; s.setAttribute('aria-hidden', 'true'); s.style.setProperty('--d', `${((i * 5 + n * 3) % 7) * .13}s`); el.append(s); }); });

  /* ---------------------------------------------------------------- edit
     shot, first frame, last frame, length in screens of scroll, seconds when played, dissolve in (screens) */
  const INTRO = 1.2; // screens of scroll from the seat to the inside of the picture
  const EDIT = [
    ['drop', 0, 3, INTRO, 6.5], ['drop', 3, 9, .75, 4.2], ['drop', 9, 17, .7, 1.7], ['drop', 17, 44, 1.7, 8.5], ['drop', 44, 68, 1.7, 9.5], ['drop', 68, 80, .8, 4],
    ['ritual', 0, 10, 1, 5, .4], ['ritual', 10, 34, 1.5, 7.5], ['ritual', 34, 48, 1.4, 8],
    ['hall', 0, 40, 2.6, 13, .4], ['hall', 40, 64, 1.8, 9.5]
  ];
  const shots = {}; let END = 0, SECS = 0; const clock = [[0, 0]];
  for (const [name, a, b, len, sec, over = 0] of EDIT) {
    const s = shots[name] ||= { name, x: [END - over], y: [a], over, start: END - over };
    if (s.x.length === 1 && over) END -= over;
    END += len; SECS += sec; s.x.push(END); s.y.push(b); s.end = END; clock.push([END, SECS]);
  }
  const list = Object.values(shots);
  for (const s of list) { // monotone cubic: no speed jumps between segments
    const n = s.x.length, d = [], m = [];
    for (let i = 0; i < n - 1; i++) d.push((s.y[i + 1] - s.y[i]) / (s.x[i + 1] - s.x[i]));
    m[0] = d[0]; m[n - 1] = d[n - 2]; for (let i = 1; i < n - 1; i++) m[i] = 2 * d[i - 1] * d[i] / (d[i - 1] + d[i]);
    s.at = p => {
      if (p <= s.x[0]) return s.y[0]; if (p >= s.x[n - 1]) return s.y[n - 1];
      let i = 0; while (p > s.x[i + 1]) i++;
      const h = s.x[i + 1] - s.x[i], t = (p - s.x[i]) / h, u = 1 - t;
      return s.y[i] * (1 + 2 * t) * u * u + m[i] * h * t * u * u + s.y[i + 1] * t * t * (3 - 2 * t) - m[i + 1] * h * t * t * u;
    };
  }
  const posOf = key => { // "drop:44" -> position in screens
    const [n, f] = key.split(':'), s = shots[n]; let a = s.x[0], b = s.x.at(-1);
    for (let i = 0; i < 24; i++) { const c = (a + b) / 2; s.at(c) < +f ? a = c : b = c; } return (a + b) / 2;
  };
  const secsAt = p => { let i = 0; while (i < clock.length - 2 && p > clock[i + 1][0]) i++; const [a, s] = clock[i], [b, t] = clock[i + 1]; return s + (t - s) * clamp((p - a) / (b - a)); };
  const posAtSec = q => { let i = 0; while (i < clock.length - 2 && q > clock[i + 1][1]) i++; const [a, s] = clock[i], [b, t] = clock[i + 1]; return a + (b - a) * clamp((q - s) / (t - s)); };
  /* reframing: where the picture is cropped (-1..1 along the cropped side), so captions never cover the subject */
  const FRAMING = {
    p: { drop: [[46, 0], [56, .4], [68, .4], [76, 0]], ritual: [[28, 0], [36, .75]], hall: [[29, 0], [37, 1], [45, 1], [53, 0]] },
    l: { hall: [[29, 0], [37, -1], [45, -1], [53, 0]] }
  };
  const framing = (name, v) => { const K = FRAMING[orient]?.[name]; if (!K) return 0; if (v <= K[0][0]) return K[0][1]; for (let i = 1; i < K.length; i++) if (v < K[i][0]) return K[i - 1][1] + (K[i][1] - K[i - 1][1]) * smooth(K[i - 1][0], K[i][0], v); return K.at(-1)[1]; };
  const HOLD = .45; // the last title rests on the white screen
  section.style.setProperty('--len', (END + HOLD + 1).toFixed(3));

  /* ---------------------------------------------------------------- the cinema
     Rendered in depth layers by a level camera; hole = the screen, vp = vanishing point (image fractions),
     focal in image widths, distances in metres. Moving the camera is then plain perspective. */
  const ROOM = {
    p: { ar: 9 / 16, hole: [.09, .17151, .82, .30991], vp: [.5, .405], focal: 1.82838, wall: 8.25, row3: 5.5, row2: 3.8, row1: 2.1, lift: .21 },
    l: { ar: 16 / 9, hole: [.25799, .21979, .48403, .36109], vp: [.5, .497], focal: .79864, wall: 8.25, row3: 5.5, row2: 3.8, row1: 2.1, lift: 0 }
  };
  const room = $('.room'), leader = $('.leader'), opening = $('.cue--open .cue__in');
  const layers = ['wall', 'row3', 'row2', 'row1'].map(d => { const el = document.createElement('div'); el.className = 'room__' + d; room.append(el); return { d, el }; });
  let G = null, hasRoom = false, inside = null;
  function furnish(o) { // -> loading jobs for the five pictures of the room
    hasRoom = false; stage.classList.remove('has-room'); layers.forEach(l => l.el.replaceChildren());
    return ['off', 'on', 'row3', 'row2', 'row1'].map(n => { const i = new Image(); i.alt = ''; i.decoding = 'async'; if (n === 'on') i.className = 'room__on'; const host = layers.find(l => l.d === n) || layers[0]; host.el.append(i); return { at: 0, lv: -3, run: async () => { i.src = `${BASE}room/${o}-${n}.webp`; await i.decode(); loaded++; } }; });
  }
  function seat(top, bot, h, gt) {
    const J = ROOM[orient] || ROOM.p, iw = Math.max(W, H * J.ar), ih = iw / J.ar, ox = (W - iw) / 2, oy = Math.min(0, Math.max((H - ih) / 2, top + 8 - J.hole[1] * ih)), [x, y, w, k] = J.hole;
    G = { J, iw, hw: w * iw, hh: k * ih, hy: oy + (y + k / 2) * ih, vy: oy + J.vp[1] * ih, gh: h, gy: gt + h / 2, F: iw * J.focal };
    G.dolly = J.wall * (1 - 1 / (Math.max(W / G.hw, h / G.hh) * 1.02));
    for (const { el } of layers) Object.assign(el.style, { left: ox + 'px', top: oy + 'px', width: iw + 'px', height: ih + 'px', transformOrigin: `${J.vp[0] * 100}% ${J.vp[1] * 100}%` });
    const at = target() > INTRO * .5 || !room ? [0, gt, W, h] : [ox + x * iw - 1, oy + y * ih - 1, G.hw + 2, G.hh + 2]; ['--lx', '--ly', '--lw', '--lh'].forEach((n, i) => leader.style.setProperty(n, at[i].toFixed(1) + 'px'));
  }
  function walk(q, t, live) { // q: 0 = in the seat, 1 = through the screen
    const now = q >= 1 || !hasRoom; if (now !== inside) { inside = now; stage.classList.toggle('is-inside', now); if (now) { gate.style.transform = ''; room.style.opacity = ''; } }
    if (now) return; if (reduce) q = 0;
    const veil = 1 - smooth(.93, 1, q); q = Math.min(1, q / .93); // the last bit only fades what is left around the picture
    const { J, F } = G, ez = q * q * (3 - 2 * q), D = G.dolly * q * (.42 + .58 * q * (2 - q) * (q + .5) / 1.5), up = .42 * smooth(0, .75, q);
    const mx = live * (Math.sin(t * .27) * .016 + sx * 3), my = live * (Math.sin(t * .21 + 1) * .007 + sy * 1.6), sw = J.wall / (J.wall - D), cy = G.hy + (G.gy - G.hy) * ez;
    const T = cy - (G.vy + sw * (G.hy - G.vy) + F * up / (J.wall - D));
    for (const { d, el } of layers) { const left = J[d] - D; if (left < .3) { el.style.visibility = 'hidden'; continue; } el.style.visibility = ''; el.style.transform = `translate3d(${(F * mx / left).toFixed(2)}px,${(F * (up + my) / left + T).toFixed(2)}px,0) scale(${(J[d] / left).toFixed(5)})`; }
    // the picture is glued to the screen until it is as large as the gate, then the screen opens up around it
    const a = G.hw * sw / W, b = G.hh * sw / G.gh, f = 1 + (Math.min(Math.max(1, b), Math.max(a, b)) / (1 + .02 * q) - 1) * veil, fy = (cy + Math.max(0, Math.min(J.lift * G.gh * f, (f * G.gh - G.hh * sw) / 2))) * (1 - ez) + G.gy * ez;
    gate.style.transform = `translate3d(${(F * mx / (J.wall - D)).toFixed(2)}px,${(fy - G.gy + F * my / (J.wall - D)).toFixed(2)}px,0) scale(${f.toFixed(5)})`;
    room.style.opacity = veil < 1 ? veil.toFixed(3) : '';
    opening.style.transform = `translate3d(0,${(q * q * 900).toFixed(1)}px,0)`; opening.style.opacity = (1 - smooth(.06, .34, q)).toFixed(3);
  }

  /* ---------------------------------------------------------------- geometry */
  let W = 0, H = 0, unit = 1, orient = '', man = null, crop = [1, 1], fine = 1;
  let noWide = false; const wanted = () => noWide ? 'p' : innerWidth / Math.max(1, stage.clientHeight) < .92 ? 'p' : 'l';
  function layout() {
    W = stage.clientWidth; H = unit = stage.clientHeight;
    const cs = getComputedStyle(stage), top = parseFloat(cs.getPropertyValue('--bar-t')) || 56, bot = parseFloat(cs.getPropertyValue('--bar-b')) || 64;
    const ratio = orient === 'l' ? 1440 / 602 : 720 / 1280, avail = H - top - bot, h = Math.round(clamp(W / ratio, Math.min(avail, H * .74), avail));
    const gt = Math.round(top + (avail - h) / 2); stage.style.setProperty('--gt', `${gt}px`); stage.style.setProperty('--gh', `${h}px`); seat(top, bot, h, gt);
    const dpr = Math.min(devicePixelRatio || 1, 2), cap = Math.min(1, (orient === 'l' ? 1800 : 900) / (W * dpr));
    cv.width = Math.round(W * dpr * cap * fine); cv.height = Math.round(h * dpr * cap * fine);
    const g = W / h; crop = g > ratio ? [1, ratio / g] : [g / ratio, 1]; dirty = true;
  }

  /* ---------------------------------------------------------------- loading */
  let frames = {}, dirty = true, loaded = 0, need = 1, ready = false, gen = 0;
  const bitmap = async b => { try { return await createImageBitmap(b, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }); } catch { return createImageBitmap(b); } };
  // whatever is nearest to the playhead comes first, coarse steps before fine ones
  const next = jobs => { let k = 0, best = 1e9; jobs.forEach((j, i) => { const c = j.lv * 1.4 + Math.abs(j.at - head - .4); if (c < best) { best = c; k = i; } }); return jobs.splice(k, 1)[0]; };
  async function pull(jobs, width) { await Promise.all(Array.from({ length: width }, async () => { while (jobs.length) try { await next(jobs).run(); } catch { /* a missing frame is bridged by its neighbours */ } })); }
  const blobOf = async u => { const r = await fetch(u); if (!r.ok) throw r.status; return r.blob(); };
  async function load(o) {
    orient = o; retime(); const my = ++gen; let m;
    try { const res = await fetch(`${BASE}${o}.json`); if (!res.ok) throw res.status; m = await res.json(); }
    catch (e) { if (my !== gen) return; if (o === 'l') { noWide = true; return load('p'); } throw e; } // without the wide print the tall one is shown
    if (my !== gen) return;
    freeAll(); frames = {}; man = m; loaded = 0; layout();
    const all = [];
    for (const s of m.shots) { const S = shots[s.name]; if (!S) continue; const L = s.ids.map((id, i) => ({ v: s.keys[i], i, url: `${BASE}${o}/${s.name}-${id}.webp`, blob: null, tex: null, busy: false, used: 0 })); frames[s.name] = { ...s, L, flow: null }; all.push(...L.map(f => ({ f, s: s.name }))); }
    const get = ({ f, s }) => ({ at: posOf(`${s}:${f.v}`), lv: f.i % 4 === 0 ? 0 : f.i % 2 === 0 ? 1 : 2, run: async () => { if (my !== gen || f.blob) return; f.blob = await blobOf(f.url); loaded++; dirty = true; } });
    const flow = n => ({ at: shots[n].start, lv: -1, run: async () => { const F = frames[n], b = await bitmap(await blobOf(`${BASE}${o}/${n}-flow.webp`)); if (my === gen) { F.flow = texture(b); b.close?.(); dirty = true; } } });
    // the leader counts down until the part around the playhead is here
    const near = j => j.at > head - .4 && j.at < head + 1.9, jobs = all.map(get), first = jobs.filter(near), here = (list.find(s => head <= s.end) || list.at(-1)).name, decor = furnish(o);
    need = first.length + decor.length; const hall = pull(decor, 5).then(() => { if (my !== gen) return; hasRoom = !!layers[0].el.firstChild?.naturalWidth; stage.classList.toggle('has-room', hasRoom); });
    await Promise.all([hall, pull([...first, flow(here)], 5)]); if (my !== gen) return;
    ready = true; stage.classList.add('is-ready'); document.dispatchEvent(new Event('film:ready'));
    await pull([...m.shots.filter(s => s.name !== here).map(s => flow(s.name)), ...jobs.filter(j => !first.includes(j))], 6);
  }

  /* ---------------------------------------------------------------- GPU */
  const gl = cv.getContext('webgl', { alpha: false, antialias: false, powerPreference: 'high-performance' }), c2 = gl ? null : cv.getContext('2d');
  let prog, U = {}, dust, DU = {}, blank, quad, dots; const DOTS = 54;
  const VS = 'attribute vec2 a;varying vec2 v;void main(){v=vec2(a.x*.5+.5,.5-a.y*.5);gl_Position=vec4(a,0.,1.);}';
  // motion maps: rg = rest of the motion around an affine part (X, Y), b = which frame shows this spot (0 first, .5 both, 1 second); centred half-way
  const FS = `precision highp float;varying vec2 v;
uniform sampler2D A0,B0,F0,A1,B1,F1;uniform vec4 T0,T1;uniform vec3 P0,P1,X0,X1,Y0,Y1;uniform vec2 M0,M1,S0,S1,crop,sway,res,tile;uniform float zoom,mixv,time,fade,white,grain;uniform vec4 TB,BB;uniform vec3 XB,YB;uniform vec2 MB;
struct S{vec3 a,b;float w,e;};float wet;
// the liquid is a layer of its own (only looked at inside the box BB): rg = its motion, b = distance to its outline in px; o = time - .5
vec3 bd(vec2 p){p=clamp(p,.6/tile,1.-.6/tile);vec3 c=(texture2D(F0,TB.xy+p*TB.zw).rgb*255.-128.)/127.;return vec3(c.rg*MB+vec2(dot(XB,vec3(1.,p)),dot(YB,vec3(1.,p))),c.b*64.);}
vec3 liq(vec2 p,float o){vec3 f=bd(p);f=bd(p-o*f.xy);f=bd(p-o*f.xy);return bd(p-o*f.xy);}
float off(vec2 p){vec2 q=step(0.,p)*step(p,vec2(1.));return 1.-q.x*q.y;}
// hidden in both frames: take the picture right next to the liquid
vec2 beside(vec2 p,float o,float d,float k){vec2 u=1./tile;vec2 g=vec2(liq(p+vec2(u.x,0.),o).z-liq(p-vec2(u.x,0.),o).z,liq(p+vec2(0.,u.y),o).z-liq(p-vec2(0.,u.y),o).z);return p-g/(length(g)+.001)*k*max(0.,d+8.)*u*.1;}
vec3 fl(sampler2D F,vec4 T,vec2 m,vec3 X,vec3 Y,vec2 p){p=clamp(p,.6/tile,1.-.6/tile);vec3 c=texture2D(F,T.xy+p*T.zw).rgb;return vec3((c.rg*255.-128.)/127.*m+vec2(dot(X,vec3(1.,p)),dot(Y,vec3(1.,p))),clamp(c.b,.03,.97));}
S see(sampler2D A,sampler2D B,vec3 f,float t,vec2 p){S s;vec2 a=p-t*f.xy,b=p+(1.-t)*f.xy;s.w=f.z;
 if(wet>.5){float u=liq(a,-.5).z,v=liq(b,.5).z,x=max(smoothstep(-5.,-3.,u),off(a)),y=max(smoothstep(-5.,-3.,v),off(b));s.w=clamp((s.w+(1.-s.w)*x*(1.-y))*(1.-y*(1.-x)),.004,.996);
  if(x*y>.01){a=beside(a,-.5,u,x*y);b=beside(b,.5,v,x*y);}}
 s.a=texture2D(A,a).rgb;s.b=texture2D(B,b).rgb;vec3 d=abs(s.a-s.b);s.e=max(d.r,max(d.g,d.b))*(1.-abs(2.*f.z-1.));return s;}
vec3 one(S s,float t){return mix(s.a,s.b,t*s.w/((1.-t)*(1.-s.w)+t*s.w));}
vec3 back(sampler2D A,sampler2D B,sampler2D F,vec4 T,vec2 m,vec3 X,vec3 Y,vec3 P,vec2 p){float t=P.x;
 if(P.y<.5)return mix(texture2D(A,p).rgb,texture2D(B,p).rgb,smoothstep(.40,.60,t));
 float o=t-.5;vec2 q=p-o*fl(F,T,m,X,Y,p).xy;q=p-o*fl(F,T,m,X,Y,q).xy;S s=see(A,B,fl(F,T,m,X,Y,q),t,p);
 if(s.e<.03)return one(s,t);
 // both halves disagree: ask the four neighbouring cells too, the better a candidate fits the more it counts
 float g=clamp((s.e-.03)/.05,0.,1.),k=exp(-45.*s.e),z=k;vec3 c=one(s,t)*k;vec2 u=1./tile;
 s=see(A,B,fl(F,T,m,X,Y,q+vec2(u.x,0.)),t,p);k=g*exp(-45.*s.e-.9);c+=one(s,t)*k;z+=k;s=see(A,B,fl(F,T,m,X,Y,q-vec2(u.x,0.)),t,p);k=g*exp(-45.*s.e-.9);c+=one(s,t)*k;z+=k;
 s=see(A,B,fl(F,T,m,X,Y,q+vec2(0.,u.y)),t,p);k=g*exp(-45.*s.e-.9);c+=one(s,t)*k;z+=k;s=see(A,B,fl(F,T,m,X,Y,q-vec2(0.,u.y)),t,p);k=g*exp(-45.*s.e-.9);c+=one(s,t)*k;z+=k;
 return c/z;}
vec3 lay(sampler2D A,sampler2D B,sampler2D F,vec4 T,vec2 m,vec3 X,vec3 Y,vec3 P,vec2 p){vec3 c=back(A,B,F,T,m,X,Y,P,p);if(wet<.5)return c;float t=P.x;
 vec3 f=liq(p,t-.5);float k=smoothstep(-3.,-1.,f.z);return k>0.?mix(c,mix(texture2D(A,p-t*f.xy).rgb,texture2D(B,p+(1.-t)*f.xy).rgb,t),k):c;}
float h(vec2 p){p=fract(p*vec2(443.897,441.423));p+=dot(p,p.yx+19.19);return fract((p.x+p.y)*p.x);}
void main(){vec2 q=(v-.5)/zoom;vec2 p=q*crop+.5+sway;vec4 n=step(BB,vec4(p+S0,p+S0));wet=n.x*n.y*(1.-n.z)*(1.-n.w);vec3 c=lay(A0,B0,F0,T0,M0,X0,Y0,P0,p+S0);
 if(mixv>0.){wet=0.;vec3 d=lay(A1,B1,F1,T1,M1,X1,Y1,P1,p+S1);float l=dot(c,vec3(.3,.59,.11)),k=smoothstep(0.,1.,clamp(mixv*1.9-.45+(l-.5)*.7,0.,1.));float burn=k*(1.-k)*4.;c=mix(c,d,k)+vec3(1.,.55,.22)*burn*.20;}
 float r=dot(q*vec2(1.,.9),q*vec2(1.,.9));c*=1.-smoothstep(.12,.62,r)*.42;
 float g=h(v*res*.5+fract(time*7.13)*91.7)-.5,l=dot(c,vec3(.3,.59,.11));c+=g*grain*(.35+l*(1.-l)*2.6);
 c*=fade;c=mix(c*(1.+white*2.2),vec3(.984,.965,.933),smoothstep(.25,1.,white));gl_FragColor=vec4(c,1.);}`;
  const DV = `attribute vec4 a;uniform float time,px,asp,go,amt;varying float b,z;void main(){z=a.z;vec2 p=vec2(fract(a.x+sin(time*.05+a.w*6.3)*.05+time*.004*(a.w-.5)),fract(a.y+time*(.006+.012*a.w)+go*(.10+.55*a.z)));
 float e=smoothstep(0.,.12,p.x)*smoothstep(0.,.12,1.-p.x)*smoothstep(0.,.15,p.y)*smoothstep(0.,.15,1.-p.y);b=e*amt*(.35+.65*pow(.5+.5*sin(time*(.4+a.w)+a.w*40.),2.))/(1.+a.z*a.z*26.);gl_Position=vec4(p*2.-1.,0.,1.);gl_PointSize=px*(.006+.062*a.z*a.z);}`;
  const DF = `precision mediump float;varying float b,z;void main(){float d=length(gl_PointCoord-.5)*2.;float s=smoothstep(1.,.86,d)*(.62+.5*smoothstep(.55,.95,d));float t=exp(-d*d*5.);float m=mix(t*1.6,s,smoothstep(.18,.42,z));gl_FragColor=vec4(vec3(1.,.74,.42)*m*b,1.);}`;
  const mk = (vs, fs) => { const p = gl.createProgram(); for (const [t, s] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) console.warn(gl.getShaderInfoLog(o)); gl.attachShader(p, o); } gl.linkProgram(p); const u = {}; for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) { const n = gl.getActiveUniform(p, i).name; u[n] = gl.getUniformLocation(p, n); } return [p, u]; };
  function texture(src) {
    if (!gl) return src; const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    if (src) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, src); else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, 1, 1, 0, gl.RGB, gl.UNSIGNED_BYTE, new Uint8Array([0, 0, 0]));
    for (const [k, x] of [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR]]) gl.texParameteri(gl.TEXTURE_2D, k, x); return t;
  }
  function initGL() {
    if (!gl) return; [prog, U] = mk(VS, FS); [dust, DU] = mk(DV, DF); blank = texture(null);
    quad = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, quad); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    let s = 7; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647, d = []; for (let i = 0; i < DOTS; i++) d.push(rnd(), rnd(), Math.pow(rnd(), 1.7), rnd()); dots = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, dots); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(d), gl.STATIC_DRAW);
  }
  const free = f => { if (f.tex) { gl ? gl.deleteTexture(f.tex) : f.tex.close?.(); f.tex = null; } };
  function freeAll() { for (const F of Object.values(frames)) { F.L.forEach(free); if (gl && F.flow) gl.deleteTexture(F.flow); } }
  cv.addEventListener('webglcontextlost', e => e.preventDefault());
  cv.addEventListener('webglcontextrestored', () => { for (const F of Object.values(frames)) { F.L.forEach(f => f.tex = null); F.flow = null; } initGL(); load(orient); });
  initGL();

  /* keep a window of decoded frames around the playhead, more of them in the direction of travel */
  let tick = 0; const MAX = 18;
  function warm(F, v, dir) {
    let i = 0; while (i < F.L.length - 1 && F.L[i + 1].v <= v) i++;
    const order = [0, 1]; for (let k = 1; k <= 6; k++) order.push(dir >= 0 ? 1 + k : -k, k <= 2 ? (dir >= 0 ? -k : 1 + k) : 99);
    let live = 0; for (const o of order) {
      const f = F.L[i + o]; if (!f) continue; f.used = tick; if (f.tex || f.busy || !f.blob || live > 2) continue;
      f.busy = true; live++; bitmap(f.blob).then(b => { f.busy = false; if (frames[F.name] !== F) return b.close?.(); f.tex = texture(b); if (gl) b.close?.(); dirty = true; evict(); }, () => { f.busy = false; });
    }
  }
  function evict() { const L = Object.values(frames).flatMap(F => F.L).filter(f => f.tex); if (L.length > MAX) L.sort((a, b) => a.used - b.used).slice(0, L.length - MAX).forEach(free); }
  function pick(F, v) { // bracketing decoded frames
    let a = null, b = null; for (const f of F.L) if (f.tex) { if (f.v <= v) a = f; else { b = f; break; } }
    a ||= b; b ||= a; if (!a) return null; const adj = b.i === a.i + 1, mag = adj ? F.mag[a.i] : 0;
    return { a, b, t: a === b ? 0 : clamp((v - a.v) / (b.v - a.v)), flow: mag > 0 && F.flow, mag, n: a.i, F, v };
  }
  function bind(k, r) {
    const base = k * 3, set = (u, t, name) => { gl.activeTexture(gl.TEXTURE0 + base + u); gl.bindTexture(gl.TEXTURE_2D, t); gl.uniform1i(U[name + k], base + u); };
    set(0, r ? r.a.tex : blank, 'A'); set(1, r ? r.b.tex : blank, 'B'); set(2, r && r.flow || blank, 'F'); if (!r) return;
    const c = r.n % r.F.cols, w = Math.floor(r.n / r.F.cols); gl.uniform4f(U['T' + k], c / r.F.cols, w / r.F.rows, 1 / r.F.cols, 1 / r.F.rows); gl.uniform2f(U['M' + k], r.mag / man.w, r.mag / man.h); const a = r.F.aff?.[r.n] || [0, 0, 0, 0, 0, 0]; gl.uniform3f(U['X' + k], a[0] / man.w, a[1] / man.w, a[2] / man.w); gl.uniform3f(U['Y' + k], a[3] / man.h, a[4] / man.h, a[5] / man.h); gl.uniform3f(U['P' + k], r.t, r.flow ? 1 : 0, 0);
    if (!k) { const B = r.flow ? r.F.body?.[r.n] ?? -1 : -1, j = B - (r.F.L.length - 1); gl.uniform4f(U.BB, ...(B < 0 ? [0, 0, 0, 0] : r.F.bbox[j])); if (B >= 0) { const e = r.F.baff[j], g = r.F.bmag[j]; gl.uniform4f(U.TB, B % r.F.cols / r.F.cols, Math.floor(B / r.F.cols) / r.F.rows, 1 / r.F.cols, 1 / r.F.rows); gl.uniform2f(U.MB, g / man.w, g / man.h); gl.uniform3f(U.XB, e[0] / man.w, e[1] / man.w, e[2] / man.w); gl.uniform3f(U.YB, e[3] / man.h, e[4] / man.h, e[5] / man.h); } }
    const s = framing(r.F.name, r.v); gl.uniform2f(U['S' + k], s * Math.max(0, (1 - crop[0]) / 2 - .008), s * Math.max(0, (1 - crop[1]) / 2 - .008));
  }

  /* ---------------------------------------------------------------- transport */
  let head = 0, vel = 0, drift = 0, still = 0, last = 0, playing = false, playSec = 0, sx = 0, sy = 0, tx = 0, ty = 0, open = 0, seen = true;
  const target = () => clamp(-section.getBoundingClientRect().top / unit, 0, END + HOLD);
  const jump = p => scrollTo({ top: section.offsetTop + (section.classList.contains('film--still') ? 0 : p) * unit + 1, behavior: 'instant' });
  const cues = $$('[data-in]', stage).map(el => ({ el, big: el.classList.contains('big'), a: 99, b: 99, on: null }));
  // data-in / data-out, or data-in-l / data-out-l where the wide picture leaves room at another moment
  function retime() { const at = v => v === 'start' ? -1 : v === 'end' ? 99 : posOf(v), wide = orient === 'l'; for (const c of cues) { const d = c.el.dataset; c.a = at(wide && d.inL || d.in); c.b = at(wide && d.outL || d.out); } }
  const marks = $$('[data-go]', stage).map(el => ({ el, p: posOf(el.dataset.go), to: posOf(el.dataset.to || el.dataset.go) })), fill = $('.reel__fill'), code = $('.reel__code'), seek = $('#film-seek'), playBtns = $$('[data-play]');
  const WHITE = [posOf('hall:55'), END], sounds = [['whoosh', INTRO * .42], ['drop', posOf('drop:17')], ['silk', posOf('ritual:9')], ['whoosh', shots.hall.start], ['light', posOf('hall:46')]];
  let seeking = false, chapter = '', spoken = '', rew = 0, held = false;
  const fmt = s => `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
  marks.forEach((m, i) => { m.name = m.el.textContent; m.el.style.setProperty('--x', `${secsAt(m.p) / SECS * 100}%`); m.el.addEventListener('click', () => { stop(); jump(m.to); }); m.next = marks[i + 1]?.p ?? 99; });

  const state = on => { playing = on; stage.classList.toggle('is-playing', on); playBtns.forEach(b => { b.setAttribute('aria-pressed', on); if (b.classList.contains('ic')) b.setAttribute('aria-label', on ? 'Filmi duraklat' : 'Filmi oynat'); }); };
  function play() { if (target() >= END - .15) { jump(0); head = 0; playSec = 0; } else playSec = secsAt(target()); rew = 0; state(true); }
  function stop() { rew = 0; if (playing) state(false); }
  function rewind() { stop(); jump(END); head = END; if (reduce) return jump(0); rew = performance.now(); }
  playBtns.forEach(b => b.addEventListener('click', () => { if (playing) return stop(); if (b.dataset.play === 'sound') sound(true); play(); }));
  addEventListener('pointerdown', e => { held = playing; if (!e.target.closest?.('[data-play],[data-sound]')) stop(); }, { passive: true });
  for (const e of ['wheel', 'touchmove']) addEventListener(e, stop, { passive: true });
  gate.addEventListener('click', () => { if (!held) play(); held = false; });
  if (seek) {
    seek.addEventListener('pointerdown', () => { seeking = true; }); for (const e of ['pointerup', 'pointercancel', 'change', 'blur']) seek.addEventListener(e, () => { seeking = false; });
    seek.addEventListener('input', () => { stop(); jump(posAtSec(seek.value / 1000 * SECS)); });
  }
  addEventListener('keydown', e => {
    if (/^(ArrowUp|ArrowDown|PageUp|PageDown|Home|End)$/.test(e.key)) stop();
    if (e.key === ' ' && seen && !e.target.closest?.('button,a,input,select,textarea,dialog')) { e.preventDefault(); playing ? stop() : play(); }
  });
  if (matchMedia('(hover: hover)').matches && !reduce) addEventListener('pointermove', e => { tx = (e.clientX / innerWidth - .5) * -.012; ty = (e.clientY / innerHeight - .5) * -.010; }, { passive: true });

  /* a phone that cannot keep up gets a slightly smaller picture; if that does not help (battery saver), the full one comes back */
  let pace = [], trial = 0, settled = navigator.webdriver === true; // previews are taken without a graphics card: keep them sharp
  function watch(ms) {
    if (settled || !ready || ms > 250) return; pace.push(ms); if (pace.length < 70) return;
    const mid = pace.sort((a, b) => a - b)[35]; pace = [];
    if (trial && mid > trial * .85) { fine = Math.min(1, fine / .75); settled = true; layout(); return; }
    trial = 0; if (mid < 24) return; if (fine < .6) { settled = true; return; } trial = mid; fine *= .75; layout();
  }
  function frame(now) {
    requestAnimationFrame(frame); const gap = now - last, dt = Math.min(.05, gap / 1000 || .016); last = now; if (!seen || document.hidden) { pace = []; return; } tick++; if (gl && !reduce) watch(gap);
    if (playing) { playSec += dt; jump(posAtSec(playSec)); if (playSec >= SECS + .4) stop(); }
    if (rew) { const u = clamp((now - rew) / 4600); jump(posAtSec(SECS * (1 - u * u * (3 - 2 * u)))); if (u >= 1) rew = 0; }
    const goal = target(), prev = head; head += (goal - head) * (reduce ? 1 : 1 - Math.exp(-dt * (playing || rew ? 14 : 7.5))); if (Math.abs(goal - head) < 1e-4) head = goal;
    vel += ((head - prev) / dt - vel) * .2; still = Math.abs(goal - head) < .004 && !playing ? still + dt : 0;
    // when the hand rests, the film keeps running a little longer in slow motion
    drift += ((reduce || !still ? 0 : .085 * (1 - Math.exp(-still / 5))) - drift) * (still ? .04 : .12);
    const p = clamp(head + drift * smooth(.02, .4, END - head), 0, END), t = now / 1000;
    if (ready) open += ((1) - open) * Math.min(1, dt * 1.1);
    for (const s of sounds) if (prev < s[1] && head >= s[1] && head - prev < .5) hit(s[0]);
    for (const c of cues) { const on = head >= c.a && head < c.b && (ready || c.a < 0); if (on !== c.on) { c.on = on; c.el.classList.toggle('is-on', on); } if (on && c.big && !reduce) c.el.style.setProperty('--k', ((head - c.a) / (c.b - c.a)).toFixed(3)); }
    for (const m of marks) { const on = head >= m.p - .02 && head < m.next - .02; if (on) chapter = m.name; if (on !== m.on) { m.on = on; on ? m.el.setAttribute('aria-current', 'true') : m.el.removeAttribute('aria-current'); } }
    const sec = secsAt(clamp(head, 0, END)); if (fill) fill.style.transform = `scaleX(${sec / SECS})`; const tc = orient === 'l' ? `${fmt(sec)} / ${fmt(SECS)}` : fmt(sec); if (code && code.textContent !== tc) code.textContent = tc;
    if (seek) { if (!seeking) seek.value = Math.round(sec / SECS * 1000); const say = `${fmt(sec)}, ${chapter}`; if (say !== spoken) seek.setAttribute('aria-valuetext', spoken = say); }
    const white = smooth(WHITE[0], WHITE[1], head); stage.style.setProperty('--white', white.toFixed(3)); stage.classList.toggle('is-light', white > .62); stage.classList.toggle('is-over', head > END + .12);
    if (!reduce) { sx += (tx - sx) * .05; sy += (ty - sy) * .05; } walk(reduce && head > INTRO * .4 ? 1 : p / INTRO, t, reduce ? 0 : 1);
    if (!man) return;
    let L0 = null, L1 = null, mix = 0; for (const s of list) { const F = frames[s.name]; if (!F) continue; if (p > s.start - .5 && p < s.end + .3) warm(F, s.at(p), vel); if (p >= s.start && p <= s.end) { const r = pick(F, s.at(p)); if (!r) continue; if (!L0) L0 = r; else { L1 = r; mix = clamp((p - s.start) / s.over); } } }
    if (!L0 || (reduce && !dirty && goal === prev)) return; dirty = false;
    if (!gl) { const f = L0.t < .5 ? L0.a : L0.b, b = f.tex, w = b.width * crop[0], h = b.height * crop[1]; c2.globalAlpha = 1; c2.drawImage(b, (b.width - w) / 2, (b.height - h) / 2, w, h, 0, 0, cv.width, cv.height); if (L1) { const g = (L1.t < .5 ? L1.a : L1.b).tex; c2.globalAlpha = mix; c2.drawImage(g, (g.width - w) / 2, (g.height - h) / 2, w, h, 0, 0, cv.width, cv.height); } return; }
    const hand = reduce ? 0 : 1;
    gl.viewport(0, 0, cv.width, cv.height); gl.disable(gl.BLEND); gl.useProgram(prog); gl.bindBuffer(gl.ARRAY_BUFFER, quad); gl.enableVertexAttribArray(0); gl.bindAttribLocation(prog, 0, 'a'); const al = gl.getAttribLocation(prog, 'a'); gl.enableVertexAttribArray(al); gl.vertexAttribPointer(al, 2, gl.FLOAT, false, 0, 0);
    bind(0, L0); bind(1, L1); gl.uniform2f(U.crop, ...crop); gl.uniform2f(U.res, cv.width, cv.height); gl.uniform2f(U.tile, Math.floor(man.w / man.td), Math.floor(man.h / man.td));
    gl.uniform2f(U.sway, hand * (Math.sin(t * .37) * .0030 + Math.sin(t * .83 + 1) * .0012) + sx, hand * (Math.sin(t * .29 + 2) * .0026 + Math.sin(t * .71) * .0011) + sy);
    gl.uniform1f(U.zoom, 1.028); gl.uniform1f(U.mixv, mix); gl.uniform1f(U.time, hand * (t % 60)); gl.uniform1f(U.fade, smooth(0, 1, open)); gl.uniform1f(U.white, white); gl.uniform1f(U.grain, hand * .066); gl.drawArrays(gl.TRIANGLES, 0, 3);
    if (hand) { // floating dust and bokeh, alive even when the film is still
      const amt = (.50 * (1 - smooth(shots.ritual.start, shots.ritual.start + .5, p)) + .30 * smooth(shots.ritual.start, shots.ritual.start + .5, p) + .30 * smooth(shots.hall.start, shots.hall.start + .5, p)) * open * (1 - white);
      gl.useProgram(dust); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); gl.bindBuffer(gl.ARRAY_BUFFER, dots); const da = gl.getAttribLocation(dust, 'a'); gl.enableVertexAttribArray(da); gl.vertexAttribPointer(da, 4, gl.FLOAT, false, 0, 0);
      gl.uniform1f(DU.time, t % 900); gl.uniform1f(DU.px, Math.max(cv.width, cv.height) * .8); gl.uniform1f(DU.go, head * .5); gl.uniform1f(DU.amt, amt * .55); gl.drawArrays(gl.POINTS, 0, DOTS);
    }
  }

  /* ---------------------------------------------------------------- leader (real loading progress) */
  const num = $('.leader__n'); let shown = 0;
  const lead = setInterval(() => {
    const q = ready ? 1 : clamp(loaded / Math.max(1, need)); shown = Math.min(q, shown + .07); leader.style.setProperty('--q', (shown * 3 % 1 || (shown >= 1 ? 1 : 0)).toFixed(3)); num.textContent = shown >= .67 ? 1 : shown >= .34 ? 2 : 3;
    if (ready && shown >= 1) { clearInterval(lead); stage.classList.add('is-open'); setTimeout(() => leader.remove(), 900); }
  }, 60);

  /* ---------------------------------------------------------------- sound (off until asked) */
  let ac, master, bank = {}, on = false; const sBtns = $$('[data-sound]');
  async function sound(want) {
    on = want; sBtns.forEach(b => { b.setAttribute('aria-pressed', on); b.setAttribute('aria-label', on ? 'Sesi kapat' : 'Sesi aç'); });
    try {
      if (on && !ac) {
        ac = new (window.AudioContext || window.webkitAudioContext)(); master = ac.createGain(); master.gain.value = 0; master.connect(ac.destination); ac.resume();
        const dec = async n => { const b = await (await fetch(`${BASE}audio/${n}.mp3`)).arrayBuffer(); bank[n] = await new Promise((r, j) => ac.decodeAudioData(b, r, j)); };
        await dec('score'); const s = ac.createBufferSource(); s.buffer = bank.score; s.loop = true; s.loopStart = .5; s.loopEnd = 64.5; const g = ac.createGain(); g.gain.value = .62; s.connect(g).connect(master); s.start(0, .5);
        ['drop', 'silk', 'whoosh', 'light'].forEach(n => dec(n).catch(() => {}));
      }
      if (ac) { if (on) ac.resume(); level(); }
    } catch { on = false; sBtns.forEach(b => b.setAttribute('aria-pressed', 'false')); }
  }
  const level = () => { if (ac) master.gain.setTargetAtTime(on ? (seen ? .8 : .28) : 0, ac.currentTime, on ? .9 : .25); };
  function hit(n) { if (!on || !ac || !bank[n]) return; const s = ac.createBufferSource(), g = ac.createGain(); s.buffer = bank[n]; g.gain.value = { drop: .9, silk: .5, whoosh: .7, light: .6 }[n]; s.connect(g).connect(master); s.start(); }
  sBtns.forEach(b => b.addEventListener('click', () => sound(!on)));
  document.addEventListener('visibilitychange', () => { if (ac) document.hidden ? ac.suspend() : on && ac.resume(); });

  /* ---------------------------------------------------------------- start */
  new IntersectionObserver(([e]) => { seen = e.isIntersecting; level(); if (!seen) stop(); }).observe(section);
  let rz; new ResizeObserver(() => { clearTimeout(rz); rz = setTimeout(() => { const keep = target(); const o = wanted(); if (o !== orient) load(o).catch(fail); else layout(); if (Math.abs(target() - keep) > .02) jump(keep); }, 120); }).observe(stage);
  const fail = () => { section.classList.add('film--still'); stage.classList.add('is-open', 'is-ready', 'no-film'); leader?.remove(); clearInterval(lead); }; // no pictures: one still screen instead of a long scroll
  load(wanted()).catch(fail); layout(); head = target(); requestAnimationFrame(frame);
  const stills = (name, a, b) => (frames[name]?.L || []).filter(f => f.v >= a && f.v <= b).map(f => f.url);
  // jump to a film frame; resolves once that picture is on screen (or after a short wait)
  function scene(key) {
    stop(); const p = posOf(key), n = key.split(':')[0], v = shots[n].at(p), t0 = performance.now(); jump(p); head = p;
    return new Promise(done => { const look = () => { const r = frames[n] && pick(frames[n], v); (r && r.b.v - r.a.v <= 4 && v >= r.a.v - 2 && v <= r.b.v + 2) || performance.now() - t0 > 1400 ? done() : setTimeout(look, 40); }; look(); });
  }
  window.MLFilm = { posOf, jump, play, stop, rewind, stills, scene, get state() { return { head, END, SECS, orient, loaded, ready, drift, playing }; } };
}
