const { chromium } = require('playwright');
(async () => {
  const [url, out] = process.argv.slice(2);
  const b = await chromium.launch(); const ctx = await b.newContext({viewport:{width:1280,height:900}, acceptDownloads:true});
  const p = await ctx.newPage();
  p.on('requestfailed', r => { const u=r.url(); if (!/apple\.com\/wss|cdn-apple|feedbackws/.test(u)) console.log('FAIL', u.slice(0,110), r.failure()?.errorText); });
  await p.goto(url, {waitUntil:'load', timeout:90000});
  let frame=null;
  for (let i=0;i<60&&!frame;i++){ for (const f of p.frames()) if (await f.getByRole('button',{name:/^Download/}).count().catch(()=>0)) {frame=f;break;} if(!frame) await p.waitForTimeout(1000); }
  await p.waitForTimeout(5000);
  await p.screenshot({path: out + '/page.png'});
  const dlP = p.waitForEvent('download', {timeout: 900000});
  await frame.getByRole('button',{name:/^Download/}).first().click();
  const dl = await dlP; const dest = out + '/' + dl.suggestedFilename(); await dl.saveAs(dest); console.log('SAVED', dest);
  await b.close();
})().catch(e=>{console.error(String(e).slice(0,300)); process.exit(1);});
