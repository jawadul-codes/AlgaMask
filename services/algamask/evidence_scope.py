"""Report selection metadata. A paper can cover several outcomes or separate arms."""
import re


# Only joint treatments qualify. Two material links can mean parallel arms.
JOINT = {"CHK-NUTR-BLEND-WHEAT"}
# Only levels with an identifiable ingredient-input denominator. No flour
# substitutions, dry-weight assays or nominal percentages with conflicting totals.
INPUT_LEVELS = {
    "CHK-FST-2020-06719-SPI": (2, 6),
    "CHK-FANARI-CHL": (5,),
    "CHK-FANARI-GRASS": (2.5, 5),
    "CHK-FANARI-SPI": (2.5, 5),
    "CHK-FANARI-SWEET": (2.5, 5),
    "CHK-NUTR-FANARI": (5,),
    "CHK-NUTR-CRNFSJ-2018-26": (7.5,),
    "CHK-NUTR-FRFST-2023-1265828": (2, 6),
    "CHK-NUTR-PRUNE": (3,),
    "CHK-LETRAS": (5,),
}
TOPICS = {
    "bar_sensory": {"CHK-FANARI-SPI", "CHK-FANARI-CHL", "CHK-FANARI-GRASS", "CHK-FANARI-SWEET",
                    "CHK-FSN-2025-70154-SPI", "CHK-FST-2020-06719-SPI", "CHK-NUTR-VALA",
                    "CHK-SNACK-RANGE", "CHK-NUTR-AGR-2017-7026"},
    "bar_texture": {"CHK-NUTR-FANARI", "CHK-NUTR-AGR-2017-7026", "CHK-NUTR-BROWN",
                    "CHK-PET", "CHK-MALECKI", "CHK-BANACH", "CHK-DIETRICH"},
    "protein": {"CHK-NUTR-IJAERS-2021-31", "CHK-NUTR-AGR-2017-7026", "CHK-NUTR-CRNFSJ-2018-26",
                "CHK-NUTR-FRFST-2023-1265828", "CHK-NUTR-GF", "CHK-NUTR-WHEAT", "CHK-NUTR-PEA"},
    "storage": {"CHK-PET", "CHK-BANACH", "CHK-DIETRICH", "CHK-MALECKI", "CHK-UGHETTI-SPI"},
    "processing": {"CHK-NUTR-PRUNE", "CHK-NUTR-LOSS", "CHK-VANDEWALLE-CHL", "CHK-UGHETTI-SPI",
                   "CHK-NUTR-GRACA", "CHK-NUTR-CRNFSJ-2018-26", "CHK-NUTR-FANARI"},
    "flavour": {"CHK-CIN-OTHER-FOODS", "CHK-BOLANHO-SPI", "CHK-PEAR", "CHK-QUINOA",
                "CHK-STIRRED", "CHK-FSN-2025-70154-SPI", "CHK-LETRAS", "CHK-BATISTA-BOTH",
                "CHK-NICCOLAI-SPI", "CHK-FST-2020-06719-SPI", "CHK-PASTA"},
    "encapsulation": {"CHK-PEAR", "CHK-STIRRED", "CHK-QUINOA"},
    "masking_limit": {"CHK-NO-MASK"},
}


def matches_species(name, chunk_id, species):
    if name == "blend":
        return chunk_id in JOINT and set(species) == {"spirulina", "chlorella"}
    return not name or (name in species and chunk_id not in JOINT)


def query_variants(query):
    """Keep the literal question alongside a domain-specific interpretation."""
    q = query.casefold()
    variants = [query]
    if re.search(r"\b(syrups?|binders?)\b", q) and "moisture" in q and "glucose" not in q:
        variants.append("Moisture variation in algae bars using liquid glucose and jaggery as binders")
    if re.search(r"\bboth (algae|powders)\b", q) and re.search(r"equal|together|same|mix", q):
        variants.append("Spirulina and chlorella combined in a single blend. " + query)
    if re.search(r"\b(smell|odou?r|aroma)\b", q) and re.search(r"\b(sample|headspace|compound)\b", q):
        variants.append("Volatile odorants detected by GC-O in headspace. " + query)
    return variants


def missing_measurement(query):
    """Identify requests for project results outside the literature index."""
    q = query.casefold()
    project = re.search(r"\b(algamask|our|we|my|a0|a1|b0)\b", q)
    if not project:
        if re.search(r"\b(blend|50:50)\b", q) and "bar" in q and re.search(
            r"\b(beat|outperform\w*|superior|better than)\b", q
        ):
            return "No indexed bar trial compares a joint blend with both single-species controls."
        return None
    if re.search(r"\b(lot|supplier|purchased?|bought)\b", q):
        return "A reference product cannot identify the purchased lot. Check the batch record."
    if re.search(r"\b(shelf life|shelf-life|hardness|newtons?|break|stored|storage)\b", q):
        return "No matched AlgaMask storage or mechanical test is indexed for this recipe."
    if re.search(r"\b(scores?|taste|flavou?r|aftertaste|mask(?:ed|ing)?|bitterness|fishy|liking)\b", q):
        return "No matched AlgaMask sensory trial is indexed for this comparison."
    if re.search(r"\b(measured|assayed|finished|yield|cooling|cooled|weighed|actual)\b", q):
        return "Finished yield and measured composition require a batch record. Recipe estimates use input mass."
    return None
