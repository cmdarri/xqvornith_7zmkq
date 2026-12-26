import {chromium} from 'playwright-core'; import fs from 'fs'; import {execSync} from 'child_process';
const [,, times, tune, tag='l'] = process.argv;
const files = execSync("ls /home/claude/fraz-world-assets/02_MODELS/*/M033_* /home/claude/fraz-world-assets/02_MODELS/*/M043_* /home/claude/fraz-world-assets/02_MODELS/*/M035_* /home/claude/fraz-world-assets/02_MODELS/*/M032_* /home/claude/fraz-world-assets/02_MODELS/*/M046_* /home/claude/fraz-world-assets/02_MODELS/*/M131_* /home/claude/fraz-world-assets/02_MODELS/*/M115_* /home/claude/fraz-world-assets/02_MODELS/*/M107_* /home/claude/fraz-world-assets/02_MODELS/*/M102_* /home/claude/fraz-world-assets/02_MODELS/*/M121_* /home/claude/fraz-world-assets/02_MODELS/*/M108_* /home/claude/fraz-world-assets/02_MODELS/*/M114_* /home/claude/fraz-world-assets/02_MODELS/*/M053_* /home/claude/fraz-world-assets/02_MODELS/*/M070_* /home/claude/fraz-world-assets/02_MODELS/*/M133_* /home/claude/fraz-world-assets/02_MODELS/*/M134_* /home/claude/fraz-world-assets/02_MODELS/*/M056_* /home/claude/fraz-narrator-studio/models/narrator_old_man_M008.glb /home/claude/work/street/mic/M151_*.glb").toString().trim().split('\n');
const b = await chromium.launch({executablePath:'/usr/bin/google-chrome', args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const p = await b.newPage({viewport:{width:540,height:1000}});
p.on('console', m => { if (m.type()==='error') console.log('console:', m.text()); });
await p.goto('file:///home/claude/work/street/out/ai_street_interview_LITE.html');
await p.setInputFiles('#file', files);
await p.waitForFunction("!document.getElementById('go').disabled", null, {timeout: 30000});
await p.click('#go');
await p.waitForFunction('window.__ready||window.__err', null, {timeout: 280000});
const err = await p.evaluate('window.__err'); if (err) { console.log('ERR', err); process.exit(1); }
if (tune && tune !== '-') await p.evaluate(t => Object.assign(window.__tune, JSON.parse(t)), tune);
fs.mkdirSync('shots', {recursive:true});
for (const t of times.split(',')) {
  await p.evaluate(t => window.__dbg.at(+t), t);
  const d = await p.evaluate(() => document.getElementById('cv').toDataURL('image/jpeg', 0.85));
  fs.writeFileSync(`shots/${tag}_${t}.jpg`, Buffer.from(d.split(',')[1], 'base64'));
}
await b.close();
