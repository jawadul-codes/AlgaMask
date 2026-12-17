from ..evidence_scope import INPUT_LEVELS, TOPICS
from ..retrieval import retrieve_mock
from ..search_schemas import SearchRequest


def has_required_evidence(searches):
    return all(item["result"]["hits"] for item in searches if item["required"])


def run(request, search=None):
    if search is None:
        return retrieve_mock(), []
    species = ["spirulina", "chlorella"] if request.algae.value == "blend" else [request.algae.value]
    results = []
    selected = {}
    sources = set()
    dose = request.inclusion_pct / len(species)

    def lookup(text, *, required=False, **filters):
        query = SearchRequest(query=text, target_matrix="protein bar",
                              target_species=filters.get("species", request.algae.value), **filters)
        response = search.search(query)
        results.append({"request": query.model_dump(), "result": response.model_dump(), "required": required})
        return response.hits

    def take(hits, *, diversify=False, prefer_dose=False):
        # Scores are comparable within a query, not across different questions.
        available = [h for h in hits if h.chunk_id not in selected]
        if diversify:
            available.sort(key=lambda h: h.source_id in sources)
        if prefer_dose:
            available.sort(key=lambda h: dose not in INPUT_LEVELS.get(h.chunk_id, ()))
        if available:
            hit = available[0]
            selected[hit.chunk_id] = hit.model_dump()
            sources.add(hit.source_id)

    # Give each species a measured food observation before powder chemistry.
    diagnosis = []
    for name in species:
        hits = lookup(f"What grassy or prawn tastes did panelists detect in energy bars containing {dose:g}% {name}?",
                      chunk_tag="diagnosis", species=name, required=True, top_k=10)
        diagnosis.append(hits)
        take([h for h in hits if h.chunk_id in TOPICS["bar_sensory"]] or hits, prefer_dose=True)

    if len(species) == 2:
        take(lookup("How did a 50:50 spirulina and chlorella blend affect moisture and taste?",
                    chunk_tag="intervention", species="blend", top_k=1))
    # The limitation is independent of any flavour or species ranking.
    take(lookup("Does a controlled protein bar trial show that flavouring masks an algae off-note?",
                chunk_tag="intervention", topic="masking_limit", nutrition_comparison=False,
                required=True, top_k=1))

    for name in species:
        hits = lookup(f"What protein and fibre did oat cereal snacks and bars with {dose:g}% {name} contain?",
                      chunk_tag="intervention", species=name, topic="protein", nutrition_comparison=True)
        take(hits, prefer_dose=True)

    if request.protein_source != "auto":
        protein = "whey milk protein" if request.protein_source == "milk" else "pea protein isolate"
        take(lookup(f"How did {protein} bars harden during storage?", topic="storage",
                    chunk_tag="intervention"))
    else:
        # The closest matched physical study for chlorella also reports water content.
        name = species[-1]
        take(lookup(f"How did {dose:g}% {name} affect hardness, cutting force and moisture in snack bars?",
                    topic="bar_texture", species=name, chunk_tag="intervention"))

    flavour = {"cocoa-spice": "cinnamon powder", "vanilla": "vanilla and chocolate chips",
               "citrus": "lemon and basil, fruit aroma and taste in fruit snacks"}[request.flavour]
    pairings = lookup(f"What sensory effects were measured with {flavour} and {request.algae.value}?",
                      topic="flavour", chunk_tag="intervention", nutrition_comparison=False,
                      species=species[0] if len(species) == 1 else None)
    ingredient = {"cocoa-spice": "cinnamon", "vanilla": "vanilla", "citrus": "citrus"}[request.flavour]
    take([h for h in pairings if ingredient in h.claim_summary.lower()] or pairings)
    if len(species) == 1:
        name = species[0]
        if request.protein_source == "auto":
            take(lookup(f"How did tasters rate {name} snack bars at {dose:g}% inclusion?",
                        topic="bar_sensory", species=name, chunk_tag="intervention"),
                 diversify=True, prefer_dose=True)
        else:
            take(lookup(f"How did {name} change the hardness and cutting force of cereal bars?",
                        topic="bar_texture", species=name, chunk_tag="intervention"), diversify=True)
        take(lookup(f"How did drying affect odour and moisture of {name} powder?",
                    topic="processing", species=name), diversify=True, prefer_dose=True)
        take(diagnosis[0], diversify=True)
    # Keep the complete ranked lists in the trace. Only selected notes reach generation.
    return list(selected.values())[:8], results
