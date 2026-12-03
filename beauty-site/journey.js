/* =========================================================
   Scroll-driven 3D journey
   Kaydırdıkça kamera üç altın kemerden geçer (her kemerin ardında
   bir Higgsfield görseli), yanında 3D bir altın serum şişesi uçar,
   sonunda kubbeli rotundada tavandaki görsele doğru yükselir.
   ========================================================= */
(() => {
  if (typeof THREE === 'undefined') return;
  const section = document.getElementById('yolculuk');
  const canvas = document.getElementById('journey-canvas');
  if (!section || !canvas) return;

  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const isTouch = window.matchMedia('(hover: none)').matches;
  const A = window.ML_ASSETS || {};

  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
  const win = (t, a, b, f) => smooth(a, a + f, t) * (1 - smooth(b - f, b, t));

  /* ---------- renderer / scene ---------- */
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, isTouch ? 1.5 : 2));
  renderer.setClearColor(0x0b0908, 1);
  renderer.outputEncoding = THREE.sRGBEncoding;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.15;

  const scene = new THREE.Scene();
  scene.fog = new THREE.Fog(0x0b0908, 16, 62);
  const camera = new THREE.PerspectiveCamera(50, 1, 0.1, 220);

  const loader = new THREE.TextureLoader();
  const loadTex = (src, cb) => {
    if (!src) return null;
    const t = loader.load(src, cb);
    t.encoding = THREE.sRGBEncoding;
    t.anisotropy = 4;
    return t;
  };

  // Image-based reflections from the Higgsfield hero render (warm gold light)
  const pmrem = new THREE.PMREMGenerator(renderer);
  if (A.hero) {
    loader.load(A.hero, (t) => {
      t.mapping = THREE.EquirectangularReflectionMapping;
      t.encoding = THREE.sRGBEncoding;
      scene.environment = pmrem.fromEquirectangular(t).texture;
      t.dispose();
    });
  }

  /* ---------- materials ---------- */
  const wallMat = new THREE.MeshStandardMaterial({ color: 0x120d0a, roughness: 0.9, metalness: 0.05, envMapIntensity: 0.25 });
  const stoneMat = new THREE.MeshStandardMaterial({ color: 0x3a2e24, roughness: 0.45, metalness: 0.2, envMapIntensity: 0.6 });
  const goldMat = new THREE.MeshStandardMaterial({ color: 0xd9b27a, roughness: 0.22, metalness: 1, envMapIntensity: 1.4 });
  const floorMat = new THREE.MeshStandardMaterial({ color: 0x0d0a08, roughness: 0.28, metalness: 0.6, envMapIntensity: 0.5 });

  scene.add(new THREE.HemisphereLight(0xffe3bd, 0x120c08, 0.3));
  const key = new THREE.DirectionalLight(0xfff0dc, 1.3);
  scene.add(key, key.target);

  /* ---------- floor ---------- */
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(220, 320), floorMat);
  floor.rotation.x = -Math.PI / 2;
  floor.position.set(0, -6, -50);
  scene.add(floor);

  /* ---------- arches ---------- */
  const R = 5, BASE = -6, SPRING = 4;
  const archOutline = () => {
    const p = new THREE.Path();
    p.moveTo(-R, BASE); p.lineTo(R, BASE); p.lineTo(R, SPRING);
    p.absarc(0, SPRING, R, 0, Math.PI, false);
    p.lineTo(-R, BASE);
    return p;
  };
  const trimCurve = (r) => {
    const pts = [new THREE.Vector3(r, BASE, 0), new THREE.Vector3(r, SPRING, 0)];
    for (let k = 1; k < 40; k++) {
      const a = (k / 40) * Math.PI;
      pts.push(new THREE.Vector3(Math.cos(a) * r, SPRING + Math.sin(a) * r, 0));
    }
    pts.push(new THREE.Vector3(-r, SPRING, 0), new THREE.Vector3(-r, BASE, 0));
    return new THREE.CatmullRomCurve3(pts, false, 'centripetal', 0.2);
  };
  const column = (x) => {
    const g = new THREE.Group();
    const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.55, 0.62, 10, 32), stoneMat);
    shaft.position.y = -1;
    const cap = new THREE.Mesh(new THREE.BoxGeometry(1.7, 0.35, 1.7), goldMat);
    cap.position.y = 4.15;
    const base = new THREE.Mesh(new THREE.BoxGeometry(1.7, 0.4, 1.7), goldMat);
    base.position.y = -5.8;
    g.add(shaft, cap, base);
    g.position.set(x, 0, 0.9);
    return g;
  };

  const ARCH_Z = [0, -26, -52];
  const ARCH_IMG = [A.serum, A.guasha, A.spa];
  const arches = ARCH_Z.map((z, i) => {
    const g = new THREE.Group();
    g.position.z = z;

    const shape = new THREE.Shape();
    shape.moveTo(-70, -9); shape.lineTo(70, -9); shape.lineTo(70, 45); shape.lineTo(-70, 45); shape.lineTo(-70, -9);
    shape.holes.push(archOutline());
    const wall = new THREE.Mesh(new THREE.ExtrudeGeometry(shape, { depth: 1.4, bevelEnabled: false, curveSegments: 48 }), wallMat);
    wall.position.z = -1.4;
    g.add(wall);

    const trim = new THREE.Mesh(new THREE.TubeGeometry(trimCurve(R + 0.05), 240, 0.1, 10, false), goldMat);
    const trim2 = new THREE.Mesh(new THREE.TubeGeometry(trimCurve(R + 0.55), 240, 0.05, 8, false), goldMat);
    trim.position.z = trim2.position.z = 0.06;
    g.add(trim, trim2, column(-(R + 1.6)), column(R + 1.6));

    // keystone
    const ks = new THREE.Mesh(new THREE.BoxGeometry(0.9, 1.3, 0.5), goldMat);
    ks.position.set(0, SPRING + R + 0.4, 0.2);
    g.add(ks);

    let plane = null;
    if (ARCH_IMG[i]) {
      const mat = new THREE.MeshBasicMaterial({ map: loadTex(ARCH_IMG[i]), transparent: true, toneMapped: false, fog: false });
      plane = new THREE.Mesh(new THREE.PlaneGeometry(17.6, 22), mat);
      plane.position.set(0, 1.5, -8);
      g.add(plane);
    }

    const light = new THREE.PointLight(0xffc68a, 1.4, 24, 2);
    light.position.set(0, 7, 4);
    g.add(light);

    scene.add(g);
    return { z, plane };
  });

  /* ---------- rotunda with painted oculus ---------- */
  const ROT_Z = -80, CEIL_Y = 20;
  const rot = new THREE.Group();
  rot.position.set(0, 0, ROT_Z);
  scene.add(rot);
  for (let k = 0; k < 10; k++) {
    const a = (k / 10) * Math.PI * 2;
    const c = new THREE.Mesh(new THREE.CylinderGeometry(0.7, 0.8, 26, 32), stoneMat);
    c.position.set(Math.cos(a) * 15, 7, Math.sin(a) * 15);
    rot.add(c);
  }
  const ceil = new THREE.Group();
  ceil.position.y = CEIL_Y;
  ceil.rotation.x = Math.PI / 2;
  rot.add(ceil);
  ceil.add(new THREE.Mesh(new THREE.RingGeometry(9.1, 60, 128), new THREE.MeshStandardMaterial({ color: 0x2a2018, roughness: 0.7, side: THREE.DoubleSide })));
  [[9.2, 0.28], [10.6, 0.08], [12.8, 0.32], [15.5, 0.12]].forEach(([r, t]) => ceil.add(new THREE.Mesh(new THREE.TorusGeometry(r, t, 16, 160), goldMat)));
  for (let k = 0; k < 24; k++) {
    const a = (k / 24) * Math.PI * 2;
    const ros = new THREE.Mesh(new THREE.SphereGeometry(0.42, 20, 20), goldMat);
    ros.position.set(Math.cos(a) * 11.7, Math.sin(a) * 11.7, 0.1);
    ceil.add(ros);
  }
  for (let k = 0; k < 16; k++) {
    const a = (k / 16) * Math.PI * 2;
    const cof = new THREE.Mesh(new THREE.BoxGeometry(2.4, 2.4, 0.9), wallMat);
    cof.position.set(Math.cos(a) * 18.5, Math.sin(a) * 18.5, -0.3);
    cof.rotation.z = a;
    ceil.add(cof);
  }
  if (A.hero) {
    const t = loadTex(A.hero);
    t.repeat.set(752 / 1344, 1);
    t.offset.set((1 - 752 / 1344) / 2, 0);
    const oculus = new THREE.Mesh(new THREE.CircleGeometry(9.1, 96), new THREE.MeshBasicMaterial({ map: t, toneMapped: false, fog: false, side: THREE.DoubleSide }));
    oculus.rotation.z = Math.PI; // image upright when looking up
    ceil.add(oculus);
  }
  const rotLight = new THREE.PointLight(0xffd29a, 2, 40, 2);
  rotLight.position.set(0, 12, 0);
  rot.add(rotLight);

  /* ---------- the hero object: the real Higgsfield serum bottle ----------
     A clean cut-out of the photographed bottle (assets/bottle.webp) shown as a
     camera-facing card: it floats, leans into its motion and catches a moving
     light sweep, like a product film — no fake geometry. */
  const BOTTLE_H = 4.4, BOTTLE_W = BOTTLE_H * (297 / 796);
  const bottle = new THREE.Group();
  const bottleUniforms = { uMap: { value: null }, uSweep: { value: -1 }, uOpacity: { value: 0 }, uFree: { value: 0 } };
  const bottleCard = new THREE.Mesh(
    new THREE.PlaneGeometry(BOTTLE_W, BOTTLE_H),
    new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, uniforms: bottleUniforms,
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
      fragmentShader: `
        uniform sampler2D uMap; uniform float uSweep; uniform float uOpacity; uniform float uFree; varying vec2 vUv;
        void main(){
          vec4 c = texture2D(uMap, vUv);
          // diagonal light sweep across the glass and gold collar
          float d = (vUv.x * .55 + vUv.y) - uSweep;
          float band = exp(-d*d*180.) * .55 + exp(-d*d*16.) * .12;
          c.rgb += vec3(1., .93, .8) * band * c.a * uFree;
          gl_FragColor = vec4(c.rgb, c.a * uOpacity);
        }`
    })
  );
  if (A.bottle) {
    loader.load(A.bottle, (t) => {
      t.anisotropy = 8;
      t.minFilter = THREE.LinearMipmapLinearFilter;
      bottleUniforms.uMap.value = t;
    });
  }
  // soft warm glow behind the bottle
  const glowTex = (() => {
    const c = document.createElement('canvas'); c.width = c.height = 128;
    const g = c.getContext('2d');
    const r = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    r.addColorStop(0, 'rgba(255,214,150,.55)'); r.addColorStop(.4, 'rgba(255,190,110,.18)'); r.addColorStop(1, 'rgba(255,190,110,0)');
    g.fillStyle = r; g.fillRect(0, 0, 128, 128);
    return new THREE.CanvasTexture(c);
  })();
  const glow = new THREE.Mesh(new THREE.PlaneGeometry(BOTTLE_H * 1.5, BOTTLE_H * 1.5),
    new THREE.MeshBasicMaterial({ map: glowTex, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false, fog: false }));
  glow.position.set(0, -BOTTLE_H * 0.12, -0.05);
  bottle.add(glow, bottleCard);
  scene.add(bottle);

  /* ---------- gold dust along the whole path ---------- */
  const dust = (() => {
    const n = isTouch ? 700 : 1600;
    const pos = new Float32Array(n * 3), seed = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      pos[i * 3] = (Math.random() - 0.5) * 30;
      pos[i * 3 + 1] = -6 + Math.random() * 26;
      pos[i * 3 + 2] = 28 - Math.random() * 120;
      seed[i] = Math.random();
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('aSeed', new THREE.BufferAttribute(seed, 1));
    const m = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      uniforms: { uTime: { value: 0 }, uSize: { value: 70 * renderer.getPixelRatio() } },
      vertexShader: `
        uniform float uTime; uniform float uSize; attribute float aSeed; varying float vA;
        void main(){
          vec3 p = position;
          p.y += mod(uTime*.25*(.3+aSeed) + aSeed*26., 26.) - 13.;
          p.x += sin(uTime*.4 + aSeed*30.)*.3;
          vec4 mv = modelViewMatrix * vec4(p,1.);
          gl_PointSize = uSize * (.3+aSeed) / -mv.z;
          vA = (.4 + .6*(sin(uTime*1.6*aSeed + aSeed*40.)*.5+.5)) * smoothstep(60., 8., -mv.z);
          gl_Position = projectionMatrix * mv;
        }`,
      fragmentShader: `
        varying float vA;
        void main(){ float d = length(gl_PointCoord-.5); gl_FragColor = vec4(1.,.84,.58, smoothstep(.5,0.,d)*vA); }`
    });
    const pts = new THREE.Points(g, m);
    pts.frustumCulled = false;
    scene.add(pts);
    return m;
  })();

  /* ---------- choreography (p = 0..1 scroll progress) ---------- */
  const V = (x, y, z) => new THREE.Vector3(x, y, z);
  // nine evenly spaced stops: frame arch, pass through, frame next...
  const camPath = new THREE.CatmullRomCurve3([
    V(0, 0.2, 25), V(0, -0.4, 13.5), V(0, -0.6, 7.5),
    V(0, -0.4, -12.5), V(0, -0.6, -18.5),
    V(0, -0.4, -38.5), V(0, -0.6, -44.5),
    V(0, 0.5, -70), V(0, -1.5, -80)
  ], false, 'catmullrom', 0.35);
  const bottlePath = new THREE.CatmullRomCurve3([
    V(2.6, -0.4, 17), V(3.4, -0.8, 6.5), V(0.4, 0, -2),
    V(-3.4, -0.6, -19.5), V(0, 0, -28),
    V(3.4, -0.6, -45.5), V(0, 0.2, -54),
    V(0, 1.5, -77), V(0, 11, -80)
  ], false, 'catmullrom', 0.35);
  const ceilTarget = V(0, CEIL_Y, ROT_Z);

  /* ---------- DOM overlay ---------- */
  const chapters = [...section.querySelectorAll('.chapter')].map((el) => ({
    el,
    a: parseFloat(el.dataset.from),
    b: parseFloat(el.dataset.to),
    title: el.querySelector('.chapter__title'),
    detail: el.querySelector('.chapter__detail')
  }));
  const indexItems = [...section.querySelectorAll('.journey__index li')];
  const bar = section.querySelector('.journey__bar i');
  const hint = section.querySelector('.journey__hint');

  /* ---------- sizing / visibility ---------- */
  let visible = false;
  new IntersectionObserver(([e]) => { visible = e.isIntersecting; }).observe(section);

  const resize = () => {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.fov = camera.aspect < 0.8 ? 62 : 50;
    camera.updateProjectionMatrix();
  };
  window.addEventListener('resize', resize);
  resize();

  const progress = () => {
    const r = section.getBoundingClientRect();
    return clamp(-r.top / (r.height - window.innerHeight));
  };

  let p = progress();
  let lastBx = 0;
  const PAINTED = new THREE.Vector3(), TMP = new THREE.Vector3();
  // painted bottle in serum.webp spans 776 of 1120 px on a 22-unit-tall plane
  const PAINTED_SCALE = (776 / 1120) * 22 / BOTTLE_H;
  const look = new THREE.Vector3(), fwd = new THREE.Vector3();
  const clock = new THREE.Clock();

  const render = () => {
    const t = clock.getElapsedTime();
    const target = progress();
    p += reduceMotion ? target - p : (target - p) * 0.085;

    // camera
    const cp = camPath.getPoint(p);
    camera.position.copy(cp);
    const up = smooth(0.82, 0.97, p);
    fwd.set(cp.x, cp.y, cp.z - 10);
    look.copy(fwd).lerp(ceilTarget, up);
    if (!reduceMotion && !isTouch) { look.x += mouse.x * 0.8; look.y -= mouse.y * 0.5; }
    camera.lookAt(look);

    // bottle: scale sideways offsets on narrow screens so it stays in frame
    const bp = bottlePath.getPoint(p);
    const sx = clamp(camera.aspect / 1.5, 0.35, 1);
    // Chapter I: the bottle lifts out of the serum painting. While the painting is
    // on screen the card sits exactly over the painted bottle (same pixels), then it
    // crossfades in as the painting dissolves and flies off along its path.
    const paint0 = arches[0].plane ? clamp((cp.z - (arches[0].z - 2.5)) / 6) : 0;
    const emerge = 1 - paint0;
    const fly = smooth(-2.5, -11, cp.z);
    const free = fly;                         // 0 = locked to painting, 1 = free flight
    PAINTED.set(0, 3.28, arches[0].z - 7.95);
    TMP.set(bp.x * sx, bp.y + Math.sin(t * 1.1) * 0.14 * free, bp.z);
    bottle.position.copy(PAINTED).lerp(TMP, free);
    const lean = clamp((bp.x - lastBx) * 5, -0.12, 0.12) * free;
    lastBx += (bp.x - lastBx) * 0.05;
    bottle.quaternion.copy(camera.quaternion);
    bottle.rotateZ(-lean + Math.sin(t * 0.7) * 0.03 * free);
    bottle.scale.setScalar(PAINTED_SCALE + (1 + up * 0.15 - PAINTED_SCALE) * free);
    bottleUniforms.uOpacity.value = bottleUniforms.uMap.value ? smooth(0, 0.12, emerge) : 0;
    bottleUniforms.uFree.value = free;
    glow.material.opacity = free;
    bottleUniforms.uSweep.value = ((t * 0.18 + p * 3) % 1.6) - 0.3;
    key.position.set(cp.x + 6, cp.y + 8, cp.z + 4);
    key.target.position.copy(bottle.position);

    // images dissolve as the camera passes their arch
    arches.forEach((a) => {
      if (a.plane) a.plane.material.opacity = clamp((cp.z - (a.z - 2.5)) / 6);
    });

    dust.uniforms.uTime.value = reduceMotion ? 0 : t;
    renderer.render(scene, camera);

    // overlay copy
    let active = 0;
    chapters.forEach((c, i) => {
      const lt = (p - c.a) / (c.b - c.a);
      if (lt >= 0 && lt <= 1) active = i;
      const o1 = win(lt, 0, 0.52, 0.16);
      const o2 = win(lt, 0.46, 1, 0.16);
      const y1 = (1 - o1) * (lt < 0.26 ? 50 : -50);
      const y2 = (1 - o2) * (lt < 0.73 ? 40 : -40);
      c.title.style.opacity = o1;
      c.title.style.transform = `translate3d(0, ${y1}px, 0) scale(${0.96 + o1 * 0.04})`;
      c.title.style.filter = `blur(${(1 - o1) * 10}px)`;
      if (c.detail) {
        c.detail.style.opacity = o2;
        c.detail.style.transform = `translate3d(0, ${y2}px, 0)`;
      }
      c.el.style.visibility = o1 + o2 > 0.01 ? 'visible' : 'hidden';
    });
    indexItems.forEach((li, i) => li.classList.toggle('is-active', i === active));
    if (hint) hint.style.opacity = 1 - smooth(0.01, 0.05, p);
    if (bar) bar.style.transform = window.innerWidth > 1080 ? `scaleY(${p})` : `scaleX(${p})`;
  };

  const mouse = { x: 0, y: 0, tx: 0, ty: 0 };
  window.addEventListener('pointermove', (e) => {
    mouse.tx = e.clientX / window.innerWidth - 0.5;
    mouse.ty = e.clientY / window.innerHeight - 0.5;
  }, { passive: true });

  const loop = () => {
    mouse.x += (mouse.tx - mouse.x) * 0.05;
    mouse.y += (mouse.ty - mouse.y) * 0.05;
    if (visible) render();
    requestAnimationFrame(loop);
  };
  render();
  loop();

  // index items jump to their chapter
  indexItems.forEach((li, i) => {
    li.querySelector('button').addEventListener('click', () => {
      const c = chapters[i];
      const mid = Math.max(0, c.a) + (c.b - Math.max(0, c.a)) * 0.3;
      const top = section.offsetTop + mid * (section.offsetHeight - window.innerHeight);
      window.scrollTo({ top, behavior: reduceMotion ? 'auto' : 'smooth' });
    });
  });
})();
