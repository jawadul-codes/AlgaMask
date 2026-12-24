// This boundary validates the screening contract, never estimates nutrient values.
function validScience(data) {
  const object = x => x !== null && typeof x === 'object' && !Array.isArray(x);
  const text = x => typeof x === 'string' && x.trim().length > 0;
  const strings = xs => Array.isArray(xs) && xs.every(text);
  const unique = xs => strings(xs) && new Set(xs).size === xs.length;
  const positive = x => Number.isFinite(x) && x > 0;
  const optional = x => x === null || (Number.isFinite(x) && x >= 0);
  const fields = (x, keys) => object(x) && keys.every(k => text(x[k]));
  const {request, status, retrieval, generation, evidence, trace, timeline, impact,
    formulations, controls, interpretation, limitations} = data;
  const ready = status === 'report_ready', failed = status === 'generation_failed';
  if (!(ready || failed || status === 'insufficient_data')
      || !['rag_development','rag'].includes(data.mode)
      || !object(request) || !positive(request.serving_g) || !text(data.version)
      || !Number.isFinite(Date.parse(data.created_at))
      || ![evidence,trace,timeline,formulations,controls,data.sensory_map].every(Array.isArray)
      || !data.sensory_map.length || !data.sensory_map.every(item=>fields(item,['category'])
          && item.status==='unmeasured' && item.relative_risk===null)
      || !strings(limitations) || !limitations.length
      || !fields(retrieval,['index_version','dataset_version','dataset_hash'])
      || !/^[a-f0-9]{64}$/.test(retrieval.dataset_hash)
      || retrieval.development_only !== (data.mode === 'rag_development')
      || !fields(interpretation,['title','reason','outcome','nutrition_notice','sensory','mass_basis'])
      || !strings(interpretation.blocking_reasons) || !object(interpretation.evidence)
      || !object(interpretation.display_names)
      || !fields(impact,['explanation','primary_metric']) || impact.panel_size !== 0
      || impact.sensory_change_pct !== null || impact.status !== (ready?'estimated':'unavailable')
      || !(impact.nutrition_change_pct === null || Number.isFinite(impact.nutrition_change_pct))) return false;

  const missing = !ready && !failed && generation === null;
  const agents = ['Profile','Retrieval','Chemistry','Recipe','Critic','Impact'];
  const path = missing ? [0,1] : failed ? [0,1,2,4] : [0,1,2,3,4,5];
  const repair = timeline.findIndex(t=>t?.decision === 'CORRECTION_REQUESTED');
  if (repair === 3 && !missing) path.splice(2,0,2,4);
  else if (repair === 4 && ready) path.splice(3,0,3,4);
  else if (repair !== -1) return false;
  const attempts = new Map();
  if (timeline.length !== path.length || !timeline.every((t,i)=>{
    const agent = agents[path[i]];
    attempts.set(agent,(attempts.get(agent)||0)+1);
    return t?.agent === agent && t.run_id === data.run_id && t.sequence === i+1
      && t.attempt === attempts.get(agent) && t.next_agent === (agents[path[i+1]]??null)
      && Number.isFinite(t.duration_ms) && t.duration_ms >= 0 && strings(t.reason_codes)
      && typeof t.started_at === 'string' && typeof t.finished_at === 'string'
      && Date.parse(t.started_at) <= Date.parse(t.finished_at)
      && fields(t,['decision','input_summary','output_summary'])
      && (t.decision === 'CORRECTION_REQUESTED') === (repair === i);
  })) return false;
  const latest = ['UNMEASURED',missing?'INSUFFICIENT_EVIDENCE':'EVIDENCE_RETRIEVED',
    failed?'GENERATION_BLOCKED':'EXPLANATION_GENERATED','RECIPES_SCREENED',
    failed?'BLOCKED':ready?'SCREENING_PASSED':'REJECTED',ready?'COMPOSITION_ESTIMATED':'BLOCKED'];
  if (repair!==-1 && (timeline[repair].status!=='blocked'
      || timeline[repair-1].decision!==(repair===3?'GENERATION_BLOCKED':'RECIPES_SCREENED'))) return false;
  const blockedFrom = missing?1:failed?2:ready?6:3;
  if (trace.length !== 6 || !trace.every((step,i)=>{
    const last = path.lastIndexOf(i), event = timeline[last], blocked = i >= blockedFrom;
    return step?.agent === agents[i] && fields(step,['state','summary']) && object(step.output)
      && step.status === (blocked?'blocked':i===0?'assumed':'complete')
      && (last < 0 ? step.state==='BLOCKED' : event.decision===step.state && latest[i]===step.state
          && (blocked ? event.status==='blocked' : ['completed','corrected'].includes(event.status)));
  })) return false;

  const source = ['source_id','source_title','source_location','matrix','evidence_type',
    'evidence_status','support_class','review_status'];
  if (!unique(evidence.map(e=>e?.chunk_id)) || !evidence.every(e=>{
    const scope = interpretation.evidence[e.chunk_id];
    return fields(e,[...source,'source_review_status','claim_summary'])
      && (e.source_url === null || text(e.source_url)) && strings(e.species) && strings(e.scope_flags)
      && ['diagnosis','intervention'].includes(e.chunk_tag)
      && fields(scope,['label']) && scope.recipe_validated === false && strings(scope.notes) && scope.notes.length;
  })) return false;
  if (!ready && (formulations.length || controls.length || Object.keys(interpretation.display_names).length
      || (impact.nutrition !== undefined && (!object(impact.nutrition)||Object.keys(impact.nutrition).length)))) return false;
  if (missing) return timeline.at(-1).decision === 'INSUFFICIENT_EVIDENCE';
  if (!['diagnosis','intervention'].every(tag=>evidence.some(hit=>hit.chunk_tag===tag))) return false;
  if (!fields(generation,['provider','limitation']) || !Array.isArray(generation.claims)
      || generation.attempts !== attempts.get('Chemistry')
      || !['extractive','model_assisted'].includes(generation.method)) return false;
  if (failed) return generation.status==='blocked' && !generation.claims.length && timeline.at(-1).decision==='BLOCKED';
  const claims = generation.claims;
  if (evidence.some(hit=>hit.chunk_id==='CHK-NO-MASK') &&
      !claims.some(c=>c?.citation?.chunk_id==='CHK-NO-MASK')) return false;
  if (generation.status !== 'complete' || generation.failure_code != null || !unique(claims.map(c=>c?.citation?.chunk_id))
      || !['diagnosis','intervention'].every(tag=>claims.some(c=>c.section===tag))
      || !claims.every(c=>{
        const hit = evidence.find(e=>e.chunk_id===c.citation.chunk_id);
        return hit && c.text===hit.claim_summary && c.section===hit.chunk_tag
          && c.citation.dataset_hash===retrieval.dataset_hash
          && [...source,'source_url'].every(k=>hit[k]===c.citation[k]);
      })) return false;
  if (impact.dataset_hash !== retrieval.dataset_hash || !object(impact.nutrition)
      || !Array.isArray(impact.screening?.selected_ids)
      || JSON.stringify(impact.screening.selected_ids)!==JSON.stringify(formulations.map(f=>f?.id))) return false;
  if (!ready) return trace[4].state==='REJECTED' && trace[5].state==='BLOCKED';
  const all = [...formulations,...controls];
  if (trace[4].state!=='SCREENING_PASSED' || trace[5].state!=='COMPOSITION_ESTIMATED'
      || !formulations.length || formulations.length>3 || controls.length!==2
      || controls[0]?.id!=='B0' || controls[1]?.id!=='A0'
      || !unique(all.map(f=>f?.id)) || Object.keys(impact.nutrition).length!==all.length) return false;
  const nutrients=['protein_g','energy_kcal','carbohydrate_g','fat_g','fibre_g','iron_mg','sugar_g','total_omega3_g'];
  return all.every(f=>{
    const n = impact.nutrition[f.id], items = f.ingredients;
    if (f.status !== 'computational_screening' || !fields(f,['name','status']) || !strings(f.warnings) || !text(interpretation.display_names[f.id])
        || !positive(f.total_g) || Math.abs(f.total_g-request.serving_g)>0.001
        || !Array.isArray(items) || !items.length || !unique(items.map(i=>i?.ingredient_id))
        || !items.every(i=>positive(i.grams) && text(i.role) && unique(i.chunk_ids)
          && i.chunk_ids.every(id=>evidence.some(hit=>hit.chunk_id===id)))
        || Math.abs(items.reduce((sum,i)=>sum+i.grams,0)-f.total_g)>0.001
        || !object(n) || n.formulation_id!==f.id || n.serving_g!==f.total_g || !text(n.status)
        || !optional(n.protein_g_per_100_kcal) || !strings(n.warnings)
        || !Array.isArray(n.records) || !unique(n.records.map(r=>r?.ingredient_form_id))) return false;
    const ids = new Set(items.map(i=>i.ingredient_id));
    return n.records.every(r=>text(r.nutrition_id) && ids.has(r.ingredient_form_id) && r.basis==='per_100g')
      && nutrients.every(key=>{
        const absent=n.missing?.[key], serving=n.per_serving?.[key], standard=n.per_100g?.[key];
        return unique(absent) && absent.every(id=>ids.has(id))
          && items.every(i=>absent.includes(i.ingredient_id)||n.records.some(r=>r.ingredient_form_id===i.ingredient_id))
          && optional(serving) && optional(standard)
          && (serving === null || (Math.abs(standard - serving * 100 / f.total_g) <= 1e-6
            && (key === 'energy_kcal' || standard <= (key === 'iron_mg' ? 100000 : 100) + 1e-6))) && (serving===null)===(absent.length>0)
          && (standard===null)===(absent.length>0);
      });
  });
}
