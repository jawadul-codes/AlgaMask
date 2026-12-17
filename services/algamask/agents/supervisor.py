from datetime import datetime, timezone
from uuid import uuid4

from ..optimizer import build_formula
from .. import formulation_engine
from ..schemas import AgentOutput, RunRequest, RunResult, TraceStep
from . import chemistry, critic, impact_agent, profile, recipe, retrieve


def run_workflow(request: RunRequest, search=None, generation_provider=None, search_version=None) -> RunResult:
    from ..report_interpretation import interpret
    result = _run_workflow(request, search, generation_provider, search_version)
    return result.model_copy(update={'interpretation': interpret(result)})


def _run_workflow(request: RunRequest, search=None, generation_provider=None, search_version=None) -> RunResult:
    if search is None and request.protein_source != 'auto':
        raise ValueError("Protein source selection requires development retrieval; mock execution is not supported.")
    if request.experiment != "engineering_grid" and search is None:
        raise ValueError("Fixed experiment requires development retrieval; mock execution is not supported.")
    trace = []

    def record(agent, state, summary, output, status="mock"):
        validated = AgentOutput(agent=agent, state=state, summary=summary, output=output, status=status)
        trace.append(TraceStep(**validated.model_dump()))

    sensory = profile.run(request)
    record("Profile", "UNMEASURED", "Listed possible sensory categories; no measured risks or masking predictions are available.", {"sensory_map": sensory}, 'assumed')
    evidence, searches = retrieve.run(request, search)
    metadata = None
    generation = None
    grounding_errors = []
    mode = "mock"
    limitations = ["Mock run: no live AI, vector retrieval or molecular calculations.", "All recipes, sensory risks and evidence cards are synthetic software fixtures.", "No reviewed nutritional composition or human sensory results are loaded.", "Screening bounds, calorie and sugar constraints, and scientific claim review are future tasks."]
    if search is not None:
        metadata = {key: search.manifest[key] for key in ("dataset_version", "dataset_hash", "index_version", "embedding", "development_only")}
        metadata["searches"] = searches
        mode = "rag_development" if metadata["development_only"] else "rag"
        limitations = ["Cited explanations use local retrieval; sensory effects and flavour masking remain unmeasured.",
                       "Retrieved passages do not establish effective or safe ingredient doses.",
                       "Recipe search uses an explicit experimental grid, not scientifically validated protein-bar bounds.",
                       "Composition estimates are not product measurements; missing values remain unknown.",
                       "Manufacturing, complete allergen coverage and human sensory outcomes remain unverified."]
        if metadata["development_only"]:
            limitations.insert(0, "Development candidate data: record-level review and publication checks remain unresolved.")
        limitations.append("Missing batch measurements include cooled yield, moisture, water activity, "
                           "finished protein, texture over storage and matched off-note scores.")
        if request.algae.value == "blend":
            limitations.append("No matched bar trial compares this blend with both individual algae at the same total dose.")
        if request.exclusions and request.exclusion_mode == 'ingredient_preference':
            limitations.append('Ingredient preferences: ' + ', '.join(request.exclusions) +
                               '. Selected foods are omitted from the recipe; supplier cross-contact and allergy safety are not verified.')
        if request.experiment == "spirulina-proof-v1":
            limitations[limitations.index("Recipe search uses an explicit experimental grid, not scientifically validated protein-bar bounds.")] = (
                "spirulina-proof-v1 is a fixed engineering assumption, not an optimized or approved recipe."
            )
            limitations.append("45 g is ingredient input mass, not measured finished serving mass. Per-serving nutrition here means per 45 g input before processing; yield is unknown.")
            limitations.append("B0/A0/A1 retain cocoa and dates. A1 versus A0 substitutes cinnamon for oats; it cannot isolate a pure cinnamon mechanism. Not approved for physical testing.")
        indirect = [h["chunk_id"] for h in evidence if h.get("scope_flags")]
        if indirect:
            limitations.append("Indirect species or food matrix context only: " + ", ".join(indirect) + ".")
        complete = retrieve.has_required_evidence(searches)
        record("Retrieval", "EVIDENCE_RETRIEVED" if complete else "INSUFFICIENT_EVIDENCE",
               "Searched diagnosis and intervention evidence with source provenance.",
               {"chunks": evidence, **metadata}, "complete" if complete else "blocked")
        if not complete:
            for agent in ("Chemistry", "Recipe", "Critic", "Impact"):
                record(agent, "BLOCKED", "Required retrieval context is missing; downstream generation was skipped.", {}, "blocked")
            return RunResult(run_id=str(uuid4()), created_at=datetime.now(timezone.utc).isoformat(), mode=mode,
                             retrieval=metadata, request=request, status="insufficient_data", trace=trace,
                             sensory_map=sensory, evidence=evidence, formulations=[], controls=[],
                             impact=impact_agent.run(request, []), limitations=limitations)
    else:
        record("Retrieval", "EVIDENCE_RETRIEVED", "Loaded synthetic evidence cards.", {"chunks": evidence})
    if search is not None:
        generation = chemistry.explain(request, evidence, metadata["dataset_hash"], generation_provider)
        grounding_errors = critic.check_grounding(generation, evidence, metadata["dataset_hash"])
        record("Chemistry", "EXPLANATION_GENERATED" if not grounding_errors else "GENERATION_BLOCKED",
               "Selected source-scoped evidence statements and validated their citations.", generation.model_dump(),
               "complete" if not grounding_errors else "blocked")
        if grounding_errors:
            for agent in ("Recipe", "Critic", "Impact"):
                record(agent, "BLOCKED", "Generation failed grounding checks; no downstream result was generated.",
                       {"grounding_errors": grounding_errors} if agent == "Critic" else {}, "blocked")
            return RunResult(run_id=str(uuid4()), created_at=datetime.now(timezone.utc).isoformat(), mode=mode,
                             retrieval=metadata, generation=generation, request=request, status="generation_failed",
                             trace=trace, sensory_map=sensory, evidence=evidence, formulations=[], controls=[],
                             impact=impact_agent.run(request, []), limitations=limitations)
        candidates = {"strategy": request.flavour, "context_chunk_ids": [c.citation.chunk_id for c in generation.claims],
                      "status": "demonstration recipe strategy; evidence summary is separately cited"}
    else:
        candidates = chemistry.run(request, evidence)
        record("Chemistry", "CANDIDATES_GENERATED", "Selected a placeholder aroma strategy.", candidates)
    if search is not None:
        formulas, controls, audit = formulation_engine.screen(
            request, search.snapshot, development=metadata["development_only"], version=search_version)
        record("Recipe", "RECIPES_SCREENED", "Checked the selected versioned engineering experiment.",
               audit, "complete" if formulas else "blocked")
        policy_version = audit.get("search_version")
        verdicts = {f.id: formulation_engine.check_formula(
            f, request, search.snapshot, version=policy_version) for f in formulas}
        accepted = [f for f in formulas if not verdicts[f.id]]
        if len(accepted) != len(formulas):
            raise ValueError("Independent formulation check failed")
        for control in controls:
            control_errors = formulation_engine.check_formula(
                control, request, search.snapshot, baseline=control.id == "B0", check_targets=False, check_grid=False, version=policy_version)
            if control_errors:
                raise ValueError(f"Independent control check failed: {control_errors}")
        record("Critic", "SCREENING_PASSED" if accepted else "REJECTED",
               "Checked mass, species inclusion, exclusions and requested nutrition targets; not scientific approval.",
               {"verdicts": verdicts, "accepted_ids": [f.id for f in accepted],
                "grounding_checked": True, "grounding_errors": grounding_errors, "production_eligible": False},
               "complete" if accepted else "blocked")
        impact = formulation_engine.impact(accepted, controls, search.snapshot)
        impact["dataset_hash"] = metadata["dataset_hash"]
        impact["screening"] = audit
        record("Impact", "COMPOSITION_ESTIMATED" if accepted else "BLOCKED",
               "Calculated available nutrients with source records; sensory outcomes are unknown.",
               impact, "complete" if accepted else "blocked")
        return RunResult(run_id=str(uuid4()), created_at=datetime.now(timezone.utc).isoformat(), mode=mode,
                         retrieval=metadata, generation=generation, request=request,
                         status="report_ready" if accepted else "insufficient_data", trace=trace,
                         sensory_map=sensory, evidence=evidence, formulations=accepted, controls=controls,
                         impact=impact, limitations=limitations)
    formulas = recipe.run(request, candidates)
    record("Recipe", "RECIPES_GENERATED", "Created three mass-balanced demonstration concepts.", {"formulations": [f.model_dump() for f in formulas]})
    verdicts = critic.run(request, formulas)
    approved = [f for f in formulas if not verdicts[f.id]]
    record("Critic", "DEMO_CHECKS_PASSED" if approved else "REJECTED", "Checked demonstration recipe arithmetic and exclusions; this is not scientific approval.", {"verdicts": verdicts, "approved_ids": [f.id for f in approved], "grounding_errors": grounding_errors, "grounding_checked": generation is not None}, "complete" if search else "mock")
    impact = impact_agent.run(request, approved)
    record("Impact", "IMPACT_CALCULATED" if approved else "BLOCKED", "Nutrition and sensory measurements are unavailable.", impact)
    controls = [build_formula(request, "B0", None, False), build_formula(request, "A0", None)]
    if any(critic.run(request, controls).values()):
        controls = []
    return RunResult(run_id=str(uuid4()), created_at=datetime.now(timezone.utc).isoformat(), mode=mode, retrieval=metadata, generation=generation, request=request, status="report_ready" if approved else "insufficient_data", trace=trace, sensory_map=sensory, evidence=evidence, formulations=approved, controls=controls, impact=impact, limitations=limitations)
