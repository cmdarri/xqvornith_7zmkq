import {chromium} from 'playwright-core';
import fs from 'fs';
const [,, html, spec] = process.argv;   // spec: JSON list of {tag,t,tune,cam}
const b = await chromium.launch({executablePath:'/usr/bin/google-chrome', args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const p = await b.newPage({viewport:{width:540,height:1000}});
await p.goto('file://'+html);
await p.waitForFunction('window.__ready||window.__err', null, {timeout: 240000});
const base = await p.evaluate(()=>JSON.stringify(window.__tune));
fs.mkdirSync('shots',{recursive:true});
for (const s of JSON.parse(spec)) {
  await p.evaluate(([b,t,c])=>{ window.__tune=Object.assign(window.__tune,JSON.parse(b),t||{}); window.__co=c||null; }, [base, s.tune, s.cam]);
  await p.evaluate(t=>window.__dbg.at(t), s.t);
  const d = await p.evaluate(()=>document.getElementById('cv').toDataURL('image/jpeg',0.85));
  fs.writeFileSync(`shots/${s.tag}.jpg`, Buffer.from(d.split(',')[1],'base64'));
}
await b.close();
