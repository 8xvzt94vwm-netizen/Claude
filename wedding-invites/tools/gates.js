#!/usr/bin/env node
// Draws the three carved gateways guests pass through (code-drawn, lit with SVG lighting):  node gates.js OUT_DIR
const { chromium } = require('playwright'), out = process.argv[2] || '.';
const W = 1080, H = 2340, cx = 540;
// a cusped (multifoil) arch opening: half-width w, top y0, springing y1
const arch = (w, y0, y1, n = 4) => { // from left springing up to the apex, then mirrored
  const P = [[cx - w, y1]]; for (let i = 1; i <= n; i++) { const a = Math.PI / 2 * i / n; P.push([cx - w * Math.cos(a) ** 1.0, y1 - (y1 - y0) * Math.sin(a) ** 1.25]); }
  let d = `M${P[0]}`; const seg = (p, q) => { const L = Math.hypot(q[0] - p[0], q[1] - p[1]); return `A${L * .56} ${L * .56} 0 0 1 ${q[0].toFixed(1)} ${q[1].toFixed(1)}`; };
  for (let i = 1; i < P.length; i++) d += i === n ? `Q${P[i - 1][0] + w * .16} ${y0 + (P[i - 1][1] - y0) * .12} ${P[i]}` : seg(P[i - 1], P[i]);
  const R = P.map(([x, y]) => [2 * cx - x, y]).reverse(); for (let i = 1; i < R.length; i++) d += i === 1 ? `Q${R[1][0] - w * .16} ${y0 + (R[1][1] - y0) * .12} ${R[1]}` : seg(R[i - 1], R[i]); return d; };
const hole = (w, y0, y1) => arch(w, y0, y1) + `V${H + 20}H${cx - w}Z`;
const rot = (x, y, a, s, body) => `<g transform="translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${a.toFixed(1)}) scale(${s})">${body}</g>`;
const petal = 'M0 0C-25 -13 -20 -37 0 -48C20 -37 25 -13 0 0Z', leaf = 'M0 0C-12 -10 -14 -30 0 -52C14 -30 12 -10 0 0Z';
const flower = (n, c1, c2, c3) => Array.from({ length: n }, (_, i) => `<path d="${petal}" transform="rotate(${i * 360 / n})" fill="${c1}"/>`).join('') + Array.from({ length: n }, (_, i) => `<path d="${petal}" transform="rotate(${(i + .5) * 360 / n}) scale(.66)" fill="${c2}"/>`).join('') + `<circle r="9" fill="${c3}"/>`;
const gate = c => {
  const fl = flower(8, c.f1, c.f2, c.gold), lf = `<path d="${leaf}" fill="${c.leaf}"/>`, w = 395, y0 = 300, y1 = 900;
  // vine climbing each pillar and running over the arch
  const vine = m => { let s = '', d = ''; const X = y => m * (0 + 26 * Math.sin(y / 78)); for (let y = H + 20; y > 980; y -= 13) d += `${d ? 'L' : 'M'}${(cx + m * 484 + X(y)).toFixed(1)} ${y}`; s += `<path d="${d}" fill="none" stroke="${c.leaf}" stroke-width="7"/>`;
    for (let k = 0, y = H - 10; y > 990; y -= 47, k++) { const x = cx + m * 484 + X(y); s += rot(x, y, k % 2 ? 58 : -58, .82, lf) + rot(x, y - 14, k % 2 ? -30 : 30, .55, lf); if (k % 3 === 1) s += rot(x + (k % 2 ? -14 : 14), y - 8, k * 20, .74, fl); } return s; };
  // jaali screen: eight-point stars in the spandrels
  let ja = ''; for (let r = 0; r < 17; r++) for (let q = 0; q < 17; q++) { const x = 28 + q * 64, y = 128 + r * 64; ja += `<g transform="translate(${x} ${y})"><path d="M0 -25L7 -9 L17.7 -17.7L9 -7 L25 0L9 7L17.7 17.7L7 9L0 25L-7 9L-17.7 17.7L-9 7L-25 0L-9 -7L-17.7 -17.7L-7 -9Z"/></g><circle cx="${x + 32}" cy="${y + 32}" r="8.5"/>`; }
  let beads = '', teeth = ''; for (let i = 0; i < 46; i++) beads += `<circle cx="${12 + i * 23.5}" cy="99" r="8"/>`; for (let i = 0; i < 28; i++) teeth += `<path d="M${i * 40 - 10} 34h40v22c0 26-20 36-20 36s-20-10-20-36z" fill="${i % 2 ? c.wall2 : c.f2}"/>`;
  const ring = (dw, st, sw, extra = '') => `<path d="${hole(w + dw, y0 - dw, y1)}" fill="none" stroke="${st}" stroke-width="${sw}" ${extra}/>`;
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}"><defs>
  <linearGradient id="wall" x2="0" y2="1"><stop stop-color="${c.wall}"/><stop offset=".5" stop-color="${c.wall2}"/><stop offset="1" stop-color="${c.wall3}"/></linearGradient>
  <linearGradient id="gold" x2="1" y2="1"><stop stop-color="#FCEBC0"/><stop offset=".22" stop-color="#C98E3E"/><stop offset=".45" stop-color="#F6DA9A"/><stop offset=".7" stop-color="#A86C25"/><stop offset="1" stop-color="#F3D28C"/></linearGradient>
  <filter id="carve" x="-5%" y="-5%" width="110%" height="110%" color-interpolation-filters="sRGB"><feGaussianBlur in="SourceAlpha" stdDeviation="3.2" result="b"/><feDiffuseLighting in="b" surfaceScale="7" diffuseConstant="1.12" lighting-color="#fff6ea" result="d"><feDistantLight azimuth="232" elevation="56"/></feDiffuseLighting><feSpecularLighting in="b" surfaceScale="6" specularConstant=".55" specularExponent="22" lighting-color="#fff" result="s"><feDistantLight azimuth="232" elevation="48"/></feSpecularLighting><feComposite in="SourceGraphic" in2="d" operator="arithmetic" k1="1.06" result="l"/><feComposite in="l" in2="s" operator="arithmetic" k2="1" k3=".75" result="m"/><feComposite in="m" in2="SourceAlpha" operator="in" result="o"/><feDropShadow in="o" dx="5" dy="7" stdDeviation="5" flood-color="${c.shade}" flood-opacity=".55"/></filter>
  <filter id="grain"><feTurbulence type="fractalNoise" baseFrequency=".012 .03" numOctaves="5" seed="4"/><feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 1.5 -.62"/></filter>
  <mask id="open"><rect width="${W}" height="${H}" fill="#fff"/><path d="${hole(w, y0, y1)}" fill="#000"/></mask>
  <clipPath id="span"><path clip-rule="evenodd" d="M46 126H${W - 46}V960H46Z${hole(w + 74, y0 - 74, y1)}"/></clipPath>
  <linearGradient id="inn" x2="1"><stop stop-color="${c.shade}" stop-opacity=".75"/><stop offset=".12" stop-color="${c.shade}" stop-opacity="0"/><stop offset=".88" stop-color="${c.shade}" stop-opacity="0"/><stop offset="1" stop-color="${c.shade}" stop-opacity=".45"/></linearGradient></defs>
  <g mask="url(#open)"><rect width="${W}" height="${H}" fill="url(#wall)"/><rect width="${W}" height="${H}" filter="url(#grain)" opacity=".34"/>
   <g clip-path="url(#span)"><rect y="120" width="${W}" height="860" fill="${c.shade}"/><g fill="${c.glow}" opacity=".95">${ja}</g><g filter="url(#carve)"><path fill-rule="evenodd" fill="${c.wall}" d="M0 90H${W}V1000H0Z ${''}" mask="url(#jm)"/></g></g>
   <mask id="jm"><rect width="${W}" height="${H}" fill="#fff"/><g fill="#000">${ja}</g></mask>
   <g filter="url(#carve)"><path fill="none" stroke="${c.wall}" stroke-width="26" d="M46 126H${W - 46}V966H${cx + w + 60}M46 126V966H${cx - w - 60}"/>
     <rect x="-10" y="-10" width="${W + 20}" height="44" fill="${c.wall}"/>${teeth}<g fill="url(#gold)">${beads}<rect x="-10" y="110" width="${W + 20}" height="9"/></g></g>
   <g filter="url(#carve)">${ring(58, c.wall, 34)}${ring(34, c.band, 26)}${ring(14, 'url(#gold)', 11)}${ring(78, 'url(#gold)', 6)}</g>
   <g filter="url(#carve)">${[-1, 1].map(m => `<rect x="${cx + m * 484 - 50}" y="990" width="100" height="${H}" rx="8" fill="${c.wall}"/><path d="M${cx + m * 484 - 58} 1000h116l-12 -34h-92z" fill="url(#gold)"/>`).join('')}</g>
   <g filter="url(#carve)">${vine(1)}${vine(-1)}</g><g id="studs" filter="url(#carve)"></g>
   <g filter="url(#carve)">${rot(cx, 178, 0, 1.75, flower(12, c.f1, c.f2, c.gold))}${[-1, 1].map(m => rot(cx + m * 392, 330, 0, 1.9, flower(12, c.f1, c.f2, c.gold)) + [0, 72, 144, 216, 288].map(a => rot(cx + m * 392 + 104 * Math.sin(a / 57.3), 330 - 104 * Math.cos(a / 57.3), a, 1, lf)).join('') + rot(cx + m * 150, 190, 0, .9, fl) + rot(cx + m * 455, 720, 0, 1, fl)).join('')}</g>
   <rect width="${W}" height="${H}" fill="url(#inn)"/></g>
  <path d="${hole(w + 2, y0 - 2, y1)}" fill="none" stroke="${c.shade}" stroke-opacity=".5" stroke-width="4"/>
  <path id="track" d="${hole(w + 34, y0 - 34, y1)}" fill="none"/></svg>
  <script>{const t=document.getElementById('track'),L=t.getTotalLength(),g=document.getElementById('studs');let s='';for(let i=0;i<L;i+=41){const p=t.getPointAtLength(i);if(p.y>${H}+10)continue;s+='<g transform="translate('+p.x+' '+p.y+') scale('+(Math.round(i/41)%2?.26:.4)+')">${flower(8, c.f1, c.f2, c.gold).replace(/"/g, '\\"').replace(/\\"/g, '&quot;').replace(/&quot;/g, "\\u0022")}</g>'}g.innerHTML=s}</script>`; };
const looks = {
  gate_puja: { wall: '#FFE9CF', wall2: '#F9D2A4', wall3: '#EFB67C', band: '#C8543A', f1: '#F08A2C', f2: '#FFC04D', leaf: '#6F8A3F', gold: '#FFE9A8', shade: '#7A3218', glow: '#FFDF9A' },
  gate_grah: { wall: '#FFF6F1', wall2: '#F9DDD8', wall3: '#EDB9B8', band: '#8E2F4A', f1: '#E07A93', f2: '#FFD9DD', leaf: '#6E8F6A', gold: '#FFE6A6', shade: '#6E2A3E', glow: '#FFE7D2' },
  gate_hasta: { wall: '#8A2C4D', wall2: '#641C40', wall3: '#3A1033', band: '#2A0B2B', f1: '#E9B65A', f2: '#FFE7AE', leaf: '#C98E3E', gold: '#FFF1C4', shade: '#16041C', glow: '#FFC46B' },
};
(async () => { const b = await chromium.launch(), only = process.argv[3]; await Promise.all(Object.entries(looks).filter(([n]) => !only || n === only).map(async ([n, c]) => { const p = await b.newPage({ viewport: { width: W, height: H } }); p.on('pageerror', e => console.log(n, e.message)); await p.setContent(`<style>*{margin:0}body{background:transparent}svg{display:block}</style>` + gate(c)); await p.screenshot({ path: `${out}/${n}.png`, omitBackground: true }); })); await b.close(); })();
