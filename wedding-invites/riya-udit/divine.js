{
const FILM = location.hash === '#render', $ = s => document.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const calm = !FILM && matchMedia('(prefers-reduced-motion: reduce)').matches;
if (FILM) document.body.classList.add('film');
$$('.w').forEach(e => { e.innerHTML = e.textContent.trim().split(/\s+/).map(w => `<i>${w.replace(/&/g, '&amp;')}</i>`).join(' '); });
const tl = gsap.timeline({ paused: true, defaults: { ease: 'power2.out' } }), amt = { v: .3, wind: 0 }, marks = [0];
const write = (e, at, d = 1.5) => tl.fromTo(e, { '--m': '100%' }, { '--m': '0%', duration: d, ease: 'sine.inOut' }, at);
const rise = (e, at) => { const q = $$('i', e); tl.fromTo(q, { y: '1em', opacity: 0, rotation: 4 }, { y: 0, opacity: 1, rotation: 0, duration: .8, stagger: { amount: Math.min(1.7, q.length * .06) }, ease: 'power3.out' }, at); };
const page = (id, t, end, step = .55) => { // everything on a page enters in reading order, then lifts away
  tl.set(id, { autoAlpha: 1 }, t); let k = t + .2;
  $$(`${id}>*`).forEach(e => { if (e.matches('.ink')) write(e, k); else if (e.matches('.w') && !(id === '#s4' && e.matches('.body'))) rise(e, k); else if (e.matches('dl')) { $$(':scope>div', e).forEach((d, i) => tl.fromTo(d, { y: '1.4rem', opacity: 0 }, { y: 0, opacity: 1, duration: .8 }, k + i * .32)); } else if (e.matches('.em')) tl.fromTo(e, { y: '9rem', scale: .7, opacity: 0 }, { y: 0, scale: 1, opacity: 1, duration: 1.5, ease: 'back.out(1.25)' }, t + .1); k += step; });
  if (end) tl.to(id, { y: '-3rem', opacity: 0, duration: .6, ease: 'power2.in' }, end - .6).set(id, { visibility: 'hidden' }, end); };

/* 0 - 8  the drapes, the sunrise, then through them into the light */
const z = v => calm ? 1 : v; // no camera moves for guests who ask for less motion
tl.fromTo('#hills', { scale: 1.02 }, { scale: z(1.42), duration: 7.6, ease: 'power2.in' }, 0).fromTo('#frame', { scale: 1 }, { scale: z(1.42), duration: 2.8, ease: 'power2.inOut' }, .5).to('#frame', { scale: z(3.6), duration: 3.4, ease: 'power2.in' }, 4.7).to('#frame', { opacity: 0, duration: 1.1, ease: 'power1.in' }, 6.8)
  .fromTo('#altar', { scale: 1, y: 0, opacity: 1 }, { scale: z(2.3), y: calm ? 0 : '15rem', duration: 3.4, ease: 'power2.in' }, 4.7).to('#altar', { opacity: 0, duration: .8 }, 6.6).fromTo('#rays', { rotation: 0, opacity: .5 }, { rotation: calm ? 0 : 22, opacity: 1, duration: 8, ease: 'none' }, 0)
  .to(amt, { v: 1, duration: 3 }, 1);
page('#s0', 1.7, 6.6, .7);
tl.fromTo('#bloom', { opacity: 0 }, { opacity: 1, duration: 1.3, ease: 'power2.in' }, 6.8).set('#paper,#trim', { visibility: 'visible' }, 8.1).set('#scene', { visibility: 'hidden' }, 8.1).to('#bloom', { opacity: 0, duration: 1.5 }, 8.2)
  .fromTo('.garland', { yPercent: -110 }, { yPercent: 0, duration: 1.7, ease: 'power3.out' }, 8.3).fromTo('.bell', { yPercent: -115 }, { yPercent: 0, duration: 1.9, stagger: .15, ease: 'power3.out' }, 8.6).fromTo('.cor', { opacity: 0, scaleX: i => i ? -.4 : .4, scaleY: .4 }, { opacity: 1, scaleX: i => i ? -1 : 1, scaleY: 1, duration: 1.6 }, 8.6);
/* 8 - 17  monogram and invocation */
marks.push(8.4); tl.fromTo('#ring', { scale: .5, opacity: 0, rotation: -30 }, { scale: 1, opacity: 1, rotation: 0, duration: 1.8, ease: 'back.out(1.3)' }, 8.6); $$('.mono span').forEach((e, i) => write(e, 9.5 + i * .6, 1.2)); page('#s1', 8.5, 17, .75);
/* 17 - 25  puja, 25 - 38  grahshantak: the words, then the details in their place */
marks.push(17.05); tl.to('.cor', { opacity: 0, duration: .6 }, 16.6); page('#s2', 17, 25.2, .45);
marks.push(25.25); page('#s3', 25.2, 38); rise($('.swap .body'), 26.6); tl.to('.swap .body', { opacity: 0, y: '-1.4rem', duration: .5, ease: 'power2.in' }, 31.6);
$$('.swap dl>div').forEach((d, i) => tl.fromTo(d, { y: '1.4rem', opacity: 0 }, { y: 0, opacity: 1, duration: .8 }, 32.1 + i * .32));
/* 38 - 58  the mandap fills the page, steps back for the families' words, then the details */
marks.push(38.05); tl.to('#palace', { opacity: .5, duration: 2 }, 37.8).fromTo('#palace', { y: '3rem' }, { y: 0, duration: 10.3, ease: 'none' }, 37.8)
  .fromTo('#mandap', { autoAlpha: 0, y: '10rem', scale: .7, transformOrigin: '50% 100%' }, { autoAlpha: 1, y: '-1.5rem', scale: 1, duration: 2, ease: 'back.out(1.1)' }, 38.2).to('#mandap', { scale: .56, y: '1rem', duration: 1.4, ease: 'power2.inOut' }, 41.4)
  .to('#mandap', { autoAlpha: 0, y: '6rem', duration: .8, ease: 'power2.in' }, 48.2).to('#palace', { opacity: 0, duration: .8 }, 48.2).to('.cor', { opacity: 1, duration: 1 }, 49);
page('#s4', 38.4, 49, .8); rise($('#s4 .body'), 42.2);
marks.push(49.05); page('#s5', 49, 58);
/* 58 - 69  back out to the sunrise */
marks.push(58.25); tl.to('#bloom', { opacity: 1, duration: .8, ease: 'power2.in' }, 57.4).set('#scene', { visibility: 'visible' }, 58.2).set('#paper,#trim', { visibility: 'hidden' }, 58.2).set('#frame,#altar', { opacity: 1 }, 58.2).to('#bloom', { opacity: 0, duration: 1.6 }, 58.3)
  .fromTo('#frame', { scale: z(3) }, { scale: z(1.5), duration: 3, ease: 'power3.out', immediateRender: false }, 58.2).fromTo('#altar', { scale: 1, y: '18rem' }, { scale: 1, y: '10.5rem', duration: 3, ease: 'power3.out', immediateRender: false }, 58.2).fromTo('#hills', { scale: z(1.3) }, { scale: 1.03, duration: 5, immediateRender: false }, 58.2)
  .to('#veil', { opacity: 1, duration: 1.8 }, 59);
page('#s6', 59.3, 0, .9); tl.to({}, { duration: .1 }, 68.9);

/* ---------- petals ---------- */
const pc = $('#petals'), px = pc.getContext('2d'); let W, H, seed = 11; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
const size = () => { const q = FILM ? 2 : Math.min(2, devicePixelRatio || 1); W = pc.clientWidth; H = pc.clientHeight; pc.width = W * q; pc.height = H * q; }; size(); addEventListener('resize', size);
const tint = [['#F6C3C9', '#D98592'], ['#FBE4DC', '#EDBFAE'], ['#F0A3B0', '#C96A7F'], ['#FFF3EA', '#EFCDB6']].map(([a, b]) => { const s = document.createElement('canvas'); s.width = s.height = 64; const x = s.getContext('2d'), g = x.createLinearGradient(12, 6, 48, 60); g.addColorStop(0, '#fff'); g.addColorStop(.3, a); g.addColorStop(1, b); x.fillStyle = g; x.beginPath(); x.moveTo(32, 60); x.bezierCurveTo(4, 44, 6, 10, 26, 6); x.quadraticCurveTo(32, 12, 38, 6); x.bezierCurveTo(58, 10, 60, 44, 32, 60); x.fill(); return s; });
const P = Array.from({ length: 30 }, () => ({ x: rnd(), y: rnd(), v: .035 + rnd() * .05, s: 7 + rnd() * 13, a: rnd() * 7, w: .4 + rnd(), t: Math.floor(rnd() * 4) }));
const bells = $$('.bell'), ems = $$('.em,#mandap'), bars = marks.map(() => $('#bars').appendChild(document.createElement('i')));
const frame = (T, t) => {
  if (!FILM) bars.forEach((b, i) => { const a = marks[i], e = marks[i + 1] ?? tl.duration(); b.style.setProperty('--p', Math.max(0, Math.min(1, (t - a) / (e - a))).toFixed(3)); });
  if (calm) return;
  const q = pc.width / W; px.setTransform(q, 0, 0, q, 0, 0); px.clearRect(0, 0, W, H); const read = t > 9 && t < 58 ? 1 : 0;
  P.forEach((p, i) => { if (i / P.length > amt.v) return; const x = (p.x + .06 * Math.sin(T * p.w + p.a) + .014 * T) % 1.1, y = (p.y + p.v * T) % 1.1 - .05, side = Math.min(1, Math.abs(x - .53) * 2.1) ** 1.6; px.save(); px.globalAlpha = .92 * (1 - read * (1 - side)); px.translate(x * W - 14, y * H); px.rotate(T * p.w + p.a); const s = p.s * W / 400; px.scale(1, .3 + .7 * Math.abs(Math.cos(T * p.w * 1.6 + p.a))); px.drawImage(tint[p.t], -s, -s, s * 2, s * 2); px.restore(); });
  bells.forEach((e, i) => gsap.set(e, { rotation: Math.sin(T * 1.7 + i * 1.4) * 4 })); gsap.set('.garland', { rotation: Math.sin(T * .9) * .5 });
  $('#frame').style.translate = `${(Math.sin(T * .8) * .12).toFixed(3)}rem 0`;
  ems.forEach((e, i) => { e.style.filter = `brightness(${(1 + .03 * Math.sin(T * 9 + i) * Math.sin(T * 5.3)).toFixed(3)})`; }); $('#altar').style.filter = `brightness(${(1 + .03 * Math.sin(T * 8) * Math.sin(T * 5.1)).toFixed(3)})`;
};
if (FILM) { window.DURATION = 70; window.READY = Promise.all([document.fonts.ready, ...$$('img').map(i => i.decode().catch(() => {}))]).then(() => { size(); window.seek = v => { tl.time(v); frame(v, v); }; seek(0); return true; }); }
else {
  const au = $('#music'), snd = $('#snd'); let T = 0, on = false; tl.time(0);
  gsap.ticker.add((_, dt) => { T += Math.min(dt, 60) / 1000; frame(T, tl.time()); });
  const jump = d => { const t = tl.time(); let i = marks.length - 1; while (i > 0 && t < marks[i] - .01) i--; if (d < 0 && t - marks[i] > 2.5) d = 0; i = Math.max(0, Math.min(marks.length - 1, i + d)); document.body.classList.remove('done'); tl.play(marks[i] + (i ? .02 : 0)); };
  const begin = () => { on = true; document.body.classList.add('on'); document.body.classList.remove('done'); tl.play(0); au.currentTime = 0; au.play().catch(() => {}); };
  $('#begin').addEventListener('click', begin); $('#again').addEventListener('click', begin); $('#next').addEventListener('click', () => jump(1)); $('#prev').addEventListener('click', () => jump(-1));
  addEventListener('keydown', e => { if (!on) return; if (e.key === 'ArrowRight') jump(1); if (e.key === 'ArrowLeft') jump(-1); });
  tl.eventCallback('onComplete', () => document.body.classList.add('done'));
  snd.addEventListener('click', () => { au.muted = !au.muted; snd.setAttribute('aria-pressed', au.muted); snd.textContent = au.muted ? 'Music on' : 'Music off'; });
  document.addEventListener('visibilitychange', () => { if (!on) return; if (document.hidden) { tl.pause(); au.pause(); } else { tl.play(); au.play().catch(() => {}); } });
}
}
