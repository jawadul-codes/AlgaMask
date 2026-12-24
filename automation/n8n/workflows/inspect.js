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
function pending() {
  return output({stage:'poll', status:'pending', http:202, code:'JOB_POLLING_TIMEOUT', retryable:true});
}
if (stage === 'poll' && (!Number.isFinite(s.deadline) || now >= s.deadline || s.polls > 40)) return pending();

function wait(target, minimum) {
  const raw = String(headers['retry-after'] ?? headers['Retry-After'] ?? '').trim();
  // Date.parse also accepts negative numbers and fractional seconds as dates.
  const date = /^[a-z]{3,9}[, ]/i.test(raw) ? Date.parse(raw) : NaN;
  const seconds = /^\d+$/.test(raw) ? Number(raw) : (date - now) / 1000;
  const delay = Math.max(minimum, Math.ceil(seconds || 0));
  if (target === 'poll' && (s.polls >= 40 || now + delay*1000 >= s.deadline)) {
    return pending();
  }
  if (target !== 'poll' && delay > 30) return fail('BACKEND_UNAVAILABLE', 503, true);
  return output({stage:target, delay});
}
if (!http || [429,502,504].includes(http)) {
  if (s.attempt < (['screening','preflight'].includes(stage) ? 1 : 2)) {
    s.attempt++;
    return wait(stage, stage === 'poll' ? 3 : s.attempt);
  }
  if (stage === 'poll') return pending();
  return fail(({screening:'SCREENING_TIMEOUT',preflight:'PREFLIGHT_TIMEOUT',
    result:'RESULT_RETRIEVAL_FAILED'})[stage] || 'BACKEND_UNAVAILABLE',503,true);
}
if (stage === 'report') {
  if (http !== 200 || !/^text\/html(?:\s*;|$)/i.test(headers['content-type']) ||
      typeof body !== 'string' || !uuid(s.run_id) || !new RegExp('\\bRun '+s.run_id+'(?=[\\s<]|$)').test(body) ||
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
const carriesOutput = value => value && ['result','formulations','report','recommendations'].some(
  key => value[key] != null && !(Array.isArray(value[key]) && !value[key].length));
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
    if (typeof data.can_run !== 'boolean' || !Array.isArray(data.messages) || data.messages.some(m=>typeof m !== 'string') || carriesOutput(data)) return invalid();
    s.preflight = data;
    if (!data.can_run) return output({http:200,status:'blocked',code:'PREFLIGHT_BLOCKED'});
    return next('screening');
  case 'screening':
    if (http === 202) {
      if (carriesOutput(data) || carriesOutput(data.job)
          || (data.job?.request && !sameRequest(s.formulation,data.job.request))
          || !uuid(data.job?.job_id) || !['running','queued'].includes(data.job.state)) return invalid();
      s.job_id = data.job.job_id;
      s.deadline = now + 120000;
      s.attempt = 0;
      s.stages.push(stage);
      return wait('poll',3);
    }
    if (!uuid(data.run_id) || !sameRequest(s.formulation,data.request) || !validScience(data)) return invalid();
    s.run_id = data.run_id;
    s.expected = data.request;
    s.submitted_status = data.status;
    return next('result');
  case 'poll':
    if (data.state !== 'completed' && carriesOutput(data)) return invalid();
    if (data.job_id !== s.job_id || (data.request && !sameRequest(s.formulation,data.request))) return invalid();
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
      || (s.submitted_status && s.submitted_status !== data.status)
      || !sameRequest(s.expected,request) || !sameRequest(s.formulation,request)
      || !validScience(data)) return invalid();
    s.result = data;
    s.screening_status = data.status;
    return next(s.include_report && data.status === 'report_ready' ? 'report' : null);
  }
  default: return invalid();
}

// RunRequest defaults. Only exclusions have set semantics.
function sameRequest(left, right) {
  const defaults = {experiment:'engineering_grid', algae:'blend', inclusion_pct:5, serving_g:45,
    exclusions:[], exclusion_mode:'verified_free_from', flavour:'cocoa-spice', protein_source:'auto',
    min_protein_g:null, max_energy_kcal:null, max_sugar_g:null};
  function canonical(input) {
    if (!input || typeof input !== 'object' || Array.isArray(input)
        || Object.keys(input).some(k=>!Object.hasOwn(defaults,k))) return null;
    const value = {...defaults,...input};
    if (!Array.isArray(value.exclusions) || value.exclusions.some(x=>typeof x !== 'string')) return null;
    value.exclusions = [...new Set(value.exclusions)].sort();
    for (const key of Object.keys(defaults)) {
      if ((typeof defaults[key] === 'number' || defaults[key] === null)
          && typeof value[key] === 'string' && value[key].trim() && Number.isFinite(Number(value[key]))) {
        value[key] = Number(value[key]);
      }
    }
    return JSON.stringify(value);
  }
  const a = canonical(left);
  return a !== null && a === canonical(right);
}
