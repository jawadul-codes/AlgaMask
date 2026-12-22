// Count Unicode scalar values without Node globals in the Code sandbox.
function utf8Size(text) {
  let bytes = 0;
  for (const char of text) {
    const cp = char.codePointAt(0);
    bytes += cp < 128 ? 1 : cp < 2048 ? 2 : cp < 65536 ? 3 : 4;
    if (bytes > 16384) break;
  }
  return bytes;
}
const { body, headers } = $input.first().json;
const object = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const id = typeof body?.request_id === 'string' && uuid.test(body.request_id) ? body.request_id : null;
const valid = object(body) && id && object(body.formulation)
  && Object.keys(body).every(k => ['request_id', 'include_report', 'formulation'].includes(k))
  && (body.include_report === undefined || typeof body.include_report === 'boolean');
const jsonType = /^application\/json(\s*;|$)/i.test(headers['content-type'] || '');
const large = Number(headers['content-length']) > 16384 || utf8Size(JSON.stringify(body ?? '')) > 16384;
const state = {
  request_id: id, start: Date.now(), stages: [], durations: {},
  polls: 0, retries: 0, attempt: 0, screening_submitted: false,
};
if (!valid || !jsonType || large) {
  return [{json: {...state, stage: 'validation', status: 'failed', code: 'INVALID_REQUEST',
    http: large ? 413 : !jsonType ? 415 : 422}}];
}
return [{json: {...state, stage: 'health', formulation: body.formulation,
  include_report: body.include_report ?? true}}];
