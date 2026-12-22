import 'analytics/report_analytics.dart';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:url_launcher/url_launcher.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'design.dart';
import 'sourcing/ingredient_extractor.dart';
import 'sourcing/smart_sourcing_screen.dart';

class ReportView extends StatelessWidget {
  const ReportView({
    super.key,
    required this.result,
    required this.reportUri,
    this.onAdjust,
    this.onNewExperiment,
    this.onOpenHistory,
  });
  final Map<String, dynamic> result;
  final Uri reportUri;
  final VoidCallback? onAdjust;
  final VoidCallback? onNewExperiment;
  final VoidCallback? onOpenHistory;

  String number(dynamic value, {int decimals = 1}) =>
      value is num ? value.toStringAsFixed(decimals) : 'unknown';
  String label(dynamic value) => '$value'.replaceAll('_', ' ');
  Map<String, dynamic> get impact =>
      (result['impact'] as Map?)?.cast<String, dynamic>() ?? {};
  Map<String, dynamic> get nutrition =>
      (impact['nutrition'] as Map?)?.cast<String, dynamic>() ?? {};
  Map<String, dynamic> get screening =>
      (impact['screening'] as Map?)?.cast<String, dynamic>() ?? {};
  Map get interpretation => result['interpretation'] as Map? ?? {};
  bool get hasCandidate =>
      result['status'] == 'report_ready' &&
      (result['formulations'] as List? ?? []).isNotEmpty;
  String get outcomeLabel => result['status'] == 'generation_failed'
      ? 'Explanation blocked'
      : !hasCandidate
      ? 'No candidate returned'
      : result['mode'] == 'mock'
      ? 'Demo only'
      : 'Candidates found';
  String ingredientName(dynamic id) =>
      '${(interpretation['ingredient_names'] as Map?)?[id] ?? label(id)}';
  String get controlsNote =>
      '${interpretation['controls'] ?? 'Base recipe (B0) and Algae version (A0) are comparison controls. Nutrition targets apply to candidates only; controls may exceed those limits.'}';
  List<dynamic> get formulas => [
    ...?result['controls'] as List?,
    ...?result['formulations'] as List?,
  ];

  Widget heading(String title, String subtitle) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Text(
        title,
        style: const TextStyle(
          fontSize: 18,
          fontWeight: FontWeight.w800,
          letterSpacing: -0.4,
        ),
      ),
      const SizedBox(height: 3),
      Text(
        subtitle,
        style: const TextStyle(fontSize: 12, color: AlgaColors.muted),
      ),
    ],
  );

  Widget details(String title, dynamic data) => ExpansionTile(
    tilePadding: EdgeInsets.zero,
    title: Text(
      title,
      style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w700),
    ),
    children: [
      Padding(
        padding: const EdgeInsets.only(bottom: 14),
        child: SelectableText(
          const JsonEncoder.withIndent('  ').convert(data),
          style: const TextStyle(fontSize: 11),
        ),
      ),
    ],
  );

  Future<void> open(BuildContext context, Uri uri) async {
    try {
      if (!['http', 'https'].contains(uri.scheme) ||
          !await launchUrl(uri, webOnlyWindowName: '_blank')) {
        throw StateError('Cannot open link');
      }
    } catch (_) {
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text(
              'Could not open link. Check the backend or source URL.',
            ),
          ),
        );
      }
    }
  }

  Future<void> copy(BuildContext context) async {
    try {
      await Clipboard.setData(
        ClipboardData(text: const JsonEncoder.withIndent('  ').convert(result)),
      );
    } catch (_) {
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text(
              'Could not copy the report. Allow clipboard access or use the print report.',
            ),
          ),
        );
      }
      return;
    }
    if (context.mounted) {
      ScaffoldMessenger.of(context)
          .showSnackBar(const SnackBar(content: Text('Run JSON copied.')));
    }
  }

  String displayName(String id) {
    final names = interpretation['display_names'] as Map? ?? {};
    if (names[id] != null) return '${names[id]}';
    if (id == 'B0') return 'Base recipe';
    if (id == 'A0') return 'Algae version';
    if (id == 'A1' &&
        result['request']?['experiment'] == 'spirulina-proof-v1') {
      return 'Flavour version';
    }
    final candidates = result['formulations'] as List? ?? [];
    final index = candidates.indexWhere(
      (item) => item is Map && item['id'] == id,
    );
    return index < 0 ? id : 'Recipe option ${index + 1}';
  }

  String get consumerOutcome => result['status'] == 'generation_failed'
      ? 'We couldn’t verify this result'
      : hasCandidate
      ? 'Recipe option found'
      : 'No recipe met your choices';

  String get mainReason {
    if (interpretation['primary_blocker'] != null) {
      return '${interpretation['primary_blocker']}';
    }
    final reasons = interpretation['blocking_reasons'] as List? ?? [];
    if (reasons.isNotEmpty) return '${reasons.first}';
    if (screening['reason'] != null) return '${screening['reason']}';
    return result['status'] == 'generation_failed'
        ? 'The evidence explanation did not pass its checks.'
        : 'The checked recipes did not meet all your choices together.';
  }

  Widget _summaryMetric(String name, dynamic value, String unit) => Expanded(
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          name,
          style: const TextStyle(color: AlgaColors.muted, fontSize: 13),
        ),
        const SizedBox(height: 4),
        Text(
          value is num ? '${number(value, decimals: 2)} $unit' : 'Unknown',
          style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w700),
        ),
      ],
    ),
  );

  Widget _selectedCard(BuildContext context, Map selected) {
    final id = '${selected['id']}';
    final values = (nutrition[id] as Map?)?['per_serving'] as Map? ?? {};
    final ingredients = selected['ingredients'] as List? ?? [];
    final mass = result['request']?['serving_g'] ?? selected['total_g'];
    return AlgaCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            displayName(id),
            style: const TextStyle(fontSize: 25, fontWeight: FontWeight.w800),
          ),
          if (result['run_id'] != null)
            Align(alignment: Alignment.centerLeft, child: TextButton.icon(
              onPressed: () => _editTrial(context, id),
              icon: const Icon(Icons.edit_note),
              label: const Text('Tasting outcome & notes'),
            )),
          const SizedBox(height: 5),
          Text(
            'Estimated for $mass g of ingredients before processing',
            style: const TextStyle(color: AlgaColors.muted),
          ),
          const SizedBox(height: 18),
          Row(
            children: [
              _summaryMetric('Protein', values['protein_g'], 'g'),
              _summaryMetric('Energy', values['energy_kcal'], 'kcal'),
              _summaryMetric('Total sugar', values['sugar_g'], 'g'),
            ],
          ),
          const SizedBox(height: 18),
          const Text(
            'Ingredients in this option',
            style: TextStyle(fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: 7),
          for (final item in ingredients)
            if (item is Map)
              Padding(
                padding: const EdgeInsets.only(bottom: 4),
                child: Text(
                  '• ${ingredientName(item['ingredient_id'])}: ${number(item['grams'], decimals: 2)} g',
                ),
              ),
          const SizedBox(height: 12),
          const Text(
            'These are calculations from ingredient records, not measurements of a finished bar. Unknown does not mean zero.',
            style: TextStyle(color: AlgaColors.muted, fontSize: 13),
          ),
          if (canOfferSourcing(result: result, formulation: selected)) ...[
            const SizedBox(height: 16),
            Align(
              alignment: Alignment.centerLeft,
              child: FilledButton.icon(
                onPressed: () => _openSmartSourcing(context, selected),
                icon: const Icon(Icons.shopping_basket_outlined),
                label: const Text('Find ingredients'),
              ),
            ),
          ],
        ],
      ),
    );
  }

  void _openSmartSourcing(BuildContext context, Map selected) {
    Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => SmartSourcingScreen(
          key: ValueKey('sourcing-${result['run_id']}-${selected['id']}'),
          result: result,
          formulation: Map<String, dynamic>.from(selected),
          onNew: onNewExperiment ?? onAdjust,
          onHistory: onOpenHistory,
        ),
      ),
    );
  }

  Widget _timeline(List events) {
    final total = events.fold<double>(0, (sum, event) => sum + event['duration_ms']);
    final corrections = events.where((e) => e['decision'] == 'CORRECTION_REQUESTED').length;
    final seen = events.map((e) => e['agent']).toSet();
    return ExpansionTile(
      tilePadding: EdgeInsets.zero,
      title: const Text('Agent Execution Timeline'),
      subtitle: Text('${total.toStringAsFixed(1)} ms across stages · Corrections: $corrections'),
      children: [
        for (final event in events)
          ListTile(
            contentPadding: EdgeInsets.zero,
            title: Text("${event['sequence']}. ${event['agent']} · ${event['status']}"),
            subtitle: Text("${event['output_summary']}\n${event['duration_ms']} ms · Attempt ${event['attempt']}"),
          ),
        for (final step in result['trace'] as List? ?? [])
          if (!seen.contains(step['agent']))
            ListTile(title: Text("${step['agent']} · skipped")),
      ],
    );
  }

  Widget _detailGroup(String title, List<Widget> children) => Padding(
    padding: const EdgeInsets.only(top: 12),
    child: AlgaCard(
      child: ExpansionTile(
        tilePadding: EdgeInsets.zero,
        title: Text(
          title,
          style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w700),
        ),
        children: children,
      ),
    ),
  );

  Future<void> _editTrial(BuildContext context, String optionId) async {
    final key = 'bench/${result['run_id']}/$optionId';
    try {
      final storage = await SharedPreferences.getInstance();
      final record = storage.getString('$key/tasting');
      final saved = record == null ? <String, dynamic>{} : jsonDecode(record) as Map;
      var notes = saved['notes'] as String? ?? storage.getString(key) ?? '';
      var intensity = saved['intensity'] as String?;
      final flavour = result['request']?['flavour'];
      if (!context.mounted) return;
      final edited = await showDialog<String>(
        context: context,
        builder: (dialog) => AlertDialog(
          scrollable: true,
          title: Text('Tasting · ${displayName(optionId)}'),
          content: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            mainAxisSize: MainAxisSize.min,
            children: [
              const Text('Screening expectation', style: TextStyle(fontWeight: FontWeight.bold)),
              Text('${flavour == null ? '' : 'Flavour direction: ${label(flavour)}. '}Sensory change is unknown until tasted.'),
              const SizedBox(height: 20),
              DropdownButtonFormField<String>(
                isExpanded: true,
                initialValue: intensity ?? 'Unrated',
                decoration: const InputDecoration(labelText: 'Observed algae flavour'),
                items: [for (final level in const ['Unrated', 'Undetectable', 'Mild', 'Moderate', 'Strong'])
                  DropdownMenuItem(value: level, child: Text(level))],
                onChanged: (value) => intensity = value == 'Unrated' ? null : value,
              ),
              const SizedBox(height: 14),
              TextFormField(
                initialValue: notes,
                minLines: 2,
                maxLines: 6,
                decoration: const InputDecoration(labelText: 'Tasting notes', hintText: 'Describe the aftertaste, texture or aroma.'),
                onChanged: (value) => notes = value,
              ),
              const SizedBox(height: 10),
              const Text('Saved in this browser for this run and recipe.', style: TextStyle(color: AlgaColors.muted)),
            ],
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(dialog), child: const Text('Cancel')),
            FilledButton(onPressed: () => Navigator.pop(dialog, jsonEncode({'intensity': intensity, 'notes': notes})), child: const Text('Save outcome')),
          ],
        ),
      );
      if (edited == null) return;
      if (!await storage.setString('$key/tasting', edited)) throw StateError('Save failed');
      if (context.mounted) ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Tasting outcome saved')));
    } catch (_) {
      if (context.mounted) ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Could not access bench notes on this device.')));
    }
  }

  Widget _recipeOptions(List candidates) => LayoutBuilder(
    builder: (context, constraints) {
      final options = candidates.whereType<Map>().toList();
      final columns = constraints.maxWidth >= 1050 ? 3 : 1;
      final width = (constraints.maxWidth - 16 * (columns - 1)) / columns;
      return Wrap(
        spacing: 16,
        runSpacing: 16,
        children: [
          for (final option in options)
            SizedBox(width: width, child: _selectedCard(context, option)),
        ],
      );
    },
  );

  @override
  Widget build(BuildContext context) {
    final selected = _selectedFormula();
    final candidates = result['formulations'] as List? ?? [];
    final mock = result['mode'] == 'mock';
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const Text(
          'YOUR SCREENING RESULT',
          style: TextStyle(
            color: AlgaColors.green,
            fontWeight: FontWeight.w800,
            letterSpacing: 1.2,
          ),
        ),
        const SizedBox(height: 12),
        Text(
          consumerOutcome,
          style: const TextStyle(fontSize: 34, fontWeight: FontWeight.w800),
        ),
        const SizedBox(height: 8),
        if (!hasCandidate)
          Text(mainReason, style: const TextStyle(fontSize: 16)),
        if (mock)
          const Padding(
            padding: EdgeInsets.only(top: 8),
            child: AlgaNotice(
              text: 'Demo result using synthetic fixtures. These numbers are illustrative.',
            ),
          ),
        if ((result['request']?['exclusions'] as List? ?? []).isNotEmpty)
          Padding(
            padding: const EdgeInsets.only(top: 10),
            child: Text(
              '${result['request']?['exclusion_mode'] == 'ingredient_preference' ? 'Ingredient preferences (allergy safety not verified)' : 'Verified-free-from requirements'}: ${(result['request']['exclusions'] as List).map(label).join(', ')}',
            ),
          ),
        const SizedBox(height: 12),
        const AlgaNotice(
          text: 'Experimental screening only. This does not establish flavour performance, food safety, or approval to make or eat this recipe.',
        ),
        const SizedBox(height: 16),
        if (candidates.length > 1)
          _detailGroup('Compare options', [
            Table(children: [
              const TableRow(children: [Text('Option'), Text('Protein (g)'), Text('Energy (kcal)'), Text('Sugar (g)')]),
              for (final option in candidates)
                TableRow(children: [
                  Text(displayName('${option['id']}')),
                  for (final nutrient in ['protein_g', 'energy_kcal', 'sugar_g'])
                    Text(number(nutrition[option['id']]?['per_serving']?[nutrient], decimals: 2)),
                ]),
            ]),
          ]),
        ExpansionTile(title: const Text('Visual analytics'), children: [ReportAnalytics(result: result)]),
        if (selected != null) _recipeOptions(candidates),
        if (selected == null)
          AlgaCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'What to do next',
                  style: TextStyle(fontSize: 20, fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: 6),
                const Text(
                  'Adjust your choices and run the check again. The detailed checks below explain what stopped this run.',
                ),
                if (onAdjust != null)
                  Padding(
                    padding: const EdgeInsets.only(top: 12),
                    child: FilledButton(
                      onPressed: onAdjust,
                      child: const Text('Adjust my choices'),
                    ),
                  ),
              ],
            ),
          ),
        if (selected != null)
          const Padding(
            padding: EdgeInsets.only(top: 14, bottom: 2),
            child: Text(
              'Next step: review the ingredient estimates and evidence limits before deciding what to investigate further.',
            ),
          ),
        _detailGroup('How these recipes were compared', [_candidates()]),
        _detailGroup('Nutrition details', [_nutrition()]),
        _detailGroup('Sources and what they can tell us', [_evidence(context)]),
        _detailGroup('Screening checks', [_checks()]),
        _detailGroup('Full research details', [
          Text(result['mode'] == 'mock'
              ? 'MOCK · synthetic fixtures'
              : result['mode'] == 'rag_development'
                  ? 'LOCAL RAG · development data'
                  : 'LOCAL RAG · released evidence'),
          details('Submitted settings', result['request']),
          details('Dataset provenance', result['retrieval'] ?? {}),
          details('Retrieved evidence', result['evidence'] ?? []),
          if ((result['timeline'] as List? ?? []).isNotEmpty)
            _timeline(result['timeline'] as List),
          details('Six-agent trace', result['trace'] ?? []),
          details('Limitations', result['limitations'] ?? []),
          const SizedBox(height: 12),
          Wrap(
            spacing: 10,
            runSpacing: 10,
            children: [
              FilledButton.icon(
                onPressed: () => open(context, reportUri),
                icon: const Icon(Icons.description_outlined),
                label: const Text('Open print report'),
              ),
              OutlinedButton.icon(
                onPressed: () => copy(context),
                icon: const Icon(Icons.copy_outlined),
                label: const Text('Copy run JSON'),
              ),
            ],
          ),
        ]),
      ],
    );
  }

  Map? _selectedFormula() {
    if (!hasCandidate) return null;
    final candidates = result['formulations'] as List? ?? [];
    for (final item in candidates) {
      if (item is Map && item['id'] == 'A1') return item;
    }
    if (candidates.isNotEmpty && candidates.first is Map) {
      return candidates.first as Map;
    }
    return null;
  }

  Widget _candidates() => AlgaCard(
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        heading(
          'Candidate comparison',
          'Formula mass and estimated key outputs per serving',
        ),
        const SizedBox(height: 8),
        Text(
          controlsNote,
          style: const TextStyle(fontSize: 12, color: AlgaColors.muted),
        ),
        const Text(
          'Ingredient amounts are displayed to four decimal places; JSON retains calculation precision.',
          style: TextStyle(fontSize: 11, color: AlgaColors.muted),
        ),
        const SizedBox(height: 17),
        if (formulas.isEmpty)
          const Text(
            'No formulations were returned for this run.',
            style: TextStyle(color: AlgaColors.muted),
          ),
        for (final raw in formulas)
          if (raw is Map) _formulaRow(raw),
      ],
    ),
  );

  Widget _formulaRow(Map formula) {
    final id = '${formula['id']}';
    final isSelected = id == _selectedFormula()?['id'];
    final isControl = (result['controls'] as List? ?? []).any(
      (f) => f is Map && f['id'] == id,
    );
    final ingredients = formula['ingredients'] as List? ?? [];
    final estimate = nutrition[id] as Map?;
    final perServing = estimate?['per_serving'] as Map?;
    final total = formula['total_g'] is num
        ? (formula['total_g'] as num).toDouble()
        : 0.0;
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(13),
      decoration: BoxDecoration(
        color: isSelected ? const Color(0xfff3f8f1) : Colors.white,
        border: Border.all(
          color: isSelected ? AlgaColors.green : AlgaColors.line,
        ),
        borderRadius: BorderRadius.circular(8),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            isControl
                ? 'Comparison control · candidate nutrition limits do not apply'
                : 'Candidate · requested nutrition targets checked',
            style: const TextStyle(fontSize: 11, color: AlgaColors.muted),
          ),
          const SizedBox(height: 7),
          Row(
            children: [
              Container(
                width: 42,
                height: 34,
                alignment: Alignment.center,
                decoration: BoxDecoration(
                  color: isSelected ? AlgaColors.forest : AlgaColors.pale,
                  borderRadius: BorderRadius.circular(5),
                ),
                child: Text(
                  id,
                  style: TextStyle(
                    color: isSelected ? Colors.white : AlgaColors.forest,
                    fontWeight: FontWeight.w800,
                  ),
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Text(
                  displayName(id),
                  style: const TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w700,
                  ),
                  maxLines: 2,
                ),
              ),
              Text(
                '${number(total)} g',
                style: const TextStyle(fontSize: 12, color: AlgaColors.muted),
              ),
            ],
          ),
          const SizedBox(height: 11),
          ClipRRect(
            borderRadius: BorderRadius.circular(4),
            child: SizedBox(
              height: 10,
              child: Row(
                children: [
                  for (var i = 0; i < ingredients.length; i++)
                    if (ingredients[i] is Map &&
                        ingredients[i]['grams'] is num &&
                        total > 0)
                      Expanded(
                        flex:
                            (((ingredients[i]['grams'] as num).toDouble() /
                                        total) *
                                    1000)
                                .round()
                                .clamp(1, 1000),
                        child: Container(
                          color: [
                            AlgaColors.forest,
                            const Color(0xff8ba88e),
                            const Color(0xffb8c9b3),
                            const Color(0xffc7b09e),
                            const Color(0xffded7c6),
                          ][i % 5],
                        ),
                      ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 8),
          Wrap(
            spacing: 13,
            runSpacing: 4,
            children: [
              for (final ingredient in ingredients)
                if (ingredient is Map)
                  Text(
                    '${ingredientName(ingredient['ingredient_id'])} ${number(ingredient['grams'], decimals: 4)} g',
                    style: const TextStyle(
                      fontSize: 10,
                      color: AlgaColors.muted,
                    ),
                  ),
            ],
          ),
          const SizedBox(height: 9),
          Text(
            'Estimated protein: ${number(perServing?['protein_g'], decimals: 2)} g   ·   Energy: ${number(perServing?['energy_kcal'], decimals: 2)} kcal',
            style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w700),
          ),
          if ((formula['warnings'] as List? ?? []).isNotEmpty)
            details('Formula warnings', formula['warnings']),
        ],
      ),
    );
  }

  Widget _nutrition() => AlgaCard(
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        heading(
          'Nutrition estimate',
          'Calculated composition; missing values remain unknown',
        ),
        const SizedBox(height: 14),
        Text(
          '${impact['explanation'] ?? 'No nutrition comparison available.'}',
          style: const TextStyle(fontSize: 12, color: AlgaColors.muted),
        ),
        const SizedBox(height: 12),
        Text(
          hasCandidate
              ? 'Selected candidate sugar: ${number(((nutrition[_selectedFormula()?['id']] as Map?)?['per_serving'] as Map?)?['sugar_g'], decimals: 3)} g. Unknown does not mean zero.'
              : 'No candidate nutrition values are available.',
          style: const TextStyle(fontSize: 12, color: AlgaColors.muted),
        ),
        if (nutrition.isEmpty)
          const Text(
            'No composition estimates were returned.',
            style: TextStyle(color: AlgaColors.muted),
          ),
        for (final entry in nutrition.entries)
          if (entry.value is Map) _nutritionRow(entry.key, entry.value as Map),
        const SizedBox(height: 5),
        Text(
          'Estimated protein-density change: ${number(impact['nutrition_change_pct'])}%  ·  Sensory change: unknown  ·  Prototype panel participants: 0',
          style: const TextStyle(fontSize: 11, color: AlgaColors.muted),
        ),
      ],
    ),
  );

  Widget _nutritionRow(String id, Map estimate) {
    final perServing = estimate['per_serving'] as Map? ?? {};
    return ExpansionTile(
      tilePadding: EdgeInsets.zero,
      title: Text(
        '${displayName(id)} ($id) · composition estimate',
        style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w700),
      ),
      subtitle: Text(
        'Protein ${number(perServing['protein_g'])} g  ·  Energy ${number(perServing['energy_kcal'], decimals: 0)} kcal',
        style: const TextStyle(fontSize: 11),
      ),
      children: [
        for (final nutrient in perServing.entries)
          ListTile(
            dense: true,
            contentPadding: EdgeInsets.zero,
            title: Text(
              '${nutrient.key}: ${number(nutrient.value, decimals: 3)} per serving',
              style: const TextStyle(fontSize: 12),
            ),
            subtitle: Text(
              'Per 100 g: ${number((estimate['per_100g'] as Map?)?[nutrient.key], decimals: 3)} · Missing forms: ${((estimate['missing'] as Map?)?[nutrient.key] as List? ?? []).join(', ')}',
              style: const TextStyle(fontSize: 11),
            ),
          ),
        Text(
          'Protein g per 100 kcal: ${number(estimate['protein_g_per_100_kcal'], decimals: 3)}',
          style: const TextStyle(fontSize: 11),
        ),
        for (final warning in estimate['warnings'] as List? ?? [])
          Text(
            '$warning',
            style: const TextStyle(fontSize: 11, color: AlgaColors.amber),
          ),
        details('Nutrition source records', estimate['records'] ?? []),
      ],
    );
  }

  Widget _evidence(BuildContext context) {
    final generation = result['generation'] as Map?;
    final claims =
        generation?['status'] == 'complete' &&
            result['status'] != 'generation_failed'
        ? ((generation?['claims'] as List?) ?? <dynamic>[])
        : <dynamic>[];
    final evidence = result['evidence'] as List? ?? [];
    return AlgaCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          heading(
            'Evidence context and limits',
            'Retrieved studies provide context; recipe masking efficacy is unverified',
          ),
          const SizedBox(height: 12),
          Text(
            '${generation?['method'] ?? 'No generated explanation'} · ${generation?['status'] ?? 'unavailable'}  ·  ${evidence.length} retrieved records',
            style: const TextStyle(fontSize: 11, color: AlgaColors.muted),
          ),
          if (generation?['limitation'] != null)
            Padding(
              padding: const EdgeInsets.only(top: 7),
              child: Text(
                '${generation!['limitation']}',
                style: const TextStyle(fontSize: 11, color: AlgaColors.muted),
              ),
            ),
          const SizedBox(height: 10),
          if (claims.isEmpty)
            const Text(
              'No cited explanation was returned.',
              style: TextStyle(fontSize: 12, color: AlgaColors.muted),
            ),
          for (final item in claims)
            if (item is Map)
              Container(
                margin: const EdgeInsets.only(bottom: 8),
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  border: Border.all(color: AlgaColors.line),
                  borderRadius: BorderRadius.circular(7),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      '${item['text']}',
                      style: const TextStyle(fontSize: 12, height: 1.45),
                    ),
                    const SizedBox(height: 7),
                    ..._scopeWidgets(item),
                    const SizedBox(height: 8),
                    Text(
                      '${(item['citation'] as Map?)?['chunk_id'] ?? 'Citation'} · ${(item['citation'] as Map?)?['source_id'] ?? 'source unknown'}',
                      style: const TextStyle(
                        fontSize: 10,
                        fontWeight: FontWeight.w800,
                        color: AlgaColors.green,
                      ),
                    ),
                    details('Citation provenance', item['citation']),
                  ],
                ),
              ),
          if (claims.isEmpty && evidence.isNotEmpty) ...[
            const SizedBox(height: 8),
            for (final item in evidence.take(3))
              if (item is Map)
                Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      '${item['source_title'] ?? item['title'] ?? item['source_id']}: ${item['claim_summary'] ?? item['text'] ?? ''}',
                      style: const TextStyle(fontSize: 12, height: 1.5),
                    ),
                    ..._scopeWidgets({'citation': item}),
                  ],
                ),
          ],
        ],
      ),
    );
  }

  List<Widget> _scopeWidgets(Map claim) {
    final citation = claim['citation'] as Map? ?? {};
    final scope =
        (interpretation['evidence'] as Map?)?[citation['chunk_id']] as Map?;
    return [
      Text(
        '${scope?['label'] ?? 'Background context · recipe applicability unverified'}',
        style: const TextStyle(
          fontSize: 11,
          fontWeight: FontWeight.w700,
          color: AlgaColors.amber,
        ),
      ),
      Text(
        'Study material: ${citation['matrix'] ?? 'not recorded'}. Source statement support: ${citation['support_class'] ?? 'unknown'}. Review: ${citation['review_status'] ?? 'unknown'}.',
        style: const TextStyle(fontSize: 11, color: AlgaColors.muted),
      ),
      for (final note
          in scope?['notes'] as List? ??
              [
                'Selected flavour, inclusion and masking effect have not been validated for this recipe.',
              ])
        Text(
          '$note',
          style: const TextStyle(fontSize: 11, color: AlgaColors.muted),
        ),
    ];
  }

  Widget _checks() {
    final verdicts = screening['verdicts'] as Map? ?? {};
    return AlgaCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          heading(
            'Screening checks',
            'Automated checks against experiment constraints',
          ),
          const SizedBox(height: 12),
          if (screening['search_version'] != null)
            Text(
              'Policy ${screening['search_version']}',
              style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w700),
            ),
          if (screening['scope'] != null)
            Text(
              '${screening['scope']}',
              style: const TextStyle(fontSize: 11, color: AlgaColors.muted),
            ),
          if (screening['reason'] != null)
            Padding(
              padding: const EdgeInsets.only(top: 7),
              child: Text(
                '${screening['reason']}',
                style: const TextStyle(fontSize: 12, color: AlgaColors.amber),
              ),
            ),
          if (verdicts.isEmpty)
            const Padding(
              padding: EdgeInsets.only(top: 12),
              child: Text(
                'No screening verdicts were returned.',
                style: TextStyle(color: AlgaColors.muted),
              ),
            ),
          for (final entry in verdicts.entries)
            _checkRow('${entry.key}', entry.value as List? ?? []),
          if (screening.isNotEmpty)
            details('Search and comparison basis', screening),
        ],
      ),
    );
  }

  Widget _checkRow(String id, List reasons) => Container(
    margin: const EdgeInsets.only(top: 9),
    padding: const EdgeInsets.all(10),
    decoration: BoxDecoration(
      border: Border.all(color: AlgaColors.line),
      borderRadius: BorderRadius.circular(7),
    ),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(
          reasons.isEmpty ? Icons.check_circle : Icons.info_outline_rounded,
          size: 18,
          color: reasons.isEmpty ? AlgaColors.green : AlgaColors.amber,
        ),
        const SizedBox(width: 9),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                id,
                style: const TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.w800,
                ),
              ),
              Text(
                reasons.isEmpty
                    ? 'Passed computational checks'
                    : reasons.join(' '),
                style: const TextStyle(
                  fontSize: 11,
                  color: AlgaColors.muted,
                  height: 1.4,
                ),
              ),
            ],
          ),
        ),
      ],
    ),
  );
}

