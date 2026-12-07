// Download the original files from a public iCloud Photos share link with headless Chromium.
//   node fetch_icloud.js "https://share.icloud.com/photos/XXXX" OUTDIR
// Prints the saved path. iCloud gives a .zip when the share holds several items (extract it with
//   python3 -I -m zipfile -e FILE.zip OUTDIR/ ).
// The share page keeps its Download button inside an iframe; clicking it opens a dialog with a second
// "Download" button that starts the real download.
const { chromium } = require('playwright');

(async () => {
  const [url, out] = process.argv.slice(2);
  if (!url || !out) { console.error('usage: node fetch_icloud.js URL OUTDIR'); process.exit(2); }
  require('fs').mkdirSync(out, { recursive: true });
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 }, acceptDownloads: true });
  const page = await ctx.newPage();
  await page.goto(url, { waitUntil: 'load', timeout: 90000 });

  const findFrame = async () => {
    for (const f of page.frames()) {
      if (await f.getByRole('button', { name: /^Download/ }).count().catch(() => 0)) return f;
    }
    return null;
  };
  let frame = null;
  for (let i = 0; i < 90 && !frame; i++) { frame = await findFrame(); if (!frame) await page.waitForTimeout(1000); }
  if (!frame) { console.error('No Download button found: is the link public and not expired?'); await page.screenshot({ path: out + '/icloud_page.png' }); process.exit(1); }
  await page.waitForTimeout(2000);

  const dlP = page.waitForEvent('download', { timeout: 900000 });
  await frame.getByRole('button', { name: /^Download/ }).first().click();
  // a confirmation dialog may offer a second Download button
  for (let i = 0; i < 20; i++) {
    const n = await frame.getByRole('button', { name: /^Download/ }).count().catch(() => 0);
    if (n > 1) { await frame.getByRole('button', { name: /^Download/ }).last().click(); break; }
    await page.waitForTimeout(500);
  }
  const dl = await dlP;
  const dest = out + '/' + dl.suggestedFilename();
  await dl.saveAs(dest);
  console.log(dest);
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
