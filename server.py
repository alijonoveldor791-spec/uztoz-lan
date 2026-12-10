import os, secrets, time, json, socket
from pathlib import Path
from flask import Flask, request, session, abort, send_from_directory, render_template_string
from werkzeug.utils import secure_filename
from werkzeug.security import check_password_hash
from pairing import valid_join_code
app=Flask(__name__); app.secret_key=secrets.token_hex(32); app.config['MAX_CONTENT_LENGTH']=256*1024*1024
PIN=secrets.token_hex(3); JOIN=secrets.token_hex(3); root=Path(__file__).parent/'shared'; root.mkdir(exist_ok=True)
clients={}; messages=[]; uploads={}; frames={}
attempts={}

@app.before_request
def protect_request():
 if request.method == 'POST':
  from urllib.parse import urlsplit
  origin=request.headers.get('Origin')
  if not origin or urlsplit(origin).netloc != request.host: abort(403)

@app.after_request
def secure_response(response):
 response.headers['X-Content-Type-Options']='nosniff'
 response.headers['X-Frame-Options']='DENY'
 response.headers['Referrer-Policy']='no-referrer'
 response.headers['Cache-Control']='no-store'
 return response
HTML='''<!doctype html><html lang="uz"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Ustoz LAN</title><style>body{font:16px system-ui;background:#edf2f8;color:#17263c;max-width:1100px;margin:30px auto;padding:16px}section{background:white;border-radius:12px;padding:20px;margin:14px 0}button,input,select{font:inherit;padding:10px;margin:5px;border:1px solid #aab8ca;border-radius:7px}button{background:#174fa4;color:white;cursor:pointer}#screens{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:12px}img{width:100%;background:#ddd}small{color:#52647a}</style><h1>Ustoz LAN · {{role}}</h1>{% if not role %}<section><form method="post" action="/login"><select name="role"><option>Student</option><option>Teacher</option></select><input name="name" placeholder="Ism yoki kompyuter nomi" required><input name="pin" placeholder="Kirish kodi (2-6 belgi)" minlength="2" maxlength="6" required><button>Kirish</button></form></section>{% else %}<section><b>{{name}}</b> · <a href="/logout">Chiqish</a><div id="people"></div></section><section><h2>Ma’lumot almashish</h2><select id="target"><option value="all">Barchaga</option></select><input id="msg" placeholder="Xabar yoki havola"><button onclick="send()">Yuborish</button><br><input type="file" id="files" multiple><input type="file" id="folder" webkitdirectory multiple><button onclick="upload()">Fayl / papka yuborish</button><div id="status"></div><div id="inbox"></div></section><section><h2>Ekran ulashish</h2><p>Ekran faqat o‘zingiz tanlaganingizda va ulashishni yoqqaningizda ko‘rinadi.</p><button onclick="start()">Ekranni ulashish</button><button onclick="stop()">Ulashishni to‘xtatish</button><small id="sharing"></small><div id="screens"></div></section><script>
const role={{role|tojson}}, me={{uid|tojson}};let stream=null,timer=null;const $=id=>document.getElementById(id);async function api(url,data){let r=await fetch(url,data?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}:{});if(!r.ok)throw Error('So‘rov bajarilmadi');return r.json()}
async function send(){await api('/message',{target:$('target').value,text:$('msg').value});$('msg').value='';poll()}
async function upload(){let fs=[...$('files').files,...$('folder').files];for(let f of fs){let d=new FormData();d.append('file',f);d.append('path',f.webkitRelativePath||f.name);d.append('target',$('target').value);let r=await fetch('/upload',{method:'POST',body:d});if(!r.ok){$('status').textContent='Yuklashda xato: '+f.name;return}}$('status').textContent=fs.length+' ta fayl yuborildi';poll()}
async function poll(){try{let d=await api('/state');$('people').textContent='Onlayn: '+d.clients.map(c=>c.name+' ('+c.role+')').join(', ');let old=$('target').value;$('target').replaceChildren(new Option('Barchaga','all'),...d.clients.filter(c=>c.id!==me).map(c=>new Option(c.name,c.id)));$('target').value=[...$('target').options].some(o=>o.value===old)?old:'all';$('inbox').replaceChildren();for(let m of d.messages){let p=document.createElement('p');p.textContent=m.name+': '+m.text;if(m.file){let a=document.createElement('a');a.href='/download/'+m.file;a.textContent=' — Yuklab olish';p.append(a)}else if(/^https?:\\/\\//i.test(m.text)){let a=document.createElement('a');a.href=m.text;a.target='_blank';a.rel='noopener noreferrer';a.textContent=' — Ochish';p.append(a)}$('inbox').append(p)}$('screens').replaceChildren();for(let c of d.screens){let b=document.createElement('div');b.textContent=c.name;let im=document.createElement('img');im.src='/frame/'+c.id+'?t='+Date.now();b.append(im);$('screens').append(b)}}catch(e){$('status').textContent=e.message}}
async function start(){try{if(!navigator.mediaDevices?.getDisplayMedia)throw Error('Ekran ulashish uchun HTTPS yoki localhost kerak.');stream=await navigator.mediaDevices.getDisplayMedia({video:true,audio:false});let v=document.createElement('video');v.srcObject=stream;await v.play();let c=document.createElement('canvas');c.width=640;c.height=360;stream.getVideoTracks()[0].onended=stop;$('sharing').textContent='Ekran ulashilmoqda';timer=setInterval(()=>{c.getContext('2d').drawImage(v,0,0,640,360);c.toBlob(b=>{if(b&&stream)fetch('/frame',{method:'POST',body:b})},'image/jpeg',.55)},1200)}catch(e){$('sharing').textContent=e.message}}
function stop(){clearInterval(timer);let s=stream;stream=null;if(s)s.getTracks().forEach(t=>t.stop());fetch('/stop',{method:'POST'});$('sharing').textContent='Ulashish o‘chirilgan'}poll();setInterval(poll,2500);</script>{% endif %}</html>'''
def user():
 u=session.get('uid'); c=clients.get(u)
 if not c: abort(401)
 c['seen']=time.time(); return u,c
def visible(m,u):return m['target'] in ('all',u) or m['sender']==u
@app.get('/')
def index():
 u=session.get('uid'); c=clients.get(u,{})
 return render_template_string(HTML,role=c.get('role'),name=c.get('name'),uid=u)
@app.post('/login')
def login():
 from flask import redirect
 role=request.form.get('role'); pin=request.form.get('pin','')
 address=request.remote_addr; now=time.time()
 recent=[t for t in attempts.get(address,[]) if now-t<60]
 attempts[address]=recent
 if len(recent)>=5:abort(429)
 recent.append(now)
 valid=False
 if role=='Teacher':
  valid=address in ('127.0.0.1','::1') and secrets.compare_digest(pin,PIN)
 elif role=='Student':
  hashed=app.config.get('JOIN_HASH')
  valid=valid_join_code(pin) and (check_password_hash(hashed,pin) if hashed else secrets.compare_digest(pin,JOIN))
 if not valid:abort(403)
 attempts.pop(address,None)
 session.clear()
 u=secrets.token_hex(12);session['uid']=u;clients[u]={'id':u,'role':role,'name':request.form.get('name','')[:80],'seen':time.time()};return redirect('/')
@app.get('/logout')
def logout():
 from flask import redirect
 u=session.pop('uid',None);frames.pop(u,None);clients.pop(u,None);return redirect('/')
@app.get('/state')
def state():
 u,c=user(); active=[v for v in clients.values() if time.time()-v['seen']<15];return {'clients':active,'messages':[m for m in messages if visible(m,u)][-100:],'screens':[v for v in active if v['id']!=u and v['id'] in frames and time.time()-frames[v['id']][0]<5 and (c['role']=='Teacher' or v['role']=='Teacher')]}
@app.post('/message')
def message():
 u,c=user();d=request.get_json();messages.append(dict(sender=u,name=c['name'],target=d.get('target','all'),text=str(d.get('text',''))[:4000]));return {'ok':True}
@app.post('/upload')
def upload():
 u,c=user();f=request.files['file'];key=secrets.token_hex(16);f.save(root/key);m=dict(sender=u,name=c['name'],target=request.form.get('target','all'),text=request.form.get('path',f.filename)[:500],file=key);uploads[key]=m;messages.append(m);return {'ok':True}
@app.get('/download/<key>')
def download(key):
 u,c=user();m=uploads.get(key)
 if not m or not visible(m,u):abort(404)
 return send_from_directory(root,key,as_attachment=True,download_name=secure_filename(m['text'].split('/')[-1]) or 'file')
@app.post('/frame')
def frame():
 u,c=user();b=request.get_data()
 if len(b)>500000 or not b.startswith(b'\xff\xd8'):abort(400)
 frames[u]=(time.time(),b);return {'ok':True}
@app.get('/frame/<uid>')
def getframe(uid):
 u,c=user();v=clients.get(uid,{});f=frames.get(uid)
 if not f or time.time()-f[0]>5 or not (c['role']=='Teacher' or v.get('role')=='Teacher'):abort(404)
 return f[1],200,{'Content-Type':'image/jpeg','Cache-Control':'no-store'}
@app.post('/stop')
def stop():
 u,c=user();frames.pop(u,None);return {'ok':True}
if __name__=='__main__':
 print('Teacher kodi:',PIN,'Student kodi:',JOIN,flush=True);print('Teacher: http://localhost:8765 | Student: http://TEACHER-IP:8765',flush=True);app.run(host='0.0.0.0',port=8765,threaded=True)
