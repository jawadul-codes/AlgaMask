"""Presentation derived from stored facts; never upgrades source support to recipe proof."""
from .evidence_scope import INPUT_LEVELS, JOINT

INGREDIENT_NAMES = {
    'IF-SPI-PWD': 'Spirulina powder', 'IF-CHL-PWD': 'Chlorella powder',
    'IF-OAT-DRY': 'Dry oats', 'IF-DATE-DRIED': 'Dried dates',
    'IF-COCOA-PWD': 'Cocoa powder', 'IF-CINN-PWD': 'Cinnamon powder',
    'IF-VAN-EXT': 'Vanilla extract', 'IF-ORANGE-PEEL': 'Raw orange peel',
    'IF-WHEY-PWD': 'Whey protein powder isolate (beverage reference)',
}


def display_name(result, formula_id):
    """Human-readable role derived at read time; stored recipe IDs stay stable."""
    fixed = result.request.experiment == 'spirulina-proof-v1'
    if formula_id == 'B0':
        return 'Base recipe'
    if formula_id == 'A0':
        return 'Algae version'
    if fixed and formula_id == 'A1':
        return 'Flavour version'
    for index, formula in enumerate(result.formulations, 1):
        if formula.id == formula_id:
            return f'Recipe option {index}'
    return formula_id


def evidence_scope(item, request):
    requested = {'spirulina', 'chlorella'} if request.algae.value == 'blend' else {request.algae.value}
    species = set(item.get('species', []))
    matrix = item.get('matrix') or 'not recorded'
    tag = item.get('chunk_tag')
    label = ('Hypothesis or evidence limitation' if item.get('support_class') == 'hypothesis'
             else 'Species background' if tag == 'diagnosis' and requested <= species
             else 'Related-study background')
    notes = [f'Study material: {matrix}.']
    levels = INPUT_LEVELS.get(item.get('chunk_id'))
    if levels:
        compared = ', '.join(f'{v:g}%' for v in levels)
        dose = request.inclusion_pct / len(requested)
        notes.append(f'Study input levels excluding control were {compared}. '
                     f'This recipe uses {dose:g}% per species by input weight.')
    if item.get('chunk_id') in JOINT:
        notes.append('Both algae were combined in one treatment. The food matrix differs from this recipe.')
    elif request.algae.value == 'blend' and len(species) == 2:
        notes.append('The two species are discussed separately. This provides no joint treatment result.')
    elif not species:
        notes.append('Species applicability is unspecified.')
    elif not requested <= species:
        notes.append('The study does not cover all requested algae species.')
    else:
        notes.append('The study includes the requested species; material and supplier may differ.')
    notes.append('Source support describes the cited statement, not validation of this recipe.')
    notes.append('The selected flavour, inclusion and masking effect have not been validated for this recipe.')
    return {'label': label, 'notes': notes, 'recipe_validated': False}


def interpret(result):
    status = result.status
    if status == 'generation_failed':
        title = 'Evidence explanation could not be verified'
        reason = 'No formulation is available because the cited explanation failed its checks.'
    elif status != 'report_ready' or not result.formulations:
        title = 'No candidate returned for this configuration'
        reason = 'No candidate was returned. Review the recorded reasons below before adjusting inputs.'
    elif result.mode == 'mock':
        title = 'Demonstration result — synthetic ingredients and evidence'
        reason = 'This result is a software fixture; it does not establish nutritional or sensory performance.'
    else:
        title = 'Candidates passed computational checks'
        screening = result.impact.get('screening') or {}
        version = screening.get('search_version')
        if result.request.experiment == 'spirulina-proof-v1':
            reason = 'Fixed ingredient amounts were checked against the requested targets.'
        elif version == 'protein-source-grid-v3':
            reason = ('The first option has the highest estimated protein among passing recipes. In auto mode, '
                      'a passing option from the other protein path appears next when available, followed by the next ranked option. '
                      'Values apply to named reference products. This is not a sensory ranking.')
        elif version == 'protein-base-grid-v2':
            reason = ('Candidates from the protein-base grid (dates, flavour, and beverage whey isolate at 0/10/20% of input, replacing oats) '
                      'are ordered by estimated protein, then candidate ID. This is not a sensory ranking.')
        elif version in (None, 'exact-form-grid-v1'):
            reason = 'Candidates from nine recipe variations are ordered by estimated protein, then candidate ID.'
        else:
            reason = screening.get('scope') or 'Candidates are ordered by estimated protein, then candidate ID.'
    reasons = []
    if status != 'report_ready' or not result.formulations:
        audit = result.impact.get('screening', {})
        if audit.get('reason'):
            reasons.append(audit['reason'])
        for errors in audit.get('verdicts', {}).values():
            reasons.extend(errors)
        for step in result.trace:
            if step.status == 'blocked':
                reasons.append(step.summary)
    specific_reasons = [reason for errors in (result.impact.get('screening') or {}).get('verdicts', {}).values()
                        for reason in errors]
    primary_blocker = (specific_reasons[0] if specific_reasons else reasons[0] if reasons else reason)
    sensory = 'Sensory effects and flavour masking are unmeasured. No risk score or improvement percentage is available.'
    if any(isinstance(item.get('relative_risk'), (int, float)) for item in result.sensory_map):
        sensory += ' Historical demo scores in the stored record are illustrative only, not measurements.'
    values = (result.impact.get('nutrition', {}).get(result.formulations[0].id, {}).get('per_serving', {})
              if result.formulations else {})
    unavailable = [label for key, label in [('protein_g', 'protein'), ('energy_kcal', 'energy'), ('sugar_g', 'sugar')]
                   if values.get(key) is None]
    nutrition_notice = ('No candidate nutrition values are available.' if not result.formulations else
                        'Selected candidate has unknown ' + ', '.join(unavailable) + '. Unknown does not mean zero.'
                        if unavailable else 'Selected candidate nutrition values are composition estimates, not product measurements.')
    ingredient_names = dict(INGREDIENT_NAMES)
    for estimate in result.impact.get('nutrition', {}).values():
        for record in estimate.get('records', []):
            if record.get('nutrition_source_type') == 'supplier_label' and record.get('ingredient_name'):
                ingredient_names[record['ingredient_form_id']] = record['ingredient_name']
            elif record.get('nutrition_id') == 'NUT-CHL-ALGOMED-LABEL':
                ingredient_names['IF-CHL-PWD'] = 'Algomed chlorella powder (reference)'
    return {'version': 'report-clarity-v1', 'title': title, 'reason': reason,
            'outcome': ('We couldn’t verify this result' if status == 'generation_failed' else
                        'Recipe option found' if status == 'report_ready' and result.formulations else
                        'No recipe met your choices'),
            'display_names': {formula.id: display_name(result, formula.id)
                              for formula in result.controls + result.formulations},
            'ingredient_names': ingredient_names,
            'nutrition_notice': nutrition_notice,
            'blocking_reasons': list(dict.fromkeys(reasons)),
            'primary_blocker': primary_blocker,
            'sensory': sensory,
            'controls': ('Base recipe (B0) and Algae version (A0) are comparison controls. Nutrition targets apply to candidates only; controls may exceed those limits.'
                         + (' Flavour and algae are replaced with oats. Beverage whey isolate, when the top candidate uses it, remains in both controls and is a milk ingredient.'
                            if (result.impact.get('screening') or {}).get('search_version') == 'protein-base-grid-v2' else
                            ' Flavour and algae are replaced with oats; the selected protein powder remains in both controls.'
                            if (result.impact.get('screening') or {}).get('search_version') == 'protein-source-grid-v3' else '')),
            'mass_basis': f'Nutrition is estimated per {result.request.serving_g:g} g ingredient input. Finished product yield is unmeasured.',
            'evidence': {e['chunk_id']: evidence_scope(e, result.request) for e in result.evidence}}
