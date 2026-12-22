// Paired Code-node checks. No HTTP, credentials or user data.
const {execFileSync}=require('node:child_process');
const sample=require('./science-fixture.cjs');
const current=require('../workflows/algamask-screening.json');
const original=JSON.parse(execFileSync('git',['show','d8b7e59:automation/n8n/workflows/algamask-screening.json']));
const id=sample().run_id;
const clock=Date.UTC(2026,1,1);
class Clock extends Date {static now(){return clock;}}
function probe(flow) {
  const scripts={};
  for(const node of flow.nodes.filter(x=>x.parameters.jsCode)) {
    scripts[node.name]=new Function('$input','$','$runIndex','Date',node.parameters.jsCode);
  }
  function call(name,json,s) {
    const out=scripts[name]({first:()=>({json})},()=>({all:()=>[{json:s}]}),0,Clock)[0].json;
    return out.code || (out.delay ? 'wait '+out.delay : out.status || out.stage);
  }
  const state={run_id:id,job_id:id,request_id:id,durations:{},sent:clock,deadline:clock+120000,
    stage:'result',stages:[],attempt:0,retries:0,polls:1,include_report:false};
  function inspect(data,patch={},statusCode=200,headers={}) {
    return call('Inspect outcome and feasibility',{body:data,statusCode,headers},
      {...state,expected:data.request,formulation:data.request,...patch});
  }
  const empty={...sample(),formulations:[],timeline:[],evidence:[],impact:{},interpretation:{}};
  const bad=sample();
  bad.formulations[0].ingredients=[];
  bad.impact.nutrition[bad.formulations[0].id]={};
  const failed={...bad,status:'generation_failed'};
  const sorted=sample();
  sorted.request.exclusions=['milk','soy'];
  const envelope={request_id:id,formulation:{x:'\u09ac'.repeat(6000)}};
  return {
    empty:inspect(empty),incomplete:inspect(bad),contradiction:inspect(failed),
    reordered:inspect(sorted,{formulation:{...sorted.request,exclusions:['soy','milk','soy']}}),
    oversized:call('Validate envelope',{headers:{'content-type':'application/json'},body:envelope}),
    late:inspect({job_id:id,state:'completed',request:{}},{stage:'poll',deadline:clock-1}),
    retryAfter:inspect({},{stage:'poll'},429,{'retry-after':'60'}),
    ready:inspect(sample()),noMatch:inspect(sample('empty')),generationFailed:inspect(sample('failed'))
  };
}
const expected={empty:'INVALID_BACKEND_RESPONSE',incomplete:'INVALID_BACKEND_RESPONSE',
  contradiction:'INVALID_BACKEND_RESPONSE',reordered:'completed',oversized:'INVALID_REQUEST',
  late:'JOB_POLLING_TIMEOUT',retryAfter:'wait 60',ready:'completed',noMatch:'completed',generationFailed:'completed'};
const before=probe(original), after=probe(current);
console.log(JSON.stringify({method:'simulated exported JavaScript nodes, fixed clock',baseline:'d8b7e59',expected,before,after},null,2));
require('node:assert/strict').deepEqual(after,expected);
