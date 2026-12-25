import gzip,base64,json,subprocess,glob,os,sys
W='/home/claude/fraz-world-assets/02_MODELS/'
def g(pat): return glob.glob(pat)[0]
A={
 'narrator':'/home/claude/fraz-narrator-studio/models/narrator_old_man_M008.glb',
 # the five AI models standing in the street (all from fraz-world-assets/02_MODELS/people)
 'npc1':g(W+'people/M033_*'),   # Hunyuan AI        - man 38, fair skin, stubble, blue-grey coat
 'npc2':g(W+'people/M043_*'),   # Nova Micro 1.0    - Tunde, mustard sweater
 'npc3':g(W+'people/M035_*'),   # Chatbox AI        - Mateo, denim jacket
 'npc4':g(W+'people/M032_*'),   # Teamily AI        - man 24, beanie, green bomber
 'npc5':g(W+'people/M046_*'),   # Claude Haiku 5.5  - the female model: woman 45, terracotta coat
 'road':g(W+'environment/M131_*'),'terrace':g(W+'buildings/M115_*'),'shop':g(W+'buildings/M107_*'),
 'apt':g(W+'buildings/M102_*'),'house':g(W+'buildings/M121_*'),'cottage':g(W+'buildings/M108_*'),'petrol':g(W+'buildings/M114_*'),
 'lamp':g(W+'props/M053_*'),'lamp2':g(W+'props/M070_*'),
 'oak':g(W+'environment/M133_*'),'oak_lod':g(W+'environment/M134_*'),     # real oaks from the repo
 'stall':g(W+'props/M056_*'),
 'car':g(W+'ships_vehicles/M079_*'),'car2':g(W+'ships_vehicles/M088_*'),'van':g(W+'ships_vehicles/M097_*'),
 'pickup':g(W+'ships_vehicles/M082_*'),'bus':g(W+'ships_vehicles/M080_*'),
 'mic':'mic/M151_props_handheld_reporter_microphone_foam_windscreen_cmdarri_flag.glb',   # the real 3D mic
 'voice':'voice.mp3',
}
subprocess.check_call(['npx','esbuild','src/main.js','--bundle','--minify','--format=esm','--outfile=dist/main.js','--log-level=warning'])
js=open('dist/main.js',encoding='utf-8').read().replace('</script','<\\/script')
parts=[]
for k,f in A.items():
    b=base64.b64encode(gzip.compress(open(f,'rb').read(),6)).decode()
    parts.append(f'<script type=text/plain id=a_{k}>{b}</script>')
lip=open('lip.json').read()
html=f'''<!DOCTYPE html><html lang=en><head><meta charset="utf-8"><title>AI Street Interview - religion - 9:16</title><meta name="viewport" content="width=device-width,initial-scale=1">
<style>html,body{{margin:0;background:#000;color:#cfe;font-family:Georgia,serif}}
#stage{{position:relative;display:flex;justify-content:center}}canvas#cv{{height:calc(100vh - 60px);height:calc(100dvh - 60px);max-width:100vw;object-fit:contain;aspect-ratio:9/16;background:#000;cursor:pointer}}
#bar{{display:flex;gap:8px;align-items:center;justify-content:center;height:56px;flex-wrap:nowrap;padding:0 6px}}
button{{font:14px Georgia,serif;padding:7px 14px;border-radius:7px;background:#12203a;color:#d5e5f5;border:1px solid #2c4463;cursor:pointer;white-space:nowrap;flex:none}}
#sl{{flex:0 1 30vw;width:auto;min-width:40px}}#tl{{min-width:90px;font-size:14px}}
#ld{{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);text-align:center;font-size:16px;width:280px}}
@media(max-width:560px){{button{{font-size:12px;padding:7px 8px}}#tl{{font-size:12px;min-width:0;white-space:nowrap}}}}</style></head><body>
<div id="stage"><canvas id="cv" width="1080" height="1920"></canvas><div id="ld">Loading the street…</div></div>
<div id="bar"><button id="pp">&#9654;</button><input id="sl" type="range" min="0" max="10000" value="0"><span id="tl">0:00</span><button id="rc">&#9210; Record video</button></div>
{''.join(parts)}
<script type=text/plain id=lip>{lip}</script>
<script type=module>{js}</script></body></html>'''
os.makedirs('out',exist_ok=True)
open('out/ai_street_interview_religion_9x16.html','w',encoding='utf-8').write(html)
print('html MB',round(len(html)/1048576,1))
