#!/usr/bin/env node
// Films the sunrise invite (the palace one is a scrolling page, not a film) as a 1080 x 1920 MP4 for WhatsApp and Instagram:  node film.js 
// The page steps its own clock, so every frame is exact. Each worker films one stretch.
const { chromium } = require('playwright'), { spawn, spawnSync } = require('child_process'), path = require('path'), fs = require('fs'), os = require('os');
const Q = process.argv[2] === 'shiv', V = Q || process.argv[2] === 'vrindavan', page = V ? 'index' : process.argv[2] || 'divine', FPS = 30, N = 4, dir = path.join(__dirname, Q ? 'shiv' : V ? 'vrindavan' : 'riya-udit'), out = path.join(__dirname, Q ? 'riya-udit-shiv-parvati.mp4' : V ? 'riya-udit-vrindavan.mp4' : page === 'index' ? 'riya-udit-palace.mp4' : 'riya-udit-divine.mp4');
(async () => {
  const b = await chromium.launch({ args: ['--allow-file-access-from-files', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }), tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'film-')); let total, done = 0;
  const open = async () => { const p = await b.newPage({ viewport: { width: 540, height: 960 }, deviceScaleFactor: 2 }); p.on('pageerror', e => console.error('PAGE ERROR', e.message)); await p.goto('file://' + dir + `/${page}.html#render`); await p.waitForFunction('window.READY'); await p.evaluate('READY'); return p; };
  const pages = await Promise.all(Array.from({ length: N }, open)), dur = await pages[0].evaluate('DURATION'); total = Math.round(dur * FPS);
  await Promise.all(pages.map(async (p, k) => {
    const a = Math.floor(total * k / N), z = Math.floor(total * (k + 1) / N), ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', FPS, '-i', '-', '-vf', 'scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p', '-c:v', 'libx264', '-preset', 'fast', '-crf', '19', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', path.join(tmp, k + '.mp4')], { stdio: ['pipe', 'inherit', 'inherit'] });
    if (!V) await p.evaluate(async ([n, f]) => { for (let i = 0; i < n; i++) { seek(i / f); if (i % 60 === 0) await new Promise(r => setTimeout(r)); } }, [a, FPS]);
    for (let i = a; i < z; i++) { await p.evaluate(t => seek(t), i / FPS); if (!ff.stdin.write(await p.screenshot({ type: 'jpeg', quality: 94 }))) await new Promise(r => ff.stdin.once('drain', r)); if (++done % 300 === 0) console.log(done + '/' + total); }
    ff.stdin.end(); await new Promise(r => ff.on('close', r));
  }));
  await b.close(); fs.writeFileSync(path.join(tmp, 'l.txt'), Array.from({ length: N }, (_, k) => `file '${k}.mp4'`).join('\n'));
  // the Shiv Parvati film is delivered silent: the family adds its own song
  const sound = Q ? [[], ['-an']] : [['-i', path.join(dir, V && fs.existsSync(path.join(dir, 'song.m4a')) ? 'song.m4a' : page === 'index' ? 'music.mp3' : 'divine.mp3')], ['-map', '1:a', '-af', `afade=t=out:st=${dur - 3}:d=3`, '-c:a', 'aac', '-b:a', '160k']];
  const r = spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'concat', '-i', path.join(tmp, 'l.txt'), ...sound[0], '-map', '0:v', '-c:v', 'copy', ...sound[1], '-t', String(dur), '-movflags', '+faststart', out], { stdio: 'inherit' });
  fs.rmSync(tmp, { recursive: true }); console.log(r.status ? 'FAILED' : 'Wrote ' + out);
})();
