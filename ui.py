HTML = r'''<!doctype html>
<html lang="uz"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Ustoz LAN</title>
<style>
[hidden]{display:none!important}
button:disabled{background:#8998ab;cursor:default}.camera-button{padding:5px 8px;margin:0;font-size:13px}.card-head{align-items:center;position:relative;z-index:3;background:#f9fbff}#camera-preview{width:min(480px,100%);max-height:320px;background:#142039;display:block;border-radius:8px;margin-top:12px}
*{box-sizing:border-box}body{font:15px system-ui;background:#edf2f8;color:#17263c;max-width:1440px;margin:24px auto;padding:16px}section{background:white;border-radius:14px;padding:22px;margin:18px 0}button,input,select{font:inherit;padding:10px;margin:5px;border:1px solid #aab8ca;border-radius:7px}button{background:#174fa4;color:white;cursor:pointer}button:focus-visible,a:focus-visible,article:focus-visible{outline:3px solid #3385ec;outline-offset:3px}small,.muted{color:#52647a}.bar{display:flex;align-items:center;justify-content:space-between;gap:15px;flex-wrap:wrap}h2{margin:0 0 10px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:18px}.student-card{position:relative;min-width:0;border:1px solid #d9e3ef;border-radius:12px;background:#f9fbff;overflow:hidden}.card-head{display:flex;justify-content:space-between;padding:13px;gap:12px}.badge{font-size:12px;color:#855400}.badge.live{color:#067344}.preview{width:100%;aspect-ratio:16/9;object-fit:contain;background:#142039;display:block}.placeholder{aspect-ratio:16/9;display:grid;place-items:center;background:#e2e9f2;color:#52647a;padding:20px;text-align:center}.summary{padding:12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.details{position:absolute;inset:48px 0 0;background:rgba(14,28,49,.96);color:#fff;padding:18px;overflow:auto;opacity:0;visibility:hidden;transition:opacity .15s;z-index:2}.student-card:hover .details,.student-card:focus-within .details{opacity:1;visibility:visible}.details a{color:#8bc5ff;overflow-wrap:anywhere}.details p{margin:7px 0;overflow-wrap:anywhere}.details small{color:#b8c9df}.details button{margin-left:0}.history{padding-left:20px;font-size:13px}.history li{margin:7px 0;overflow-wrap:anywhere}.empty{padding:35px;text-align:center;border:1px dashed #bdccde;border-radius:10px}.error{color:#b32424}dialog{width:min(1200px,96vw);max-height:94vh;border:0;border-radius:14px;padding:20px}dialog::backdrop{background:#0b182cc9}dialog img{width:100%;max-height:65vh;object-fit:contain;background:#142039}#detail-info{overflow-wrap:anywhere}.screen{width:100%}#screens img{width:100%;background:#142039}#people{margin-top:12px}.sharing-note{border-left:4px solid #174fa4;padding:8px 12px;background:#f0f6ff}
</style></head><body>
<h1>Ustoz LAN <small>· {{role or 'Kirish'}}</small></h1>
{% if not role %}
<section><form method="post" action="/login"><select name="role"><option>Student</option><option>Teacher</option></select><input name="name" placeholder="Ism yoki kompyuter nomi" required><input name="pin" type="password" placeholder="Kirish kodi (2–6 belgi)" minlength="2" maxlength="6" required><button>Kirish</button></form></section>
{% else %}
<section><b>{{name}}</b> · <a href="/logout">Chiqish</a><div id="people"></div><p id="status" role="status" class="error"></p></section>
{% if role == 'Teacher' %}
<section><div class="bar"><h2>Sinf ekranlari</h2><span id="class-count" class="muted"></span></div>
<p class="muted">Kartochka ustiga kursor olib boring — faol dastur, havola va yaqindagi faoliyat ko‘rinadi. Kartochkani bosib ekranni kattalashtiring.</p>
<div id="students" class="grid"></div><p id="no-students" class="empty">Student kompyuterlari ulanishi kutilmoqda.</p></section>
<dialog id="detail-dialog"><div class="bar"><h2 id="detail-name"></h2><button id="close-detail">Yopish</button></div><img id="detail-screen" alt="O‘quvchi ekrani"><p id="detail-media-status" role="status"></p><div id="detail-info"></div></dialog>
{% else %}
<section class="sharing-note">Ekran va faol dastur ma’lumotini uzatish uchun Student dasturi oynasidagi <b>“Ekran va faoliyatni ulashish”</b> tugmasini bosing. Holat va to‘xtatish tugmasi o‘sha oynada ko‘rinadi.</section>
<section><h2>📷 Kamerani ulashish</h2><p>Kamera faqat siz yoqqaningizda va brauzer ruxsatini berganingizda Teacher’da ko‘rinadi. Ovoz yuborilmaydi.</p><label>Ism-familiya <input id="student-name" maxlength="80" placeholder="Ism-familiyangiz"></label><button id="save-name">Ismni saqlash</button><p id="name-status" role="status">Ism o‘quvchi tomonidan kiritiladi; avtomatik tasdiqlanmaydi.</p><button id="start-camera">Kamerani ulashish</button><button id="stop-camera">Kamerani to‘xtatish</button><strong id="camera-status" role="status">Kamera o‘chirilgan</strong><video id="camera-preview" muted autoplay playsinline hidden></video></section>
{% endif %}
<section><h2>Ma’lumot almashish</h2><select id="target"><option value="all">Barchaga</option></select><input id="msg" placeholder="Xabar yoki havola"><button id="send-message">Yuborish</button><br><input type="file" id="files" multiple><input type="file" id="folder" webkitdirectory multiple><button id="send-files">Fayl / papka yuborish</button><div id="upload-status" role="status"></div><div id="inbox"></div></section>
<section><h2>Brauzer orqali ekran ulashish</h2><p>Tanlangan ekran brauzer ruxsati bilan ulashiladi. Student dasturidagi ulashishdan alohida ishlaydi.</p><button id="start-sharing">Ekranni tanlash</button><button id="stop-sharing">To‘xtatish</button><small id="sharing"></small><div id="screens" class="grid"></div></section>
<script>
const role={{role|tojson}}, me={{uid|tojson}}, $=id=>document.getElementById(id);
let stream=null, timer=null, frameBusy=false, pollBusy=false, selected=null, selectedView='screen';
let cameraStream=null, cameraTimer=null, cameraBusy=false, cameraStarting=false, cameraToken=null, cameraGeneration=0;
const cards=new Map(), students=new Map();
async function api(url,data){const r=await fetch(url,data?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}:{});if(!r.ok)throw Error(r.status===401?'Sessiya tugadi. Dasturdan sinfni qayta oching.':'So‘rov bajarilmadi ('+r.status+')');return r.json();}
function node(tag,text,cls){const el=document.createElement(tag);if(text!==undefined)el.textContent=text;if(cls)el.className=cls;return el;}
function details(student,container){
 container.replaceChildren();const activity=student.activity||{};
 if(student.display_name){container.append(node('p','Kiritilgan ism: '+student.display_name),node('small','Ism o‘quvchi tomonidan kiritilgan; shaxs avtomatik tasdiqlanmagan.'));}
 container.append(node('p','Kompyuter: '+student.name));
 container.append(node('p',activity.enabled?'Faol dastur: '+(activity.app||'Aniqlanmadi'):'Faoliyat ulashilmayapti'));
 if(activity.enabled){container.append(node('p',activity.title||'Oyna sarlavhasi yo‘q'));
  if(activity.url){const p=node('p','Havola: '), a=node('a',activity.url);a.href=activity.url;a.target='_blank';a.rel='noopener noreferrer';p.append(a);container.append(p);}
  else container.append(node('small',activity.url_status||'Havola mavjud emas'));
 }
 if(student.history?.length){container.append(node('p','Yaqindagi faoliyat'));const list=node('ol',undefined,'history');for(const item of [...student.history].reverse().slice(0,6)){const time=new Date(item.at*1000).toLocaleTimeString('uz-UZ');list.append(node('li',time+' · '+(item.app||'Dastur')+' · '+(item.url||item.title||'—')));}container.append(list);}
}
function showDetail(id,view='screen'){selected=id;selectedView=view;refreshDetail();if(!$('detail-dialog').open)$('detail-dialog').showModal();}
function refreshDetail(){if(!selected)return;const student=students.get(selected);if(!student){$('detail-name').textContent='Kompyuter aloqadan uzildi';$('detail-screen').hidden=true;$('detail-info').replaceChildren();$('detail-media-status').textContent='Aloqa uzildi';return;}const camera=selectedView==='camera',active=camera?student.camera:student.sharing;$('detail-name').textContent=(student.display_name||student.name)+(camera?' — Kamera':' — Ekran');$('detail-screen').hidden=!active;$('detail-screen').alt=camera?'O‘quvchi ulashayotgan kamera tasviri':'O‘quvchi ekrani';if(active)$('detail-screen').src=(camera?'/camera/':'/frame/')+student.id+'?t='+Date.now();else $('detail-screen').removeAttribute('src');$('detail-media-status').textContent=active?(camera?'● Kamera ulashilmoqda':'● Ekran ulashilmoqda'):(camera?'Student kamerani ulashmayapti':'Student ekranni ulashmayapti');details(student,$('detail-info'));}
function renderStudents(list){
 const ids=new Set(list.map(s=>s.id));for(const [id,card] of cards){if(!ids.has(id)){card.remove();cards.delete(id);students.delete(id);}}
 $('no-students').hidden=list.length>0;$('class-count').textContent=list.length+' ta kompyuter · '+list.filter(s=>s.sharing).length+' ta ekran ulashilmoqda';
 for(const student of list){students.set(student.id,student);let card=cards.get(student.id);
  if(!card){card=node('article',undefined,'student-card');card.tabIndex=0;card.setAttribute('aria-label',student.name+' ekrani va faoliyati');card.append(node('div',undefined,'card-head'),node('img',undefined,'preview'),node('div','Student’da ekran ulashish yoqilishini kutmoqda','placeholder'),node('div',undefined,'summary'),node('div',undefined,'details'));card.querySelector('img').alt=student.name+' ekrani';card.addEventListener('click',e=>{if(!e.target.closest('a'))showDetail(student.id);});card.addEventListener('keydown',e=>{if(e.target===card&&(e.key==='Enter'||e.key===' ')){e.preventDefault();showDetail(student.id);}});cards.set(student.id,card);$('students').append(card);}
  const cameraButton=node('button',student.camera?'📷 Kamera':'📷 O‘chiq','camera-button');cameraButton.disabled=!student.camera;cameraButton.setAttribute('aria-label',student.name+' kamerasini ochish');cameraButton.onclick=event=>{event.stopPropagation();showDetail(student.id,'camera');};
  card.querySelector('.card-head').replaceChildren(node('b',student.display_name||student.name),node('span',student.sharing?'● Jonli':'Ulashish o‘chirilgan','badge'+(student.sharing?' live':'')),cameraButton);
  const image=card.querySelector('img');image.hidden=!student.sharing;card.querySelector('.placeholder').hidden=student.sharing;if(student.sharing)image.src='/frame/'+student.id+'?t='+Date.now();else image.removeAttribute('src');
  card.querySelector('.summary').textContent=student.activity?.enabled?(student.activity.app||'Dastur aniqlanmadi'):'Faoliyat ulashilmayapti';details(student,card.querySelector('.details'));
 }refreshDetail();
}
async function send(){await api('/message',{target:$('target').value,text:$('msg').value});$('msg').value='';await poll();}
async function upload(){const files=[...$('files').files,...$('folder').files];for(const file of files){const data=new FormData();data.append('file',file);data.append('path',file.webkitRelativePath||file.name);data.append('target',$('target').value);const r=await fetch('/upload',{method:'POST',body:data});if(!r.ok)throw Error('Yuklashda xato: '+file.name);}$('upload-status').textContent=files.length+' ta fayl yuborildi';await poll();}
async function poll(){if(pollBusy)return;pollBusy=true;try{const data=await api('/state');$('status').textContent='';$('people').textContent='Onlayn: '+data.clients.map(c=>c.name+' ('+c.role+')').join(', ');const previous=$('target').value;$('target').replaceChildren(new Option('Barchaga','all'),...data.clients.filter(c=>c.id!==me).map(c=>new Option(c.name,c.id)));$('target').value=[...$('target').options].some(o=>o.value===previous)?previous:'all';$('inbox').replaceChildren();for(const message of data.messages){const p=node('p',message.name+': '+message.text);if(message.file){const a=node('a',' — Yuklab olish');a.href='/download/'+message.file;p.append(a);}else if(/^https?:\/\//i.test(message.text)){const a=node('a',' — Ochish');a.href=message.text;a.target='_blank';a.rel='noopener noreferrer';p.append(a);}$('inbox').append(p);}if(role==='Teacher')renderStudents(data.students||[]);$('screens').replaceChildren();for(const client of data.screens){if(role==='Teacher'&&client.role==='Student')continue;const box=node('div',client.name),image=node('img');image.alt=client.name+' ekrani';image.src='/frame/'+client.id+'?t='+Date.now();box.append(image);$('screens').append(box);}}catch(error){$('status').textContent=error.message;}finally{pollBusy=false;}}
async function start(){if(stream)return;try{if(!navigator.mediaDevices?.getDisplayMedia)throw Error('Ekran ulashish uchun HTTPS yoki localhost kerak.');stream=await navigator.mediaDevices.getDisplayMedia({video:true,audio:false});const video=document.createElement('video');video.srcObject=stream;await video.play();const canvas=document.createElement('canvas');canvas.width=960;canvas.height=540;stream.getVideoTracks()[0].onended=stop;$('sharing').textContent='● Ekran ulashilmoqda';timer=setInterval(()=>{if(frameBusy||!stream)return;frameBusy=true;canvas.getContext('2d').drawImage(video,0,0,960,540);canvas.toBlob(async blob=>{try{if(blob&&stream){const r=await fetch('/frame',{method:'POST',body:blob});if(!r.ok)throw Error('Ekran yuborilmadi');}}catch(error){$('sharing').textContent=error.message;}finally{frameBusy=false;}},'image/jpeg',.55);},1500);}catch(error){$('sharing').textContent=error.message;if(stream)stop();}}
function stop(){clearInterval(timer);const old=stream;stream=null;if(old)old.getTracks().forEach(track=>track.stop());fetch('/stop',{method:'POST'}).catch(()=>{});$('sharing').textContent='Ulashish o‘chirilgan';}
async function startCamera(){
 if(cameraStream||cameraStarting)return;cameraStarting=true;$('start-camera').disabled=true;const generation=++cameraGeneration;
 try{
  if(!navigator.mediaDevices?.getUserMedia)throw Error('Kamera uchun localhost yoki HTTPS kerak.');
  const media=await navigator.mediaDevices.getUserMedia({video:{width:{ideal:640},height:{ideal:360}},audio:false});
  if(generation!==cameraGeneration){media.getTracks().forEach(track=>track.stop());return;}
  cameraStream=media;const video=$('camera-preview');video.srcObject=media;video.hidden=false;await video.play();
  const result=await api('/camera/start',{});if(generation!==cameraGeneration){await api('/camera/stop',{});return;}cameraToken=result.token;
  media.getVideoTracks()[0].onended=()=>stopCamera();$('camera-status').textContent='● Kamera Teacher’ga ulashilmoqda';
  const canvas=document.createElement('canvas');canvas.width=640;canvas.height=360;
  cameraTimer=setInterval(()=>{
   if(cameraBusy||!cameraStream||generation!==cameraGeneration)return;cameraBusy=true;canvas.getContext('2d').drawImage(video,0,0,640,360);
   canvas.toBlob(async blob=>{try{if(!blob||!cameraStream||generation!==cameraGeneration)return;const response=await fetch('/camera',{method:'POST',headers:{'X-Camera-Token':cameraToken},body:blob});if(!response.ok)throw Error('Kamera aloqasi uzildi');}catch(error){stopCamera(error.message);}finally{cameraBusy=false;}},'image/jpeg',.55);
  },1500);
 }catch(error){const message=error.name==='NotAllowedError'?'Kamera ruxsati berilmadi.':error.name==='NotFoundError'?'Kamera topilmadi.':error.message;stopCamera(message);}
 finally{cameraStarting=false;$('start-camera').disabled=!!cameraStream;}
}
function stopCamera(message='Kamera o‘chirilgan'){
 cameraGeneration++;clearInterval(cameraTimer);cameraTimer=null;cameraToken=null;const old=cameraStream;cameraStream=null;if(old)old.getTracks().forEach(track=>{track.onended=null;track.stop();});
 $('camera-preview').srcObject=null;$('camera-preview').hidden=true;$('camera-status').textContent=message;$('start-camera').disabled=cameraStarting;
 fetch('/camera/stop',{method:'POST'}).catch(()=>{});
}
const guarded=fn=>()=>fn().catch(error=>{$('status').textContent=error.message;});
$('send-message').onclick=guarded(send);$('send-files').onclick=guarded(upload);$('start-sharing').onclick=start;$('stop-sharing').onclick=stop;
if(role==='Teacher'){$('close-detail').onclick=()=>{$('detail-dialog').close();selected=null;};$('detail-dialog').addEventListener('close',()=>{selected=null;});}
else{$('start-camera').onclick=startCamera;$('stop-camera').onclick=()=>stopCamera();$('save-name').onclick=guarded(async()=>{await api('/student-name',{name:$('student-name').value});$('name-status').textContent='Ism saqlandi. Bu ism o‘quvchi tomonidan kiritilgan.';});window.addEventListener('pagehide',()=>{if(cameraStream||cameraStarting){if(cameraStream)cameraStream.getTracks().forEach(track=>track.stop());navigator.sendBeacon('/camera/stop','');}});}
poll();setInterval(poll,2000);
</script>{% endif %}</body></html>'''
