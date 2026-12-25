import {chromium} from 'playwright-core';
import fs from 'fs';
const [,, html, times, tune, tag='s'] = process.argv;
const b = await chromium.launch({executablePath:'/usr/bin/google-chrome', args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-gpu-sandbox']});
const p = await b.newPage({viewport:{width:540,height:1000}});
p.on('console', m => { if (m.type()==='error') console.log('console:', m.text()); });
await p.goto('file://'+html);
await p.waitForFunction('window.__ready||window.__err', null, {timeout: 240000});
const err = await p.evaluate('window.__err'); if (err) { console.log('ERR', err); process.exit(1); }
if (tune && tune !== '-') await p.evaluate(t => Object.assign(window.__tune, JSON.parse(t)), tune);
fs.mkdirSync('shots', {recursive:true});
for (const t of times.split(',')) {
  await p.evaluate(t => window.__dbg.at(+t), t);
  const d = await p.evaluate(() => document.getElementById('cv').toDataURL('image/jpeg', 0.85));
  fs.writeFileSync(`shots/${tag}_${t}.jpg`, Buffer.from(d.split(',')[1], 'base64'));
}
await b.close();
