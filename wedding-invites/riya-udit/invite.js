{
const FILM = location.hash === '#render', $ = s => document.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const calm = !FILM && matchMedia('(prefers-reduced-motion: reduce)').matches;
const FRAMES = 22, WEDDING = Date.UTC(2027, 1, 27, 13, 30); // 7:00 PM in India
document.body.classList.add('shut'); if (FILM) document.body.classList.add('film');

/* ---------- text: script is written on, the rest rises word by word ---------- */
$$('.w').forEach(e => { e.innerHTML = e.textContent.trim().split(/\s+/).map(w => `<i>${w.replace(/&/g, '&amp;')}</i>`).join(' '); });
const write = (e, d = 1.6, delay = 0) => calm ? gsap.set(e, { '--m': '0%' }) : gsap.fromTo(e, { '--m': '100%' }, { '--m': '0%', duration: d, delay, ease: 'sine.inOut' });
const rise = (e, delay = 0) => calm ? gsap.set($$('i', e), { opacity: 1 }) : gsap.fromTo($$('i', e), { y: '1.1em', opacity: 0, rotation: 4 }, { y: 0, opacity: 1, rotation: 0, duration: .9, delay, stagger: { amount: Math.min(1.6, $$('i', e).length * .06) }, ease: 'power3.out' });

/* ---------- paper cards: a Mughal arch cut to each card's own height ---------- */
const arch = (w, h, k, r) => { // k = inset, r = arch height
  const W = w - k * 2, a = Math.min(r, W * .3), cx = w / 2, q = W / 2, c = 13;
  return `M${k} ${a + k}C${k} ${a * .55 + k} ${k + q * .2} ${a * .62 + k} ${k + q * .3} ${a * .5 + k}C${k + q * .36} ${a * .3 + k} ${k + q * .56} ${a * .42 + k} ${k + q * .68} ${a * .26 + k}C${k + q * .8} ${a * .14 + k} ${cx - q * .08} ${a * .16 + k} ${cx} ${k}C${cx + q * .08} ${a * .16 + k} ${w - k - q * .8} ${a * .14 + k} ${w - k - q * .68} ${a * .26 + k}C${w - k - q * .56} ${a * .42 + k} ${w - k - q * .36} ${a * .3 + k} ${w - k - q * .3} ${a * .5 + k}C${w - k - q * .2} ${a * .62 + k} ${w - k} ${a * .55 + k} ${w - k} ${a + k}V${h - k - c * 2}Q${w - k - c * 1.6} ${h - k - c * 1.6} ${w - k - c * 2} ${h - k}H${k + c * 2}Q${k + c * 1.6} ${h - k - c * 1.6} ${k} ${h - k - c * 2}Z`; };
const papers = () => $$('.paper').forEach((p, i) => { const w = p.clientWidth, h = p.clientHeight, r = w * .3; p.innerHTML = `<svg viewBox="0 0 ${w} ${h}"><defs><linearGradient id="pg${i}" x2=".4" y2="1"><stop stop-color="#FFFCF7"/><stop offset="1" stop-color="#FBEFE4"/></linearGradient><linearGradient id="gg${i}" x2="1" y2="1"><stop stop-color="#E9C79D"/><stop offset=".35" stop-color="#B9854A"/><stop offset=".55" stop-color="#F3DDB8"/><stop offset="1" stop-color="#C08D55"/></linearGradient></defs><path d="${arch(w, h, 0, r)}" fill="url(#pg${i})"/><path class="ln" pathLength="1" d="${arch(w, h, 7, r)}" fill="none" stroke="url(#gg${i})" stroke-width="2.4"/><path class="ln" pathLength="1" d="${arch(w, h, 12, r)}" fill="none" stroke="url(#gg${i})" stroke-width="1"/></svg>`; });
papers(); addEventListener('resize', papers); document.fonts.ready.then(papers);

/* ---------- silk curtain: 22 rendered frames ---------- */
const silk = $('#silk'), sc = silk.getContext('2d'), fr = Array.from({ length: FRAMES }, (_, i) => { const m = new Image(); m.src = `img/curtain/${String(i).padStart(2, '0')}.webp`; m.onload = () => { if (!i) drape(); }; return m; });
const S = { silk: 0, scroll: 0 };
const drape = () => { silk.width = 720; silk.height = 1560; const f = S.silk * (FRAMES - 1), a = Math.floor(f), m = fr[a]; if (m.complete && m.naturalWidth) sc.drawImage(m, 0, 0, 720, 1560); };

/* ---------- foil heart ---------- */
const foil = $('#foil'), fc = foil.getContext('2d', { willReadFrequently: true }); let scratched = false;
const heart = (c, w, h) => { c.beginPath(); c.moveTo(w / 2, h * .97); c.bezierCurveTo(w * .1, h * .68, 0, h * .46, 0, h * .29); c.bezierCurveTo(0, h * .1, w * .13, 0, w * .27, 0); c.bezierCurveTo(w * .38, 0, w * .47, h * .07, w / 2, h * .17); c.bezierCurveTo(w * .53, h * .07, w * .62, 0, w * .73, 0); c.bezierCurveTo(w * .87, 0, w, h * .1, w, h * .29); c.bezierCurveTo(w, h * .46, w * .9, h * .68, w / 2, h * .97); c.closePath(); };
const layFoil = () => {
  const w = foil.width = 680, h = foil.height = 640, g = fc.createLinearGradient(0, 0, w, h); [[0, '#E9C48F'], [.22, '#C48D4C'], [.42, '#F6DFB4'], [.6, '#C99556'], [.8, '#EFCF9C'], [1, '#B57E40']].forEach(([o, c]) => g.addColorStop(o, c));
  heart(fc, w, h); fc.save(); fc.clip(); fc.fillStyle = g; fc.fillRect(0, 0, w, h); let s = 9; const r = () => (s = s * 16807 % 2147483647) / 2147483647;
  for (let i = 0; i < 5200; i++) { fc.fillStyle = r() > .5 ? 'rgba(255,248,226,.30)' : 'rgba(120,74,28,.16)'; fc.fillRect(r() * w, r() * h, 1 + r() * 3, 1 + r() * 3); } fc.restore(); };
layFoil();
const rub = (x, y, r = 58) => { fc.globalCompositeOperation = 'destination-out'; const g = fc.createRadialGradient(x, y, r * .5, x, y, r); g.addColorStop(0, '#000'); g.addColorStop(1, 'transparent'); fc.fillStyle = g; fc.beginPath(); fc.arc(x, y, r, 0, 7); fc.fill(); fc.globalCompositeOperation = 'source-over'; };
const done = () => { if (scratched) return; scratched = true; $('#reveal').disabled = true; gsap.to(foil, { opacity: 0, duration: .8 }); const b = $('#heart').getBoundingClientRect(), a = $('#app').getBoundingClientRect(); burst(b.left - a.left + b.width / 2, b.top + b.height * .45); gsap.fromTo('#under>*', { scale: .7, opacity: .4 }, { scale: 1, opacity: 1, duration: .9, stagger: .08, ease: 'back.out(2)' }); };
let n = 0; const at = e => { const b = foil.getBoundingClientRect(); return [(e.clientX - b.left) / b.width * 680, (e.clientY - b.top) / b.height * 640]; }; let last = null;
foil.addEventListener('pointermove', e => { if (e.pointerType === 'mouse' && !e.buttons) { last = null; return; } const p = at(e); if (last) for (let i = 1; i <= 6; i++) rub(last[0] + (p[0] - last[0]) * i / 6, last[1] + (p[1] - last[1]) * i / 6); else rub(...p); last = p; if (++n % 12 === 0) { const d = fc.getImageData(0, 0, 680, 640).data; let c = 0, t = 0; for (let y = 60; y < 500; y += 16) for (let x = 60; x < 620; x += 16) { t++; if (d[(y * 680 + x) * 4 + 3] < 60) c++; } if (c / t > .55) done(); } });
addEventListener('pointerup', () => { last = null; });
const autoScratch = () => { const o = { u: 0 }; let pu = 0; gsap.to(o, { u: 1, duration: 2, ease: 'none', onUpdate: () => { for (let v = pu; v <= o.u; v += .004) rub(340 + Math.sin(v * 34) * 290, 40 + v * 560, 66); pu = o.u; }, onComplete: done }); };
$('#reveal').addEventListener('click', autoScratch);

/* ---------- petals: soft, shaded, tumbling ---------- */
const pc = $('#petals'), px = pc.getContext('2d'); let PW, PH, seed = 5; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
const size = () => { const q = FILM ? 2 : Math.min(2, devicePixelRatio || 1); PW = pc.clientWidth; PH = pc.clientHeight; pc.width = PW * q; pc.height = PH * q; }; size(); addEventListener('resize', size);
const tint = ['#F6C3C9', '#FBE4DC', '#F0A3B0', '#FFF3EA'].map((c, i) => { const s = document.createElement('canvas'); s.width = s.height = 64; const x = s.getContext('2d'), g = x.createLinearGradient(12, 6, 48, 60); g.addColorStop(0, '#FFFFFF'); g.addColorStop(.3, c); g.addColorStop(1, ['#D98592', '#EDBFAE', '#C96A7F', '#EFCDB6'][i]); x.fillStyle = g; x.beginPath(); x.moveTo(32, 60); x.bezierCurveTo(4, 44, 6, 10, 26, 6); x.quadraticCurveTo(32, 12, 38, 6); x.bezierCurveTo(58, 10, 60, 44, 32, 60); x.fill(); return s; });
const P = Array.from({ length: 26 }, () => ({ x: rnd(), y: rnd(), v: .035 + rnd() * .05, s: 9 + rnd() * 15, a: rnd() * 7, w: .4 + rnd(), t: Math.floor(rnd() * 4) })), B = [];
const burst = (x, y) => { for (let i = 0; i < 46; i++) { const a = rnd() * 6.28, v = 90 + rnd() * 260; B.push({ x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 120, t0: T, s: 9 + rnd() * 14, a: rnd() * 7, w: 2 + rnd() * 4, t: Math.floor(rnd() * 4) }); } };
let T = 0; const amt = { v: 0 };
const petal = (t, x, y, s, r, f, o) => { px.save(); px.globalAlpha = o; px.translate(x, y); px.rotate(r); px.scale(1, .3 + .7 * Math.abs(f)); px.drawImage(tint[t], -s, -s, s * 2, s * 2); px.restore(); };
const petals = () => { const q = pc.width / PW; px.setTransform(q, 0, 0, q, 0, 0); px.clearRect(0, 0, PW, PH);
  P.forEach((p, i) => { if (i / P.length > amt.v) return; const y = ((p.y + p.v * T + S.scroll * -.00012 * p.s) % 1.1 + 1.1) % 1.1 - .05; const X = (p.x + .06 * Math.sin(T * p.w + p.a) + .012 * T) % 1.1, read = Math.min(1, S.scroll / PH), side = Math.min(1, Math.abs(X - .53) * 2.1) ** 1.6; petal(p.t, X * PW - 14, y * PH, p.s * PW / 420, T * p.w + p.a, Math.cos(T * p.w * 1.6 + p.a), .92 * (1 - read * (1 - side))); });
  for (let i = B.length - 1; i >= 0; i--) { const b = B[i], u = T - b.t0; if (u > 2.6) { B.splice(i, 1); continue; } const d = (1 - Math.exp(-u * 2.2)) / 2.2; petal(b.t, b.x + b.vx * d, b.y + b.vy * d + 95 * u * u, b.s, b.a + b.w * u, Math.cos(b.a + u * 5), Math.min(1, (2.6 - u) * 1.4)); } };

/* ---------- things that enter once they are on screen ---------- */
const shows = [];
const show = (sel, fn, at = .84) => $$(sel).forEach(e => shows.push({ e, fn, at }));
if (!calm) {
  show('#invoke h2,#scratch h2,#events h2,#count h2,#close h2', e => write(e)); show('main .w:not(#names .w)', e => rise(e)); show('.sub,.sign', e => write(e, 1.5, .25));
  show('.paper', e => gsap.fromTo($$('.ln', e), { strokeDasharray: '1 1', strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: 2.4, ease: 'power2.inOut' }), .8);
  show('.em', e => gsap.fromTo(e, { y: '5rem', scale: .72, opacity: 0, rotation: -3 }, { y: 0, scale: 1, opacity: 1, rotation: 0, duration: 1.5, ease: 'back.out(1.35)' }), .9);
  show('dl div', e => gsap.fromTo(e, { y: '1.6rem', opacity: 0 }, { y: 0, opacity: 1, duration: .9, ease: 'power3.out' }), .9); show('.map,#reveal', e => gsap.fromTo(e, { scale: .8, opacity: 0 }, { scale: 1, opacity: 1, duration: .8, ease: 'back.out(1.8)' }), .95);
  show('#heart', e => gsap.fromTo(e, { scale: .6, opacity: 0, rotation: -8 }, { scale: 1, opacity: 1, rotation: 0, duration: 1.4, ease: 'back.out(1.5)' }), .82);
  show('.bell,.lan', e => gsap.fromTo(e, { yPercent: -100 }, { yPercent: 0, duration: 1.8, ease: 'power3.out' }), .8); show('#clock div', e => gsap.fromTo(e, { y: '3rem', opacity: 0 }, { y: 0, opacity: 1, duration: 1, delay: $$('#clock div').indexOf(e) * .12, ease: 'back.out(1.4)' }), .9);
  show('.cor', e => gsap.fromTo(e, { scale: .3, opacity: 0, scaleX: e.classList.contains('r') ? -.3 : .3 }, { scale: 1, scaleX: e.classList.contains('r') ? -1 : 1, opacity: 1, duration: 1.8, ease: 'power3.out' }), .98);
  // hide until shown, using the same start state
  shows.forEach(s => { if (s.e.matches('.ink')) gsap.set(s.e, { '--m': '100%' }); else if (s.e.matches('.w')) gsap.set($$('i', s.e), { opacity: 0 }); else if (s.e.matches('.bell,.lan')) gsap.set(s.e, { yPercent: -100 }); else if (!s.e.matches('.paper')) gsap.set(s.e, { opacity: 0 }); });
  gsap.set('#names .ink', { '--m': '100%' }); gsap.set('#names .w i', { opacity: 0 });
}
const check = () => { const H = innerHeight; for (let i = shows.length - 1; i >= 0; i--) { const s = shows[i], b = (s.e.matches('.bell,.lan,.em') ? s.e.parentNode : s.e).getBoundingClientRect(); if (b.top < H * s.at || (innerHeight + scrollY >= document.documentElement.scrollHeight - 4)) { shows.splice(i, 1); s.fn(s.e); } } };

/* ---------- opening ---------- */
const au = $('#music'), snd = $('#snd'); let open = false;
const unseal = () => {
  if (open) return; open = true; if (!FILM) { au.volume = .8; au.play().catch(() => {}); }
  const t = gsap.timeline();
  t.to('#plaque', { scale: .93, duration: .16, ease: 'power2.in' }).to('#plaque', { scale: 1.25, opacity: 0, duration: .7, ease: 'power2.out' })
   .to('#doorL', { rotationY: -104, duration: 2.3, ease: 'power2.inOut' }, .3).to('#doorR', { rotationY: 104, duration: 2.3, ease: 'power2.inOut' }, .3)
   .to(S, { silk: 1, duration: 2.5, ease: 'sine.inOut', onUpdate: drape }, 1.7).to(silk, { opacity: 0, scale: 1.12, duration: 1, ease: 'power1.in' }, 3.7)
   .fromTo('#garden', { scale: 1.22 }, { scale: 1, duration: 4.4, ease: 'power2.out' }, 1.7).fromTo('#garland', { yPercent: -110 }, { yPercent: 0, duration: 1.9, ease: 'power3.out' }, 3.3)
   .to(amt, { v: 1, duration: 3 }, 2.6).set('#intro', { display: 'none' }, 4.75)
   .add(() => { rise($('#names .dev')); }, 3.6).add(() => { $$('#names .ink').forEach((e, i) => write(e, [1.5, .7, 1.5][i], [0, 1.0, 1.4][i])); }, 4).add(() => { rise($('#names .date')); document.body.classList.remove('shut'); document.body.classList.add('open'); }, 6.2);
  if (calm) t.progress(1);
};
$('#plaque').addEventListener('click', unseal);

/* ---------- every frame ---------- */
const bells = $$('.bell'), lans = $$('.lan'), ems = $$('.em'), ids = ['cd', 'ch', 'cm', 'cs'].map(i => $('#' + i)); let lastS = -1;
const frame = () => {
  const y = S.scroll = scrollY, H = innerHeight; if (open) check();
  if (!calm) {
    if (y < H) { gsap.set('#garden', { y: y * .22 }); gsap.set('#sun', { y: y * .4, scale: 1 + .05 * Math.sin(T * 1.3) }); gsap.set('#names', { y: y * .42, opacity: Math.max(0, 1 - y / H * 1.5) }); gsap.set('#garland', { rotation: Math.sin(T * .9) * .5 }); }
    bells.forEach((e, i) => gsap.set(e, { rotation: Math.sin(T * 1.7 + i * 1.3) * 4.2 })); lans.forEach((e, i) => gsap.set(e, { rotation: Math.sin(T * 1.2 + i * 2) * 3.2 }));
    ems.forEach((e, i) => { e.style.translate = `0 ${(Math.sin(T * 1.3 + i) * .28).toFixed(3)}rem`; e.style.filter = `brightness(${(1 + .025 * Math.sin(T * 9 + i) * Math.sin(T * 5.3)).toFixed(3)})`; });
    petals();
  }
  const left = Math.max(0, Math.floor((WEDDING - (FILM ? Date.UTC(2026, 11, 24, 4, 0) + T * 1000 : Date.now())) / 1000)); if (left !== lastS) { lastS = left; [left / 86400, left / 3600 % 24, left / 60 % 60, left % 60].forEach((v, i) => { ids[i].textContent = Math.floor(v); }); }
};

/* ---------- live, or stepped for the film ---------- */
const go = (y, d, ease = 'power1.inOut', delay = 0) => { const o = { v: 0 }; let from = scrollY; return gsap.to(o, { v: 1, duration: d, delay, ease, onStart() { from = scrollY; }, onUpdate() { scrollTo(0, from + (y - from) * o.v); } }); };
if (FILM) {
  gsap.ticker.remove(gsap.updateRoot); let base = 0; // the film steps time itself
  window.READY = Promise.all([document.fonts.ready, ...$$('img').map(i => i.decode().catch(() => {})), ...fr.map(i => i.decode().catch(() => {}))]).then(() => {
    papers(); const top = s => { const b = $(s).getBoundingClientRect(); return b.top + scrollY; }, H = innerHeight, cards = $$('.card').map(c => c.getBoundingClientRect().top + scrollY), hh = $$('.card').map(c => c.offsetHeight), R = parseFloat(getComputedStyle(document.documentElement).fontSize);
    base = gsap.globalTimeline.time(); gsap.updateRoot(base); gsap.delayedCall(1.3, unseal);
    let t = 11; const leg = (y, d, hold) => { const Y = y, at = t; gsap.delayedCall(at, () => go(Y, d, 'sine.inOut')); t += d + hold; };
    leg(top('#invoke') + 1 * R, 3, 3.2); leg(top('#scratch') - H / 2 + $('#scratch').offsetHeight / 2, 2.2, 0); gsap.delayedCall(t + .5, autoScratch); t += 4.3;
    cards.forEach((c, i) => { leg(c - 8.4 * R, 2.4, 1.6); const more = c + hh[i] - H + 1.5 * R; if (more > c - 8 * R) leg(more, 2.6, 2); });
    leg(top('#count') - 1 * R, 2.4, 1.8); leg(document.documentElement.scrollHeight - H, 2.4, 0); window.DURATION = t + 5;
    window.seek = v => { T = v; gsap.updateRoot(base + v); frame(); }; seek(0); return true; });
} else {
  gsap.ticker.add((_, dt) => { T += Math.min(dt, 60) / 1000; frame(); });
  let auto = null; const ab = $('#auto'), stop = () => { if (auto) { auto.kill(); auto = null; } ab.setAttribute('aria-pressed', false); ab.textContent = 'Auto-scroll'; };
  ab.addEventListener('click', () => { if (auto) return stop(); const end = document.documentElement.scrollHeight - innerHeight; auto = go(end, Math.max(4, (end - scrollY) / innerHeight * 7), 'none'); auto.eventCallback('onComplete', stop); ab.setAttribute('aria-pressed', true); ab.textContent = 'Stop scroll'; });
  ['wheel', 'touchstart'].forEach(v => addEventListener(v, e => { if (!e.target.closest || !e.target.closest('#ui')) stop(); }, { passive: true }));
  snd.addEventListener('click', () => { au.muted = !au.muted; snd.setAttribute('aria-pressed', au.muted); snd.textContent = au.muted ? 'Music on' : 'Music off'; });
  document.addEventListener('visibilitychange', () => { if (open) document.hidden ? au.pause() : au.play().catch(() => {}); });
}
}
