(() => {
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const isTouch = window.matchMedia('(hover: none)').matches;

  /* ---------------- Loader ---------------- */
  const finishLoad = () => document.body.classList.add('loaded');
  window.addEventListener('load', () => setTimeout(finishLoad, 300));
  setTimeout(finishLoad, 1500); // safety net

  /* ---------------- Hero video (optional) ---------------- */
  const heroVideo = document.querySelector('.hero__video');
  if (heroVideo) {
    if (reduceMotion) heroVideo.removeAttribute('autoplay');
    heroVideo.addEventListener('loadeddata', () => {
      document.querySelector('.hero').classList.add('has-video');
      if (reduceMotion) heroVideo.pause();
    });
    heroVideo.querySelector('source').addEventListener('error', () => heroVideo.remove());
  }

  /* ---------------- Service card videos (optional) ----------------
     assets/serum.mp4, assets/gua-sha.mp4, assets/spa.mp4 varsa:
     görünür olunca yüklenir; masaüstünde hover'da, mobilde ekrandayken oynar. */
  document.querySelectorAll('.card__media video[data-src]').forEach((v) => {
    const media = v.parentElement;
    const card = v.closest('.card');
    let ready = false;
    const play = () => { if (ready && !reduceMotion) v.play().catch(() => {}); };
    const pause = () => v.pause();
    v.addEventListener('loadeddata', () => {
      ready = true;
      media.classList.add('has-video');
      if (isTouch || card.matches(':hover')) play();
    });
    v.addEventListener('error', () => v.remove());
    const vio = new IntersectionObserver(([en]) => {
      if (en.isIntersecting && !v.src) { v.src = v.dataset.src; v.load(); }
      if (isTouch) (en.isIntersecting ? play() : pause());
    }, { threshold: 0.35 });
    vio.observe(media);
    if (!isTouch) {
      card.addEventListener('pointerenter', play);
      card.addEventListener('pointerleave', pause);
    }
  });

  /* ---------------- Scroll-linked motion ----------------
     Marquee speeds up and follows the scroll direction; card
     images drift (parallax) as they pass through the viewport. */
  let lastY = window.scrollY, vel = 0;
  const track = document.querySelector('.marquee__track');
  const medias = [...document.querySelectorAll('.card__media')];
  if (!reduceMotion) {
    if (track) track.classList.add('is-js');
    let mx = 0, dir = 1;
    const scrollFx = () => {
      const y = window.scrollY;
      vel += ((y - lastY) - vel) * 0.2;
      lastY = y;
      if (Math.abs(vel) > 0.5) dir = Math.sign(vel);
      if (track) {
        const half = track.scrollWidth / 2;
        mx -= (0.6 + Math.min(Math.abs(vel) * 0.35, 18)) * dir;
        if (mx <= -half) mx += half;
        if (mx > 0) mx -= half;
        track.style.transform = `translate3d(${mx}px,0,0) skewX(${Math.max(-10, Math.min(10, -vel * 0.2))}deg)`;
      }
      const vh = window.innerHeight;
      medias.forEach((m) => {
        const r = m.getBoundingClientRect();
        if (r.bottom < 0 || r.top > vh) return;
        const off = ((r.top + r.height / 2) - vh / 2) / vh; // -1..1
        m.style.backgroundPosition = `center calc(50% + ${off * 40}px)`;
      });
      requestAnimationFrame(scrollFx);
    };
    scrollFx();
  }

  /* ---------------- Nav ---------------- */
  const nav = document.querySelector('.nav');
  const onScroll = () => nav.classList.toggle('is-scrolled', window.scrollY > 40);
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  const toggle = document.querySelector('.nav__toggle');
  const menu = document.getElementById('mobile-menu');
  const setMenu = (open) => {
    toggle.setAttribute('aria-expanded', String(open));
    toggle.setAttribute('aria-label', open ? 'Menüyü kapat' : 'Menüyü aç');
    menu.hidden = !open;
    document.body.style.overflow = open ? 'hidden' : '';
  };
  toggle.addEventListener('click', () => setMenu(menu.hidden));
  menu.addEventListener('click', (e) => { if (e.target.closest('a')) setMenu(false); });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !menu.hidden) setMenu(false); });

  /* ---------------- Reveal on scroll ---------------- */
  const io = new IntersectionObserver((entries) => {
    entries.forEach((en) => {
      if (!en.isIntersecting) return;
      en.target.classList.add('is-in');
      en.target.classList.remove('is-pre');
      io.unobserve(en.target);
    });
  }, { threshold: 0.15, rootMargin: '0px 0px -40px 0px' });
  // Elements start visible; only those below the first screen are hidden and then revealed.
  document.querySelectorAll('.reveal, .step').forEach((el, i) => {
    if (el.getBoundingClientRect().top < window.innerHeight) { el.classList.add('is-in'); return; }
    el.style.transitionDelay = `${(i % 4) * 90}ms`;
    if (el.classList.contains('reveal') && !reduceMotion) el.classList.add('is-pre');
    io.observe(el);
  });

  /* ---------------- Counters ---------------- */
  const fmt = new Intl.NumberFormat('tr-TR');
  const counterIO = new IntersectionObserver((entries) => {
    entries.forEach((en) => {
      if (!en.isIntersecting) return;
      const el = en.target;
      const target = +el.dataset.count;
      const start = performance.now();
      const dur = reduceMotion ? 1 : 1800;
      const tick = (t) => {
        const p = Math.min((t - start) / dur, 1);
        el.textContent = fmt.format(Math.round(target * (1 - Math.pow(1 - p, 3)))) + (p === 1 && target > 1000 ? '+' : '');
        if (p < 1) requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
      counterIO.unobserve(el);
    });
  }, { threshold: 0.6 });
  document.querySelectorAll('[data-count]').forEach((el) => counterIO.observe(el));

  /* ---------------- 3D tilt cards ---------------- */
  if (!isTouch && !reduceMotion) {
    document.querySelectorAll('.tilt').forEach((card) => {
      const glare = document.createElement('div');
      glare.className = 'card__glare';
      card.appendChild(glare);
      card.addEventListener('pointermove', (e) => {
        const r = card.getBoundingClientRect();
        const x = (e.clientX - r.left) / r.width;
        const y = (e.clientY - r.top) / r.height;
        card.style.transform = `rotateY(${(x - 0.5) * 14}deg) rotateX(${(0.5 - y) * 14}deg) translateZ(0)`;
        glare.style.background = `radial-gradient(circle at ${x * 100}% ${y * 100}%, rgba(255,235,200,.55), transparent 55%)`;
      });
      card.addEventListener('pointerleave', () => { card.style.transform = ''; });
    });
  }

  /* ---------------- Magnetic buttons + cursor ---------------- */
  if (!isTouch && !reduceMotion) {
    document.querySelectorAll('.magnetic').forEach((btn) => {
      btn.addEventListener('pointermove', (e) => {
        const r = btn.getBoundingClientRect();
        btn.style.transform = `translate(${(e.clientX - r.left - r.width / 2) * 0.25}px, ${(e.clientY - r.top - r.height / 2) * 0.35}px)`;
      });
      btn.addEventListener('pointerleave', () => { btn.style.transform = ''; });
    });

    const cursor = document.querySelector('.cursor');
    let cx = 0, cy = 0, tx = 0, ty = 0;
    window.addEventListener('pointermove', (e) => { tx = e.clientX; ty = e.clientY; cursor.classList.add('is-on'); });
    document.addEventListener('pointerleave', () => cursor.classList.remove('is-on'));
    document.querySelectorAll('a, button, .card, input, select, canvas').forEach((el) => {
      el.addEventListener('pointerenter', () => cursor.classList.add('is-hover'));
      el.addEventListener('pointerleave', () => cursor.classList.remove('is-hover'));
    });
    const loop = () => {
      cx += (tx - cx) * 0.18; cy += (ty - cy) * 0.18;
      cursor.style.transform = `translate(${cx}px, ${cy}px)`;
      requestAnimationFrame(loop);
    };
    loop();
  }

  /* ---------------- Testimonials ---------------- */
  const quotes = [...document.querySelectorAll('.quote')];
  const dots = [...document.querySelectorAll('.quotes__dots button')];
  let qi = 0, qTimer;
  const showQuote = (i) => {
    qi = i;
    quotes.forEach((q, k) => q.classList.toggle('is-active', k === i));
    dots.forEach((d, k) => d.setAttribute('aria-selected', String(k === i)));
  };
  const autoQuotes = () => { clearInterval(qTimer); if (!reduceMotion) qTimer = setInterval(() => showQuote((qi + 1) % quotes.length), 6000); };
  dots.forEach((d, i) => d.addEventListener('click', () => { showQuote(i); autoQuotes(); }));
  autoQuotes();

  /* ---------------- Booking form ---------------- */
  const form = document.querySelector('.form');
  const dateInput = document.getElementById('f-date');
  dateInput.min = new Date().toISOString().split('T')[0];
  form.addEventListener('submit', (e) => {
    e.preventDefault();
    let ok = true;
    form.querySelectorAll('input, select').forEach((f) => {
      const valid = f.checkValidity();
      f.closest('.field').classList.toggle('is-invalid', !valid);
      if (!valid) ok = false;
    });
    const msg = form.querySelector('.form__msg');
    if (!ok) { msg.textContent = 'Lütfen işaretli alanları kontrol edin.'; return; }
    const name = form.name.value.trim().split(' ')[0];
    msg.textContent = `Teşekkürler ${name}, talebiniz alındı. Danışmanınız kısa süre içinde sizi arayacak.`;
    form.reset();
  });

  /* =========================================================
     THREE.JS — real-time 3D
     ========================================================= */
  if (typeof THREE === 'undefined') return;

  const NOISE = `
    vec3 mod289(vec3 x){return x-floor(x*(1./289.))*289.;}
    vec4 mod289(vec4 x){return x-floor(x*(1./289.))*289.;}
    vec4 permute(vec4 x){return mod289(((x*34.)+1.)*x);}
    vec4 taylorInvSqrt(vec4 r){return 1.79284291400159-.85373472095314*r;}
    float snoise(vec3 v){
      const vec2 C=vec2(1./6.,1./3.);const vec4 D=vec4(0.,.5,1.,2.);
      vec3 i=floor(v+dot(v,C.yyy));vec3 x0=v-i+dot(i,C.xxx);
      vec3 g=step(x0.yzx,x0.xyz);vec3 l=1.-g;vec3 i1=min(g.xyz,l.zxy);vec3 i2=max(g.xyz,l.zxy);
      vec3 x1=x0-i1+C.xxx;vec3 x2=x0-i2+C.yyy;vec3 x3=x0-D.yyy;
      i=mod289(i);
      vec4 p=permute(permute(permute(i.z+vec4(0.,i1.z,i2.z,1.))+i.y+vec4(0.,i1.y,i2.y,1.))+i.x+vec4(0.,i1.x,i2.x,1.));
      float n_=.142857142857;vec3 ns=n_*D.wyz-D.xzx;
      vec4 j=p-49.*floor(p*ns.z*ns.z);vec4 x_=floor(j*ns.z);vec4 y_=floor(j-7.*x_);
      vec4 x=x_*ns.x+ns.yyyy;vec4 y=y_*ns.x+ns.yyyy;vec4 h=1.-abs(x)-abs(y);
      vec4 b0=vec4(x.xy,y.xy);vec4 b1=vec4(x.zw,y.zw);
      vec4 s0=floor(b0)*2.+1.;vec4 s1=floor(b1)*2.+1.;vec4 sh=-step(h,vec4(0.));
      vec4 a0=b0.xzyw+s0.xzyw*sh.xxyy;vec4 a1=b1.xzyw+s1.xzyw*sh.zzww;
      vec3 p0=vec3(a0.xy,h.x);vec3 p1=vec3(a0.zw,h.y);vec3 p2=vec3(a1.xy,h.z);vec3 p3=vec3(a1.zw,h.w);
      vec4 norm=taylorInvSqrt(vec4(dot(p0,p0),dot(p1,p1),dot(p2,p2),dot(p3,p3)));
      p0*=norm.x;p1*=norm.y;p2*=norm.z;p3*=norm.w;
      vec4 m=max(.6-vec4(dot(x0,x0),dot(x1,x1),dot(x2,x2),dot(x3,x3)),0.);m=m*m;
      return 42.*dot(m*m,vec4(dot(p0,x0),dot(p1,x1),dot(p2,x2),dot(p3,x3)));
    }`;

  // Liquid gold material: noise-displaced vertices, fresnel + fake environment bands
  const liquidGold = (amp = 0.22) => new THREE.ShaderMaterial({
    uniforms: { uTime: { value: 0 }, uAmp: { value: amp }, uHover: { value: 0 } },
    vertexShader: `
      uniform float uTime; uniform float uAmp; uniform float uHover;
      varying vec3 vN; varying vec3 vView; varying float vD;
      ${NOISE}
      float disp(vec3 p){ return snoise(p*.85 + uTime*.22) * (uAmp + uHover*.1) + snoise(p*2.2 - uTime*.3)*.015; }
      void main(){
        vec3 p = position + normal * disp(position);
        // recompute normal via neighbours
        vec3 t = normalize(cross(normal, vec3(0.,1.,0.)+.001));
        vec3 b = normalize(cross(normal, t));
        float e = .01;
        vec3 p1 = position + t*e; p1 += normal * disp(p1);
        vec3 p2 = position + b*e; p2 += normal * disp(p2);
        vec3 n = normalize(cross(p1 - p, p2 - p));
        vD = disp(position);
        vN = normalize(normalMatrix * n);
        vec4 mv = modelViewMatrix * vec4(p,1.);
        vView = normalize(-mv.xyz);
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: `
      varying vec3 vN; varying vec3 vView; varying float vD;
      void main(){
        vec3 n = normalize(vN);
        vec3 r = reflect(-vView, n);
        float fres = pow(1. - max(dot(n, vView), 0.), 2.5);
        // studio-like environment: soft bands of light
        float band = smoothstep(.2,.9, r.y*.5+.5);
        float key = pow(max(dot(r, normalize(vec3(.6,.8,.4))),0.), 18.);
        float rim = pow(max(dot(r, normalize(vec3(-.8,.2,-.3))),0.), 6.);
        vec3 deep = vec3(.22,.13,.06);
        vec3 gold = vec3(.86,.64,.36);
        vec3 pale = vec3(1.,.9,.72);
        vec3 col = mix(deep, gold, band);
        col += pale * key * 1.4 + vec3(.95,.62,.55) * rim * .6;
        col = mix(col, pale, fres*.55);
        col += vD * .25;
        gl_FragColor = vec4(col, 1.);
      }`
  });

  const makeRenderer = (canvas) => {
    const r = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
    r.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    r.setClearColor(0x000000, 0);
    return r;
  };

  const makeParticles = (count, spread, size) => {
    const g = new THREE.BufferGeometry();
    const pos = new Float32Array(count * 3);
    const seed = new Float32Array(count);
    for (let i = 0; i < count; i++) {
      pos[i * 3] = (Math.random() - 0.5) * spread;
      pos[i * 3 + 1] = (Math.random() - 0.5) * spread * 0.6;
      pos[i * 3 + 2] = (Math.random() - 0.5) * spread * 0.6;
      seed[i] = Math.random();
    }
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('aSeed', new THREE.BufferAttribute(seed, 1));
    const m = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      uniforms: { uTime: { value: 0 }, uSize: { value: size * Math.min(window.devicePixelRatio, 2) } },
      vertexShader: `
        uniform float uTime; uniform float uSize; attribute float aSeed; varying float vA;
        void main(){
          vec3 p = position;
          p.y += mod(uTime*.15*(.4+aSeed) + aSeed*10., 6.) - 3.;
          p.x += sin(uTime*.5 + aSeed*20.)*.15;
          vec4 mv = modelViewMatrix * vec4(p,1.);
          gl_PointSize = uSize * (.4+aSeed) / -mv.z;
          vA = .35 + .65*sin(uTime*2.*aSeed + aSeed*30.)*.5+.5;
          gl_Position = projectionMatrix * mv;
        }`,
      fragmentShader: `
        varying float vA;
        void main(){
          float d = length(gl_PointCoord-.5);
          float a = smoothstep(.5,0.,d);
          gl_FragColor = vec4(vec3(1.,.84,.58), a*vA*.8);
        }`
    });
    return new THREE.Points(g, m);
  };

  const scenes = [];
  const visible = new Map();
  const visIO = new IntersectionObserver((es) => es.forEach((e) => visible.set(e.target, e.isIntersecting)));

  /* ---- HERO scene: floating gold drop, silk rings & dust ---- */
  const heroCanvas = document.getElementById('hero-canvas');
  if (heroCanvas) {
    const renderer = makeRenderer(heroCanvas);
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(35, 1, 0.1, 100);
    camera.position.set(0, 0, 9);

    const group = new THREE.Group();
    scene.add(group);


    const ringMat = new THREE.MeshBasicMaterial({ color: 0xe8c48e, transparent: true, opacity: 0.35 });
    const rings = [2.0, 2.45, 2.95].map((rad, i) => {
      const m = new THREE.Mesh(new THREE.TorusGeometry(rad, 0.006 + i * 0.002, 8, 220), ringMat);
      m.rotation.set(1.2 + i * 0.25, 0.3 * i, 0);
      group.add(m);
      return m;
    });

    const pearls = [];
    const pearlMat = liquidGold(0.04);
    for (let i = 0; i < 6; i++) {
      const p = new THREE.Mesh(new THREE.SphereGeometry(0.09 + Math.random() * 0.08, 32, 32), pearlMat);
      p.userData = { r: 2 + Math.random() * 1.1, s: 0.2 + Math.random() * 0.3, o: Math.random() * 6.28, y: (Math.random() - 0.5) * 1.6 };
      group.add(p);
      pearls.push(p);
    }

    const dust = makeParticles(isTouch ? 260 : 600, 16, 60);
    scene.add(dust);

    const mouse = { x: 0, y: 0, tx: 0, ty: 0 };
    window.addEventListener('pointermove', (e) => {
      mouse.tx = (e.clientX / window.innerWidth - 0.5) * 2;
      mouse.ty = (e.clientY / window.innerHeight - 0.5) * 2;
    }, { passive: true });

    const resize = () => {
      const w = heroCanvas.clientWidth, h = heroCanvas.clientHeight;
      renderer.setSize(w, h, false);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      // keep object on right side on desktop, centred-high on mobile
      // rings circle the sphere in the Higgsfield hero image (centre, upper third)
      group.position.set(0, 0.7, 0);
    };

    scenes.push({
      canvas: heroCanvas, resize,
      render: (t) => {
        mouse.x += (mouse.tx - mouse.x) * 0.05;
        mouse.y += (mouse.ty - mouse.y) * 0.05;
        pearlMat.uniforms.uTime.value = t;
        dust.material.uniforms.uTime.value = t;
        const scrollP = Math.min(window.scrollY / window.innerHeight, 1);
        group.rotation.y = t * 0.12 + mouse.x * 0.2;
        group.rotation.x = mouse.y * 0.2 + scrollP * 0.6;
        group.position.y += (0.7 - scrollP * 1.5 - group.position.y) * 0.08;
        rings.forEach((r, i) => { r.rotation.z = t * (0.08 + i * 0.04) * (i % 2 ? -1 : 1); });
        pearls.forEach((p) => {
          const u = p.userData, a = u.o + t * u.s;
          p.position.set(Math.cos(a) * u.r, u.y + Math.sin(t + u.o) * 0.2, Math.sin(a) * u.r);
        });
        camera.position.x = mouse.x * 0.4;
        camera.position.y = -mouse.y * 0.3;
        camera.lookAt(0, 0, 0);
        renderer.render(scene, camera);
      }
    });
    visIO.observe(heroCanvas);
  }

  /* ---- EXPERIENCE scene: draggable liquid gold orb ---- */
  const orbCanvas = document.getElementById('orb-canvas');
  if (orbCanvas) {
    const renderer = makeRenderer(orbCanvas);
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(32, 1, 0.1, 100);
    camera.position.set(0, -0.2, 8);

    const holder = new THREE.Group();
    scene.add(holder);

    const mat = liquidGold(0.2);
    const orb = new THREE.Mesh(new THREE.IcosahedronGeometry(1.35, 96), mat);
    holder.add(orb);

    // orbiting halo built from a torus knot wire
    const halo = new THREE.Mesh(
      new THREE.TorusKnotGeometry(1.9, 0.004, 400, 8, 2, 5),
      new THREE.MeshBasicMaterial({ color: 0xd4b07a, transparent: true, opacity: 0.45 })
    );
    holder.add(halo);

    // marble pedestal
    const ped = new THREE.Mesh(
      new THREE.CylinderGeometry(1.25, 1.35, 0.22, 96),
      new THREE.MeshStandardMaterial({ color: 0x15110e, roughness: 0.25, metalness: 0.3 })
    );
    ped.position.y = -1.85;
    scene.add(ped);
    const pedRim = new THREE.Mesh(new THREE.TorusGeometry(1.3, 0.008, 8, 160), new THREE.MeshBasicMaterial({ color: 0xe8c48e }));
    pedRim.rotation.x = Math.PI / 2;
    pedRim.position.y = -1.74;
    scene.add(pedRim);
    scene.add(new THREE.AmbientLight(0xffe7c4, 0.4));
    const spot = new THREE.PointLight(0xffd9a0, 2.2, 10);
    spot.position.set(0, 0.5, 2);
    scene.add(spot);

    const dust = makeParticles(isTouch ? 120 : 260, 7, 50);
    scene.add(dust);

    // drag-to-rotate with inertia
    let dragging = false, lx = 0, ly = 0, vx = 0, vy = 0.004, rx = 0, ry = 0, hover = 0, hoverT = 0;
    orbCanvas.addEventListener('pointerdown', (e) => { dragging = true; lx = e.clientX; ly = e.clientY; orbCanvas.setPointerCapture(e.pointerId); });
    orbCanvas.addEventListener('pointermove', (e) => {
      if (!dragging) return;
      vy = (e.clientX - lx) * 0.006; vx = (e.clientY - ly) * 0.006;
      lx = e.clientX; ly = e.clientY;
    });
    const stop = () => { dragging = false; };
    orbCanvas.addEventListener('pointerup', stop);
    orbCanvas.addEventListener('pointercancel', stop);
    orbCanvas.addEventListener('pointerenter', () => { hoverT = 1; });
    orbCanvas.addEventListener('pointerleave', () => { hoverT = 0; });

    const resize = () => {
      const w = orbCanvas.clientWidth, h = orbCanvas.clientHeight;
      renderer.setSize(w, h, false);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
    };

    scenes.push({
      canvas: orbCanvas, resize,
      render: (t) => {
        hover += (hoverT - hover) * 0.06;
        mat.uniforms.uTime.value = t;
        mat.uniforms.uHover.value = hover;
        dust.material.uniforms.uTime.value = t;
        ry += vy; rx += vx;
        if (!dragging) { vy += (0.004 - vy) * 0.03; vx *= 0.94; rx *= 0.98; }
        holder.rotation.set(rx, ry, 0);
        holder.position.y = Math.sin(t * 0.9) * 0.1;
        halo.rotation.z = t * 0.15;
        renderer.render(scene, camera);
      }
    });
    visIO.observe(orbCanvas);
  }

  const resizeAll = () => scenes.forEach((s) => s.resize());
  window.addEventListener('resize', resizeAll);
  resizeAll();

  const clock = new THREE.Clock();
  const frame = () => {
    const t = clock.getElapsedTime();
    scenes.forEach((s) => { if (visible.get(s.canvas) !== false) s.render(reduceMotion ? 0 : t); });
    if (!reduceMotion) requestAnimationFrame(frame);
  };
  frame();
  if (reduceMotion) setTimeout(() => scenes.forEach((s) => s.render(0)), 100);
})();
