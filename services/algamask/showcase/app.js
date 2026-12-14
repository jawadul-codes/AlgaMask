'use strict';
const $=s=>document.querySelector(s), all=s=>[...document.querySelectorAll(s)];
const esc=v=>String(v??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const button=(label,action,cls='')=>'<button class="'+cls+'" data-action="'+action+'">'+esc(label)+'</button>';
let model, token='', timer, expiry, poll, busy=false, dirty=false;
const app=$('#app'), actions=$('#actions'), admin=document.body.dataset.mode==='admin';
function notify(text){
  $('#message').textContent=text;
  clearTimeout(timer); timer=setTimeout(()=>$('#message').textContent='',5000);
}
async function request(path,payload){
  const headers=token?{Authorization:'Bearer '+token}:{};
  if(payload) headers['Content-Type']='application/json';
  const response=await fetch('/docs/'+path,{headers,method:payload?'POST':'GET',body:JSON.stringify(payload),cache:'no-store',signal:AbortSignal.timeout(10000)});
  if(response.status===403){closePage();throw Error('Publication closed')}
  const data=await response.json();
  if(!response.ok) throw Error(data.detail||'Request failed');
  return data;
}
function closePage(){
  clearTimeout(poll); clearTimeout(expiry); model=null; actions.replaceChildren();
  app.innerHTML='<div class="loading"><h2>Not Available</h2>Publication closed or connection lost. <a href="/docs">Retry</a></div>';
}
function art(){
  let paths='';
  for(let i=0;i<43;i++){
    const y=8*i,x=142+68*Math.sin(i/6);
    paths+='<ellipse cx="'+x+'" cy="'+y+'" rx="82" ry="26" transform="rotate('+(-35+i*.8)+' '+x+' '+y+')" stroke-width="1.25" stroke="'+(i%6?'#91cf99':'#ddff8c')+'"/>';
  }
  return '<svg aria-hidden="true" class="art" viewBox="0 0 320 360" fill="none">'+paths+'</svg>';
}
function diagram(labels){
  const small=matchMedia('(max-width: 980px)').matches||labels.length>5;
  const w=small?320:labels.length*182,h=small?labels.length*82:140;
  let out='<svg class="diagram" role="img" aria-label="'+esc(labels.join(' → '))+'" viewBox="0 0 '+w+' '+h+'">';
  labels.forEach((s,i)=>{
    const x=small?160:91+182*i,y=small?41+82*i:70;
    const lines=s.match(/.{1,16}(?:\s|$)|.{1,16}/g)||[''];
    out+='<g transform="translate('+x+' '+y+')"><rect x="-77" y="-28" width="154" height="56" rx="10" fill="#10493d"/>';
    lines.forEach((l,j)=>out+='<text fill="white" text-anchor="middle" font-size="13" y="'+(4+15*(j-(lines.length-1)/2))+'">'+esc(l)+'</text>');
    if(i<labels.length-1)out+='<path stroke="#125949" fill="none" stroke-width="2" d="'+(small?'M0 31v18m-5 -6 5 6 5 -6':'M80 0h22m-6 -5 6 5 -6 5')+'"/>';
    out+='</g>';
  });
  return out+'</svg>';
}
function portrait(p){
  return p.photo?'<img loading="lazy" class="portrait" alt="'+esc(p.name)+'" src="'+esc(p.photo)+'">':'<span class="portrait">'+esc(p.name.split(/\s+/).map(x=>x[0]).join('').slice(0,2))+'</span>';
}
function team(page){
  return '<h3>'+esc(page.team)+'</h3><div class="cards">'+page.people.map(p=>'<article class="card">'+portrait(p)+'<h3>'+esc(p.name)+'</h3><p>'+esc(p.role)+'</p><a href="mailto:'+esc(p.email)+'">'+esc(p.email)+'</a></article>').join('')+'</div>';
}
const metric=(n,label)=>'<div class="metric"><strong>'+esc(n??'—')+'</strong><span>'+label+'</span></div>';
const line=(name,status,future=false)=>'<div class="bar"><span>'+esc(name)+'</span><span class="badge '+(future?'future':'')+'">'+esc(status)+'</span></div>';
function features(l){
  const has=path=>l.routes.some(r=>r.path===path);
  const status=path=>!has(path)?'Unavailable':l.mode==='mock'?'Demo mode':l.retrieval==='ready'?'Ready':'Check retrieval';
  return line('Nutrition preflight',l.mode==='development'?status('/runs/preflight'):'Requires development mode')+
    line('Recipe screening · '+l.grid+' options',status('/runs'))+line('Evidence retrieval',l.retrieval,l.retrieval!=='ready')+
    line('Saved reports',has('/runs/{run_id}/report')?'API available':'Unavailable')+
    line('Expanded intervention review','Upcoming',true)+line('Sensory panel validation','Planned',true);
}
function analytics(l){
  const stats=l.stats;
  return line('Backend · '+l.api,l.mode)+line('Retrieval',l.retrieval)+line('Explanation provider',l.provider)+
    line('Screening policy',l.policy)+line('Configured dataset',l.dataset||'Unavailable')+line('Configured index',l.index||'Unavailable')+
    (stats?line('Saved runs',stats.runs)+Object.entries(stats.jobs).map(([s,n])=>line('Jobs · '+s,n)).join('')+
    line('Last job event',stats.latest?new Date(stats.latest).toLocaleString():'No jobs'):'<p>Run storage unavailable or uninitialized.</p>')+
    line('Unique users','Not tracked',true);
}
function endpoints(l){
  return l.routes.map(r=>'<details><summary><b>'+esc(r.method)+'</b> '+esc(r.path)+'</summary><p>'+esc(r.summary)+'<br>Inputs · '+esc([r.body,...r.inputs].filter(Boolean).join(', ')||'None')+'<br>Response · '+esc(r.result)+'</p></details>').join('')+'<a href="/api/docs" target="_blank" rel="noopener">Open interactive API schemas ↗</a>';
}
// Extensions render trusted templates. Text from the editor must always be escaped.
const plugins={
  team:()=>team(model.page),contributors:()=>'<a href="#team">View the team ↑</a>',
  overview:()=>'<a href="#demo">See the demo steps ↑</a>',
  traction:()=>'<a href="#analytics">Inspect live activity ↓</a>',
  features:()=>features(model.live),analytics:()=>analytics(model.live),api:()=>endpoints(model.live),
  changes:()=>line('Documentation edition',model.version)+line('API version',model.live.api)
};
function render(){
  const p=model.page;
  actions.innerHTML=button('Share','share')+button('Markdown','markdown')+button('PDF','pdf','primary');
  let group='';
  const links=p.sections.map(s=>{
    const title=group!==s.group?'<b>'+esc(s.group)+'</b>':'';
    group=s.group;
    return title+'<a href="#'+s.id+'">'+esc(s.title)+'</a>';
  }).join('');
  app.innerHTML='<div class="layout"><aside><input type="search" aria-label="Search guide" placeholder="Search guide    /"><nav>'+links+'</nav></aside><main>'+
    '<div class="hero">'+art()+'<small>Food science &nbsp; / &nbsp; Field guide</small><h1>'+esc(p.headline)+'</h1><p>'+esc(p.intro)+'</p>'+button('Explore the demo ↓','demo')+'</div>'+
    '<div class="metrics"></div><p class="muted" id="sync"></p><p id="empty" hidden>No matching sections.</p>'+
    p.sections.map((s,i)=>'<section id="'+s.id+'"><small>'+esc(s.group)+' &nbsp; / &nbsp; '+String(i+1).padStart(2,'0')+'</small><h2>'+esc(s.title)+'<a aria-label="Section link" href="#'+s.id+'">#</a></h2><div class="copy">'+esc(s.body)+'</div>'+
      (s.nodes.length?'<div class="extra chart">'+diagram(s.nodes)+'</div>':'')+
      '<div class="extra plugin">'+(Object.hasOwn(plugins,s.id)?plugins[s.id]():'')+'</div></section>').join('')+'</main></div>';
  $('input[type=search]').oninput=filter;
  app.querySelector('nav').onclick=()=>{$('aside').classList.remove('open');filter('')};
  sync();
  if(location.hash)document.getElementById(location.hash.slice(1))?.scrollIntoView();
  highlight();
}
function filter(reset){
  const input=$('input[type=search]');
  if(reset==='')input.value='';
  const q=input.value.toLowerCase().trim();
  let count=0;
  all('main section').forEach(s=>{
    const match=s.textContent.toLowerCase().includes(q);
    s.hidden=!match; $('nav a[href="#'+s.id+'"]').hidden=!match;
    if(match) count++;
  });
  $('#empty').hidden=!!count;
}
function highlight(){
  const current=all('main section').filter(x=>!x.hidden&&x.getBoundingClientRect().top<=140).at(-1);
  all('nav a').forEach(a=>a.classList.toggle('active',a.hash==='#'+current?.id));
}
function sync(){
  const l=model.live;
  $('.metrics').innerHTML=metric(l.grid,'Grid options')+metric(l.notes,'Indexed notes')+metric(l.stats?.runs,'Saved runs');
  $('#sync').textContent='Updated '+new Date(model.now).toLocaleTimeString()+' · '+l.mode+' mode · '+l.routes.length+' API operations · Edition '+model.version;
  for(const id of ['features','analytics'])$('#'+id+' .plugin').innerHTML=plugins[id]();
}
async function refresh(){
  clearTimeout(poll);
  try{
    const data=await request('data?version='+(model?.version||0));
    model={...model,...data};
    clearTimeout(expiry);
    if(data.expires){
      const delay=Date.parse(data.expires)-Date.parse(data.now);
      if(delay<2147483647)expiry=setTimeout(closePage,Math.max(0,delay));
    }
    if(data.page)render();else sync();
    poll=setTimeout(refresh,5000);
  }catch(e){console.error(e);closePage()}
}
function markdown(){
  const p=model.page;
  const parts=['# '+p.headline,p.intro,$('#sync').textContent];
  for(const s of p.sections){
    parts.push('## '+s.title,s.body,s.nodes.join(' → '));
    if(s.id==='team')parts.push(p.team,...p.people.map(m=>'- '+m.name+' · '+m.role+' · '+m.email));
    else if(s.id==='api')parts.push(...model.live.routes.map(r=>'- '+r.method+' '+r.path+' — '+r.summary+' ('+[r.body,...r.inputs].filter(Boolean).join(', ')+') → '+r.result));
    else parts.push(...all('#'+s.id+' .bar').map(el=>'- '+el.firstChild.textContent+' · '+el.lastChild.textContent));
  }
  const link=document.createElement('a');
  link.href=URL.createObjectURL(new Blob([parts.filter(Boolean).join('\n\n').replaceAll('<','&lt;')],{type:'text/markdown'}));
  link.download='AlgaMask-guide.md';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),5000);
}
function login(){
  token='';model=null;dirty=false;actions.replaceChildren();$('#menu').hidden=true;
  app.innerHTML='<form class="panel login"><small>AlgaMask / Publishing</small><h2>Editor sign in</h2><label>Admin or super admin key<input id="key" type="password" required autocomplete="current-password"></label><button class="primary">Open editor</button></form>';
  $('form').onsubmit=async e=>{
    e.preventDefault(); token=$('#key').value.trim();
    try{model=await request('admin/state');editor()}catch(err){token='';notify(err.message)}
  };
}
const local=iso=>new Date(Date.parse(iso)+21600000).toISOString().slice(0,16);
const utc=value=>new Date(value+':00+06:00').toISOString();
function editor(){
  const p=model.page,a=model.access;
  actions.innerHTML=button('Preview','preview')+button('Save draft','draft')+button('Publish','publish','primary')+button('Sign out','logout');
  app.innerHTML='<main class="edit"><small>'+esc(model.role)+' / Publication studio</small><h2>Field guide editor</h2><p id="status"></p>'+
    '<div class="panel"><h3>Public access</h3><label>Visibility<select id="mode"><option value="off">Off · close now</option><option value="on">On · always available</option><option value="scheduled">Scheduled</option></select></label>'+
    '<div id="window"><p>Dhaka time (UTC+6). The end minute is included.</p><label>Start<input type="datetime-local" id="start" value="'+local(a.start)+'"></label><label>End<input type="datetime-local" id="end" value="'+local(new Date(Date.parse(a.end)-60000).toISOString())+'"></label>'+
    '<label>Or set duration in hours<input type="number" min="1" max="87600" id="duration" placeholder="From start time"></label></div>'+button('Apply access only','access','primary')+'</div>'+
    '<p>Click text to edit it in place. Drag a section handle or use the arrows to reorder. Publishing replaces the public edition and keeps the current access settings.</p>'+
    '<div class="hero"><h1 contenteditable="plaintext-only" id="headline">'+esc(p.headline)+'</h1><p contenteditable="plaintext-only" id="intro">'+esc(p.intro)+'</p></div><div id="blocks"></div>'+button('Add section','add')+'</main>';
  $('#mode').value=a.mode;
  $('#mode').onchange=()=>$('#window').hidden=$('#mode').value!=='scheduled';
  $('#mode').onchange();
  $('#duration').oninput=()=>{
    const hours=Number($('#duration').value);
    if(hours>=1&&hours<=87600&&$('#start').value)$('#end').value=local(new Date(Date.parse(utc($('#start').value))+hours*3600000-60000).toISOString());
  };
  $('#start').onchange=$('#duration').oninput;
  $('#end').oninput=()=>$('#duration').value='';
  p.sections.forEach(block);status();
  app.oninput=()=>{dirty=true};
}
function status(){
  $('#status').textContent='Public access '+(model.visible?'open':'closed')+' · '+model.access.mode+' · Edition '+model.version+' · Revision '+model.revision;
}
function field(label,name,value){
  return '<label>'+label+'<input class="'+name+'" value="'+esc(value)+'"></label>';
}
function person(p){
  const el=document.createElement('div');el.className='card person';
  el.innerHTML=portrait(p)+'<label>Portrait<input type="file" accept="image/jpeg,image/png,image/webp"></label>'+field('Full name','name',p.name)+field('Role','role',p.role)+field('Public email','email',p.email)+button('Remove member','remove');
  el.dataset.photo=p.photo;
  el.querySelector('[type=file]').onchange=async e=>{
    const file=e.target.files[0];if(!file)return;
    try{
      if(file.size>10000000)throw Error();
      const img=await createImageBitmap(file);
      const side=Math.min(img.width,img.height),c=document.createElement('canvas');
      c.width=c.height=320;c.getContext('2d').drawImage(img,(img.width-side)/2,(img.height-side)/2,side,side,0,0,320,320);img.close();
      el.dataset.photo=c.toDataURL('image/jpeg',.84);
      el.querySelector('.portrait').outerHTML=portrait({photo:el.dataset.photo,name:''});
    }catch{notify('Use a valid portrait up to 10 MB.')}
  };
  $('.cards').append(el);
}
let dragged;
function block(s){
  const el=document.createElement('section');el.className='panel';el.dataset.id=s.id;
  el.innerHTML='<div class="row"><button draggable="true" aria-label="Drag section">⠿ Move</button>'+button('↑','up')+button('↓','down')+(s.id.startsWith('extra-')?button('Remove','remove'):'')+'</div>'+
    field('Navigation group','group',s.group)+'<h2 contenteditable="plaintext-only">'+esc(s.title)+'</h2><div class="copy" contenteditable="plaintext-only">'+esc(s.body)+'</div>'+
    (s.nodes.length?field('Steps separated by |','nodes',s.nodes.join(' | '))+'<div class="chart">'+diagram(s.nodes)+'</div>':'')+
    (s.id==='team'?field('Team name (optional)','team',model.page.team)+'<p>Only publish portraits and emails with permission.</p><div class="cards"></div>'+button('Add member','member'):'');
  $('#blocks').append(el);
  if(s.id==='team')model.page.people.forEach(person);
  if(s.nodes.length)el.querySelector('.nodes').oninput=e=>el.querySelector('.chart').innerHTML=diagram(e.target.value.split('|').map(n=>n.trim()).slice(0,8));
  el.ondragstart=e=>{if(e.target.draggable){dragged=el;e.dataTransfer.setData('text/plain',s.id)}};
  el.ondragend=()=>dragged=null;
  el.ondragover=e=>e.preventDefault();
  el.ondrop=e=>{e.preventDefault();if(dragged&&dragged!==el){el.before(dragged);dirty=true}dragged=null};
}
function collect(){
  return {headline:$('#headline').innerText,intro:$('#intro').innerText,team:$('.team').value,
    people:all('.person').map(el=>({name:el.querySelector('.name').value,role:el.querySelector('.role').value,email:el.querySelector('.email').value,photo:el.dataset.photo})),
    sections:all('#blocks section').map(el=>({id:el.dataset.id,title:el.querySelector('h2').innerText,body:el.querySelector('.copy').innerText,group:el.querySelector('.group').value,nodes:el.querySelector('.nodes')?.value.split('|').map(n=>n.trim())||[]}))};
}
async function save(action){
  if(busy)return;
  const payload={action,revision:model.revision};
  if(action==='access'){
    const mode=$('#mode').value;
    payload.access=mode==='scheduled'?{mode,start:utc($('#start').value),end:new Date(Date.parse(utc($('#end').value))+60000).toISOString()}:{...model.access,mode};
  }else{
    payload.page=collect();
    if(action==='publish'&&!confirm('Publish this edition, including all team contacts, under the current access settings?'))return;
  }
  busy=true;
  try{
    model=await request('admin/state',payload);status();
    if(action!=='access')dirty=false;
    notify({draft:'Draft saved',publish:'Edition published',access:'Access updated'}[action]);
  }finally{busy=false}
}
document.addEventListener('click',async e=>{
  const b=e.target.closest('button');if(!b)return;
  const a=b.dataset.action,el=b.closest('section');
  try{
    if(a==='preview'&&!busy){
      const fresh=await request('admin/state');
      if(!model||busy)return;
      const original=model, scroll=window.scrollY, page=collect(), controls=actions.innerHTML;
      const saved=document.createDocumentFragment();
      while(app.firstChild)saved.append(app.firstChild);
      model={...model,live:fresh.live,now:fresh.now,page};
      render();
      actions.innerHTML=button('Back to editor','back','primary');
      $('#menu').hidden=false;
      window.scrollTo(0,0);
      actions.querySelector('button').onclick=()=>{
        model=original;
        app.replaceChildren(saved);
        $('#menu').hidden=true;
        actions.innerHTML=controls;
        window.scrollTo(0,scroll);
      };
    }
    if(['draft','publish','access'].includes(a))await save(a);
    if(a==='logout'&&(!dirty||confirm('Discard unsaved edits?')))login();
    if(a==='member')person({name:'',role:'',email:'',photo:''});
    if(a==='add'){block({id:'extra-'+Date.now(),title:'New section',group:'Appendix',nodes:[],body:'Enter section text'});$('#blocks').lastChild.scrollIntoView()}
    if(a==='remove')b.closest('.person,section').remove();
    if(a==='up')el.previousElementSibling?.before(el);
    if(a==='down')el.nextElementSibling?.after(el);
    if(['member','add','remove','up','down'].includes(a))dirty=true;
    if(b.id==='menu')$('aside')?.classList.toggle('open');
    if(a==='demo'){filter('');location.hash='demo';$('#demo').scrollIntoView()}
    if(a==='share'){try{await navigator.clipboard.writeText(location.href);notify('Link copied')}catch{prompt('Copy link',location.href)}}
    if(a==='markdown'||a==='pdf'){
      const check=await request('data?version='+model.version);
      if(check.page){location.reload();return}
      if(a==='markdown')markdown();
      else{filter('');const closed=all('details:not([open])');closed.forEach(d=>d.open=true);window.print();closed.forEach(d=>d.open=false)}
    }
  }catch(error){notify(error.message)}
});
if(admin){
  login();window.onbeforeunload=e=>{if(dirty){e.preventDefault();e.returnValue=true}};
}else{
  refresh();window.onscroll=highlight;
  window.onpageshow=e=>{if(e.persisted)location.reload()};
  window.onkeydown=e=>{
    if(!model)return;
    if(e.key==='/'&&e.target.tagName!=='INPUT'){e.preventDefault();$('aside').classList.add('open');$('input').focus()}
    if(e.key==='Escape'){$('aside').classList.remove('open');filter('')}
    if(e.key==='Enter'&&e.target.type==='search')$('nav a:not([hidden])')?.click();
  };
  matchMedia('(max-width: 980px)').onchange=()=>model?.page.sections.forEach(s=>{if(s.nodes.length)$('#'+s.id+' .chart').innerHTML=diagram(s.nodes)});
}

