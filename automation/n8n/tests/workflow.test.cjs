// Execute the exported Code nodes with isolated n8n inputs. These tests do
// not start n8n or claim to exercise authentication or the HTTP transport.
const test = require('node:test');
const assert = require('node:assert/strict');
const flow = require('../workflows/algamask-screening.json');
const node = name => flow.nodes.find(n => n.name === name);
const id = '05ca924f-d7c4-4d7b-ab6f-1f116872b314';
const formulation = {algae:'spirulina', exclusions:['milk'], serving_g:45};
const headers = {'content-type':'application/json', 'x-algamask-key':'private'};
function run(name, json, prior, store={}) {
  const evaluate = new Function('$input', '$', '$runIndex', '$execution', '$workflow', '$getWorkflowStaticData',
    node(name).parameters.jsCode);
  return evaluate({first:()=>({json})}, () => ({all:()=>[{json:prior}]}), 0,
    {id:'test'}, flow, () => store)[0].json;
}
const validate = (body, h=headers) => run('Validate envelope',{body,headers:h});
const initial = validate({request_id:id, formulation});
function inspect(state, body, statusCode=200, headers={}) {
  return run('Inspect outcome and feasibility',{body,statusCode,headers},run('Dispatch',state));
}
const at = stage => ({...initial,stage});
test('B04–B06, B09–B12 reject invalid envelopes without echoing header or input', () => {
  for (const body of [{formulation},{request_id:'bad',formulation},{request_id:id},
    {request_id:id,formulation,url:'http://example.invalid'}, {request_id:id,formulation,include_report:1},
    {request_id:id,formulation:{x:'q'.repeat(17000)}}]) {
    const result = validate(body);
    assert.equal(result.code,'INVALID_REQUEST');
    assert.doesNotMatch(JSON.stringify(result), /private|example.invalid/);
  }
  assert.equal(validate({request_id:id,formulation},{}).http,415);
});
test('G14–G15 retain at most 50 metadata records and discard credentials and payloads', () => {
  const store = {};
  const failed = inspect(at('screening'),{detail:{job:{job_id:id},message:'private'}},503);
  for(let i=0;i<51;i++) {
    const {response} = run('Build response',failed,null,store);
    assert.equal(response.error_code,'SCREENING_FAILED');
    assert.doesNotMatch(JSON.stringify(response),/private/);
  }
  assert.equal(store.history.length,50);
  assert.equal(store.history[0].job_id,id);
  assert.doesNotMatch(JSON.stringify(store),/private|spirulina/);
});
test('E08 and G09 terminal backend jobs cannot trigger a retry', () => {
  const response = inspect(at('screening'),{detail:{code:'generation_failed',job:{job_id:id}}},503);
  assert.equal(response.job_id,id);
  assert.equal(response.status,'failed');
  assert.equal(response.retryable,false);
  assert.ok(!flow.nodes.some(n=>n.parameters.url?.includes('/retry')));
});
test('D01, D12–15, H01–04 pass through the saved scientific payload', () => {
  const result = {run_id:id, request:formulation,mode:'rag_development',status:'report_ready',
    evidence:[{source_id:'paper-1',chunk_id:'source-1'}], formulations:[{id:'f',ingredients:[{grams:45}]}],
    timeline:['Profile','Retrieval','Chemistry','Recipe','Critic','Impact'].map(agent=>({agent,run_id:id})),
    limitations:['Experimental'],impact:{nutrition:{f:{per_serving:{protein_g:9}}}},interpretation:{title:'Study'}};
  const submitted = inspect(at('screening'),result);
  const retrieved = inspect(submitted,result);
  assert.equal(retrieved.stage,'report');
  assert.deepEqual(retrieved.result,result);
  for (const patch of [{mode:'mock'}, {impact:{}}, {run_id:'bad'}, {timeline:[{run_id:'bad'}]}]) {
    assert.equal(inspect(submitted,{...result,...patch}).code,'INVALID_BACKEND_RESPONSE');
  }
});
test('G02–G03 block mock, unavailable retrieval and storage', () => {
  assert.equal(inspect(initial,{status:'ok',mode:'mock'}).code,'UNSUPPORTED_RUNTIME');
  assert.equal(inspect(initial,{status:'ok',mode:'development',retrieval:'unavailable'}).code,'RETRIEVAL_UNAVAILABLE');
  assert.equal(inspect(at('storage'),{},503).code,'STORAGE_UNAVAILABLE');
});
test('C15 blocked preflight is terminal and preserves explanation', () => {
  const blocked = inspect(at('preflight'),{can_run:false,messages:['no evidence']});
  assert.equal(blocked.status,'blocked');
  assert.equal(blocked.screening_submitted,false);
  assert.deepEqual(blocked.preflight.messages,['no evidence']);
});
test('G04–G05, C14 and E03 retry only within the per-stage budget', () => {
  for (const [stage,code,limit] of [['preflight',0,1],['screening',504,1],['health',502,2],['storage',429,2]]) {
    let state = at(stage);
    for(let n=1;n<=limit;n++) {
      state = inspect(state,{},code,{'retry-after':'4'});
      assert.equal(state.delay,4);
      assert.equal(state.request_id,id);
      assert.deepEqual(state.formulation,formulation);
    }
    assert.equal(inspect(state,{},code).status,'failed');
  }
});
test('G06–G12 no retry for rejection, server failure or malformed JSON', () => {
  for (const code of [400,401,403,409,422,503,200]) {
    const state = inspect(at('screening'),code===200?'bad json':{},code);
    assert.equal(state.status,'failed');
    assert.equal(state.retries,0);
    if(code===409) assert.equal(state.code,'SUBMISSION_CONFLICT');
  }
});
test('D05–D10 queued → running → completed keeps job ID and bounds polling', () => {
  const job={job_id:id,state:'queued',request:formulation};
  assert.equal(inspect(at('screening'),{job:{}},202).code,'INVALID_BACKEND_RESPONSE');
  const pending=inspect(at('screening'),{job},202);
  assert.equal(pending.stage,'poll');
  const running=inspect(pending,{...job,state:'running'});
  assert.equal(inspect(running,{...job,state:'completed'}).run_id,id);
  assert.equal(inspect(running,{...job,state:'failed'}).code,'SCREENING_FAILED');
  assert.equal(inspect({...running,polls:39},job).status,'pending');
  assert.equal(inspect({...running,deadline:Date.now()},job).code,'JOB_POLLING_TIMEOUT');
});
test('D03–D04 and F03 retain actual outcomes and skip ineligible reports', () => {
  const result = {run_id:id, request:formulation,mode:'rag_development', evidence:[],
    formulations:[], timeline:[],limitations:['Experimental'],impact:{},interpretation:{}};
  for(const status of ['generation_failed','insufficient_data','report_ready']) {
    const data={...result,status};
    const state=inspect({...at('screening'),include_report:false},data);
    const done=inspect(state,data);
    assert.equal(done.status,'completed');
    assert.equal(done.screening_status,status);
    assert.deepEqual(done.result,data);
    assert.equal(inspect(state,{...data,request:{}}).code,'INVALID_BACKEND_RESPONSE');
  }
});
test('F04–F07 and F11 report errors preserve the already completed experiment', () => {
  const state = {...at('report'),run_id:id,result:{run_id:id}};
  const html='Experimental screening only. Run '+id+'<h2>Limitations</h2>';
  const h={'content-type':'text/html; charset=utf-8'};
  assert.equal(inspect(state,html,200,h).report.path,'/runs/'+id+'/report');
  for (const response of [inspect(state,html,404,h),inspect(state,html,200,{}),
    inspect(state,html.replace(id,'other'),200,h),inspect({...state,attempt:2},null,0)]) {
    assert.equal(response.status,'partial');
    assert.equal(response.result.run_id,id);
  }
});
