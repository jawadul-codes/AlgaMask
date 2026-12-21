// Each HTTP attempt passes through Dispatch once. Explicit run indices avoid
// following item links across multiple loop iterations or different branches.
const s = JSON.parse(JSON.stringify($('Dispatch').all(0, $runIndex)[0].json));
const {statusCode: http, headers = {}, body} = $input.first().json;
const stage = s.stage;
const now = Date.now();
s.durations[stage] = (s.durations[stage] || 0) + now - s.sent;
const uuid = id => typeof id === 'string' && /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(id);
const output = fields => [{json: {...s, ...fields}}];
function fail(code, status = 503, retryable = false) {
  if (stage === 'report') return output({status:'partial', code:'REPORT_RETRIEVAL_FAILED', http:200, retryable});
  return output({status:'failed', code, http:status, retryable});
}
function next(target) {
  if (!s.stages.includes(stage)) s.stages.push(stage);
  return output(target ? {stage:target, attempt:0} : {status:'completed', http:200});
}
function wait(target, minimum) {
  const raw = headers['retry-after'];
  const seconds = raw && !Number.isFinite(Number(raw)) ? (Date.parse(raw)-now)/1000 : Number(raw);
  const delay = Math.max(minimum, Math.ceil(seconds || 0));
  if (target === 'poll' && (s.polls >= 40 || now + delay*1000 >= s.deadline)) {
    return output({status:'pending', http:202, code:'JOB_POLLING_TIMEOUT', retryable:true});
  }
  if (delay > 30) return fail('BACKEND_UNAVAILABLE', 503, true);
  return output({stage:target, delay});
}
if (!http || [429,502,504].includes(http)) {
  if (s.attempt < (['screening','preflight'].includes(stage) ? 1 : 2)) {
    s.attempt++;
    s.retries++;
    return wait(stage, s.attempt);
  }
  return fail(({screening:'SCREENING_TIMEOUT',preflight:'PREFLIGHT_TIMEOUT',
    result:'RESULT_RETRIEVAL_FAILED'})[stage] || 'BACKEND_UNAVAILABLE',503,true);
}
if (stage === 'report') {
  if (http !== 200 || !/^text\/html\b/i.test(headers['content-type']) ||
      typeof body !== 'string' || !body.includes('Run '+s.run_id) ||
      !body.includes('<h2>Limitations</h2>') || !body.includes('Experimental screening only')) {
    return fail('REPORT_RETRIEVAL_FAILED');
  }
  s.report = {available:true, content_type:'text/html', path:'/runs/'+s.run_id+'/report'};
  return next();
}
let data = body;
try {
  if (typeof body === 'string') data = JSON.parse(body);
} catch {
  return fail('INVALID_BACKEND_RESPONSE',502);
}
if (http === 409) return fail('SUBMISSION_CONFLICT',409);
if (http === 400 || http === 422) {
  if (Array.isArray(data?.detail)) {
    s.validation = data.detail.map(e => ({field:e?.loc?.slice?.(0,2), type:e?.type}));
  }
  if (data?.detail?.preflight) s.preflight = data.detail.preflight;
  return fail('INVALID_REQUEST',422);
}
if (http !== 200 && !(stage === 'screening' && http === 202)) {
  if (uuid(data?.detail?.job?.job_id)) s.job_id = data.detail.job.job_id;
  if (data?.detail?.code === 'retrieval_unavailable') return fail('RETRIEVAL_UNAVAILABLE');
  return fail(({storage:'STORAGE_UNAVAILABLE', screening:'SCREENING_FAILED',
    poll:'SCREENING_FAILED', result:'RESULT_RETRIEVAL_FAILED'})[stage] || 'BACKEND_UNAVAILABLE');
}
const invalid = () => fail('INVALID_BACKEND_RESPONSE',502);
if (!data || typeof data !== 'object') return invalid();
switch (stage) {
  case 'health':
    if (data.status !== 'ok') return invalid();
    if (data.mode !== 'development') return fail('UNSUPPORTED_RUNTIME');
    if (!['ready','not_loaded'].includes(data.retrieval)) return fail('RETRIEVAL_UNAVAILABLE');
    return next('storage');
  case 'storage':
    return data.status === 'ready' ? next('preflight') : fail('STORAGE_UNAVAILABLE');
  case 'preflight':
    if (typeof data.can_run !== 'boolean' || !Array.isArray(data.messages)) return invalid();
    s.preflight = data;
    if (!data.can_run) return output({http:200,status:'blocked',code:'PREFLIGHT_BLOCKED'});
    return next('screening');
  case 'screening':
    if (http === 202) {
      if (!uuid(data.job?.job_id) || !['running','queued'].includes(data.job.state)) return invalid();
      s.job_id = data.job.job_id;
      s.deadline = now + 120000;
      s.attempt = 0;
      s.stages.push(stage);
      return wait('poll',3);
    }
    if (!uuid(data.run_id)) return invalid();
    s.run_id = data.run_id;
    s.expected = data.request;
    s.screening_status = data.status;
    return next('result');
  case 'poll':
    if (data.job_id !== s.job_id) return invalid();
    if (['running','queued'].includes(data.state)) {
      s.attempt = 0;
      return wait('poll',3);
    }
    if (['interrupted','failed'].includes(data.state)) return fail('SCREENING_FAILED');
    if (data.state !== 'completed') return invalid();
    s.run_id = s.job_id;
    s.expected = data.request;
    return next('result');
  case 'result': {
    const request = data.request;
    if (!request || !s.expected || data.run_id !== s.run_id || !['rag','rag_development'].includes(data.mode)
      || !['report_ready','generation_failed','insufficient_data'].includes(data.status)
      || (s.screening_status && s.screening_status !== data.status)
      || Object.keys(s.expected).some(k => JSON.stringify(s.expected[k]) !== JSON.stringify(request[k]))
      || Object.keys(s.formulation).some(k => JSON.stringify(s.formulation[k]) !== JSON.stringify(request[k])
         && !(typeof request[k] === 'number' && Number(s.formulation[k]) === request[k]))
      || !['formulations','timeline','limitations','evidence'].every(k => Array.isArray(data[k]))
      || !data.impact || !data.interpretation || data.timeline.some(t => t?.run_id !== data.run_id)
      || data.formulations.some(f => !f?.id || !Array.isArray(f.ingredients) || !data.impact.nutrition?.[f.id])) return invalid();
    s.result = data;
    s.screening_status = data.status;
    return next(s.include_report && data.status === 'report_ready' ? 'report' : null);
  }
  default: return invalid();
}
