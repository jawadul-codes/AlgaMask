// Execute actual exported JavaScript in isolation, without credentials or network calls.
const test = require('node:test');
const assert = require('node:assert/strict');
const flow = require(process.env.ALGAMASK_TEST_EXPORT || '../workflows/algamask-screening.json');
const id = '05569ccd-cc38-44b1-879c-24dbcc08e81b';
const formulation = {algae:'spirulina'};
const run = (name, json, prior) => new Function('$input','$','$runIndex','$execution','$workflow','$getWorkflowStaticData',
    flow.nodes.find(n=>n.name===name).parameters.jsCode)(
    {first:()=>({json})},()=>({all:()=>[{json:prior}]}),0,{id:'1'},flow,()=>({}))[0].json;
function inspect(stage, statusCode, body, extra = {}) {
  const prior = {request_id:id, formulation, stages:[], durations:{}, polls:0, retries:0,
    attempt:0, start:Date.now(), sent:Date.now(), stage, ...extra};
  return run('Inspect outcome and feasibility', {statusCode,body,headers:{}}, prior);
}
test('G01 backend unavailable after exhausted health attempts',()=>{
  assert.equal(inspect('health',0,null,{attempt:2}).code,'BACKEND_UNAVAILABLE');
});
test('E03 timed out submission repeats same key and recovers original pending job',()=>{
  const retry = inspect('screening',0,null);
  assert.equal(retry.request_id,id);
  assert.equal(retry.stage,'screening');
  assert.deepEqual(retry.formulation,formulation);
  const result = inspect('screening',202,{job:{job_id:id,state:'running',request:formulation}},retry);
  assert.equal(result.job_id,id);
  assert.equal(result.stage,'poll');
});
test('D11 reject malformed saved result',()=>{
  assert.equal(inspect('result',200,{}, {run_id:id,expected:formulation}).code,'INVALID_BACKEND_RESPONSE');
});
test('G13 stop incomplete jobs at attempt bound',()=>{
  const job = {job_id:id,state:'running',request:formulation};
  const result = inspect('poll',200,job,{polls:40,deadline:Date.now()+120000,job_id:id});
  assert.equal(result.status,'pending');
  assert.equal(result.code,'JOB_POLLING_TIMEOUT');
});
