import 'package:flutter/material.dart';
import 'package:fl_chart/fl_chart.dart';

import 'calculations.dart';
import 'charts.dart';

class ReportAnalytics extends StatefulWidget {
  const ReportAnalytics({super.key, required this.result});
  final Map<String, dynamic> result;
  @override
  State<ReportAnalytics> createState() => _ReportAnalyticsState();
}

class _ReportAnalyticsState extends State<ReportAnalytics> {
  String metric = 'protein_g';
  int recipe = 0;
  int? ingredient;
  String? category;
  @override
  Widget build(BuildContext context) {
    final r = widget.result,
        impact = object(r['impact']),
        nutrition = object(impact['nutrition']);
    final formulas = records(r['formulations']),
        evidence = records(r['evidence']),
        events = records(r['timeline']);
    final durations = events
        .map((event) => finiteNumber(event['duration_ms']))
        .whereType<double>()
        .toList();
    final recordedTime = measured(
      durations.fold<double>(0, (a, b) => a + b),
      'ms',
    );
    final interpretation = object(r['interpretation']),
        names = object(interpretation['display_names']);
    final request = object(r['request']);
    final index = recipe < formulas.length ? recipe : 0;
    final selected = formulas.isEmpty ? <String, dynamic>{} : formulas[index];
    final ingredients = records(selected['ingredients']);
    final masses = ingredients.map((v) => finiteNumber(v['grams'])).toList();
    final total = masses.whereType<double>().fold<double>(0, (a, b) => a + b);
    final declared = finiteNumber(selected['total_g']);
    final massValid =
        masses.every((v) => v != null && v > 0) &&
        total > 0 &&
        declared != null &&
        (total - declared).abs() <= 0.001;
    final values = object(object(nutrition[selected['id']])['per_serving']);
    final unit = metric == 'energy_kcal' ? 'kcal' : 'g';
    final categories = counts(
      evidence.map((v) => '${v['chunk_tag'] ?? 'Unclassified'}'),
    );
    final sources = evidence
        .map((v) => v['source_id'] ?? v['source_url'])
        .whereType<String>()
        .where((v) => v.isNotEmpty)
        .toSet();
    final filtered = evidence.where(
      (e) =>
          category == null || '${e['chunk_tag'] ?? 'Unclassified'}' == category,
    );
    final ingredientNames = object(interpretation['ingredient_names']);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (formulas.isNotEmpty)
          ChartSection(
            title: 'Compare recipe estimates',
            child: Column(
              children: [
                Wrap(
                  spacing: 8,
                  children: [
                    for (final m in {
                      'protein_g': 'Protein',
                      'energy_kcal': 'Energy',
                      'sugar_g': 'Sugar',
                    }.entries)
                      ChoiceChip(
                        label: Text(m.value),
                        selected: metric == m.key,
                        onSelected: (_) => setState(() => metric = m.key),
                      ),
                  ],
                ),
                ValueBars(
                  unit: unit,
                  values: {
                    for (final f in formulas)
                      '${names[f['id']] ?? f['id']}': object(
                        object(nutrition[f['id']])['per_serving'],
                      )[metric],
                  },
                ),
                const Text(
                  'Protein: higher estimate; energy and sugar: lower estimate. Equal values are ties. These are separate trade-offs.',
                ),
              ],
            ),
          ),
        if (formulas.isNotEmpty)
          ChartSection(
            title: 'Nutrition targets and ingredient input',
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Wrap(
                  spacing: 8,
                  children: [
                    for (var i = 0; i < formulas.length; i++)
                      ChoiceChip(
                        label: Text(
                          '${names[formulas[i]['id']] ?? formulas[i]['id']}',
                        ),
                        selected: index == i,
                        onSelected: (_) => setState(() {
                          recipe = i;
                          ingredient = null;
                        }),
                      ),
                  ],
                ),
                for (final pair in [
                  ('protein_g', 'min_protein_g', true),
                  ('energy_kcal', 'max_energy_kcal', false),
                  ('sugar_g', 'max_sugar_g', false),
                ])
                  Builder(
                    builder: (context) {
                      final a = finiteNumber(values[pair.$1]),
                          t = finiteNumber(request[pair.$2]);
                      final margin = targetMargin(a, t, minimum: pair.$3);
                      return Padding(
                        padding: const EdgeInsets.symmetric(vertical: 8),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              '${pair.$1}: ${measured(a, pair.$1 == 'energy_kcal' ? 'kcal' : 'g')} · ${t == null
                                  ? 'Target not specified'
                                  : a == null
                                  ? 'Nutrient data unavailable'
                                  : '${margin! >= 0 ? 'Target met' : 'Target missed'} · margin ${measured(margin)}'}',
                            ),
                            if (a != null && t != null && t > 0)
                              LinearProgressIndicator(
                                value: (a / t).clamp(0, 1),
                              ),
                          ],
                        ),
                      );
                    },
                  ),
                const Text(
                  'Ingredient input mass; finished product yield is unmeasured.',
                ),
                if (massValid)
                  SizedBox(
                    height: 220,
                    child: PieChart(
                      PieChartData(
                        centerSpaceRadius: 45,
                        sections: [
                          for (var i = 0; i < ingredients.length; i++)
                            PieChartSectionData(
                              value: masses[i],
                              color: chartColors[i % chartColors.length],
                              title: '',
                              radius: ingredient == i ? 65 : 55,
                            ),
                        ],
                        pieTouchData: PieTouchData(
                          touchCallback: (event, response) {
                            if (event.isInterestedForInteractions) {
                              setState(
                                () => ingredient = response
                                    ?.touchedSection
                                    ?.touchedSectionIndex,
                              );
                            }
                          },
                        ),
                      ),
                      duration: Duration.zero,
                    ),
                  ),
                if (!massValid)
                  const Text(
                    'Composition percentages unavailable: input masses are missing or inconsistent.',
                  ),
                for (var i = 0; i < ingredients.length; i++)
                  ListTile(
                    selected: ingredient == i,
                    onTap: () => setState(() => ingredient = i),
                    title: Text(
                      '${ingredientNames[ingredients[i]['ingredient_id']] ?? ingredients[i]['ingredient_id']}',
                    ),
                    subtitle: Text(
                      '${measured(ingredients[i]['grams'], 'g')}${massValid ? ' · ${(masses[i]! / total * 100).toStringAsFixed(2)}% of ingredient input' : ''}',
                    ),
                  ),
              ],
            ),
          ),
        ChartSection(
          title: 'Scientific evidence overview',
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                '${evidence.length} retrieved notes · ${sources.length} identified unique sources · ${records(object(r['generation'])['claims']).length} selected claims',
              ),
              const Text(
                'Notes without source identifiers are excluded from unique-source totals. More notes do not establish greater effectiveness.',
              ),
              ValueBars(values: categories),
              ValueBars(
                values: counts(
                  evidence.map(
                    (e) =>
                        '${object(object(interpretation['evidence'])[e['chunk_id']])['label'] ?? 'Applicability unavailable'}',
                  ),
                ),
              ),
              Wrap(
                spacing: 8,
                children: [
                  ChoiceChip(
                    label: const Text('All evidence'),
                    selected: category == null,
                    onSelected: (_) => setState(() => category = null),
                  ),
                  for (final c in categories.keys)
                    ChoiceChip(
                      label: Text(c),
                      selected: category == c,
                      onSelected: (_) => setState(() => category = c),
                    ),
                ],
              ),
              for (final e in filtered)
                ListTile(
                  title: Text(
                    '${e['source_title'] ?? e['source_id'] ?? e['chunk_id'] ?? 'Source unavailable'}',
                  ),
                  subtitle: Text(
                    '${e['claim_summary'] ?? e['claim'] ?? e['text'] ?? ''}\n${e['source_url'] ?? ''}\n${object(object(interpretation['evidence'])[e['chunk_id']])['label'] ?? 'Applicability unavailable'}',
                  ),
                ),
              const Text(
                'Full citations, source locations and scientific qualifications remain in the source section below.',
              ),
            ],
          ),
        ),
        ChartSection(
          title: 'Recorded agent processing time',
          child: Column(
            children: [
              if (durations.isEmpty)
                const Text('Execution timing unavailable for this experiment.')
              else if (durations.length == events.length)
                Text('$recordedTime recorded total')
              else
                Text(
                  '$recordedTime recorded for ${durations.length} of ${events.length} events',
                ),
              ValueBars(
                unit: 'ms',
                values: {
                  for (final e in events)
                    '${e['sequence']} · ${e['agent']} · attempt ${e['attempt']} · ${e['status']}':
                        e['duration_ms'],
                },
              ),
              Text(
                '${events.length} recorded events · ${events.map((e) => finiteNumber(e['correction_attempt']) ?? 0).fold<double>(0, (a, b) => a > b ? a : b).toInt()} correction cycles',
              ),
              const Text(
                'Recorded stages exclude network and other request overhead. Finalization is not an additional AI agent.',
              ),
            ],
          ),
        ),
        if (object(impact['screening']).isNotEmpty)
          ChartSection(
            title: 'Screening audit',
            child: Text(
              object(impact['screening']).entries
                  .where((e) => e.value is num || e.value is bool)
                  .map((e) => '${e.key}: ${e.value}')
                  .join('\n'),
            ),
          ),
      ],
    );
  }
}
