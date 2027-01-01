'use strict';
const $ = id => document.getElementById(id);
const paths = {
  panel:'M5 3H19Q21 3 21 5V19Q21 21 19 21H5Q3 21 3 19V5Q3 3 5 3ZM9 3V21',
  write:'M12 4H5Q3 4 3 6V19Q3 21 5 21H18Q20 21 20 19V12M9 15L10 11L19 2L22 5L13 14Z',
  search:'M18 10a8 8 0 1 1-16 0a8 8 0 1 1 16 0M16 16L22 22',
  down:'M6 9L12 15L18 9', plus:'M5 12H19M12 5V19', arrow:'M12 21V4M5 11L12 4L19 11',
  video:'M4 5H14Q16 5 16 7V17Q16 19 14 19H4Q2 19 2 17V7Q2 5 4 5ZM16 10L22 6V18L16 14',
  image:'M5 3H19Q21 3 21 5V19Q21 21 19 21H5Q3 21 3 19V5Q3 3 5 3ZM3 17L9 11L15 17M13 15L17 11L21 15M16 7a1 1 0 1 0 0 .1',
  clock:'M22 12a10 10 0 1 1-20 0a10 10 0 1 1 20 0M12 6V12L16 14',
  ratio:'M4 5H20Q22 5 22 7V17Q22 19 20 19H4Q2 19 2 17V7Q2 5 4 5Z',
  sliders:'M3 7H7M11 7H21M3 17H13M17 17H21M11 7a2 2 0 1 1-4 0a2 2 0 1 1 4 0M17 17a2 2 0 1 1-4 0a2 2 0 1 1 4 0',
  gear:'M10 2H14L15 5L18 6L21 6L23 10L20 12V14L21 17L18 20L15 19L14 22H10L9 19L6 20L3 17L4 14V12L1 10L3 6L6 6L9 5ZM16 12a4 4 0 1 1-8 0a4 4 0 1 1 8 0',
  keys:'M2 5H22V19H2ZM6 9h.1M10 9h.1M14 9h.1M18 9h.1M6 12h.1M10 12h.1M14 12h.1M18 12h.1M8 15H16',
  waves:'M2 7Q5 4 9 7T16 7T22 7M2 12Q5 9 9 12T16 12T22 12M2 17Q5 14 9 17T16 17T22 17',
  car:'M3 11L6 5H18L21 11V18H3ZM3 11H21M6 14H8M16 14H18M5 18V20M19 18V20',
  cup:'M3 9H17V14Q17 20 11 20H9Q3 20 3 14ZM17 10H19Q24 12 20 15H17M6 3L7 6M11 3L12 6',
  close:'M6 6L18 18M18 6L6 18', stop:'M6 6H18V18H6Z',
  copy:'M9 8H21V21H9ZM15 5V3H3V15H6', yes:'M4 12L10 18L21 5',
  redo:'M4 10a8 8 0 1 1 1 7M4 4V10H10'
};
function icon(name) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg','svg');
  for(const [k,v] of Object.entries({width:19,height:19,viewBox:'0 0 24 24',fill:'none',stroke:'currentColor','stroke-width':1.7,'stroke-linecap':'round','stroke-linejoin':'round','aria-hidden':true})) svg.setAttribute(k,v);
  const path=document.createElementNS(svg.namespaceURI,'path');
  path.setAttribute('d',paths[name]); svg.append(path);
  return svg;
}
document.querySelectorAll('[data-i]').forEach(el=>el.prepend(icon(el.dataset.i)));
function wave(){
  const c=$('wave').getContext('2d');
  for(let j=0;j<45;j++) for(let i=0;i<231;i++){
    const x=i/230, t=j/44, u=x*Math.PI*2, a=Math.sin(Math.PI*x)**1.8;
    const y=154+a*(95*Math.sin(1.75*u-1.4+t*2.3)+45*Math.cos(3*u+2.9*t)+65*(t-.5));
    c.fillStyle='rgba('+(55+110*t)+','+(123+93*t)+',255,'+(Math.sin(Math.PI*x)**1.3*(.38+.5*t))+')';
    c.beginPath(); c.arc(x*1390+5,y,1.05+1.05*t,0,7); c.fill();
  }
}
wave();
const input=$('prompt'), body=document.body;
let chats=[], current=null, mode='video', reference='', busy=false, request, version=0;
try {chats=JSON.parse(localStorage.getItem('boobs.chats')||'[]');} catch {}
const say=t=>$('notice').textContent=t;
function elem(tag,text='',cls=''){
  const el=document.createElement(tag); el.textContent=text; el.className=cls; return el;
}
function action(name,label,cb,show=false){
  const b=elem('button',show?label:''); b.prepend(icon(name)); b.title=label;
  b.setAttribute('aria-label',label); b.onclick=cb; return b;
}
function persist(){
  try{localStorage.setItem('boobs.chats',JSON.stringify(chats));}
  catch{say('Browser storage full. Copy your results before closing.');}
  recents();
}
function recents(){
  const nav=$('history'), term=$('query').value.toLowerCase();
  nav.replaceChildren();
  for(const chat of chats){
    if(!JSON.stringify(chat.turns).toLowerCase().includes(term) && !chat.name.toLowerCase().includes(term)) continue;
    const row=elem('div','','row'+(chat===current?' active':''));
    const link=action(chat.turns.at(-1).mode,chat.name,()=>loadChat(chat));
    link.append(elem('span',chat.name));
    const del=action('close','Delete chat',()=>{
      if(busy||!confirm('Delete this chat?')) return;
      chats=chats.filter(c=>c!==chat);
      if(chat===current)loadChat(null);
      persist();
    });
    del.className='del'; row.append(link,del); nav.append(row);
  }
  if(!nav.children.length)nav.append(elem('p',term?'No matching chats':'No chats yet'));
}
function setMode(next){
  if(busy)return;
  mode=next;
  for(const m of ['video','image'])$(m).setAttribute('aria-pressed',String(mode===m));
  $('time').hidden=$('travel').hidden=next==='image';
  input.placeholder=current?'Describe your changes…':next==='image'?'Describe your image or add a reference…':'Describe your scene or add a reference image…';
  tuned();
}
function tuned(){
  $('tune').classList.toggle('on',['style','position',...(mode==='video'?['movement']:[])].some(k=>$(k).value!=='Auto'));
}
function resize(){input.style.height='auto';input.style.height=input.scrollHeight+'px';}
function loadChat(chat){
  if(busy){say('Stop generation before switching chats.');return;}
  current=chat; body.classList.remove('drawer');
  $('title').textContent=chat?.name||'Prompt studio';
  body.classList.toggle('started',!!chat);
  $('chat').replaceChildren(); setReference(''); input.value=''; say('');
  if(chat){
    for(const turn of chat.turns) render(turn);
    const last=chat.turns.at(-1); setMode(last.mode);
    for(const [k,v] of Object.entries(last.options))$(k).value=v;
  }else{setMode(mode);}
  tuned();resize();recents();bottom();input.focus();
}
const bottom=()=>{$('flow').scrollTop=$('flow').scrollHeight;};
function setReference(src){
  version++; reference=src; $('preview').hidden=!src;
  const img=$('preview').querySelector('img');
  if(src)img.src=src;else img.removeAttribute('src');
}
async function attach(file){
  if(!file||busy)return;
  const index=++version;
  try{
    if(!/^image\/(jpeg|png|webp|gif|bmp)$/.test(file.type))throw Error('Choose a PNG, JPG, WebP, GIF or BMP image.');
    const bmp=await createImageBitmap(file);
    const canvas=elem('canvas'), scale=Math.min(1,1024/Math.max(bmp.width,bmp.height));
    canvas.width=Math.max(1,Math.round(bmp.width*scale));canvas.height=Math.max(1,Math.round(bmp.height*scale));
    const ctx=canvas.getContext('2d');ctx.fillStyle='white';ctx.fillRect(0,0,canvas.width,canvas.height);
    ctx.drawImage(bmp,0,0,canvas.width,canvas.height);bmp.close();
    if(index===version&&!busy){setReference(canvas.toDataURL('image/jpeg',.91));say('');input.focus();}
  }catch(err){say(err.name==='Error'?err.message:'Could not read this image. Try another file.');}
}
function bubble(turn,src){
  const el=elem('div',turn.text,'bubble');
  if(src){const img=elem('img');img.src=src;img.alt='Reference';el.prepend(img);}
  else if(turn.photo)el.prepend(elem('small','Reference image · not saved'+(turn.text?'\n':'')));
  $('chat').append(el);
}
function copy(text,label){
  const btn=action('copy',label,async()=>{
    try{await navigator.clipboard.writeText(text);btn.replaceChildren(icon('yes'));setTimeout(()=>btn.replaceChildren(icon('copy'),label==='Copy all'?'Copy all':''),1400);}
    catch{say('Clipboard unavailable. Select the text to copy it.');}
  },label==='Copy all');
  return btn;
}
function render(turn,answered=false){
  if(!answered)bubble(turn);
  const el=elem('article','','reply'),heading=elem('h3',turn.mode==='video'?'Video prompt':'Image prompt');
  heading.prepend(icon(turn.mode));el.append(heading);
  const entries=Object.entries(turn.result);
  for(const [key,value] of entries){
    const caption=elem('h4',key);caption.append(copy(value,'Copy '+key));
    el.append(caption,elem('p',value));
  }
  const actions=elem('div','','actions');
  actions.append(copy(entries.map(([k,v])=>k+'\n'+v).join('\n\n'),'Copy all'),action('write','Edit brief',()=>{
    if(busy)return;input.value=turn.text;setMode(turn.mode);
    for(const [k,v] of Object.entries(turn.options))$(k).value=v;
    tuned();resize();input.focus();
    if(turn.photo&&!reference)say('Reattach the original reference to reuse it.');
  },true));
  el.append(actions);$('chat').append(el);return el;
}
function pending(on){
  busy=on;
  $('send').replaceChildren(icon(on?'stop':'arrow'));
  $('send').title=on?'Stop generating':'Generate prompt (Enter)';
  $('send').setAttribute('aria-label',$('send').title);
  for(const el of document.querySelectorAll('#modes button,#box button:not(#send),#box select,#ideas button,#new,#clear'))el.disabled=on;
  input.readOnly=on;
}
async function api(path,data){
  const r=await fetch('/api/'+path,data?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data),signal:path==='generate'?request.signal:undefined}:{});
  const json=await r.json(); if(!r.ok)throw Error(json.error); return json;
}
$('box').onsubmit=async e=>{
  e.preventDefault();
  if(busy){request.abort();return;}
  const text=input.value.trim();
  if(!text&&!reference){say('Add an image or describe your idea first.');input.focus();return;}
  const options=Object.fromEntries(['ratio','seconds','style','movement','position'].map(k=>[k,$(k).value]));
  const turn={text,mode,options,photo:!!reference};
  request=new AbortController();pending(true);say('');
  body.classList.add('started');bubble(turn,reference);
  const progress=reference?'Reading the image and composing your prompt':'Composing your prompt';
  const wait=elem('div',progress+'…','wait');
  const start=Date.now();
  const timer=setInterval(()=>{wait.textContent=progress+'… '+Math.floor((Date.now()-start)/1000)+'s';},1000);
  $('chat').append(wait);input.value='';resize();bottom();
  try{
    turn.result=await api('generate',{...turn,image:reference,previous:current?.turns.at(-1).result||{}});
    wait.remove();
    if(!current)current={name:text.slice(0,64)||'Reference · '+mode+' prompt',turns:[]};
    current.turns.push(turn);
    chats=[current,...chats.filter(c=>c!==current)];
    $('title').textContent=current.name; $('query').value='';persist();
    const reply=render(turn,true);reply.scrollIntoView({block:'start'});
  }catch(err){
    wait.previousSibling.remove();wait.remove();
    body.classList.toggle('started',!!current);
    input.value=text;resize();say(err.name==='AbortError'?'Generation stopped.':err.message);
  }finally{clearInterval(timer);pending(false);input.focus();statusCheck();}
};
function modal(options){
  $('prefs').hidden=options;$('options').hidden=!options;
  $('dtitle').textContent=options?'Prompt options':'Settings';
  $('dialog').showModal();
}
async function statusCheck(){
  try{
    const data=await api('status');body.classList.toggle('ready',data.ready);
    $('state').textContent=data.message;$('model').title=data.message;
    $('hotkey').textContent=data.hotkey.replaceAll(' + ','+')||'Off';
    $('shortcut').textContent=data.hotkey?'Open the studio with '+data.hotkey+' while the agent is running.':'Global shortcut unavailable. Open the launcher to return to the studio.';
  }catch{body.classList.remove('ready');$('state').textContent='Agent offline. Run Start.cmd to reconnect.';}
}
$('video').onclick=()=>setMode('video');$('image').onclick=()=>setMode('image');
$('new').onclick=()=>{$('query').value='';loadChat(null);};
$('query').oninput=recents;
$('open').onclick=()=>{body.classList.remove('collapsed');body.classList.add('drawer');};
$('collapse').onclick=()=>{body.classList.remove('drawer');body.classList.add('collapsed');};
$('shade').onclick=()=>body.classList.remove('drawer');
$('model').onclick=$('settings').onclick=$('keys').onclick=()=>modal(false);
$('tune').onclick=()=>modal(true);
$('close').onclick=$('done').onclick=()=>$('dialog').close();
$('dialog').onclose=()=>{tuned();input.focus();};
$('clear').onclick=()=>{if(!busy&&confirm('Delete all chat text in this browser?')){chats=[];persist();$('dialog').close();loadChat(null);}};
$('quit').onclick=async()=>{if(confirm('Stop the local agent and disable quick launch until restarted?')){await api('quit',{});$('dialog').close();say('Agent stopped. Run Start.cmd to restart.');body.classList.remove('ready');}};
$('attach').onclick=()=>$('file').click();
$('file').onchange=e=>{attach(e.target.files[0]);e.target.value='';};
$('remove').onclick=()=>setReference('');
input.oninput=()=>{say('');resize();};
input.onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();if(!busy)$('box').requestSubmit();}};
document.onkeydown=e=>{
  if($('dialog').open)return;
  if(e.key==='Escape')body.classList.remove('drawer');
  if(e.ctrlKey&&e.key.toLowerCase()==='u'){e.preventDefault();$('attach').click();}
  if(e.ctrlKey&&e.key.toLowerCase()==='k'){e.preventDefault();$('open').click();$('query').focus();}
};
document.onpaste=e=>{if(e.clipboardData.files.length){e.preventDefault();attach(e.clipboardData.files[0]);}};
document.ondragover=e=>{e.preventDefault();if(e.dataTransfer.types.includes('Files'))body.classList.add('drag');};
document.ondragleave=e=>{if(!e.relatedTarget)body.classList.remove('drag');};
document.ondrop=e=>{e.preventDefault();body.classList.remove('drag');attach(e.dataTransfer.files[0]);};
const ideas=['A glassy blue wave curls over a surfer at sunrise, sea mist catching the first light.','A silver coupe on a rain-soaked city street at midnight, neon reflected in the asphalt.','Espresso pouring into a stoneware cup in soft morning window light, a close view of the crema.'];
document.querySelectorAll('#ideas button').forEach((b,i)=>b.onclick=()=>{input.value=ideas[i];input.oninput();input.focus();});
recents();statusCheck();setInterval(statusCheck,15000);
