/* Maison Lumière: film dışındaki her şey (geçişler, menü, sahne kartları, bilet, jenerik) */
{
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const film = window.MLFilm, bar = $('#bar'), stage = $('.stage'), cut = $('.cut');

  /* ------------------------------------------------ kaydırmaya bağlı hareketler */
  const zones = $$('[data-tone]').filter(e => e !== bar), acts = $$('.act'), strip = $('.strip'), run = $('.strip__run');
  let queued = false;
  function paint() {
    queued = false; const H = innerHeight, top = bar.offsetHeight, y = top / 2;
    const z = zones.find(e => { const r = e.getBoundingClientRect(); return r.top <= y && r.bottom > y; }) || zones[0], inFilm = z.id === 'film';
    const tone = inFilm ? (stage.classList.contains('is-light') ? 'light' : 'dark') : z.dataset.tone;
    if (bar.dataset.tone !== tone) bar.dataset.tone = tone; bar.classList.toggle('is-solid', !inFilm || stage.getBoundingClientRect().top < -2);
    if (reduce) return;
    const ks = acts.map(a => clamp(1 - (a.getBoundingClientRect().top - top) / (H - top)));
    acts.forEach((a, i) => { a.style.setProperty('--k', ks[i].toFixed(3)); a.style.setProperty('--out', (ks[i + 1] || 0).toFixed(3)); });
    const r = strip.getBoundingClientRect(); if (r.bottom > -80 && r.top < H + 80) run.style.setProperty('--k', clamp((H - r.top) / (H + r.height)).toFixed(4));
  }
  const queue = () => { if (!queued) { queued = true; requestAnimationFrame(paint); } };
  addEventListener('scroll', queue, { passive: true }); addEventListener('resize', queue); new MutationObserver(queue).observe(stage, { attributes: true, attributeFilter: ['class'] });
  paint();

  /* film şeridi: damlanın suya değdiği anın ardışık kareleri */
  const fillStrip = () => { if (run.children.length || !film) return; for (const src of film.stills('drop', 17, 42).slice(0, 14)) { const i = new Image(); i.loading = 'lazy'; i.decoding = 'async'; i.alt = ''; i.width = 320; i.height = 240; i.src = src; run.append(i); } };
  document.addEventListener('film:ready', fillStrip); if (film?.state.ready) fillStrip();

  /* ------------------------------------------------ sayfa içi geçişler: uzak bölüme filmde olduğu gibi kesmeyle gidilir */
  const wait = ms => new Promise(r => setTimeout(r, ms));
  async function cutTo(go) {
    if (reduce) return go(); cut.classList.add('is-on'); await wait(240); await go(); await wait(120); cut.classList.remove('is-on');
  }
  const menu = $('#menu');
  document.addEventListener('click', e => {
    const a = e.target.closest('a[href^="#"]'); if (!a) return; const to = document.getElementById(a.hash.slice(1)); if (!to) return;
    e.preventDefault(); if (menu.open) menu.close(); film?.stop(); if (a.dataset.service) choose(a.dataset.service);
    if (a.dataset.scene && film) return cutTo(() => film.scene(a.dataset.scene));
    const y = () => Math.max(0, to.getBoundingClientRect().top + scrollY - (to.id === 'film' ? 0 : bar.offsetHeight - 1)), far = Math.abs(y() - scrollY) > innerHeight * 2.5;
    const land = () => { if (to.id !== 'film') { to.tabIndex = -1; to.focus({ preventScroll: true }); } try { history.replaceState(null, '', to.id === 'film' ? location.pathname + location.search : a.hash); } catch { /* adres çubuğu şart değil */ } };
    if (far) cutTo(() => { scrollTo({ top: y(), behavior: 'instant' }); land(); }); else { scrollTo({ top: y(), behavior: reduce ? 'instant' : 'smooth' }); land(); }
  });
  $('#rewind').addEventListener('click', () => cutTo(() => film ? film.rewind() : scrollTo(0, 0)));

  /* ------------------------------------------------ menü */
  $('#menu-open').addEventListener('click', () => { film?.stop(); menu.showModal(); });
  $('#menu-close').addEventListener('click', () => menu.close());

  /* ------------------------------------------------ bilet */
  const form = $('#booking'), svc = $('#f-service'), nameIn = $('#f-name'), phone = $('#f-phone'), ticket = $('#ticket'), done = $('#done');
  const HOURS = ['10.00', '12.30', '15.00', '17.30', '19.00'], put = (id, v) => { $(id).textContent = v; };
  const tr = (d, o) => d.toLocaleDateString('tr-TR', o);
  const chip = (group, value, inner, checked) => { const l = document.createElement('label'); l.className = 'chip'; const i = document.createElement('input'); i.type = 'radio'; i.name = group; i.value = value; i.id = `${group}-${value.replace(/\W/g, '')}`; i.checked = checked; const s = document.createElement('span'); s.append(...inner); l.append(i, s); return l; };
  const now = new Date(), days = [], late = h => { const [a, b] = h.split('.').map(Number); return now.getHours() * 60 + now.getMinutes() > a * 60 + b - 60; };
  for (let i = 0; days.length < 18; i++) { const d = new Date(now.getFullYear(), now.getMonth(), now.getDate() + i); if (d.getDay() === 0 || (i === 0 && HOURS.every(late))) continue; days.push(d); }
  days.forEach((d, i) => { const b = document.createElement('b'); b.textContent = d.getDate(); $('#days').append(chip('day', String(i), [d.toDateString() === now.toDateString() ? 'Bugün' : tr(d, { weekday: 'short' }), b, tr(d, { month: 'short' })], i === 0)); });
  HOURS.forEach(h => $('#times').append(chip('time', h, [h], false)));
  const today = () => days[+form.day.value].toDateString() === now.toDateString();
  function hours() { const free = $$('#times input'); free.forEach(i => { i.disabled = today() && late(i.value); }); if (!free.some(i => i.checked && !i.disabled)) free.find(i => !i.disabled).checked = true; }
  function show() {
    hours(); const o = svc.selectedOptions[0], who = nameIn.value.trim();
    put('#t-name', who || 'Siz'); put('#c-name', who || 'Siz'); put('#t-service', o.textContent); put('#t-min', `${o.dataset.min} dk`); put('#t-day', tr(days[+form.day.value], { day: 'numeric', month: 'long' })); put('#t-time', form.time.value);
    ticket.classList.remove('is-torn'); done.textContent = '';
  }
  function choose(v) { svc.value = v; show(); }
  const check = el => { const ok = el.value.trim() !== '' && el.checkValidity(); el.closest('.field').classList.toggle('is-bad', !ok); el.setAttribute('aria-invalid', !ok); $('#' + el.getAttribute('aria-describedby')).hidden = ok; return ok; };
  form.addEventListener('input', e => { show(); if (e.target.getAttribute('aria-invalid') === 'true') check(e.target); });
  form.addEventListener('submit', e => {
    e.preventDefault(); const bad = [nameIn, phone].filter(el => !check(el)); if (bad.length) { bad[0].focus(); return; }
    ticket.classList.add('is-torn');
    done.textContent = `Biletiniz hazır: ${tr(days[+form.day.value], { day: 'numeric', month: 'long', weekday: 'long' })}, ${form.time.value}. Bu örnek sitede form henüz bir yere iletilmiyor; randevuyu +90 212 000 00 00 numarasından kesinleştirebilirsiniz.`;
    if (innerWidth < 900) ticket.scrollIntoView({ block: 'center', behavior: reduce ? 'auto' : 'smooth' });
  });
  show();
  if (matchMedia('(hover: hover)').matches && !reduce) $('.booking').addEventListener('pointermove', e => { const r = ticket.getBoundingClientRect(); ticket.style.setProperty('--ry', `${clamp((e.clientX - r.left - r.width / 2) / r.width, -1, 1) * 9}deg`); ticket.style.setProperty('--rx', `${clamp((r.top + r.height / 2 - e.clientY) / r.height, -1, 1) * 7}deg`); });
}
