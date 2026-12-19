from ..generation import generate_explanation


def explain(request, evidence, dataset_hash, provider=None, *, previous=None):
    return generate_explanation(request.model_dump(mode="json"), evidence, dataset_hash, provider,
                                single_step=True, previous=previous)


def run(request, evidence):
    return {"strategy": request.flavour, "chunk_ids": [row["chunk_id"] for row in evidence], "score": None, "status": "assumed for demo"}
