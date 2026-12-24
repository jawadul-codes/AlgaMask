// Simulated backend contracts for Code-node tests. No real health claims.
module.exports = function sample(kind='ok') {
  const ready = kind === 'ok', missing = kind === 'missing', failed = kind === 'failed';
  const run_id = '05ca924f-d7c4-4d7b-ab6f-1f116872b314';
  const dataset_hash = 'a'.repeat(64);
  const request = {algae:'spirulina', exclusions:['milk'], serving_g:45,
    exclusion_mode:'ingredient_preference', experiment:'engineering_grid', inclusion_pct:5,
    flavour:'cocoa-spice', protein_source:'auto', min_protein_g:null,max_energy_kcal:null,max_sugar_g:null};
  const evidence = missing ? [] : ['diagnosis','intervention'].map(chunk_tag=>({
    chunk_tag,chunk_id:chunk_tag,source_id:'paper-1',source_title:'Study',source_url:null,
    source_location:'Table 1',matrix:'bar',species:['spirulina'],review_status:'extracted',
    source_review_status:'extracted',support_class:'indirect',evidence_type:'related_food_matrix',
    evidence_status:'literature_derived',claim_summary:'Context only',scope_flags:[],score:0.5}));
  const claims = evidence.map(({chunk_tag,claim_summary,species,scope_flags,score,source_review_status,...rest},i)=>
    ({claim_id:'C'+(i+1),text:claim_summary,section:chunk_tag,citation:{...rest,dataset_hash}}));
  const agents = ['Profile','Retrieval','Chemistry','Recipe','Critic','Impact'];
  const decisions = ['UNMEASURED',missing?'INSUFFICIENT_EVIDENCE':'EVIDENCE_RETRIEVED',
    failed?'GENERATION_BLOCKED':'EXPLANATION_GENERATED','RECIPES_SCREENED',
    failed?'BLOCKED':ready?'SCREENING_PASSED':'REJECTED',ready?'COMPOSITION_ESTIMATED':'BLOCKED'];
  const order = missing?[0,1]:failed?[0,1,2,4]:[0,1,2,3,4,5];
  const created_at = new Date().toISOString();
  const trace = agents.map((agent,i)=>({agent,state:order.includes(i)?decisions[i]:'BLOCKED',
    summary:'test',output:{},status:i===0?'assumed':i>=(missing?1:failed?2:ready?6:3)?'blocked':'complete'}));
  const timeline = order.map((i,j)=>({agent:agents[i],run_id,sequence:j+1,attempt:1,
    started_at:created_at,finished_at:created_at,duration_ms:1,input_summary:'input',output_summary:'output',
    reason_codes:[],decision:decisions[i],status:trace[i].status==='blocked'?'blocked':'completed',
    next_agent:agents[order[j+1]]??null,correction_attempt:0,evidence_count:evidence.length,candidate_count:0}));
  const formulas = ready ? ['f','B0','A0'].map(id=>({id,name:'Test',status:'computational_screening',warnings:[],
    ingredients:[{ingredient_id:'test',grams:45,role:'base',chunk_ids:[]}],total_g:45})) : [];
  const per_serving = {energy_kcal:90,protein_g:9,carbohydrate_g:9,sugar_g:null,fat_g:2,
    iron_mg:null,fibre_g:null,total_omega3_g:null};
  const nutrition = Object.fromEntries(formulas.map(({id})=>[id,{
    formulation_id:id,serving_g:45,per_serving:{...per_serving},protein_g_per_100_kcal:10,
    per_100g:Object.fromEntries(Object.entries(per_serving).map(([k,v])=>[k,v===null?null:v*100/45])),
    missing:Object.fromEntries(Object.entries(per_serving).map(([k,v])=>[k,v===null?['test']:[]])),
    records:[{nutrition_id:'source',ingredient_form_id:'test',basis:'per_100g'}],
    status:'estimate',warnings:['Unknown sugar']}]));
  return {run_id,created_at,version:'0.1.0',request,mode:'rag_development',
    status:ready?'report_ready':failed?'generation_failed':'insufficient_data',
    evidence,formulations:formulas.slice(0,1),controls:formulas.slice(1),trace,timeline,
    sensory_map:[{category:'Earthy',status:'unmeasured',relative_risk:null}],
    retrieval:{dataset_hash,dataset_version:'test',index_version:'test',development_only:true},
    generation:missing?null:{status:failed?'blocked':'complete',claims:failed?[]:claims,attempts:1,
      method:'extractive',limitation:'Unverified',provider:'test'},
    limitations:['Experimental'],impact:{status:ready?'estimated':'unavailable',
      primary_metric:'protein_g_per_100_kcal',nutrition_change_pct:null,sensory_change_pct:null,
      panel_size:0,explanation:'No sensory data',...(missing||failed?{}:{nutrition,dataset_hash,
        screening:{selected_ids:ready?['f']:[],search_version:'grid'}})},
    interpretation:{title:'Test',reason:'test',outcome:'test',nutrition_notice:'estimate',
      sensory:'unmeasured',mass_basis:'input',blocking_reasons:[],
      display_names:Object.fromEntries(formulas.map(f=>[f.id,f.name])),
      evidence:Object.fromEntries(evidence.map(e=>[e.chunk_id,{notes:['Unverified'],recipe_validated:false,label:'Context'}]))}};
};
