{
const $ = s => document.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)], clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v)), body = document.body, coarse = matchMedia('(pointer: coarse)').matches;
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches, WEDDING = Date.UTC(2027, 1, 27, 13, 30); // 7:00 PM in India
if (calm) body.classList.add('calm');
history.scrollRestoration = 'manual'; scrollTo(0, 0);

/* ---------- the journey: where each scene starts and how long it runs, in screens of scrolling ---------- */
const PLAN = [['hero', 0, 3.2], ['invoke', 2.85, 4], ['scratch', 6.5, 2.3], ['drive', 8.4, 5.2], ['puja', 13.1, 4.6], ['grah', 17.3, 4.8], ['hasta', 21.7, 7], ['count', 28.3, 2.1], ['close', 30, 2.2]];
const TOTAL = 32, scenes = PLAN.map(([id, a, len]) => ({ id, a, b: a + len, len, e: $('#' + id), on: null }));
const SKY = { hero: '#FDB3A6,#FDBCAE 45%,#FFD9C2', invoke: '#FFE3AE,#FFEBCB 45%,#FFD7A8', scratch: '#FFD9D0,#FFF0E5 45%,#FBCFC2', drive: '#FDB3A6,#FDC4B2 50%,#FFE3CC', puja: '#FFC874,#FFE4B0 45%,#FFC27E', grah: '#F8BFC6,#FFE9E0 45%,#F5B9B4', hasta: '#170833,#45134A 42%,#8E2E57 72%,#EE8450', count: '#120726,#2C0F40 40%,#5C1B4C 72%,#9A3853', close: '#170833,#3F1346 40%,#80294F 72%,#E2714C' };
scenes.forEach(s => { s.sky = document.createElement('i'); s.sky.style.background = `linear-gradient(${SKY[s.id]})`; $('#skies').append(s.sky); });
$$('.mandala').forEach(e => { e.innerHTML = [33, 25.2, 18.4].map((w, i) => `<img src="img/m${e.dataset.m}${i + 1}.webp" alt="" style="width:${w}rem;height:${w}rem;margin:${-w / 2}rem">`).join(''); });
{ const c = document.createElement('canvas'), x = c.getContext('2d'), n = 200; c.width = c.height = n; x.translate(n / 2, n / 2); const g = x.createRadialGradient(0, 0, 0, 0, 0, n / 2); g.addColorStop(0, 'rgba(255,250,225,.9)'); g.addColorStop(.16, 'rgba(255,246,212,.42)'); g.addColorStop(.9, 'rgba(255,240,200,0)'); x.fillStyle = g; x.filter = 'blur(2px)'; for (let i = 0; i < 13; i++) { const t = i / 13 * 6.283, w = .08 + .07 * ((i * 7) % 5) / 5; x.beginPath(); x.moveTo(0, 0); x.arc(0, 0, n / 2, t - w, t + w); x.fill(); } $('#rays').append(c); }

/* ---------- words: script is written on with gold dust, the rest rises word by word ---------- */
$$('.w').forEach(e => { let last = null; const go = n => [...n.childNodes].forEach(c => { if (c.nodeType === 3) { const f = document.createDocumentFragment(); c.textContent.split(/(\s+)/).forEach(t => { if (!t) return; if (/^\s+$/.test(t)) { if (last) last.textContent += ' '; } else { last = document.createElement('i'); last.textContent = t; f.append(last); } }); c.replaceWith(f); } else go(c); }); go(e); }); // each word carries its own space
const write = (t, e, at, d = 1.4) => { let b = null; const o = { m: 1 }, set = () => e.style.setProperty('--m', o.m * 100 + '%'); set(); t.to(o, { m: 0, duration: d, ease: 'sine.inOut', onUpdate() { set(); if (t.reversed()) return; const h = 1.5 - 2 * o.m; if (h > 0 && h < 1) { b ||= e.getBoundingClientRect(); for (let i = 0; i < 2; i++) FX.spark(b.left + b.width * h, b.top + b.height * (.2 + .6 * Math.random())); } } }, at); };
const rise = (t, e, at) => { const q = $$('i', e); t.fromTo(q, { y: '.9em', opacity: 0, rotation: 5 }, { y: 0, opacity: 1, rotation: 0, duration: .75, stagger: { amount: Math.min(1.3, q.length * .05) }, ease: 'power3.out' }, at); };
const unfold = (t, e, at) => { t.fromTo(e, { scaleX: .05, scaleY: .7, opacity: 0, rotationY: 50 }, { scaleX: 1, scaleY: 1, opacity: 1, rotationY: 0, duration: 1, ease: 'back.out(1.25)', transformPerspective: 700 }, at).fromTo(e.children, { y: '.8rem', opacity: 0 }, { y: 0, opacity: 1, duration: .6, stagger: .1, ease: 'power2.out' }, at + .3); };
const compose = els => { const t = gsap.timeline({ paused: true }); let k = 0; els.forEach(e => { if (e.matches('.ink')) { write(t, e, k); k += .45; } else if (e.matches('.w')) { rise(t, e, k); k += .3; } else if (e.matches('.tile')) { unfold(t, e, k); k += .22; } else if (e.matches('.rule')) { t.fromTo(e, { scaleX: 0 }, { scaleX: 1, duration: .9, ease: 'power3.out' }, k); k += .1; } else { t.fromTo(e, { scale: .7, opacity: 0, y: '1.5rem' }, { scale: 1, opacity: 1, y: 0, duration: .9, ease: 'back.out(1.6)' }, k); k += .2; } }); return t; };
const parts = '.ink,.w,.tile,.rule,.btn,#heart,#reveal,#clock>div';
const panels = calm ? [] : $$('.panel').map(e => ({ e, a: +e.dataset.in, z: +e.dataset.out, scene: e.closest('.scene').id, t: compose($$(parts, e)), on: false }));
const flip = (p, on) => { if (p.on === on) return; p.on = on; gsap.killTweensOf(p.e); if (on) { gsap.set(p.e, { visibility: 'visible', opacity: 1, y: 0 }); p.t.restart(); } else gsap.to(p.e, { opacity: 0, y: '-1.6rem', duration: .35, ease: 'power2.in', onComplete: () => gsap.set(p.e, { visibility: 'hidden' }) }); };
const names = compose($$('#names .w,#names .ink')); if (calm) names.progress(1);

/* ---------- camera: one timeline per scene, its clock is the scroll ---------- */
let W, H, HL, U, UNIT, seen = innerWidth; const D = { x: 0 };
const probe = document.createElement('div'); probe.style.cssText = 'position:absolute;visibility:hidden;width:1px;height:100vh;height:100svh'; body.append(probe);
const mid = (e, w) => { const el = typeof e === 'string' ? $(e) : e; el.style.width = w + 'px'; const ar = (+el.dataset.ar) || (el.dataset.ar = el.naturalHeight / el.naturalWidth || 1); gsap.set(el, { xPercent: -50, yPercent: -50 }); el._w = w; el._h = w * ar; return el; };
const build = () => {
  U = parseFloat(getComputedStyle(document.documentElement).fontSize); H = probe.offsetHeight || innerHeight; HL = $('#world').offsetHeight; W = $('#hero').offsetWidth || Math.min(innerWidth, H * .62); UNIT = H; const air = Math.max(0, (H - 41.5 * U) * .34), C = H / 2;
  scenes.forEach(s => { if (s.t) s.t.kill(); s.t = null; s.u = -1; }); $('#track').style.height = TOTAL * UNIT + innerHeight + 'px'; if (calm) return;
  const T = {}, make = (id, f) => { const s = scenes.find(s => s.id === id), t = gsap.timeline({ paused: true, defaults: { ease: 'none', force3D: true } }); f(t, q => $$(q, s.e), s.len); t.set({}, {}, s.len); s.t = t; };
  const spin = (t, q, len, d) => q('.mandala img').forEach((e, i) => t.fromTo(e, { rotation: 0 }, { rotation: [70, -100, 140][i] * d, duration: len }, 0));
  const leave = (t, id, at, d = .4) => t.to('#' + id, { opacity: 0, duration: d }, at), arrive = (t, id, d = .35) => t.fromTo('#' + id, { opacity: 0 }, { opacity: 1, duration: d }, 0);
  const flowers = (t, q, at, d, far = 0) => q('.fl,.fr').forEach((e, i) => { const k = i ? 1 : -1; t.fromTo(e, { x: k * 14 * U, y: 9 * U, scale: 2, rotation: k * 14 }, { x: k * far * U, y: 0, scale: 1, rotation: 0, duration: d, ease: 'power2.out' }, at); });
  const part = (t, q, at, d) => q('.fl,.fr').forEach((e, i) => t.to(e, { x: (i ? 1 : -1) * 15 * U, y: 5 * U, scale: 2.3, duration: d, ease: 'power1.in' }, at));

  make('hero', (t, q) => { // up the garden, past the fountain, through the palace door
    const p = $('#palace'), iw = Math.max(H * .772, W * 1.02), ih = iw * 1.4; p.style.width = iw + 'px'; p.style.left = (W - iw) / 2 + 'px'; p.style.top = Math.max(HL - ih, 20.9 * U - ih * .398) + 'px'; const f = mid('#fountain', 14.6 * U), fy = HL - C - f._h / 2 - .6 * U;
    t.fromTo(p, { scale: 1 }, { scale: 6.4, duration: 3.1, ease: 'power2.in' }, 0).fromTo(f, { scale: 1, y: fy, opacity: 1 }, { scale: 3, y: fy + 24 * U, duration: 1.7, ease: 'power1.in' }, 0).to(f, { opacity: 0, duration: .35 }, 1.2)
      .to('#hint', { autoAlpha: 0, duration: .15 }, .08).fromTo('#names', { scale: 1, y: 0, opacity: 1 }, { scale: 1.3, y: -5 * U, opacity: 0, duration: .85, ease: 'power1.in' }, .22); part(t, q, 0, 1.5); t.fromTo('#bloom', { opacity: 0 }, { opacity: 1, duration: .55, ease: 'power1.in' }, 2.3); });
  make('invoke', (t, q, L) => { const e = mid(q('.em')[0], 16.4 * U), top = -C + 2.6 * U + air + 17.6 * U / 2, k = 17.6 * U / e._h;
    t.to('#bloom', { opacity: 0, duration: .5 }, .1).set('#bloom', { opacity: 0 }, .65).fromTo(e, { scale: .5, y: U }, { scale: 1.16, y: U, duration: 1, ease: 'power2.out' }, 0).to(e, { scale: k, y: top, duration: .45, ease: 'power2.inOut' }, 1).to(e, { scale: k * 1.05, duration: L - 1.45 }, 1.45)
      .fromTo(q('.halo'), { scale: .4, y: 0 }, { scale: 1.35, duration: 1, ease: 'power2.out' }, 0).to(q('.halo'), { scale: 1, y: top, duration: .45, ease: 'power2.inOut' }, 1).fromTo(q('.mandala'), { y: 0 }, { y: 0, duration: .1 }, 0).to(q('.mandala'), { y: top, duration: .45, ease: 'power2.inOut' }, 1);
    q('.mandala img').forEach((m, i) => t.fromTo(m, { scale: .2, opacity: 0 }, { scale: 1, opacity: 1, duration: .6, ease: 'power2.out' }, .2 + (2 - i) * .16)); spin(t, q, L, 1); t.fromTo(q('.bell'), { yPercent: -115 }, { yPercent: 0, duration: .5, stagger: .06, ease: 'back.out(1.2)' }, .45); flowers(t, q, .35, .8, 3.4); leave(t, 'invoke', L - .4); });
  make('scratch', (t, q, L) => { arrive(t, 'scratch'); leave(t, 'scratch', L - .35, .35); });
  make('drive', (t, q, L) => { // the car keeps its place while the palace wall, the road and the three invitations go by
    arrive(t, 'drive', .4); D.x = 0; const off = innerWidth / 2 + 12 * U; const legs = [[.0, .95, 46], [1.35, 2.2, 112], [2.55, 3.4, 178], [3.75, 4.9, 262]]; legs.forEach(([a, b, x]) => t.to(D, { x, duration: b - a, ease: a ? 'sine.inOut' : 'sine.out' }, a));
    t.fromTo('#car', { x: -off }, { x: 0, duration: .95, ease: 'sine.out' }, .0).to('#car', { x: off + 6 * U, duration: .8, ease: 'power1.in' }, 4.15);
    q('.stop').forEach((e, i) => t.fromTo(e, { x: off, rotation: 7, scale: .92 }, { x: 0, rotation: 0, scale: 1, duration: .55, ease: 'power2.out' }, [.45, 1.7, 2.9][i]).to(e, { x: -off, rotation: -7, scale: .92, duration: .5, ease: 'power2.in' }, [1.3, 2.5, 3.85][i]));
    q('.fl,.fr').forEach((e, i) => t.fromTo(e, { x: (i ? 1 : -1) * 2 * U, y: 5 * U, scale: 1 }, { x: (i ? 1 : -1) * 6 * U, duration: L }, 0)); leave(t, 'drive', L - .55, .5); });
  ['puja', 'grah', 'hasta'].forEach((id, i) => make(id, (t, q, L) => { // the gateway comes out of the mist, we pass under it, and the ceremony is waiting
    const boxH = 10.6 * U, e = mid(q('.em')[0], [16, 19, 19][i] * U), k = Math.min(boxH / e._h, 14.4 * U / e._w), top = -C + 4.5 * U + air + boxH / 2, [g2, g1] = q('.gate'), up = i === 2 ? 2.75 : 1.65;
    const gate = (g, a, s0, d1, d2) => { t.fromTo(g, { autoAlpha: 0 }, { autoAlpha: 1, duration: .4 }, a).fromTo(g, { scale: s0, y: (1 - s0) * .4 * HL }, { scale: 1, y: 0, duration: d1, ease: 'power1.in' }, a).to(g, { scale: 3.2, duration: d2 }, a + d1).to(g, { autoAlpha: 0, duration: d2 * .42 }, a + d1 + d2 * .55); };
    gate(g1, 0, .5, .75, .75); gate(g2, .38, .3, .8, .7);
    q('.mandala img').forEach((m, j) => t.fromTo(m, { scale: .25, opacity: 0 }, { scale: 1, opacity: 1, duration: 1, ease: 'power1.out' }, .45 + (2 - j) * .15)); spin(t, q, L, i % 2 ? -1 : 1);
    t.fromTo(q('.halo'), { scale: .25, opacity: 0, y: 0 }, { scale: 1.3, opacity: 1, duration: 1.2 }, .4).fromTo(e, { scale: .14, opacity: 0, y: .27 * H }, { opacity: 1, duration: .3 }, .35).to(e, { scale: i === 2 ? 1.06 : 1.14, duration: up - .4, ease: 'power1.inOut' }, .35).to(e, { y: 0, duration: .8, ease: 'sine.inOut' }, .4).fromTo(q('.mandala'), { y: .27 * H }, { y: 0, duration: .8, ease: 'sine.inOut' }, .4);
    if (i === 2) { const c = mid('#walk', 17.5 * U); t.fromTo(c, { opacity: 0, scale: 1.5, y: 21 * U }, { opacity: 1, duration: .35 }, .95).to(c, { scale: .34, y: 6.2 * U, duration: 1.65, ease: 'power1.out' }, 1).to(c, { opacity: 0, duration: .25 }, 2.5); }
    t.to(e, { scale: k, y: top, duration: .42, ease: 'power2.inOut' }, up).to(q('.halo,.mandala'), { y: top, duration: .42, ease: 'power2.inOut' }, up).to(q('.halo'), { scale: .95, duration: .42 }, up).to(q('.mandala'), { scale: .84, duration: .42, ease: 'power2.inOut' }, up).to(e, { scale: k * 1.06, duration: L - up - .42 }, up + .42);
    flowers(t, q, up - .75, .85, 4.6); leave(t, id, L - .4); }));
  make('count', (t, q, L) => { arrive(t, 'count'); t.fromTo(q('.lan'), { yPercent: -110 }, { yPercent: 0, duration: .7, stagger: .1, ease: 'power3.out' }, .1); leave(t, 'count', L - .35, .35); });
  make('close', (t, q, L) => { arrive(t, 'close'); const c = mid('#pair', 14.5 * U), y = H / 2 - c._h / 2 + 1.2 * U; t.fromTo(c, { scale: 1.7, y: y + 14 * U, opacity: 0 }, { scale: 1, y, opacity: 1, duration: 1.3, ease: 'power2.out' }, .15); q('.mandala img').forEach((m, j) => t.fromTo(m, { scale: .3, opacity: 0, y: -4 * U }, { scale: 1.15, opacity: .42, duration: 1, ease: 'power2.out' }, .1 + j * .12)); spin(t, q, L, .6); flowers(t, q, .3, 1.1, 2.2); });
};

/* ---------- the mood of the air in each scene ---------- */
const zero = { rays: 0, stars: 0, lamps: 0, fire: 0, birds: 0, water: 0, smoke: 1, dust: .5, petals: .5, fly: 0, strings: 0, lights: 0, read: 1 };
const MOOD = { hero: { rays: .35, birds: 1, water: 1, petals: .9, fly: .8, strings: 1, read: .8 }, invoke: { rays: 1, dust: 1 }, scratch: { rays: .7, strings: .6, fly: .8 }, drive: { rays: .3, petals: .9, fly: .6, birds: .8 }, puja: { rays: .9, dust: 1, strings: 1 }, grah: { rays: .8, dust: .8, strings: 1 }, hasta: { stars: 1, lamps: .9, fire: .9, lights: 1, dust: .8, petals: .4 }, count: { stars: 1, lamps: 1, fire: .6, dust: .7, petals: .3 }, close: { stars: 1, lamps: 1, fire: 1, lights: 1, dust: .9, petals: .6 } };
scenes.forEach(s => { s.m = { ...zero, ...MOOD[s.id] }; });
const cur = { ...zero }, mood = s => { let i = scenes.length - 1; while (i && s < scenes[i].a + .05) i--; const f = i ? clamp((s - scenes[i].a - .05) / .5) : 1, a = (scenes[i - 1] || scenes[0]).m, b = scenes[i].m, u = s - scenes[i].a;
  for (const k in zero) cur[k] = FX.mix(a[k], b[k], f); if (scenes[i].id === 'hero') { cur.strings *= clamp(1 - u * 1.3); cur.birds *= clamp(2 - u); cur.water *= clamp(1.4 - u); cur.petals = Math.max(.3, cur.petals - u * .2); } if (scenes[i].e.matches('.fn')) { cur.strings *= clamp((u - 1.5) / .4); cur.lights *= clamp((u - 1.3) / .4); cur.read = clamp((u - 1.8) / .3); }
  scenes.forEach((c, j) => { const o = j === i ? f : j === i - 1 && f < 1 ? 1 : 0, op = j === i - 1 ? 1 : o; if (c.so !== op) { c.so = op; c.sky.style.display = op ? 'block' : 'none'; c.sky.style.opacity = op; } }); return cur; };
// flames: x, y and size as a share of each picture, then how much they smoke
const FIRES = { puja: [[.2, .56, .07, .3], [.81, .56, .07, .3]], grah: [[.503, .245, .17, .3]], hasta: [[.503, .815, .065, .25]], invoke: [[.224, .893, .06, .12], [.771, .893, .06, .12]] };
const box = e => { const g = gsap.getProperty, k = +g(e, 'scale'), w = e._w * k, h = e._h * k; return [innerWidth / 2 + +g(e, 'x') - w / 2, H / 2 + +g(e, 'y') - h / 2, w, h]; };

/* ---------- opening ---------- */
const FR = 22, silk = $('#silk'), sc = silk.getContext('2d'), S = { silk: 0 }; silk.width = 720; silk.height = 1560; const fr = Array.from({ length: FR }, (_, i) => { const m = new Image(); m.src = `img/curtain/${String(i).padStart(2, '0')}.webp`; if (!i) m.onload = () => drape(); return m; });
let shown = -1; const drape = () => { const i = Math.floor(S.silk * (FR - 1)), m = fr[i]; if (i === shown || !m.complete || !m.naturalWidth) return; shown = i; sc.clearRect(0, 0, 720, 1560); sc.drawImage(m, 0, 0, 720, 1560); };
const au = $('#music'), snd = $('#snd'); let open = false;
const unseal = () => { if (open) return; open = true; au.volume = .8; au.play().catch(() => {}); const t = gsap.timeline();
  t.to('#plaque', { scale: .93, duration: .16, ease: 'power2.in' }).to('#leak', { opacity: 1, duration: .5 }, .1).add(() => calm || FX.burst(innerWidth / 2, H / 2, 70), .2).to('#plaque', { scale: 1.3, opacity: 0, duration: .7, ease: 'power2.out' }, .16)
    .to('#doorL', { rotationY: -106, duration: 2.3, ease: 'power2.inOut' }, .35).to('#doorR', { rotationY: 106, duration: 2.3, ease: 'power2.inOut' }, .35).to('.door b', { opacity: .75, duration: 2, ease: 'power1.in' }, .4).to('#leak', { opacity: 0, duration: 1.2 }, 1.3)
    .to(S, { silk: 1, duration: 2.5, ease: 'sine.inOut', onUpdate: drape }, 1.7).to(silk, { opacity: 0, scale: 1.14, duration: 1, ease: 'power1.in' }, 3.7).add(() => calm ? names.progress(1) : names.restart(), 3.8).set('#intro', { display: 'none' }, 4.75)
    .add(() => { body.classList.remove('shut'); body.classList.add('open'); if (!calm) gsap.to('#hint', { opacity: 1, duration: .8 }); }, 4.8);
  if (calm) t.progress(1); };
$('#plaque').addEventListener('click', unseal);

/* ---------- foil heart ---------- */
const foil = $('#foil'), fc = foil.getContext('2d', { willReadFrequently: true }); let scratched = false;
{ const w = foil.width = 680, h = foil.height = 640, c = fc; c.beginPath(); c.moveTo(w / 2, h * .97); c.bezierCurveTo(w * .1, h * .68, 0, h * .46, 0, h * .29); c.bezierCurveTo(0, h * .1, w * .13, 0, w * .27, 0); c.bezierCurveTo(w * .38, 0, w * .47, h * .07, w / 2, h * .17); c.bezierCurveTo(w * .53, h * .07, w * .62, 0, w * .73, 0); c.bezierCurveTo(w * .87, 0, w, h * .1, w, h * .29); c.bezierCurveTo(w, h * .46, w * .9, h * .68, w / 2, h * .97); c.closePath();
  const g = c.createLinearGradient(0, 0, w, h); [[0, '#E9C48F'], [.22, '#B97C38'], [.42, '#FBE7BC'], [.6, '#C48A44'], [.8, '#F3D49C'], [1, '#A86E2C']].forEach(([o, k]) => g.addColorStop(o, k)); c.save(); c.clip(); c.fillStyle = g; c.fillRect(0, 0, w, h); for (let i = 0; i < 5200; i++) { c.fillStyle = Math.random() > .5 ? 'rgba(255,248,226,.32)' : 'rgba(120,74,28,.17)'; c.fillRect(Math.random() * w, Math.random() * h, 1 + Math.random() * 3, 1 + Math.random() * 3); } c.strokeStyle = 'rgba(120,66,18,.42)'; c.lineWidth = 2; for (let r = 40; r < 420; r += 38) for (let a = 0; a < 6.28; a += 6.28 / 18) { c.save(); c.translate(w / 2, h * .42); c.rotate(a + r); c.beginPath(); c.moveTo(r, 0); c.quadraticCurveTo(r + 16, -13, r + 34, 0); c.quadraticCurveTo(r + 16, 13, r, 0); c.stroke(); c.restore(); } c.restore(); }
const rub = (x, y, r = 58) => { fc.globalCompositeOperation = 'destination-out'; const g = fc.createRadialGradient(x, y, r * .5, x, y, r); g.addColorStop(0, '#000'); g.addColorStop(1, 'transparent'); fc.fillStyle = g; fc.beginPath(); fc.arc(x, y, r, 0, 7); fc.fill(); if (Math.random() < .4) { const b = foil.getBoundingClientRect(); FX.spark(b.left + x / 680 * b.width, b.top + y / 640 * b.height); } };
const done = () => { if (scratched) return; scratched = true; $('#reveal').disabled = true; gsap.to(foil, { opacity: 0, duration: .8 }); const b = $('#heart').getBoundingClientRect(); FX.burst(b.left + b.width / 2, b.top + b.height * .45, 90); gsap.fromTo('#under>*', { scale: .6, opacity: .3 }, { scale: 1, opacity: 1, duration: 1, stagger: .09, ease: 'back.out(2.2)' }); };
let cnt = 0, last = null; foil.addEventListener('pointermove', e => { if (e.pointerType === 'mouse' && !e.buttons) { last = null; return; } const b = foil.getBoundingClientRect(), p = [(e.clientX - b.left) / b.width * 680, (e.clientY - b.top) / b.height * 640]; if (last) for (let i = 1; i <= 6; i++) rub(last[0] + (p[0] - last[0]) * i / 6, last[1] + (p[1] - last[1]) * i / 6); else rub(...p); last = p;
  if (++cnt % 12 === 0) { const d = fc.getImageData(0, 0, 680, 640).data; let c = 0, t = 0; for (let y = 60; y < 500; y += 16) for (let x = 60; x < 620; x += 16) { t++; if (d[(y * 680 + x) * 4 + 3] < 60) c++; } if (c / t > .55) done(); } });
addEventListener('pointerup', () => { last = null; });
$('#reveal').addEventListener('click', () => { const o = { u: 0 }; let pu = 0; gsap.to(o, { u: 1, duration: calm ? .1 : 1.8, ease: 'none', onUpdate: () => { for (let v = pu; v <= o.u; v += .004) rub(340 + Math.sin(v * 34) * 290, 40 + v * 560, 66); pu = o.u; }, onComplete: done }); });

/* ---------- every frame: read the scroll once, smooth it, move everything from that one number ---------- */
const bells = $$('.bell'), lans = $$('.lan'), wheels = $$('.wh'), wall = $('#wall'), b1 = $('#band1'), b2 = $('#band2'), carB = $('#car .body'), raysE = $('#rays'), bloom = $('#bloom'), ids = ['cd', 'ch', 'cm', 'cs'].map(i => $('#' + i)); let T = 0, sy = 0, sv = 0, mx = 0, tx = null, ptr = null, lastS = -1, lastR = -1;
addEventListener('pointermove', e => { ptr = { x: e.clientX, y: e.clientY }; if (e.pointerType === 'mouse') tx = e.clientX / innerWidth * 2 - 1; }, { passive: true }); addEventListener('touchmove', e => { ptr = { x: e.touches[0].clientX, y: e.touches[0].clientY }; }, { passive: true }); addEventListener('touchend', () => { ptr = null; }, { passive: true });
const clock = () => { const left = Math.max(0, Math.floor((WEDDING - Date.now()) / 1000)); if (left === lastS) return; lastS = left; [left / 86400, left / 3600 % 24, left / 60 % 60, left % 60].forEach((v, i) => { const n = String(Math.floor(v)); if (ids[i].textContent !== n) ids[i].textContent = n; }); };
const mv = (e, x, y = 0, r = 0) => { e.style.transform = `translate3d(${x.toFixed(2)}px,${y.toFixed(2)}px,0) rotate(${r.toFixed(2)}deg)`; };
const tick = (time, dms) => { clock(); if (calm) return; const dt = Math.min(dms, 60) / 1000; T += dt; const goal = scrollY, prev = sy; sy += (goal - sy) * (1 - Math.exp(-dt * (coarse ? 9 : 6.5))); if (Math.abs(goal - sy) < .1) sy = goal; sv += ((sy - prev) - sv) * .2; mx += ((tx ?? Math.sin(T * .42) * .6) - mx) * .05;
  const s = sy / UNIT; let src = null, fount = null;
  scenes.forEach(c => { const on = s >= c.a - .02 && s <= c.b + .02; if (on !== c.on) { c.on = on; c.e.classList.toggle('on', on); } if (!c.warm && s > c.a - 1.2) { c.warm = true; $$('img', c.e).forEach(i => i.decode && i.decode().catch(() => {})); } const u = clamp(s - c.a, 0, c.len); if (on && u !== c.u) { c.t.time(u); c.u = u; } if (on && FIRES[c.id] && s < c.b - .3) { const e = $(`#${c.id} .em`), a = clamp((u - (c.id === 'invoke' ? .2 : .7)) * 4); if (a > 0) { const [x, y, w, h] = box(e); src = FIRES[c.id].map(([fx, fy, z, k]) => [x + fx * w, y + fy * h, z * w * a, k * a]); } } });
  if (scenes[0].on && s < 1.5) fount = box($('#fountain'));
  const bo = +gsap.getProperty(bloom, 'opacity'), bd = bo > .003 && s > 2 && s < 3.7 ? 'block' : 'none'; if (bloom.style.display !== bd) bloom.style.display = bd;
  if (open) panels.forEach(p => { const c = scenes.find(c => c.id === p.scene), u = s - c.a; flip(p, c.on && u >= p.a && u < p.z); });
  if (scenes[1].on) bells.forEach((e, i) => { e.style.rotate = `${(Math.sin(T * 1.7 + i * 1.3) * 4 + clamp(sv * .25, -8, 8)).toFixed(2)}deg`; });
  if (scenes[7].on) lans.forEach((e, i) => { e.style.rotate = `${(Math.sin(T * 1.2 + i * 2) * 3.4).toFixed(2)}deg`; });
  if (scenes[3].on) { const x = D.x * U, bob = Math.sin(T * 13) * .035 * U * clamp(Math.abs(sv) * .3) + Math.sin(T * 2.1) * .03 * U; mv(wall, -((x * .62) % (58.93 * U))); mv(b1, -(x % (97.6 * U))); mv(b2, -((x * 1.35) % (169 * U))); mv(carB, 0, bob); wheels.forEach(w => mv(w, 0, 0, x / (1.32 * U) * 57.3 % 360)); }
  if (scenes[6].on) { const st = s - scenes[6].a; if (st < 2.8) $('#walk').style.rotate = `${(Math.sin(sy / U * .22) * 1.3).toFixed(2)}deg`; }
  const m = mood(s); if (m.rays !== lastR) { lastR = m.rays; raysE.style.opacity = m.rays * .75; raysE.style.display = m.rays > .01 ? 'block' : 'none'; }
  FX.frame({ T, dt, m, y: sy * .55, sv: clamp(sv, -50, 50), mx, src, ptr, fount }); };
let tall = innerHeight; addEventListener('resize', () => { if (innerWidth === seen && (coarse || Math.abs(innerHeight - tall) < 2)) return; const s = scrollY / UNIT; seen = innerWidth; tall = innerHeight; FX.size(); build(); scrollTo(0, s * UNIT); sy = scrollY; });
const ready = Promise.all([document.fonts.ready, ...['#fountain', '#walk', '#pair', '.em'].flatMap(q => $$(q)).map(i => i.decode().catch(() => {}))]); body.classList.add('on'); build(); ready.then(() => { $$('[data-ar]').forEach(e => delete e.dataset.ar); build(); }); gsap.ticker.lagSmoothing(0); gsap.ticker.add(tick);

/* ---------- controls ---------- */
let auto = null; const ab = $('#auto'), stop = () => { if (auto) { auto.kill(); auto = null; } ab.setAttribute('aria-pressed', false); };
const travel = (y, d, ease) => { const o = { y: scrollY }; return gsap.to(o, { y, duration: d, ease, onUpdate: () => scrollTo(0, o.y), onComplete: stop }); };
ab.addEventListener('click', () => { if (auto) return stop(); const end = document.documentElement.scrollHeight - innerHeight; auto = travel(end, Math.max(3, (end - scrollY) / innerHeight * 2.9), 'none'); ab.setAttribute('aria-pressed', true); });
$$('.stop').forEach(a => a.addEventListener('click', e => { e.preventDefault(); stop(); auto = travel((scenes.find(s => '#' + s.id === a.getAttribute('href')).a + (a.hash === '#hasta' ? 3.7 : 2.5)) * UNIT, 2.8, 'sine.inOut'); }));
['wheel', 'touchstart', 'keydown'].forEach(v => addEventListener(v, e => { if (!e.target.closest || !e.target.closest('#ui,.stop')) stop(); }, { passive: true }));
snd.addEventListener('click', () => { au.muted = !au.muted; snd.setAttribute('aria-pressed', au.muted); });
document.addEventListener('visibilitychange', () => { if (open) document.hidden ? au.pause() : au.play().catch(() => {}); });
}
