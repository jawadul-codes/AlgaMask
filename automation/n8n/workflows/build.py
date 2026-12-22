"""Rebuild algamask-screening.json from the adjacent n8n Code node sources."""
import json
from pathlib import Path
from uuid import uuid5, NAMESPACE_URL

HERE = Path(__file__).resolve().parent
nodes = []
connections = {}


def node(name, kind, version, x, y, parameters, **options):
    nodes.append(dict(id=str(uuid5(NAMESPACE_URL, "algamask-screen/" + name)), name=name,
                      type="n8n-nodes-base." + kind, typeVersion=version, position=[x, y],
                      parameters=parameters, **options))


def connect(source, *destinations):
    connections[source] = {"main": [[{"node": dest, "type": "main", "index": 0}]
                                    for dest in destinations]}


def code(name, x, y, script):
    node(name, "code", 2, x, y, {"jsCode": script})


def switch(name, x, y, expression, *outputs):
    node(name, "switch", 3.2, x, y, dict(mode="expression", numberOutputs=len(outputs),
                                         output="={{ " + expression + " }}"))
    connect(name, *outputs)


node("Authenticated webhook", "webhook", 2, -900, 0,
     dict(httpMethod="POST", path="algamask/screen", authentication="headerAuth",
          responseMode="responseNode", options={}),
     webhookId="d15be0b8-eeab-4830-87c8-0e039b4ff4ba",
     credentials={"httpHeaderAuth": {"id": "AlgaMaskHeader01", "name": "AlgaMask Header"}})
code("Validate envelope", -660, 0, (HERE / "validate.js").read_text(encoding="utf8"))
connect("Authenticated webhook", "Validate envelope")
connect("Validate envelope", "Continue or respond")
switch("Continue or respond", -410, 0, "$json.status ? 2 : $json.delay ? 1 : 0",
       "Dispatch", "Bounded wait", "Build response")
node("Bounded wait", "wait", 1.1, -180, 260,
     dict(resume="timeInterval", amount="={{ $json.delay }}", unit="seconds"))
connect("Bounded wait", "Dispatch")
code("Dispatch", -150, -120, """
const s = {...$input.first().json, sent:Date.now(), delay:0};
if (s.stage === 'screening') s.screening_submitted = true;
if (s.stage === 'poll') {
  if (s.sent >= s.deadline || s.polls >= 40) {
    return [{json:{...s,status:'pending',http:202,code:'JOB_POLLING_TIMEOUT',retryable:true}}];
  }
  s.polls++;
}
if (s.attempt > 0) s.retries++;
return [{json:s}];
""")
stages = {
    "health": ("Check development backend", "/health", 10000),
    "storage": ("Check storage", "/storage/ready", 10000),
    "preflight": ("Preflight formulation", "/runs/preflight", 60000),
    "screening": ("Submit with original key", "/runs", 120000),
    "poll": ("Read pending job", "/jobs/{{$json.job_id}}", 10000),
    "result": ("Retrieve saved result", "/runs/{{$json.run_id}}", 15000),
    "report": ("Verify HTML report", "/runs/{{$json.run_id}}/report", 15000),
}
connect("Dispatch", "Route stage")
switch("Route stage", 90, -180, "$json.status ? 7 : " + json.dumps(list(stages)) + ".indexOf($json.stage)",
       *(config[0] for config in stages.values()), "Build response")
for index, (stage, (name, path, timeout)) in enumerate(stages.items()):
    options = {"timeout": timeout, "redirect": {"redirect": {"followRedirects": False}},
               "response": {"response": {"fullResponse": True, "neverError": True, "responseFormat": "text", "outputPropertyName": "body"}}}
    if stage == "poll":
        options["timeout"] = "={{ Math.max(1, Math.min(10000, $json.deadline - Date.now())) }}"
    parameters = {"url": ("=" if "{" in path else "") + "http://127.0.0.1:8000" + path, "options": options}
    if stage in ("preflight", "screening"):
        parameters.update(method="POST", sendBody=True, specifyBody="json", jsonBody="={{ $json.formulation }}",
                          sendHeaders=True, headerParameters={"parameters": [
                              {"name": "Idempotency-Key", "value": "={{ $json.request_id }}"}]})
    node(name, "httpRequest", 4.2, 420, index * 180 - 630, parameters, onError="continueRegularOutput")
    connect(name, "Inspect outcome and feasibility")
code("Inspect outcome and feasibility", 780, -100, (HERE / "inspect.js").read_text(encoding="utf8") + "\n" +
     (HERE / "science.js").read_text(encoding="utf8"))
connect("Inspect outcome and feasibility", "Continue or respond")
code("Build response", -360, 660, """
const s = $input.first().json;
const end = Date.now();
const automation = {
  execution_id:String($execution.id), workflow:$workflow.name, version:'1.0',
  started_at:new Date(s.start).toISOString(), completed_at:new Date(end).toISOString(),
  duration_ms:end-s.start, stage_ms:s.durations, retry_count:s.retries,
  polling_count:s.polls, completed_stages:s.stages
};
const response = {
  request_id:s.request_id, automation_status:s.status, screening_status:s.screening_status ?? null,
  screening_submitted:s.screening_submitted, run_id:s.run_id ?? null, job_id:s.job_id ?? null,
  preflight:s.preflight, messages:s.preflight?.messages, can_run:s.preflight?.can_run,
  validation:s.validation, result:s.result, report:s.report ?? {available:false}, automation
};
if (s.code) Object.assign(response, {
  error_code:s.code, failed_stage:s.stage, retryable:s.retryable ?? false,
  message:s.code.toLowerCase().replace(/_/g,' '), retry_count:s.retries
});
// Only store an allowlist of metadata. The incoming webhook item includes
// authentication headers, so ordinary full execution storage is disabled.

const record = {
  ...automation, request_id:s.request_id, run_id:response.run_id, job_id:response.job_id,
  automation_status:s.status, screening_status:response.screening_status,
  failed_stage:response.failed_stage, error_code:s.code, report_available:response.report.available
};
return [{json:{http:s.http,response,record}}];
""")
node("Respond", "respondToWebhook", 1.4, -90, 660, dict(
    respondWith="json", responseBody="={{ $json.response }}", options={"responseCode": "={{ $json.http }}"}))
node("Record metadata", "httpRequest", 4.2, -140, 840, dict(
    url="http://127.0.0.1:5679/receipt", method="POST", authentication="genericCredentialType",
    genericAuthType="httpHeaderAuth", sendBody=True, specifyBody="json", jsonBody="={{ $json.record }}",
    options={"timeout": 6000, "redirect":{"redirect":{"followRedirects":False}},
             "response":{"response":{"fullResponse":True,"responseFormat":"text","outputPropertyName":"body"}}}),
    credentials={"httpHeaderAuth":{"id":"AlgaMaskHeader01","name":"AlgaMask Header"}},
    onError="continueRegularOutput")
code("Restore response", 100, 840, """
const {http,response} = $('Build response').first().json;
return [{json:{http,response:{...response,history_recorded:$input.first().json.statusCode === 200}}}];
""")
connect("Build response", "Record metadata")
connect("Record metadata", "Restore response")
connect("Restore response", "Respond")
workflow = dict(id="AlgaMaskScreen01", name="AlgaMask — Automated Formulation Screening",
                nodes=nodes, connections=connections, active=False,
                settings={"executionOrder": "v1", "saveDataErrorExecution": "none",
                          "saveDataSuccessExecution": "none", "saveManualExecutions": False,
                          "saveExecutionProgress": False, "executionTimeout": 720})
(HERE / "algamask-screening.json").write_text(
    json.dumps(workflow, indent=2, ensure_ascii=False) + "\n", encoding="utf8", newline="\n")
