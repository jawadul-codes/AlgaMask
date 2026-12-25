'use strict';
const $=s=>document.querySelector(s), all=s=>[...document.querySelectorAll(s)];
const esc=v=>String(v??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const button=(label,action,cls='')=>'<button class="'+cls+'" data-action="'+action+'">'+esc(label)+'</button>';
let generation=0, accessDirty=false, refreshing=false, lastGood=0, interval=30000;
let model, token='', timer, expiry, poll, busy=false, dirty=false;
const app=$('#app'), actions=$('#actions'), admin=document.body.dataset.mode==='admin';
function notify(text){
  $('#message').textContent=text;
  clearTimeout(timer); timer=setTimeout(()=>$('#message').textContent='',5000);
}
async function request(path,payload){
  const cycle=generation;
  const headers=token?{Authorization:'Bearer '+token}:{};
  if(payload) headers['Content-Type']='application/json';
  const response=await fetch('/docs/'+path,{headers,method:payload?'POST':'GET',body:JSON.stringify(payload),cache:'no-store',signal:AbortSignal.timeout(10000)});
  if(response.status===403){
    if(cycle===generation)closePage();
    throw Error('Publication closed');
  }
  if(!response.headers.get('content-type')?.includes('application/json'))throw Error('Expected the documentation API. Check backend routing.');
  const data=await response.json();
  if(!response.ok) throw Error(data.detail||'Request failed');
  return data;
}
function closePage(){
  generation++;
  app.hidden=actions.hidden=false;
  clearTimeout(poll); clearTimeout(expiry); model=null; actions.replaceChildren();
  $('#progress').value=0;
  app.innerHTML='<div class="loading"><h2>Not Available</h2>Publication closed or connection lost. <a href="/docs">Retry</a></div>';
  $('.loading a').href=location.href;
  $('.loading a').onclick=e=>{e.preventDefault();location.reload()};
}
function art(){
  let paths='';
  for(let i=0;i<43;i++){
    const y=8*i,x=142+68*Math.sin(i/6);
    paths+='<ellipse cx="'+x+'" cy="'+y+'" rx="82" ry="26" transform="rotate('+(-35+i*.8)+' '+x+' '+y+')" stroke-width="1.25" stroke="'+(i%6?'#91cf99':'#ddff8c')+'"/>';
  }
  return '<svg aria-hidden="true" class="art" viewBox="0 0 320 360" fill="none">'+paths+'</svg>';
}
function formatted(body){
  return esc(body).replace(/^\*\*(.+?)\*\*$/gm,'<strong>$1</strong>');
}
function content(s){
  if(s.id==='analytics')return '<p>Review the implemented services, configured screening resources and recorded activity for this API instance. Recent successful checks appear alongside the capabilities.</p>';
  const [intro,...steps]=s.body.split('\n\n');
  if(!s.nodes.length||steps.length!==s.nodes.length)
    return '<div class="copy">'+formatted(s.body)+'</div>'+(s.nodes.length?'<div class="extra chart">'+diagram(s.nodes)+'</div>':'');
  return '<div class="copy">'+formatted(intro)+'</div><p class="muted legend">↓ Next step on the main path · Expand for conditions and alternatives</p><ol class="steps">'+
    s.nodes.map((label,i)=>'<li><details><summary>'+esc(label)+'</summary><p>'+formatted(steps[i])+'</p></details></li>').join('')+'</ol>';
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
  return '<h3>'+esc(page.team)+'</h3>'+(page.people.length?'':'<p class="muted">No public profiles in this edition.</p>')+'<div class="cards">'+page.people.map(p=>'<article class="card">'+portrait(p)+'<h3>'+esc(p.name)+'</h3><p>'+esc(p.role)+'</p><p>'+esc(p.contribution)+'</p><a href="mailto:'+esc(p.email)+'">'+esc(p.email)+'</a></article>').join('')+'</div>';
}
const metric=(n,label)=>'<div class="metric"><strong class="'+(n==null?'unknown':'')+'">'+esc(n??'Unknown')+'</strong><span>'+label+'</span></div>';
const line=(name,status,future=false)=>'<div class="bar"><span>'+esc(name)+'</span><span class="badge '+(future?'future':'')+'">'+esc(status)+'</span></div>';
  function features(l){
    const has=path=>l.routes.some(r=>r.path===path);
    const registered=path=>has(path)?'Implemented · route registered':'Unavailable';
    return [
      ['Algae and blend screening',registered('/runs')],
      ['Nutrition targets and exclusions',registered('/runs/preflight')],
      ['Protein source selection','Implemented · 90-option development grid'],
      ['Recipe comparisons','Implemented · up to 3 candidates and matched controls'],
      ['Fixed spirulina experiment','Implemented · development screening'],
      ['Saved runs and printable reports',registered('/runs/{run_id}/report')],
      ['Tasting notes','Implemented · browser-local notes'],
      ['Scientific evidence retrieval','Implemented · local RAG'],
      ['Hybrid ranking and reranking','Implemented · optional cached cross-encoder'],
      ['Citation validation and six-role orchestration','Implemented · bounded correction'],
      ['Local LLM · Ollama','Implemented · optional Llama 3.2 selection'],
      ['Research MCP','Implemented · local tool server'],
      ['n8n automation','Implemented · self-hosted workflow'],
      ['Smart Sourcing','Implemented · simulated prices and stock'],
      ['History and analytics',l.analytics]
    ].map(([name,value])=>line(name,value,!value.startsWith('Implemented')&&/unknown|concept|pending|optional|unavailable|not configured|disabled|development/i.test(value))).join('');
  }
function analytics(l){
  const date=value=>value?new Date(value).toLocaleString():'Unknown';
  const {ollama,mcp,n8n}=l.integrations;
  const rows=[
    ['API '+l.api,'Responding · '+l.mode],
    ['Retrieval policy',l.retrievalPolicy],
    ['Scientific evidence retrieval','Implemented · local RAG'],
    ['Explanation provider','Implemented · extractive and local LLM'],
    ['Ollama','Implemented · optional local inference'],
    ['MCP','Implemented · local tool server'],
    ['n8n','Implemented · self-hosted workflow'],
    ['Screening gateway','Implemented · optional integration'],
    ['Analytics dashboard','Implemented · history summaries'],
    ['Screening policy',l.policy]
  ];
  if(l.dataset)rows.push(['Configured dataset',l.dataset]);
  if(l.index)rows.push(['Configured index',l.index]);
  if(l.stats){
    rows.push(['Saved runs',l.stats.runs]);
    for(const [state,count] of Object.entries(l.stats.jobs))rows.push(['Jobs · '+state,count]);
    if(l.stats.latest)rows.push(['Last job event',date(l.stats.latest)]);
  }
  if(l.verifiedPreviously)rows.push(['Prior inference','Verified in this process']);
  if(l.workflowVerified)rows.push(['Last workflow verification',date(l.workflowVerified)]);
  if(l.gatewayVerified)rows.push(['Last integrated verification',date(l.gatewayVerified)]);
  for(const [name,item,pattern] of [['Ollama',ollama,/^Model (available|loaded)/],['MCP',mcp,/^Protocol verified · five tools discovered$/],['n8n',n8n,/^Runtime reachable$/]]){
    if(item?.checked&&Date.now()-Date.parse(item.checked)<=90000&&pattern.test(item.status))rows.push([name+' · last check',item.status+' · '+date(item.checked)]);
  }
  return rows.map(([name,status])=>line(name,status)).join('');
}
function requestFields(route){
  return (route.fields||[]).map(f=>f.name+' ('+f.kind+', '+(f.required?'required':'optional')+')');
}
function endpoints(l){
  return l.routes.map(r=>{
    const fields=requestFields(r);
    const list=fields.length?'<h4>Request body</h4><ul>'+fields.map(f=>'<li>'+esc(f)+'</li>').join('')+'</ul>':'';
    return '<details><summary><b>'+esc(r.method)+'</b> '+esc(r.path)+'</summary><p>'+esc(r.summary)+'<br>Inputs · '+esc([r.body,...r.inputs].filter(Boolean).join(', ')||'None')+'<br>Response · '+esc(r.result||'See schema')+'<br>Declared HTTP responses · '+esc(r.responses.join(', '))+'</p>'+list+'</details>';
  }).join('')+'<a href="/api/docs" target="_blank" rel="noopener">Open interactive API schemas ↗</a>';
}
// Extensions render trusted templates. Text from the editor must always be escaped.
const results=[
  ['Policy','Recall@3','MRR','p95 ms'],
  ['Dense','55/56','.9653','19.98'],
  ['Hybrid','55/56','.9777','17.74'],
  ['Hybrid + reranking','56/56','1','195.46']
];
const trace=[['Profile',0.096],['Retrieval',157.472],['Chemistry',0.973],['Recipe',27.569],['Critic',1.696],['Impact',1.502]];
const paths=[
  ['Direct screening', ['Flutter web','FastAPI','LangGraph','SQLite'], 'The service validates the brief before screening. The saved result supplies the report and history.'],
  ['Optional local gateway', ['POST /runs','n8n','Private worker','MCP get_run'], 'The worker saves the result in shared storage. The gateway reads it back through MCP.']
];
function architecture(){
  return '<div class="route-map"><h3>Two paths for one brief</h3>'+
    paths.map(([name,steps,description])=>'<h4>'+name+'</h4><ol>'+
      steps.map(step=>'<li>'+step+'</li>').join('')+'</ol><p>'+description+'</p>').join('')+
    '<a href="#gateway">Gateway setup</a> &middot; <a href="#analytics">Check live status</a></div>';
}
const plugins={
  architecture,
  scale:()=>'<table><caption>dev.11 retrieval · 56 development queries</caption>'+results.map((row,i)=>{
    const tag=i?'td':'th';
    return '<tr>'+row.map(cell=>'<'+tag+'>'+cell+'</'+tag+'>').join('')+'</tr>';
  }).join('')+'</table><h3>One cold extractive run · stage time</h3>'+
    trace.map(([name,ms])=>'<div class="bar"><span>'+name+'</span><meter min="0" max="160" value="'+ms+'" aria-label="'+name+' milliseconds"></meter><span>'+ms+' ms</span></div>').join('')+
    '<p class="muted">benchmarks/orchestration/integrity_after.json · cold trace, CPU. Stage times exclude setup.</p>',
  team:()=>team(model.page),contributors:()=>'<a href="#team">View the team ↑</a>',
  visualization:()=>'<a href="https://github.com/jawadul-codes/AlgaMask/blob/main/docs/DATA_VISUALIZATION.md#run-and-demonstrate" rel="noopener noreferrer">Open the Flutter analytics walkthrough ↗</a>',
  overview:()=>'<a href="#demo">See the demo steps</a>',
  traction:()=>'<a href="#features">Inspect implemented features ↓</a>',
  features:()=>features(model.live)+'<p class="muted">Screening policy · '+esc(model.live.policy)+'<br>Dataset · '+esc(model.live.dataset||'Not loaded')+'<br>Evidence index · '+esc(model.live.index||'Not loaded')+'</p>',analytics:()=>analytics(model.live),api:()=>endpoints(model.live),
  changes:()=>line('Documentation edition',model.version)+line('API version',model.live.api)
};
function render(){
  const p=model.page;
  actions.innerHTML=button('Share','share')+button('Markdown','markdown')+button('PDF','pdf','primary');
  const groups=[];
  for(const section of p.sections){
    if(groups.at(-1)?.name!==section.group)groups.push({name:section.group,items:[]});
    groups.at(-1).items.push(section);
  }
  const links=groups.map(g=>'<details open><summary>'+esc(g.name)+'</summary>'+
    g.items.map(s=>'<a href="#'+s.id+'">'+esc(s.title)+'</a>').join('')+'</details>').join('');
  app.innerHTML='<div class="layout"><aside id="contents"><input type="search" maxlength="160" aria-label="Search guide" placeholder="Search guide    /"><p id="matches" role="status"></p><nav aria-label="Contents">'+links+'</nav></aside><main>'+
    '<div class="hero">'+art()+'<small>Food science &nbsp; / &nbsp; FoodSphere AI 2026</small><h1>'+esc(p.headline)+'</h1><p>'+esc(p.intro)+'</p>'+'<div class="paths">'+button('Explore the demo ↓','demo')+'<a href="#architecture">Architecture</a><a href="#features">Feature matrix</a><a href="#analytics">System status</a></div></div>'+
    '<div class="metrics"></div><div class="row sync"><p class="muted" id="sync"></p>'+
    (admin?'':button('Refresh','refresh')+'<select id="interval" aria-label="Automatic refresh"><option value="30000">30 seconds</option><option value="60000">1 minute</option></select>')+'</div><p id="empty" hidden>No matching sections.</p>'+
    p.sections.map((s,i)=>'<section id="'+s.id+'"><small>'+esc(s.group)+' &nbsp; / &nbsp; '+String(i+1).padStart(2,'0')+'</small><h2>'+esc(s.title)+(admin?'':button('Copy link','copy','copylink'))+'</h2>'+content(s)+
      '<div class="extra plugin">'+(Object.hasOwn(plugins,s.id)?plugins[s.id]():'')+'</div></section>').join('')+'</main></div>'+button('↑ Top','top','top');
  $('input[type=search]').oninput=filter;
  if(!admin){
    $('#interval').value=interval;
    $('#interval').onchange=e=>{interval=Number(e.target.value);refresh()};
  }
  app.querySelector('nav').onclick=e=>{
    if(e.target.closest('a')){drawer(false);filter('')}
  };
  sync();
  if(location.hash)document.getElementById(location.hash.slice(1))?.scrollIntoView();
  highlight();
}
function drawer(open){
  $('aside')?.classList.toggle('open',open);
  $('#menu').setAttribute('aria-expanded',String(open));
  $('aside').onfocusout=e=>{
    if(e.relatedTarget&&!$('aside').contains(e.relatedTarget)&&e.relatedTarget.id!=='menu'){
      $('aside').classList.remove('open');
      $('#menu').setAttribute('aria-expanded','false');
    }
  };
  if(open)$('input[type=search]').focus();
  else if(matchMedia('(max-width:760px)').matches)$('#menu').focus();
}
function filter(reset){
  const input=$('input[type=search]');
  if(reset==='')input.value='';
  const q=input.value.toLowerCase().trim();
  all('mark').forEach(m=>{const p=m.parentNode;m.replaceWith(m.textContent);p.normalize()});
  let count=0;
  all('main section').forEach(s=>{
    const match=s.textContent.toLowerCase().includes(q);
    s.hidden=!match; $('nav a[href="#'+s.id+'"]').hidden=!match;
    if(!match)return;
    count++;
    if(!q)return;
    const walk=document.createTreeWalker(s,NodeFilter.SHOW_TEXT), nodes=[];
    while(walk.nextNode())nodes.push(walk.currentNode);
    for(const node of nodes){
      if(!node.parentElement.closest('svg,button')&&node.data.toLowerCase().includes(q)){
        const mark=document.createElement('mark');
        const tail=node.splitText(node.data.toLowerCase().indexOf(q));
        tail.splitText(Math.min(q.length,tail.length));
        tail.replaceWith(mark);mark.append(tail);
        const detail=mark.closest('details');if(detail)detail.open=true;
      }
    }
  });
  for(const d of all('nav details')){
    d.hidden=!d.querySelector('a:not([hidden])');
    if(q)d.open=true;
  }
  $('#matches').textContent=q?(count?count+' matching sections':'No matching sections'):'';
  $('#empty').hidden=!!count;
}
function highlight(){
  if(!$('.top')||app.hidden)return;
  $('.top').hidden=scrollY<480;
  $('#progress').value=scrollY/Math.max(1,document.documentElement.scrollHeight-innerHeight);
  const current=all('main section').filter(x=>!x.hidden&&x.getBoundingClientRect().top<=140).at(-1);
  for(const a of all('nav a')){
    const active=a.hash==='#'+current?.id;
    if(active&&!a.classList.contains('active')){
      const aside=$('aside');
      if(a.offsetTop<aside.scrollTop+60||a.offsetTop>aside.scrollTop+aside.clientHeight-40)
        aside.scrollTop=a.offsetTop-aside.clientHeight/2;
    }
    a.classList.toggle('active',active);
    if(active)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current');
  }
}
function sync(){
  const l=model.live;
  $('.metrics').innerHTML=metric(l.grid,'Grid options')+metric(l.notes,'Manifest notes')+metric(l.stats?.runs,'Saved runs');
  $('#sync').textContent='Updated '+new Date(model.now).toLocaleTimeString()+' · '+l.mode+' mode · '+l.routes.length+' API operations · Edition '+model.version;
  for(const id of ['features','analytics']){const target=$('#'+id+' .plugin');if(target)target.innerHTML=plugins[id]();}
  if($('input[type=search]').value)filter();
}
async function refresh(){
  if(refreshing||document.hidden)return;
  const cycle=generation, started=Date.now();
  refreshing=true;
  clearTimeout(poll);
  try{
    const data=await request('data?version='+(model?.version||0));
    if(cycle!==generation||document.hidden)return;
    if(!data.visible||(!model&&!data.page))return closePage();
    model={...model,...data};
    lastGood=Date.now();
    clearTimeout(expiry);
    if(data.expires){
      const delay=Date.parse(data.expires)-Date.parse(data.now)-(Date.now()-started);
      if(!(delay>0))return closePage();
      if(delay<2147483647)expiry=setTimeout(closePage,Math.max(0,delay));
    }
    app.hidden=actions.hidden=false;
    if(data.page)render();else sync();
  }catch{
    if(cycle!==generation||document.hidden)return;
    if(model&&Date.now()-lastGood<120000){
      try{
        const access=await request('access');
        if(cycle!==generation||document.hidden)return;
        if(model&&access.visible&&access.version===model.version&&!access.expires){
          app.hidden=actions.hidden=false;
          sync();
          $('#sync').textContent+=' · Stale data. Refresh to retry.';
          return;
        }
      }catch{}
    }
    if(cycle===generation&&!document.hidden)closePage();
  }finally{
    refreshing=false;
    if(!document.hidden){
      if(cycle!==generation&&app.hidden)refresh();
      else if(model)poll=setTimeout(refresh,interval);
    }
  }
}
function markdown(){
  const p=model.page;
  const parts=['# '+p.headline,p.intro,$('#sync').textContent];
  for(const s of p.sections){
    parts.push('## '+s.title,s.body,s.nodes.join(' → '));
    if(s.id==='architecture')for(const [name,steps,description] of paths)parts.push('### '+name,steps.join(' -> '),description);
    if(s.id==='visualization')parts.push(document.querySelector('#visualization .plugin a').href);
    if(s.id==='scale')parts.push([results[0],results[0].map(()=>'---'),...results.slice(1)].map(row=>'| '+row.join(' | ')+' |').join('\n'),'Cold stage times · benchmarks/orchestration/integrity_after.json');
    if(s.id==='team')parts.push(p.team,...p.people.map(m=>'- '+m.name+' · '+m.role+' · '+m.email+' · '+(m.contribution||'')));
    else if(s.id==='api')parts.push(...model.live.routes.map(r=>'- '+r.method+' '+r.path+' — '+r.summary+' ('+[r.body,...r.inputs].filter(Boolean).join(', ')+') → '+r.result+' (HTTP '+r.responses.join(', ')+')'+requestFields(r).map(f=>'\n  - '+f).join('')));
    else parts.push(...all('#'+s.id+' .bar').map(el=>'- '+el.firstChild.textContent+' · '+el.lastChild.textContent));
  }
  const link=document.createElement('a');
  link.href=URL.createObjectURL(new Blob([parts.filter(Boolean).join('\n\n').replaceAll('<','&lt;').replaceAll('\\','\\\\').replaceAll('[','\\[').replaceAll(']','\\]')],{type:'text/markdown'}));
  link.download='AlgaMask-guide.md';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),5000);
}
function login(){
  token='';model=null;dirty=false;accessDirty=false;app.oninput=null;actions.replaceChildren();$('#menu').hidden=true;
  app.innerHTML='<main><form class="panel login"><small>AlgaMask / Publishing</small><h1>Editor sign in</h1><label>Admin or super admin key<input id="key" type="password" required autocomplete="off"></label><button class="primary">Open editor</button></form></main>';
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
  app.innerHTML='<main class="edit"><small>'+esc(model.role)+' / Publication studio</small><h1>Field guide editor</h1><p id="status"></p>'+
    '<div class="panel"><h2>Public access</h2><label>Visibility<select id="mode"><option value="off">Off · close now</option><option value="on">On · always available</option><option value="scheduled">Scheduled</option></select></label>'+
    '<div id="window"><p>Dhaka time (UTC+6). The end minute is included.</p><label>Start<input type="datetime-local" id="start" value="'+local(a.start)+'"></label><label>End<input type="datetime-local" id="end" value="'+local(new Date(Date.parse(a.end)-60000).toISOString())+'"></label>'+
    '<label>Or set duration in hours<input type="number" min="1" max="87600" id="duration" placeholder="From start time"></label></div>'+button('Apply access only','access','primary')+'</div>'+
    '<div class="panel"><h2>Edition history</h2><div id="history"></div>'+button('Refresh default sections','defaults')+button('Discard unsaved edits','discard')+
    '<p>Refresh updates untouched original sections in the saved draft and adds missing topics. Review before publishing.</p></div>'+
    '<p>Use **bold** on a separate line for a subheading. For expandable steps, put a blank line between the introduction and each step description. Click text to edit it in place. Drag a section handle or use the arrows to reorder. Publishing replaces the public edition and keeps the current access settings.</p>'+
    '<div class="hero"><h2><span contenteditable="plaintext-only" id="headline">'+esc(p.headline)+'</span></h2><p contenteditable="plaintext-only" id="intro">'+esc(p.intro)+'</p></div><div id="blocks"></div>'+button('Add section','add')+'</main>';
  for(const id of ['headline','intro']){
    const field=$('#'+id);
    field.setAttribute('role','textbox');
    field.setAttribute('aria-label',id==='headline'?'Guide headline':'Introduction');
  }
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
  accessDirty=false;
  app.oninput=e=>{
    if(e.target.closest('#window,#mode'))accessDirty=true;
    else if(e.target.closest('.edit'))dirty=true;
  };
}
function status(){
  const access=model.access, now=Date.parse(model.now);
  const next=access.mode==='scheduled'?[access.start,access.end].find(t=>Date.parse(t)>now):null;
  $('#history').innerHTML=model.history.map(h=>'<div class="bar"><span>Edition '+h.version+' · '+esc(h.created?local(h.created).replace('T',' ')+' Dhaka · '+h.role:'Original archive')+
    (h.restored_from?' · Restored from '+h.restored_from:'')+'</span>'+(h.version===model.version?'Current':button('Restore edition '+h.version,'restore'))+'</div>').join('')||'<p>No previous editions archived.</p>';
  $('#status').textContent='Public access '+(model.visible?'open':'closed')+' · '+model.access.mode+' · Edition '+model.version+' · Revision '+model.revision+
    (next?' · Next change '+local(next).replace('T',' ')+' Dhaka (UTC+6)':' · No scheduled change');
}
function field(label,name,value){
  return '<label>'+label+'<input class="'+name+'" value="'+esc(value)+'"></label>';
}
function person(p){
  const el=document.createElement('div');el.className='card person';
  el.innerHTML=portrait(p)+'<label>Portrait<input type="file" accept="image/jpeg,image/png,image/webp"></label>'+field('Full name','name',p.name)+field('Role','role',p.role)+field('Public email','email',p.email)+field('Contribution','contribution',p.contribution)+
    button('Remove photo','unphoto')+button('Move up','up')+button('Move down','down')+button('Remove member','remove');
  el.dataset.photo=p.photo;
  el.querySelector('[type=file]').onchange=async e=>{
    const file=e.target.files[0];if(!file)return;
    try{
      if(!['image/jpeg','image/png','image/webp'].includes(file.type)||file.size>10000000)throw Error();
      const img=await createImageBitmap(file);
      const side=Math.min(img.width,img.height),c=document.createElement('canvas');
      c.width=c.height=320;c.getContext('2d').drawImage(img,(img.width-side)/2,(img.height-side)/2,side,side,0,0,320,320);img.close();
      dirty=true;el.dataset.photo=c.toDataURL('image/jpeg',.84);
      el.querySelector('.portrait').outerHTML=portrait({photo:el.dataset.photo,name:''});
    }catch{notify('Use a valid portrait up to 10 MB.')}
  };
  $('.cards').append(el);
}
let dragged;
function block(s){
  const el=document.createElement('section');el.className='panel';el.dataset.id=s.id;
  el.innerHTML='<div class="row"><button draggable="true" aria-label="Move section by dragging">⠿ Move</button>'+button('↑','up')+button('↓','down')+(s.id.startsWith('extra-')?button('Remove','remove'):'')+'</div>'+
    field('Navigation group','group',s.group)+'<h2><span contenteditable="plaintext-only">'+esc(s.title)+'</span></h2><div class="copy" contenteditable="plaintext-only">'+esc(s.body)+'</div>'+
    (s.nodes.length?field('Steps separated by |','nodes',s.nodes.join(' | '))+'<div class="chart">'+diagram(s.nodes)+'</div>':'')+
    (s.id==='team'?field('Team name (optional)','team',model.page.team)+'<p>Only publish portraits and emails with permission.</p><div class="cards"></div>'+button('Add member','member'):'');
  for(const field of el.querySelectorAll('[contenteditable]')){
    field.setAttribute('role','textbox');
    field.setAttribute('aria-label',field.matches('h2 span')?'Section title':'Section body');
  }
  for(const direction of ['up','down'])el.querySelector('[data-action='+direction+']').setAttribute('aria-label','Move section '+direction);
  $('#blocks').append(el);
  if(s.id==='team')model.page.people.forEach(person);
  if(s.nodes.length)el.querySelector('.nodes').oninput=e=>el.querySelector('.chart').innerHTML=diagram(e.target.value.split('|').map(n=>n.trim()).slice(0,12));
  el.ondragstart=e=>{if(e.target.draggable){dragged=el;e.dataTransfer.setData('text/plain',s.id)}};
  el.ondragend=()=>dragged=null;
  el.ondragover=e=>e.preventDefault();
  el.ondrop=e=>{e.preventDefault();if(dragged&&dragged!==el){el.before(dragged);dirty=true}dragged=null};
}
function collect(){
  return {headline:$('#headline').innerText,intro:$('#intro').innerText,team:$('.team').value,
    people:all('.person').map(el=>({name:el.querySelector('.name').value,role:el.querySelector('.role').value,email:el.querySelector('.email').value,contribution:el.querySelector('.contribution').value,photo:el.dataset.photo})),
    sections:all('#blocks section').map(el=>({id:el.dataset.id,title:el.querySelector('h2').innerText,body:el.querySelector('.copy').innerText,group:el.querySelector('.group').value,nodes:el.querySelector('.nodes')?.value.split('|').map(n=>n.trim())||[]}))};
}
async function save(action,version){
  if(busy)return;
  const payload={action,revision:model.revision,version};
  if(action==='access'){
    const mode=$('#mode').value;
    if(mode==='scheduled'&&['#start','#end','#duration'].some(id=>!$(id).checkValidity()||(id!=='#duration'&&!$(id).value)))
      throw Error('Check the Dhaka dates and duration.');
    payload.access=mode==='scheduled'?{mode,start:utc($('#start').value),end:new Date(Date.parse(utc($('#end').value))+60000).toISOString()}:{...model.access,mode};
  }else if(action==='publish'||action==='draft'){
    payload.page=collect();
    if(action==='publish'&&!confirm('Publish this edition, including all team contacts, under the current access settings?'))return;
  }
  busy=true;
  app.inert=true;actions.inert=true;notify('Saving…');
  try{
    model=await request('admin/state',payload);
    if(action==='refresh')editor();else status();
    if(action==='access')accessDirty=false;else dirty=false;
    notify({refresh:'Draft refreshed. Review before publishing.',rollback:'Edition restored. Draft retained.',draft:'Draft saved',publish:'Edition published',access:'Access updated'}[action]);
  }finally{busy=false;app.inert=false;actions.inert=false}
}
document.addEventListener('click',async e=>{
  const b=e.target.closest('button');if(!b)return;
  const a=b.dataset.action,el=b.closest('.person,section');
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
      actions.querySelector('button').focus();
      actions.querySelector('button').onclick=()=>{
        model=original;
        app.replaceChildren(saved);
        $('#menu').hidden=true;
        actions.innerHTML=controls;
        actions.querySelector('[data-action=preview]').focus({preventScroll:true});
        window.scrollTo(0,scroll);
      };
    }
    if(['draft','publish','access'].includes(a))await save(a);
    if(a==='discard'&&confirm('Discard all unsaved edits and reload the saved draft?')){
      model=await request('admin/state');dirty=false;editor();
    }
    if(a==='defaults'||a==='restore'){
      if(dirty||accessDirty)return notify('Save or discard edits first.');
      if(a==='defaults'&&confirm('Update untouched defaults in the private draft?'))await save('refresh');
      if(a==='restore'&&confirm('Republish this edition including its contacts? The draft stays unchanged.'))
        await save('rollback',Number(b.textContent.split(' ').at(-1)));
    }
    if(a==='unphoto'){
      el.dataset.photo='';el.querySelector('[type=file]').value='';
      el.querySelector('.portrait').outerHTML=portrait({name:el.querySelector('.name').value});
      dirty=true;
    }
    if(a==='logout'&&!busy&&(!(dirty||accessDirty)||confirm('Discard unsaved edits?')))login();
    if(a==='member')person({name:'',role:'',email:'',photo:''});
    if(a==='add'){block({id:'extra-'+Date.now(),title:'New section',group:'Appendix',nodes:[],body:'Enter section text'});$('#blocks').lastChild.scrollIntoView()}
    if(a==='remove')b.closest('.person,section').remove();
    if(a==='up')el.previousElementSibling?.before(el);
    if(a==='down')el.nextElementSibling?.after(el);
    if(['member','add','remove','up','down'].includes(a))dirty=true;
    if(b.id==='menu'&&$('aside'))drawer(!$('aside').classList.contains('open'));
    if(a==='top'){filter('');window.scrollTo(0,0)}
    if(a==='refresh')await refresh();
    if(a==='copy'){
      const url=new URL(location.href);url.hash=el.id;
      try{await navigator.clipboard.writeText(url.href);notify('Section link copied')}catch{prompt('Copy link',url.href)}
    }
    if(a==='demo'){filter('');location.hash='demo';$('#demo').scrollIntoView()}
    if(!admin&&a==='share'){try{await navigator.clipboard.writeText(location.href);notify('Link copied')}catch{prompt('Copy link',location.href)}}
    if(!admin&&(a==='markdown'||a==='pdf')){
      const cycle=generation;
      const check=await request('access');
      if(!model||cycle!==generation||document.hidden||!check.visible)return;
      if(check.version!==model.version){location.reload();return}
      if(a==='markdown')markdown();
      else{filter('');const closed=all('details:not([open])');closed.forEach(d=>d.open=true);window.print();closed.forEach(d=>d.open=false)}
    }
  }catch(error){notify(error.message)}
});
if(admin){
  login();window.onbeforeunload=e=>{if(dirty||accessDirty){e.preventDefault();e.returnValue=true}};
}else{
  refresh();window.onscroll=highlight;
  matchMedia('(max-width:760px)').onchange=e=>{
    // A queued viewport change must not steal focus after the search shortcut.
    if($('aside')&&(!e.matches||document.activeElement!==$('input[type=search]')))drawer(false);
  };
  document.onvisibilitychange=()=>{
    if(!document.hidden)return refresh();
    // Invalidate any response started before suspension. Recheck before showing cached content.
    generation++;
    clearTimeout(poll);
    app.hidden=actions.hidden=true;
  };
  window.onhashchange=()=>{if(model){if($('input[type=search]').value)filter('');document.getElementById(location.hash.slice(1))?.scrollIntoView()}};
  window.onpageshow=e=>{if(e.persisted)location.reload()};
  window.onkeydown=e=>{
    if(!model||app.hidden)return;
    if(e.key==='/'&&e.target.tagName!=='INPUT'){e.preventDefault();drawer(true)}
    if(e.key==='Escape'){drawer(false);filter('')}
    if(e.key==='Enter'&&e.target.type==='search')$('nav a:not([hidden])')?.click();
  };
  matchMedia('(max-width: 980px)').onchange=()=>model?.page.sections.forEach(s=>{const chart=$('#'+s.id+' .chart');if(chart)chart.innerHTML=diagram(s.nodes)});
}

