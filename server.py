import os, secrets, time, json, socket
import threading
from pathlib import Path
from flask import Flask, request, session, abort, send_from_directory, render_template_string
from werkzeug.utils import secure_filename
from werkzeug.security import check_password_hash
from pairing import valid_join_code
from activity import clean_activity
app=Flask(__name__); app.secret_key=secrets.token_hex(32); app.config['MAX_CONTENT_LENGTH']=256*1024*1024
PIN=secrets.token_hex(3); JOIN=secrets.token_hex(3); root=Path(__file__).parent/'shared'; root.mkdir(exist_ok=True)
clients={}; messages=[]; uploads={}; frames={}
activities={}; activity_history={}
cameras={}; camera_tokens={}
camera_lock=threading.Lock()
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
from ui import HTML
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
 u=session.pop('uid',None);frames.pop(u,None);clients.pop(u,None);activities.pop(u,None);activity_history.pop(u,None);cameras.pop(u,None);camera_tokens.pop(u,None);return redirect('/')
@app.get('/state')
def state():
 u,c=user(); now=time.time(); active=[v for v in list(clients.values()) if now-v['seen']<15]
 result={'clients':active,'messages':[m for m in messages if visible(m,u)][-100:],'screens':[v for v in active if v['id']!=u and v['id'] in frames and now-frames[v['id']][0]<5 and (c['role']=='Teacher' or v['role']=='Teacher')]}
 if c['role']=='Teacher':
  result['students']=[]
  for student in active:
   if student['role']!='Student':continue
   uid=student['id']; latest=activities.get(uid,{})
   fresh=latest.get('enabled',False) and now-latest.get('at',0)<8
   result['students'].append({'id':uid,'name':student['name'], 'sharing':uid in frames and now-frames[uid][0]<5,
    'display_name':student.get('display_name',''),'camera':now-cameras.get(uid,(0,None))[0]<5,
    'activity':latest if fresh else {'enabled':False},'history':activity_history.get(uid,[])[-50:]})
 return result

@app.post('/student-name')
def student_name():
 u,c=user()
 if c['role']!='Student':abort(403)
 data=request.get_json()
 if not isinstance(data,dict) or not isinstance(data.get('name'),str):abort(400)
 name=data['name'].strip()
 if not name or len(name)>80:abort(400)
 c['display_name']=name
 return {'ok':True}

@app.post('/camera/start')
def start_camera():
 u,c=user()
 if c['role']!='Student':abort(403)
 token=secrets.token_urlsafe(32)
 with camera_lock:
  camera_tokens[u]=token;cameras.pop(u,None)
 return {'token':token}

@app.post('/camera')
def camera_frame():
 u,c=user()
 token=camera_tokens.get(u)
 if c['role']!='Student' or not token or not secrets.compare_digest(request.headers.get('X-Camera-Token','').encode(),token.encode()):abort(403)
 if request.content_length and request.content_length>500000:abort(413)
 data=request.get_data()
 if len(data)>500000 or not data.startswith(b'\xff\xd8'):abort(400)
 # A stopped or restarted camera must reject uploads already in flight.
 with camera_lock:
  if camera_tokens.get(u)!=token:abort(403)
  cameras[u]=(time.time(),data)
 return {'ok':True}

@app.get('/camera/<uid>')
def get_camera(uid):
 u,c=user()
 if c['role']!='Teacher':abort(404)
 frame=cameras.get(uid)
 if not frame or time.time()-frame[0]>5:abort(404)
 return frame[1],200,{'Content-Type':'image/jpeg','Cache-Control':'no-store'}

@app.post('/camera/stop')
def stop_camera():
 u,c=user()
 if c['role']!='Student':abort(403)
 with camera_lock:
  camera_tokens.pop(u,None);cameras.pop(u,None)
 return {'ok':True}

@app.post('/heartbeat')
def heartbeat():
 user();return {'ok':True}

@app.post('/activity')
def activity():
 u,c=user()
 if c['role']!='Student':abort(403)
 if request.content_length and request.content_length>8192:abort(413)
 data=request.get_json()
 if not isinstance(data,dict) or not isinstance(data.get('enabled'),bool):abort(400)
 now=time.time()
 if not data['enabled']:
  activities[u]={'enabled':False,'at':now};frames.pop(u,None);return {'ok':True}
 details=clean_activity(data)
 previous=activities.get(u,{})
 activities[u]={'enabled':True,'at':now,**details}
 if any(previous.get(key)!=details[key] for key in ('app','title','url')):
  history=activity_history.setdefault(u,[])
  history.append({'at':now,**details})
  del history[:-50]
 return {'ok':True}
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
 u,c=user();frames.pop(u,None);activities[u]={'enabled':False,'at':time.time()};return {'ok':True}
if __name__=='__main__':
 print('Teacher kodi:',PIN,'Student kodi:',JOIN,flush=True);print('Teacher: http://localhost:8765 | Student: http://TEACHER-IP:8765',flush=True);app.run(host='0.0.0.0',port=8765,threaded=True)
