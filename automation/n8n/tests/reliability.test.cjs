const test = require('node:test');
const assert = require('node:assert/strict');
const flow = require('../workflows/algamask-screening.json');
const params = name => flow.nodes.find(n=>n.name===name).parameters;
const id = '05ca924f-d7c4-4d7b-ab6f-1f116872b314';
const now = Date.UTC(2026,1,1);
class Clock extends Date { static now() { return now; } }
function run(name,json,state) {
  const fn = new Function('$input','$','$runIndex','Date',params(name).jsCode);
  return fn({first:()=>({json})},()=>({all:()=>[{json:state}]}),0,Clock)[0].json;
}
const poll = {request_id:id,job_id:id,stage:'poll',sent:now-50,deadline:now+120000,
  stages:[],attempt:0,retries:0,polls:1,durations:{},formulation:{}};
const inspect = (state,body,statusCode=200,headers={}) =>
  run('Inspect outcome and feasibility',{body,statusCode,headers},state);

for (const symbol of ['x','\u754c','\u09ac','\u{1F33F}']) {
  test('UTF-8 byte boundary '+symbol,()=>{
    const body={request_id:id,formulation:{x:symbol.repeat(3500)}};
    body.formulation.x+='a'.repeat(16384-Buffer.byteLength(JSON.stringify(body)));
    const check=h=>run('Validate envelope',{body,headers:{'content-type':'application/json',...h}});
    assert.equal(check().stage,'health');
    assert.equal(check({'content-length':'16385'}).http,413);
    body.formulation.x+='x';
    for(const h of [{},{'content-length':'1'},{'transfer-encoding':'chunked'}]) assert.equal(check(h).http,413);
  });
}
test('canonical comparison follows backend defaults and set semantics',()=>{
  const same = (submitted,patch) => {
    const data = require('./science-fixture.cjs')();
    const request = {...data.request,...patch};
    const expected = {...data.request,...submitted};
    return inspect({...poll,stage:'result',run_id:id,formulation:expected,expected},
      {...data,request}).status==='completed';
  };
  const defaults = require('./science-fixture.cjs')();
  defaults.request = {...defaults.request,exclusions:[],algae:'blend',exclusion_mode:'verified_free_from'};
  assert.equal(inspect({...poll,stage:'result',run_id:id,expected:{}},defaults).status,'completed');
  assert.ok(same({exclusions:['soy','milk','milk'],serving_g:'45.0'},{exclusions:['milk','soy']}));
  for (const [k,v] of Object.entries({exclusions:['soy'],exclusion_mode:'verified_free_from',
    protein_source:'plant',min_protein_g:0,max_sugar_g:4,max_energy_kcal:210,serving_g:41,
    algae:'chlorella',flavour:'vanilla',inclusion_pct:7,experiment:'spirulina-proof-v1'})) assert.ok(!same({},{[k]:v}),k);
});
test('deadline applies to dispatch and completed responses',()=>{
  const done={job_id:id,state:'completed',request:{}};
  for(const offset of [120000,1,0,-1]) {
    const s={...poll,deadline:now+offset};
    const dispatched=run('Dispatch',s);
    const result=inspect(s,done);
    if(offset>0) assert.equal(result.stage,'result');
    else for(const item of [dispatched,result]) {
      assert.equal(item.http,202); assert.equal(item.job_id,id); assert.equal(item.request_id,id);
    }
  }
  assert.equal(run('Dispatch',{...poll,polls:40}).status,'pending');
  assert.equal(inspect({...poll,polls:40},done).stage,'result');
  assert.equal(inspect({...poll,polls:40},{...done,state:'running'}).status,'pending');
});
test('server delays, transient faults and retry exhaustion',()=>{
  for(const code of [429,502,504,0]) {
    for(const raw of ['60',new Date(now+60000).toUTCString()]) {
      assert.equal(inspect(poll,{},code,{'retry-after':raw}).delay,60);
    }
    for(const raw of [undefined,'bad','-1','0','1.5']) assert.equal(inspect(poll,{},code,{'retry-after':raw}).delay,3);
    for(const raw of ['120','2000']) assert.equal(inspect(poll,{},code,{'retry-after':raw}).http,202);
    assert.equal(inspect({...poll,attempt:2},{},code).status,'pending');
    assert.equal(inspect({...poll,deadline:now+1000},{},code).status,'pending');
  }
  for(const state of ['interrupted','failed']) assert.equal(inspect(poll,{job_id:id,state}).status,'failed');
});
test('all generated connections resolve and export excludes inline credentials',()=>{
  for (const node of flow.nodes.filter(n=>n.type==='n8n-nodes-base.httpRequest')) {
    const response=node.parameters.options.response.response;
    assert.equal(response.outputPropertyName,'body');
    assert.equal(response.fullResponse,true);
  }
  const names=new Set(flow.nodes.map(n=>n.name));
  for(const [source,outputs] of Object.entries(flow.connections)) {
    assert.ok(names.has(source));
    for(const edge of outputs.main.flat()) assert.ok(names.has(edge.node));
  }
  assert.equal(flow.connections['Route stage'].main.length,params('Route stage').numberOutputs);
  assert.doesNotMatch(JSON.stringify(flow),/X-AlgaMask-Key|ALGAMASK_WEBHOOK_SECRET/i);
});

test('recover from transient polling with one request identity and accurate counters',()=>{
  let s={...poll,polls:0};
  for (const status of [502,0,200]) {
    s=run('Dispatch',s);
    assert.equal(s.job_id,id);
    assert.equal(s.request_id,id);
    s=inspect(s,{job_id:id,state:'completed',request:{}},status);
  }
  assert.equal(s.stage,'result');
  assert.equal(s.polls,3);
  assert.equal(s.retries,2);
  assert.equal(s.run_id,id);
  const delayed=inspect({...poll,deadline:now+1000},{},429,{'retry-after':'60'});
  assert.equal(delayed.retries,0);
  assert.equal(delayed.status,'pending');
});
test('preflight and pending envelopes cannot carry scientific recommendations',()=>{
  assert.equal(inspect({...poll,stage:'preflight'},{messages:[],can_run:false,formulations:[{}]}).code,
    'INVALID_BACKEND_RESPONSE');
  for(const state of ['queued','running','interrupted','failed']) {
    const result=inspect(poll,{job_id:id,state,result:{status:'report_ready'}});
    assert.equal(result.code,'INVALID_BACKEND_RESPONSE');
    assert.equal(result.result,undefined);
  }
  assert.equal(inspect({...poll,stage:'screening'},
    {job:{job_id:id,state:'queued',request:{algae:'chlorella'}}},202).code,'INVALID_BACKEND_RESPONSE');
});
test('a rejected saved result cannot advertise scientific success',()=>{
  const sample=require('./science-fixture.cjs')();
  const submitted=inspect({...poll,stage:'screening',formulation:sample.request},sample);
  assert.equal(submitted.stage,'result');
  const rejected=inspect(submitted,{...sample,limitations:[]});
  assert.equal(rejected.code,'INVALID_BACKEND_RESPONSE');
  assert.equal(rejected.screening_status,undefined);
  assert.equal(rejected.result,undefined);
});
