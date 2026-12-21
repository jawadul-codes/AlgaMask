from dataclasses import dataclass, field
from datetime import datetime, timezone
from time import perf_counter
from typing import Any, TypedDict
from uuid import uuid4

from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime

from .. import formulation_engine
from ..generation import GenerationResult
from .evidence_seal import EvidenceSeal
from ..optimizer import build_formula
from ..schemas import (
    AgentEvent,
    AgentOutput,
    Formulation,
    RunRequest,
    RunResult,
    TraceStep,
)
from . import chemistry, critic, impact_agent, profile, recipe, retrieve


@dataclass(frozen=True)
class Services:
    search: Any
    provider: Any
    version: str | None
    seal: EvidenceSeal = field(default_factory=EvidenceSeal)


class State(TypedDict, total=False):
    run_id: str
    timeline: list[AgentEvent]
    request: RunRequest
    sensory: list[dict]
    evidence: list[dict]
    metadata: dict | None
    limitations: list[str]
    mode: str
    generation: GenerationResult | None
    candidates: dict
    formulas: list[Formulation]
    controls: list[Formulation]
    audit: dict
    impact: dict
    trace: list[TraceStep]
    status: str
    route: str
    correction: str | None
    integrity_error: bool
    provenance_error: bool


def step(agent, state, summary, output, status="mock"):
    validated = AgentOutput(agent=agent, state=state, summary=summary, output=output, status=status)
    return TraceStep(**validated.model_dump())


def prepare(state: State, runtime: Runtime[Services]):
    request = state["request"]
    sensory = profile.run(request)
    entry = step(
        "Profile",
        "UNMEASURED",
        "Listed possible sensory categories; no measured risks or masking predictions are available.",
        {
            "sensory_map": sensory,
            "validated_profile": request.model_dump(mode="json"),
            "warnings": ["Sensory effects are unmeasured."],
        },
        "assumed",
    )
    return dict(sensory=sensory, trace=[entry], route="Retrieval")


def lookup(state: State, runtime: Runtime[Services]):
    request, search = state["request"], runtime.context.search
    complete = True
    evidence, searches = retrieve.run(request, search)
    metadata = None
    mode = "mock"
    limitations = [
        "Mock run: no live AI, vector retrieval or molecular calculations.",
        "All recipes, sensory risks and evidence cards are synthetic software fixtures.",
        "No reviewed nutritional composition or human sensory results are loaded.",
        "Screening bounds, calorie and sugar constraints, and scientific claim review are future tasks.",
    ]
    if search is not None:
        metadata = {
            key: search.manifest[key]
            for key in ("dataset_version", "dataset_hash", "index_version", "embedding", "development_only")
        }
        for lookup_result in searches:
            response = lookup_result["result"]
            if any(
                response[key] != metadata[key]
                for key in ("dataset_version", "dataset_hash", "index_version", "development_only")
            ):
                raise ValueError("Evidence provenance mismatch")
        metadata["searches"] = searches
        runtime.context.seal.capture(evidence, metadata)
        evidence, metadata = runtime.context.seal.read()
        mode = "rag_development" if metadata["development_only"] else "rag"
        limitations = [
            "Cited explanations use local retrieval; sensory effects and flavour masking remain unmeasured.",
            "Retrieved passages do not establish effective or safe ingredient doses.",
            "Recipe search uses an explicit experimental grid, not scientifically validated protein-bar bounds.",
            "Composition estimates are not product measurements; missing values remain unknown.",
            "Manufacturing, complete allergen coverage and human sensory outcomes remain unverified.",
        ]
        if metadata["development_only"]:
            limitations.insert(
                0, "Development candidate data: record-level review and publication checks remain unresolved."
            )
        limitations.append(
            "Missing batch measurements include cooled yield, moisture, water activity, "
            "finished protein, texture over storage and matched off-note scores."
        )
        if request.algae.value == "blend":
            limitations.append(
                "No matched bar trial compares this blend with both individual algae at the same total dose."
            )
        if request.exclusions and request.exclusion_mode == "ingredient_preference":
            limitations.append(
                "Ingredient preferences: "
                + ", ".join(request.exclusions)
                + ". Selected foods are omitted from the recipe; supplier cross-contact and allergy safety are not verified."
            )
        if request.experiment == "spirulina-proof-v1":
            limitations[
                limitations.index(
                    "Recipe search uses an explicit experimental grid, not scientifically validated protein-bar bounds."
                )
            ] = "spirulina-proof-v1 is a fixed engineering assumption, not an optimized or approved recipe."
            limitations.append(
                "45 g is ingredient input mass, not measured finished serving mass. Per-serving nutrition here means per 45 g input before processing; yield is unknown."
            )
            limitations.append(
                "B0/A0/A1 retain cocoa and dates. A1 versus A0 substitutes cinnamon for oats; it cannot isolate a pure cinnamon mechanism. Not approved for physical testing."
            )
        indirect = [h["chunk_id"] for h in evidence if h.get("scope_flags")]
        if indirect:
            limitations.append("Indirect species or food matrix context only: " + ", ".join(indirect) + ".")
        complete = bool(evidence) and retrieve.has_required_evidence(searches)
        entry = step(
            "Retrieval",
            "EVIDENCE_RETRIEVED" if complete else "INSUFFICIENT_EVIDENCE",
            "Searched diagnosis and intervention evidence with source provenance.",
            {"chunks": evidence, **metadata},
            "complete" if complete else "blocked",
        )
    else:
        entry = step(
            "Retrieval", "EVIDENCE_RETRIEVED", "Loaded synthetic evidence cards.", {"chunks": evidence}
        )
    return dict(
        evidence=evidence,
        metadata=metadata,
        mode=mode,
        limitations=limitations,
        trace=state["trace"] + [entry],
        route="Chemistry" if complete else END,
    )


def explain(state: State, runtime: Runtime[Services]):
    request, evidence, metadata = state["request"], state["evidence"], state["metadata"]
    search, generation_provider = runtime.context.search, runtime.context.provider
    generation = None
    grounding_errors = []
    integrity_error = False
    provenance_error = False
    if search is not None:
        working = runtime.context.seal.rows()
        generation = chemistry.explain(
            request, working, metadata["dataset_hash"], generation_provider, previous=state.get("generation")
        )
        original, provenance = runtime.context.seal.read()
        integrity_error = not runtime.context.seal.unchanged(working)
        grounding_errors = critic.check_grounding(generation, original, provenance["dataset_hash"])
        if integrity_error:
            provenance_error = True
            grounding_errors = ["EVIDENCE_INTEGRITY_MISMATCH"]
        if grounding_errors and generation.status == "complete":
            provenance_error = True
            generation = generation.model_copy(update={"claims": [], "status": "blocked"})
        entry = step(
            "Chemistry",
            "EXPLANATION_GENERATED" if not grounding_errors else "GENERATION_BLOCKED",
            f"{generation.provider} ({generation.model or generation.method}) · "
            + ("Validation blocked." if grounding_errors else f"{len(generation.claims)} evidence citations validated."),
            generation.model_dump(),
            "complete" if not grounding_errors else "blocked",
        )
        candidates = {
            "strategy": request.flavour,
            "context_chunk_ids": [c.citation.chunk_id for c in generation.claims],
            "status": "demonstration recipe strategy; evidence summary is separately cited",
        }
    else:
        candidates = chemistry.run(request, evidence)
        entry = step(
            "Chemistry", "CANDIDATES_GENERATED", "Selected a placeholder aroma strategy.", candidates
        )
    return dict(
        generation=generation,
        provenance_error=provenance_error,
        integrity_error=integrity_error,
        candidates=candidates,
        trace=state["trace"] + [entry],
        status="generation_failed" if grounding_errors else "insufficient_data",
        route="Critic" if grounding_errors else "Recipe",
    )


def screen(state: State, runtime: Runtime[Services]):
    request, metadata = state["request"], state["metadata"]
    search, search_version = runtime.context.search, runtime.context.version
    if search is not None:
        if state.get("correction") == "Recipe":
            formulas, audit = state["formulas"], state["audit"]
            controls = formulation_engine.matched_controls(formulas[0])
        else:
            formulas, controls, audit = formulation_engine.screen(
                request, search.snapshot, development=metadata["development_only"], version=search_version
            )
        entry = step(
            "Recipe",
            "RECIPES_SCREENED",
            "Checked the selected versioned engineering experiment.",
            audit,
            "complete" if formulas else "blocked",
        )
    else:
        formulas = recipe.run(request, state["candidates"])
        controls, audit = [], {}
        entry = step(
            "Recipe",
            "RECIPES_GENERATED",
            "Created demonstration concepts.",
            {"formulations": [f.model_dump() for f in formulas]},
        )
    return dict(
        formulas=formulas, controls=controls, audit=audit, trace=state["trace"] + [entry], route="Critic"
    )


def correct(state, target):
    instructions = {
        "Chemistry": "Return only exact supplied evidence notes and valid supplied chunk IDs.",
        "Recipe": "Rebuild matched controls from the verified first candidate.",
    }
    if target not in instructions or state.get("correction"):
        raise ValueError("Invalid correction")
    feedback = dict(
        target_agent=target,
        instruction=instructions[target],
        attempt=1,
        maximum_attempts=1,
        reason_code="INVALID_DRAFT" if target == "Chemistry" else "CONTROL_MISMATCH",
    )
    entry = step("Critic", "CORRECTION_REQUESTED", instructions[target], feedback, "blocked")
    return dict(route=target, correction=target, controls=[], impact={}, trace=state["trace"] + [entry])


def review(state: State, runtime: Runtime[Services]):
    request, search = state["request"], runtime.context.search
    if state["status"] == "generation_failed":
        if not state.get("correction") and not state["provenance_error"] and state["generation"].correctable:
            return correct(state, "Chemistry")
        entry = step(
            "Critic",
            "BLOCKED",
            "Generation stopped before a validated explanation was available.",
            {"grounding_errors": ["Unvalidated explanation"]},
            "blocked",
        )
        return dict(trace=state["trace"] + [entry], route=END)
    formulas, controls, audit = state["formulas"], state["controls"], state["audit"]
    if search is not None:
        original, provenance = runtime.context.seal.read()
        if not runtime.context.seal.matches(state["evidence"], state["metadata"]):
            raise ValueError("EVIDENCE_INTEGRITY_MISMATCH")
        if critic.check_grounding(state["generation"], original, provenance["dataset_hash"]):
            raise ValueError("Changed scientific output")
        policy_version = audit.get("search_version")
        ids = [f.id for f in formulas]
        if len(ids) > 3 or len(set(ids)) != len(ids) or ids != audit.get("selected_ids", []):
            raise ValueError("Candidate selection mismatch")

        verdicts = {
            f.id: formulation_engine.check_formula(f, request, search.snapshot, version=policy_version)
            for f in formulas
        }
        accepted = [f for f in formulas if not verdicts[f.id]]
        if len(accepted) != len(formulas):
            raise ValueError("Independent formulation check failed")
        if formulas and request.experiment == "engineering_grid":
            expected = formulation_engine.matched_controls(formulas[0])
            if controls != expected:
                return correct(state, "Recipe")
        elif formulas and [c.id for c in controls] != ["B0", "A0"]:
            raise ValueError("Fixed control selection mismatch")
        for control in controls:
            control_errors = formulation_engine.check_formula(
                control,
                request,
                search.snapshot,
                baseline=control.id == "B0",
                check_targets=False,
                check_grid=False,
                version=policy_version,
            )
            if control_errors:
                raise ValueError(f"Independent control check failed: {control_errors}")
        entry = step(
            "Critic",
            "SCREENING_PASSED" if accepted else "REJECTED",
            "Checked mass, species inclusion, exclusions and requested nutrition targets; not scientific approval.",
            {
                "verdicts": verdicts,
                "accepted_ids": [f.id for f in accepted],
                "grounding_checked": True,
                "grounding_errors": [],
                "production_eligible": False,
            },
            "complete" if accepted else "blocked",
        )
    else:
        verdicts = critic.run(request, formulas)
        accepted = [f for f in formulas if not verdicts[f.id]]
        entry = step(
            "Critic",
            "DEMO_CHECKS_PASSED" if accepted else "REJECTED",
            "Checked demonstration recipe arithmetic and exclusions.",
            {
                "verdicts": verdicts,
                "accepted_ids": [f.id for f in accepted],
                "grounding_checked": False,
                "grounding_errors": [],
            },
            "mock" if accepted else "blocked",
        )
        controls = [build_formula(request, "B0", None, False), build_formula(request, "A0", None)]
        if any(critic.run(request, controls).values()):
            controls = []
    return dict(formulas=accepted, controls=controls, trace=state["trace"] + [entry], route="Impact")


def summarize(state: State, runtime: Runtime[Services]):
    accepted, controls = state["formulas"], state["controls"]
    metadata, audit, search = state["metadata"], state["audit"], runtime.context.search
    if search is not None:
        impact = formulation_engine.impact(accepted, controls, search.snapshot)
        for formula in accepted + controls:
            estimate = formulation_engine.estimate_nutrition(formula, search.snapshot, approved_only=False)
            if impact["nutrition"].get(formula.id) != estimate.model_dump():
                raise ValueError("Nutrition verification failed")
        if set(impact["nutrition"]) != {f.id for f in accepted + controls}:
            raise ValueError("Incomplete nutrition report")
        impact["dataset_hash"] = metadata["dataset_hash"]
        impact["screening"] = audit
        entry = step(
            "Impact",
            "COMPOSITION_ESTIMATED" if accepted else "BLOCKED",
            "Calculated available nutrients with source records; sensory outcomes are unknown.",
            impact,
            "complete" if accepted else "blocked",
        )
    else:
        impact = impact_agent.run(state["request"], accepted)
        entry = step(
            "Impact",
            "IMPACT_CALCULATED" if accepted else "BLOCKED",
            "Nutrition and sensory measurements are unavailable.",
            impact,
        )
    return dict(
        impact=impact,
        trace=state["trace"] + [entry],
        route=END,
        status="report_ready" if accepted else "insufficient_data",
    )


NODES = {
    "Profile": prepare,
    "Retrieval": lookup,
    "Chemistry": explain,
    "Recipe": screen,
    "Critic": review,
    "Impact": summarize,
}


EDGES = {
    "Profile": ["Retrieval"],
    "Retrieval": ["Chemistry", END],
    "Chemistry": ["Recipe", "Critic"],
    "Recipe": ["Critic"],
    "Critic": ["Chemistry", "Recipe", "Impact", END],
    "Impact": [END],
}


class WorkflowFailure(RuntimeError):
    def __init__(self, agent, timeline):
        self.timeline = timeline
        self.agent = agent
        self.code = "final_validation_failed" if agent == "Finalization" else agent.lower() + "_failed"
        super().__init__(self.code)


def guarded(name, node):
    def invoke(state: State, runtime: Runtime[Services]):
        history = state["timeline"]
        started = datetime.now(timezone.utc).isoformat()
        clock = perf_counter()
        failure = None
        try:
            update = node(state, runtime)
            route = update["route"]
            if route not in EDGES[name]:
                raise ValueError("Invalid workflow transition")
            row = update["trace"][-1]
            decision, summary = row.state, row.summary
            status = "blocked" if row.status == "blocked" else "completed"
            if state.get("correction") == name and status == "completed":
                status = "corrected"
        except Exception as exc:
            failure = exc
            update, route = {}, END
            decision, summary, status = name.upper() + "_FAILED", "Stage failed safely.", "failed"
        target = update.get("correction")
        reasons = [decision] if status in ("failed", "blocked") else []
        if state.get("provenance_error") and name == "Critic":
            reasons = ["CITATION_PROVENANCE_MISMATCH"]
        elif target:
            reasons = [row.output["reason_code"]]
        elif name == "Critic" and decision == "BLOCKED" and state.get("correction"):
            reasons = ["CORRECTION_EXHAUSTED"]
        generation = update.get("generation", state.get("generation"))
        if generation and generation.failure_code and name in ("Chemistry", "Critic") and not failure:
            reasons = [generation.failure_code.value]
            if name == "Critic" and decision == "BLOCKED" and state.get("correction"):
                reasons.append("CORRECTION_EXHAUSTED")
        if name in ("Chemistry", "Critic") and update.get("integrity_error", state.get("integrity_error")):
            reasons = ["EVIDENCE_INTEGRITY_MISMATCH"]
        event = AgentEvent(
            run_id=state["run_id"],
            agent=name,
            sequence=len(history) + 1,
            status=status,
            started_at=started,
            finished_at=datetime.now(timezone.utc).isoformat(),
            duration_ms=round((perf_counter() - clock) * 1000, 3),
            attempt=1 + sum(e.agent == name for e in history),
            input_summary=history[-1].decision if history else "Screening request",
            output_summary=summary,
            decision=decision,
            next_agent=None if route == END else route,
            reason_codes=reasons,
            evidence_count=len(update.get("evidence", state.get("evidence", []))),
            candidate_count=len(update.get("formulas", state.get("formulas", []))),
            error_code=decision if failure else None,
            correction_attempt=int(bool(target or state.get("correction"))),
            correction_target=target or state.get("correction"),
        )
        update["timeline"] = history + [event]
        if failure:
            raise WorkflowFailure(name, update["timeline"]) from failure
        return update

    return invoke


def compile_graph():
    graph = StateGraph(State, context_schema=Services)
    graph.add_edge(START, "Profile")
    for name, node in NODES.items():
        graph.add_node(name, guarded(name, node))
        graph.add_conditional_edges(name, lambda state: state["route"], EDGES[name])
    return graph.compile()


WORKFLOW = compile_graph()


def run_workflow(
    request: RunRequest, search=None, generation_provider=None, search_version=None
) -> RunResult:
    request = RunRequest.model_validate(request.model_dump())
    if search is None and request.protein_source != "auto":
        raise ValueError(
            "Protein source selection requires development retrieval; mock execution is not supported."
        )
    if request.experiment != "engineering_grid" and search is None:
        raise ValueError("Fixed experiment requires development retrieval; mock execution is not supported.")
    services = Services(search, generation_provider, search_version)
    run_id = str(uuid4())
    state = WORKFLOW.invoke(
        {"run_id": run_id, "timeline": [], "request": request.model_copy(deep=True), "status": "insufficient_data"},
        config={"recursion_limit": 12},
        context=services,
    )
    started, clock = datetime.now(timezone.utc), perf_counter()
    try:
        result = assemble_result(state, request)
        if result.run_id != run_id or result.request != request or state["request"] != request:
            raise ValueError("Result identity mismatch")
        services.seal.validate_result(result)
        from ..report_interpretation import evidence_scope
        expected_scope = {e["chunk_id"]: evidence_scope(e, request) for e in result.evidence}
        if result.interpretation.get("evidence") != expected_scope:
            raise ValueError("Inconsistent evidence interpretation")
        if (result.status == "report_ready") != bool(result.formulations):
            raise ValueError("Inconsistent final status")
        if search is not None and state["timeline"][-1].agent == "Impact":
            expected = formulation_engine.impact(result.formulations, result.controls, search.snapshot)
            if any(result.impact[k] != v for k, v in expected.items()):
                raise ValueError("Inconsistent final composition")
        return result
    except Exception as exc:
        raise final_failure(run_id, state["timeline"], started, clock) from exc


def final_failure(run_id, timeline, started, clock):
    """Record a terminal validation event without registering a seventh graph node."""
    code = "FINAL_VALIDATION_FAILED"
    event = AgentEvent(
        run_id=run_id, agent="Finalization", status="failed", sequence=len(timeline) + 1,
        started_at=started.isoformat(), finished_at=datetime.now(timezone.utc).isoformat(),
        duration_ms=round((perf_counter() - clock) * 1000, 3), attempt=1,
        input_summary="Screening output", output_summary="Report could not be validated.",
        decision=code, error_code=code, reason_codes=[code],
        evidence_count=timeline[-1].evidence_count if timeline else 0,
        candidate_count=timeline[-1].candidate_count if timeline else 0,
        correction_attempt=timeline[-1].correction_attempt if timeline else 0,
        correction_target=timeline[-1].correction_target if timeline else None,
    )
    return WorkflowFailure("Finalization", [*timeline, event])


def assemble_result(state, request):
    from ..report_interpretation import interpret

    latest = {row.agent: row for row in state["trace"]}
    trace = [
        latest.get(name) or step(name, "BLOCKED", "Upstream checks blocked execution.", {}, "blocked")
        for name in NODES
    ]
    result = RunResult(
        run_id=state["run_id"],
        timeline=state["timeline"],
        created_at=datetime.now(timezone.utc).isoformat(),
        mode=state["mode"],
        request=state["request"],
        retrieval=state["metadata"],
        generation=state.get("generation"),
        trace=trace,
        status=state["status"],
        sensory_map=state["sensory"],
        evidence=state["evidence"],
        formulations=state.get("formulas", []),
        controls=state.get("controls", []),
        impact=state.get("impact") or impact_agent.run(request, []),
        limitations=state["limitations"],
    )
    # Nested models may have been modified in place after their original validation.
    result = RunResult.model_validate(result.model_dump(warnings="error"))
    result.interpretation = interpret(result)
    return RunResult.model_validate_json(result.model_dump_json(warnings="error"))
