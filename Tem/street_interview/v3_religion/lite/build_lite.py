import base64,subprocess,os
subprocess.check_call(['npx','esbuild','src/lite.js','--bundle','--minify','--format=esm','--outfile=dist/lite.js','--log-level=warning'])
js=open('dist/lite.js',encoding='utf-8').read().replace('</script','<\\/script')
voice=base64.b64encode(open('voice.mp3','rb').read()).decode()
lip=open('lip.json').read()
html=f'''<!DOCTYPE html><html lang=en><head><meta charset="utf-8"><title>AI Street Interview LITE - import your own models</title><meta name="viewport" content="width=device-width,initial-scale=1">
<style>html,body{{margin:0;background:#000;color:#cfe;font-family:Georgia,serif}}
#stage{{position:relative;display:flex;justify-content:center}}canvas#cv{{height:calc(100vh - 60px);height:calc(100dvh - 60px);max-width:100vw;object-fit:contain;aspect-ratio:9/16;background:#000;cursor:pointer}}
#bar{{display:flex;gap:8px;align-items:center;justify-content:center;height:56px;padding:0 6px}}
button{{font:14px Georgia,serif;padding:7px 14px;border-radius:7px;background:#12203a;color:#d5e5f5;border:1px solid #2c4463;cursor:pointer;white-space:nowrap}}
button:disabled{{opacity:.4}}#go{{background:#ffb27a;color:#1b1009}}
#sl{{flex:0 1 30vw;min-width:40px}}#tl{{min-width:90px;font-size:14px}}
#imp,#ld{{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);text-align:center;font-size:15px;width:320px;line-height:1.5}}
#imp div{{display:flex;gap:8px;justify-content:center;margin:10px 0}}</style></head><body>
<div id="stage"><canvas id="cv" width="1080" height="1920"></canvas>
<div id="imp"><b>Import the .glb files</b><br>Drop them here or pick them: the narrator, the 5 people (M033 M043 M035 M032 M046), the mic (M151) and any street models you like. Or pick the whole models folder.
<div><button id="pick">Import files</button><button id="pickdir">Import folder</button></div><div><button id="go" disabled>Start</button></div><span id="st"></span></div><div id="ld" style="display:none"></div>
<input type="file" id="file" accept=".glb" multiple hidden><input type="file" id="dir" webkitdirectory hidden></div>
<div id="bar"><button id="pp">&#9654;</button><input id="sl" type="range" min="0" max="10000" value="0"><span id="tl">0:00</span><button id="rc">&#9210; Record video</button></div>
<script type=text/plain id=a_voice>{voice}</script>
<script type=text/plain id=lip>{lip}</script>
<script type=module>{js}</script></body></html>'''
os.makedirs('out',exist_ok=True)
open('out/ai_street_interview_LITE.html','w',encoding='utf-8').write(html)
print('MB',round(len(html)/1048576,2))
