import re
s=open('/home/claude/index.html',encoding='utf-8').read()
def rep(a,b,n=1):
    global s
    assert s.count(a)==n,(a,s.count(a))
    s=s.replace(a,b)
def cut(start,end,new):
    """thay đoạn [start, end) bằng new"""
    global s
    i=s.index(start); j=s.index(end,i)
    s=s[:i]+new+s[j:]

# ---- head
cut('<meta name="viewport"','<meta name="theme-color"','<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no,viewport-fit=cover">\n')
cut('<link rel="icon"','<title>','')
rep('<title>Mèo tiết kiệm</title>','<title>NekoSave</title>')
rep('display=swap" rel="stylesheet">','display=swap" rel="stylesheet" media="print" onload="this.media=\'all\'">')
rep("<script>\n(function(){var t='';","""<script>
/* iOS lỡ dọn bộ nhớ web thì lấy lại từ bản lưu của app */
try{if(!localStorage.getItem('taisan.init')){const r=(window.NEKO&&window.NEKO.restore)||{};for(const k in r)if(localStorage.getItem(k)===null)localStorage.setItem(k,r[k]);localStorage.setItem('taisan.init','1')}}catch(e){}
(function(){var t='';""")

# ---- CSS
rep('</style>','''/* cảm giác app + hiệu ứng */
body{-webkit-user-select:none;user-select:none;-webkit-touch-callout:none;-webkit-tap-highlight-color:transparent;overflow-x:hidden}
input,select{-webkit-user-select:text;user-select:text}
body::before{content:'';position:fixed;z-index:4;top:0;left:0;right:0;height:env(safe-area-inset-top);background:#e8e0d2}
[data-theme=dark] body::before{background:#251b17}
.shell{touch-action:pan-y}main{min-height:calc(100vh - 150px)}
button{transition:transform .12s,filter .12s}
button:active,.wal:active{transform:scale(.95)}
nav button.on{animation:tabon .28s cubic-bezier(.2,.9,.3,1.4)}
@keyframes tabon{from{transform:scale(.86)}}
dialog[open]{animation:pop .28s cubic-bezier(.2,.9,.3,1.15)}
dialog[open]::backdrop{animation:fade .28s}
dialog.closing,dialog.closing::backdrop{animation:gone .16s ease-in forwards;pointer-events:none}
#lock:not([hidden]){animation:fade .2s}
@keyframes pop{from{opacity:0;transform:translateY(34px) scale(.93)}}
@keyframes fade{from{opacity:0}}
@keyframes gone{to{opacity:0;transform:translateY(18px) scale(.97)}}
@media (prefers-reduced-motion:reduce){*,*::backdrop{animation:none!important;transition:none!important}}
</style>''')

# ---- tên app
rep('<strong>Mèo tiết kiệm</strong><h1 id="title">','<strong id="brand"></strong><h1 id="title">')
rep('aria-label="Mở khoá Mèo tiết kiệm"','aria-label="Mở khoá"')
rep('<use href="#cat"/></svg>Mèo tiết kiệm</div>','<use href="#cat"/></svg>${APP}</div>')
rep('<use href="#cat"/></svg><strong>Mèo tiết kiệm</strong>','<use href="#cat"/></svg><strong>${APP}</strong>')

# ---- cầu nối với phần iOS + lưu trữ
rep("const KEY='taisan.v1', CFG='taisan.cfg', CONTACTS='taisan.contacts';","""const KEY='taisan.v1', CFG='taisan.cfg';
const APP=(window.NEKO&&window.NEKO.name)||'NekoSave';
const native=(op,args={})=>window.webkit.messageHandlers.neko.postMessage({op,...args});
/* mỗi lần ghi, gửi thêm 1 bản cho app giữ */
function mirror(){
  const data={};
  for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i);if(k.startsWith('taisan.'))data[k]=localStorage.getItem(k)}
  native('persist',{data}).catch(()=>{});
}""")
rep("localStorage.setItem(k,JSON.stringify(v))}catch","localStorage.setItem(k,JSON.stringify(v));mirror()}catch")
rep("Object.assign({url:'',token:'',side:'buy',auto:true,rev:0,","Object.assign({clientId:'',connected:false,side:'buy',auto:true,rev:'',")

# ---- Google Drive thay cho Apps Script
cut('let pushTimer;','/* ---------- giá ---------- */', r"""let pushTimer;
function commit(){
  mature(); store(KEY,db); cfg.dirty=true; saveCfg(); render();
  if(cfg.connected&&cfg.auto){clearTimeout(pushTimer);pushTimer=setTimeout(()=>push(),1500)}
}
async function http(url,opt={}){
  let r;
  try{r=await native('http',{url,method:opt.method||'GET',headers:opt.headers||{},body:opt.body||''})}
  catch(e){const m=String(e.message||e);throw new Error(m.includes('LOGIN')?'đăng nhập Google đã hết hạn, vào Cài đặt bấm Đăng nhập lại.':m)}
  if(r.status<200||r.status>=300){
    let m='';try{m=JSON.parse(r.body).error.message}catch(e){}
    if(r.status===403&&/has not been used|is disabled/i.test(m))m='chưa bật Google Drive API trong Google Cloud.';
    throw new Error(m||'máy chủ báo lỗi HTTP '+r.status);
  }
  return r.body;
}
const DRIVE='https://www.googleapis.com/drive/v3/files', UPLOAD='https://www.googleapis.com/upload/drive/v3/files';
const JSONT={'Content-Type':'application/json; charset=UTF-8'};
async function dfind(q){
  return JSON.parse(await http(`${DRIVE}?q=${encodeURIComponent(q+' and trashed=false')}&orderBy=modifiedTime%20desc&fields=files(id,headRevisionId)`)).files[0];
}
const findFolder=()=>dfind("name='NekoSave' and mimeType='application/vnd.google-apps.folder'");
const findFile=(dir,name)=>dfind(`name='${name}' and '${dir.id}' in parents`);
async function folder(){
  return await findFolder()||JSON.parse(await http(DRIVE+'?fields=id',{method:'POST',headers:JSONT,body:JSON.stringify({name:'NekoSave',mimeType:'application/vnd.google-apps.folder'})}));
}
async function dwrite(dir,name,text,old){
  const fields='fields=id,headRevisionId';
  if(old)return JSON.parse(await http(`${UPLOAD}/${old.id}?uploadType=media&${fields}`,{method:'PATCH',headers:JSONT,body:text}));
  const b='neko'+uid()+uid();
  const body=`--${b}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n${JSON.stringify({name,parents:[dir.id]})}\r\n--${b}\r\nContent-Type: application/json\r\n\r\n${text}\r\n--${b}--`;
  return JSON.parse(await http(`${UPLOAD}?uploadType=multipart&${fields}`,{method:'POST',headers:{'Content-Type':'multipart/related; boundary='+b},body}));
}
let pushing=false;
async function push(force){
  if(!cfg.connected||pushing)return; pushing=true;
  const snapshot=JSON.stringify(db);
  try{
    const dir=await folder(), cur=await findFile(dir,'latest.json');
    if(cur&&!force&&cur.headRevisionId!==cfg.rev)syncMsg='⚠️ Dữ liệu trên Drive mới hơn. Vào Cài đặt chọn Tải về hoặc Ghi đè.';
    else{
      cfg.rev=(await dwrite(dir,'latest.json',snapshot,cur)).headRevisionId; saveCfg();
      const day=`backup-${today()}.json`;
      await dwrite(dir,day,snapshot,await findFile(dir,day)); /* mỗi ngày giữ 1 bản */
      cfg.dirty=JSON.stringify(db)!==snapshot;cfg.syncedAt=new Date().toLocaleString('vi-VN');syncMsg='';saveCfg();
    }
  }catch(e){syncMsg='⚠️ Chưa sync được: '+e.message}
  pushing=false; render();
  if(!syncMsg&&cfg.dirty&&cfg.auto)setTimeout(()=>push(),500);
}
function adopt(data,rev){db=data;cfg.rev=rev;cfg.dirty=false;cfg.syncedAt=new Date().toLocaleString('vi-VN');store(KEY,db);saveCfg()}
async function pull(manual){
  if(!cfg.connected)return;
  try{
    const dir=await findFolder(), cur=dir&&await findFile(dir,'latest.json');
    syncMsg='';
    if(!cur){if(manual)alert('Trên Drive chưa có bản backup.');render();return}
    if(manual||cur.headRevisionId!==cfg.rev){
      if(!manual&&cfg.dirty)syncMsg='⚠️ Máy này và Drive đều có thay đổi. Vào Cài đặt chọn Tải về hoặc Ghi đè.';
      else{
        const data=JSON.parse(await http(`${DRIVE}/${cur.id}?alt=media`));
        if(!valid(data))throw new Error('file backup không đúng định dạng');
        if(!manual||confirm('Thay dữ liệu trên máy này bằng bản trên Drive?'))adopt(data,cur.headRevisionId);
      }
    }
    if(mature()){store(KEY,db);cfg.dirty=true;saveCfg();if(cfg.auto)push()}
    render();
  }catch(e){syncMsg='⚠️ Chưa sync được: '+e.message;render()}
}
function loginForm(){
  const form=$('#form');form.oninput=null;
  form.innerHTML=`<b>Đăng nhập Google Drive</b><label>Client ID (tạo 1 lần, xem file hướng dẫn)<input name="id" value="${esc(cfg.clientId)}" autocapitalize="off" autocorrect="off" spellcheck="false" placeholder="…apps.googleusercontent.com"></label><div class="err"></div><div class="acts"><button class="pri">Đăng nhập</button><button type="button" data-act="close">Huỷ</button></div>`;
  form.onsubmit=async e=>{e.preventDefault();
    const id=form.elements.id.value.trim(), err=t=>form.querySelector('.err').textContent=t;
    if(!/^[\w-]+\.apps\.googleusercontent\.com$/.test(id))return err('Client ID phải kết thúc bằng .apps.googleusercontent.com');
    err('Đang mở trang Google…');
    try{await native('signIn',{clientId:id})}catch(x){return err('Chưa đăng nhập được: '+(x.message||x))}
    const hasData=['cash','coins','gold','deposits','loans'].some(k=>db[k].length);
    Object.assign(cfg,{clientId:id,connected:true,rev:'',dirty:hasData});saveCfg();syncMsg='';closeDlg();render();
    await pull(false);if(cfg.dirty&&!syncMsg)await push();
  };
  openDlg();
}
async function logout(){
  if(!confirm('Đăng xuất Google? Dữ liệu trên máy và trên Drive vẫn giữ nguyên.'))return;
  await native('signOut');Object.assign(cfg,{connected:false,rev:''});saveCfg();syncMsg='';render();
}

""")

# ---- giá: app tự lấy, không qua script
cut('async function getJSON(url){','let loadingPx=false', r"""const getJSON=async url=>JSON.parse(await http(url));
/* bảng trên giavang.org tính nghìn đồng / lượng, app dùng đồng / chỉ */
function parseGold(html){
  const rows=(html.match(/<tr[\s\S]*?<\/tr>/gi)||[]).map(tr=>(tr.match(/<t[hd][\s\S]*?<\/t[hd]>/gi)||[]).map(c=>c.replace(/<[^>]+>/g,' ').replace(/\s+/g,' ').trim()));
  const perChi=x=>Number(String(x).replace(/\D/g,''))*100;
  const find=label=>{
    for(const r of rows){
      if(r.length<3||!r.some(c=>c.normalize('NFC').includes(label)))continue;
      const buy=perChi(r[r.length-2]),sell=perChi(r[r.length-1]);
      if(buy>3e6&&buy<1e8&&sell>=buy&&sell<1e8)return{buy,sell};
    }
    return null;
  };
  const sjc=find('Vàng miếng SJC'),k24=find('Vàng Kim Gia Bảo 24K');
  if(!sjc||!k24)return null;
  const at=html.match(/Cập nhật lúc\s*(?:<[^>]+>\s*)*([\d:]+\s+[\d\/]+)/);
  return{sjc,k24,at:at?at[1]:''};
}
""")
rep("const needGold=!!cfg.url&&px.goldDay!==today();","const needGold=px.goldDay!==today();")
rep("const g=(await api({action:'prices'})).gold;\n      if(!(g&&g.sjc&&g.k24))","const g=parseGold(await http('https://giavang.org/trong-nuoc/bao-tin-manh-hai/'));\n      if(!g)")

# ---- thẻ Cài đặt
cut('<div class="card"><b>Google Sheet / Drive</b>','<div class="card"><b>File dự phòng</b>',
 """<div class="card"><b>Google Drive</b><div class="mute">${cfg.connected?`Đã đăng nhập. Sync gần nhất: ${esc(cfg.syncedAt||'chưa')}${cfg.dirty?', còn thay đổi chưa đẩy lên':''}`:'Chưa đăng nhập. Backup thẳng vào thư mục NekoSave trên Drive của bạn.'}</div>
    <div class="acts">${cfg.connected?btn('sync-push','Đẩy lên','','sm pri')+btn('sync-pull','Tải về')+btn('sync-auto',cfg.auto?'Tự đẩy: đang bật':'Tự đẩy: đang tắt')+btn('login','Đăng nhập lại')+btn('sync-force','Ghi đè Drive','','sm bad')+btn('logout','Đăng xuất','','sm bad'):btn('login','Đăng nhập Google','','sm pri')}</div></div>
    """)
cut('<div class="card"><b>Danh bạ</b>','<div class="card"><b>Định giá vàng</b>','')
rep("Chưa bật. Ai mở app cũng xem được.","Chưa bật. Ai mở app cũng xem được.")

# ---- popup
rep("function ask(title,fields,onOk,extra=''){","""let closing;
function openDlg(){clearTimeout(closing);const d=$('#dlg');d.classList.remove('closing');if(!d.open)d.showModal()}
function closeDlg(){const d=$('#dlg');if(!d.open)return;d.classList.add('closing');document.activeElement?.blur();clearTimeout(closing);closing=setTimeout(()=>{d.close();d.classList.remove('closing')},160)}
function ask(title,fields,onOk,extra=''){""")
rep("else{$('#dlg').close();commit()}","else{closeDlg();commit()}")
rep("  };\n  $('#dlg').showModal();\n}\ndocument.addEventListener('input'","  };\n  openDlg();\n}\ndocument.addEventListener('input'")

# ---- cho mượn: danh bạ iPhone
cut('function loanForm(){','function repay(id){', r"""function loanForm(){
  ask('Cho mượn',[
    {name:'name',label:'Tên người mượn'},{name:'phone',label:'Số điện thoại'},{name:'amount',label:'Số tiền',type:'money'},
    {name:'date',label:'Ngày cho mượn',type:'date',value:today()},{name:'due',label:'Hẹn trả (không bắt buộc)',type:'date'},{name:'note',label:'Ghi chú'},
    {name:'wallet',label:'Trừ tiền từ ví VND',type:'check'},
  ],v=>{
    if(!v.name||!v.amount||!v.date)return'Nhập tên, số tiền và ngày.';
    if(v.wallet&&v.amount>cashBal())return'Ví VND không đủ. Bỏ tick nếu đưa từ nguồn khác.';
    db.loans.push({id:uid(),name:v.name,phone:v.phone,amount:v.amount,date:v.date,due:v.due,note:v.note,repays:[]});
    if(v.wallet)addCash(-v.amount,`Cho ${v.name} mượn`,v.date);
  },`<div class="acts"><button type="button" data-act="pick">Chọn từ danh bạ</button></div>`);
}
async function pickContact(){
  const c=await native('contact');
  if(c.name){$('#form').elements.name.value=c.name;$('#form').elements.phone.value=c.phone||''}
}
""")
cut('function parseVcf(text){','function pickFile(accept,fn){','')
cut('async function exportFile(){','/* ---------- khoá app', r"""async function exportFile(){
  await native('share',{name:`neko-save-${today()}.json`,text:JSON.stringify(db,null,1)});
}

""")

# ---- khoá app: Face ID của máy
cut('async function pinHash(pin,salt){',"let typed='', checking=false;", "const pinHash=(pin,salt)=>native('pbkdf2',{pin,salt});\n")
rep("function lockNow(){\n  const l=getLock(); if(!l)return;","function lockNow(auto){\n  const l=getLock(); if(!l)return;\n  if(auto&&l.cred)setTimeout(()=>{if(!$('#lock').hidden)bioOpen()},350);")
rep("Mở bằng vân tay / Face ID</button>':''}","Mở bằng Face ID / Touch ID</button>':''}")
cut('async function bioAvailable(){','/* form nhập PIN trong Cài đặt */', r"""async function bioOn(){
  if(!await native('bioAvailable'))return alert('Máy này chưa cài Face ID / Touch ID.');
  try{await native('bio');const l=getLock();l.cred='native';store(LOCK,l);render();alert('Đã bật. Mã PIN vẫn dùng được khi Face ID lỗi.')}
  catch(e){alert('Chưa bật được Face ID / Touch ID.')}
}
let scanning=false;
async function bioOpen(){
  if(scanning)return; scanning=true;
  try{await native('bio');unlock()}
  catch(e){if(!$('#lock').hidden)$('#lockmsg').textContent='Chưa nhận được. Thử lại hoặc nhập mã PIN.'}
  scanning=false;
}
""")
rep("l.cred?'Tắt vân tay / Face ID':'Bật vân tay / Face ID'","l.cred?'Tắt Face ID / Touch ID':'Bật Face ID / Touch ID'")
rep("if(off){try{localStorage.removeItem(LOCK)}catch(x){}}","if(off){try{localStorage.removeItem(LOCK);mirror()}catch(x){}}")
rep("    $('#dlg').close();render();\n  };\n  $('#dlg').showModal();","    closeDlg();render();\n  };\n  openDlg();")
rep("lên Google hoặc xuất file JSON","lên Google Drive hoặc xuất file JSON")
rep("[KEY,CFG,CONTACTS,LOCK].forEach(k=>{try{localStorage.removeItem(k)}catch(e){}});\n  location.reload();",
    "[KEY,CFG,LOCK].forEach(k=>{try{localStorage.removeItem(k)}catch(e){}});\n  mirror();native('signOut').finally(()=>location.reload());")
cut("document.addEventListener('visibilitychange',()=>{\n  if(!getLock())return;","/* ---------- giao diện sáng / tối", """document.addEventListener('visibilitychange',()=>{
  if(!getLock())return;
  if(document.hidden)hiddenAt=Date.now(); /* ảnh xem trước khi chuyển app do phần iOS che */
  else if(hiddenAt&&Date.now()-hiddenAt>30000)lockNow(true);
});

""")
rep("$('meta[name=theme-color]').content=dark?'#171110':'#ddd3c3';","native('theme',{t:theme()}).catch(()=>{});")

# ---- chuyển tab: vuốt + hiệu ứng
rep("/* ---------- sự kiện ---------- */","""/* ---------- chuyển tab ---------- */
const ORDER=TABS.map(t=>t[0]);
const calm=matchMedia('(prefers-reduced-motion: reduce)');
const EASE='cubic-bezier(.2,.8,.2,1)';
function go(id){
  const v=$('#view');v.style.transform='';
  if(id===tab){scrollTo({top:0,behavior:'smooth'});return}
  const dir=Math.sign(ORDER.indexOf(id)-ORDER.indexOf(tab));
  tab=id;render();scrollTo(0,0);native('haptic').catch(()=>{});
  if(!calm.matches)v.animate([{transform:`translateX(${dir*70}px)`,opacity:0},{transform:'none',opacity:1}],{duration:300,easing:EASE});
}
let sw=null;
document.addEventListener('touchstart',e=>{
  sw=null;
  if(e.touches.length!==1||$('#dlg').open||!$('#lock').hidden||e.target.closest('nav,input,select,dialog'))return;
  sw={x:e.touches[0].clientX,y:e.touches[0].clientY,at:Date.now(),dx:0,on:null};
},{passive:true});
document.addEventListener('touchmove',e=>{
  if(!sw)return;
  const dx=e.touches[0].clientX-sw.x, dy=e.touches[0].clientY-sw.y;
  if(sw.on===null){if(Math.hypot(dx,dy)<10)return;sw.on=Math.abs(dx)>Math.abs(dy)*1.3}
  if(!sw.on)return;
  e.preventDefault();sw.dx=dx;
  const edge=!ORDER[ORDER.indexOf(tab)-Math.sign(dx)];
  $('#view').style.transform=`translateX(${edge?dx/5:dx}px)`; /* hết tab thì kéo nặng tay */
},{passive:false});
function swipeEnd(cancel){
  const s=sw;sw=null;if(!s||!s.on)return;
  const v=$('#view'), from=v.style.transform, next=ORDER[ORDER.indexOf(tab)-Math.sign(s.dx)];
  const far=Math.abs(s.dx)>innerWidth*.22||(Math.abs(s.dx)>40&&Date.now()-s.at<250);
  v.style.transform='';
  if(!cancel&&next&&far){
    if(calm.matches)return go(next);
    const out=v.animate([{transform:from,opacity:1},{transform:`translateX(${Math.sign(s.dx)*innerWidth*.45}px)`,opacity:0}],{duration:120,easing:'ease-in',fill:'forwards'});
    out.onfinish=()=>{out.cancel();go(next)};
  }else v.animate([{transform:from},{transform:'none'}],{duration:220,easing:EASE});
}
document.addEventListener('touchend',()=>swipeEnd(false));
document.addEventListener('touchcancel',()=>swipeEnd(true));

/* ---------- sự kiện ---------- */""")

# ---- hành động
rep("go:id=>{tab=id;render();scrollTo(0,0)},","go:id=>go(id),")
rep("  'sync-check':()=>checkConnection(),\n","")
rep("close:()=>$('#dlg').close(),","close:()=>closeDlg(),")
cut("  'sync-setup':()=>{","  'sync-push':()=>push(),","  login:()=>loginForm(),logout:()=>logout(),\n  'sync-auto':()=>{cfg.auto=!cfg.auto;saveCfg();render();if(cfg.auto&&cfg.dirty)push()},\n")
rep("if(confirm('Ghi đè bản trên Google bằng dữ liệu máy này?'))push(true)","if(confirm('Ghi đè bản trên Drive bằng dữ liệu máy này?'))push(true)")
cut("  vcf:()=>pickFile(","  side:()=>{","")
rep("if(cfg.url){await pull(false);","if(cfg.connected){await pull(false);")
rep("navigator.storage?.persist?.();\nlockNow();","$('#brand').textContent=APP;document.title=APP;\nlockNow(true);")
open('/home/claude/ios/src/web/index.html','w',encoding='utf-8').write(s)
print('ok',len(s))
