import 'dart:async';

import 'package:flutter/material.dart';

import 'api_client.dart';
import 'design.dart';
import 'history_screen.dart';
import 'report_view.dart';

class InputScreen extends StatefulWidget {
  const InputScreen({super.key, this.client});
  final ApiClient? client;
  @override
  State<InputScreen> createState() => _InputScreenState();
}

class _InputScreenState extends State<InputScreen> {
  late final ApiClient client = widget.client ?? ApiClient();
  int stage = 0;
  bool forward = true;
  final scroll = ScrollController();
  final form = GlobalKey<FormState>();
  final protein = TextEditingController();
  final energy = TextEditingController();
  final sugar = TextEditingController();
  String proteinSource = 'auto';
  String algae = 'spirulina', flavour = 'cocoa-spice';
  double inclusion = 5, serving = 45;
  final exclusions = <String>{};
  String exclusionMode = 'ingredient_preference';
  bool loading = false, fixedProof = false;
  String? error;
  Map<String, dynamic>? result;
  Map<String, dynamic>? feasibility;
  String? checkError;
  bool checking = true;
  Timer? debounce;
  Future<void>? activeCheck;
  int revision = 0;

  Map<String, dynamic> inputs() => {
    if (fixedProof) 'experiment': 'spirulina-proof-v1',
    'algae': fixedProof ? 'spirulina' : algae,
    'inclusion_pct': fixedProof ? 2.0 : inclusion,
    'serving_g': fixedProof ? 45.0 : serving,
    if (!fixedProof && proteinSource != 'auto') 'protein_source': proteinSource,
    'flavour': fixedProof ? 'cocoa-spice' : flavour,
    'exclusions': exclusions.toList(),
    if (exclusions.isNotEmpty) 'exclusion_mode': exclusionMode,
    if (protein.text.trim().isNotEmpty)
      'min_protein_g': double.parse(protein.text.trim()),
    if (energy.text.trim().isNotEmpty)
      'max_energy_kcal': double.parse(energy.text.trim()),
    if (sugar.text.trim().isNotEmpty)
      'max_sugar_g': double.parse(sugar.text.trim()),
  };

  @override
  void initState() {
    super.initState();
    for (final field in [protein, energy, sugar]) {
      field.addListener(scheduleCheck);
    }
    scheduleCheck();
  }

  void change(VoidCallback update) {
    setState(update);
    scheduleCheck();
  }

  void scheduleCheck() {
    debounce?.cancel();
    final current = ++revision;
    setState(() {
      checking = true;
      feasibility = null;
      checkError = null;
    });
    debounce = Timer(const Duration(milliseconds: 350), () async {
      // Only the most recent edit may start a check once the current one ends.
      await activeCheck;
      if (!mounted || current != revision) return;
      activeCheck = _check(current);
      await activeCheck;
      activeCheck = null;
    });
  }

  Future<void> _check(int current) async {
    if (!(form.currentState?.validate() ?? false)) {
      setState(() {
        checking = false;
        checkError =
            'Correct the highlighted input values to check this configuration.';
      });
      return;
    }
    try {
      final check = await client.preflight(inputs());
      if (mounted && current == revision) {
        setState(() {
          feasibility = check;
          checking = false;
        });
      }
    } catch (e) {
      if (mounted && current == revision) {
        setState(() {
          checking = false;
          checkError = e is ApiFailure ? e.message : 'Could not check the configuration. Check your backend connection and try again.';
        });
      }
    }
  }

  @override
  void dispose() {
    debounce?.cancel();
    revision++;
    scroll.dispose();
    protein.dispose();
    energy.dispose();
    sugar.dispose();
    if (widget.client == null) client.close();
    super.dispose();
  }

  Future<void> submit() async {
    if (loading ||
        checking ||
        feasibility?['can_run'] != true ||
        !form.currentState!.validate()) {
      return;
    }
    setState(() {
      loading = true;
      error = null;
      result = null;
    });
    try {
      final response = await client.run(inputs());
      if (mounted) setState(() => result = response);
    } on ApiFailure catch (failure) {
      if (mounted) setState(() => error = failure.message);
    } catch (_) {
      if (mounted) {
        setState(
          () => error =
              'Could not complete the run. Check the backend at ${client.baseUrl} and retry with the same inputs to recover the original submission, or open experiment history.',
        );
      }
    } finally {
      if (mounted) setState(() => loading = false);
    }
  }

  void newExperiment() {
    setState(() {
      result = null;
      stage = 0;
      error = null;
    });
    scheduleCheck();
  }

  Future<void> openHistory() async {
    final requestedNewExperiment = await Navigator.of(context).push<bool>(
      MaterialPageRoute<bool>(builder: (_) => HistoryScreen(client: client)),
    );
    if (mounted && requestedNewExperiment == true) {
      newExperiment();
    }
  }

  @override
  Widget build(BuildContext context) => AlgaShell(
    selected: 'new',
    onNew: result == null ? null : newExperiment,
    onHistory: loading ? null : openHistory,
    child: SingleChildScrollView(
      controller: result == null ? scroll : null,
      key: ValueKey(
        result == null ? 'experiment-builder' : 'experiment-report',
      ),
      padding: const EdgeInsets.fromLTRB(28, 24, 28, 64),
      child: Center(
        child: ConstrainedBox(
          constraints: BoxConstraints(maxWidth: result == null ? 860 : 1240),
          child: result == null
              ? _builder()
              : Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Align(
                      alignment: Alignment.centerLeft,
                      child: TextButton.icon(
                        onPressed: newExperiment,
                        icon: const Icon(Icons.arrow_back, size: 18),
                        label: const Text('New experiment'),
                      ),
                    ),
                    ReportView(
                      result: result!,
                      reportUri: client.reportUrl(result!['run_id'] as String),
                      onAdjust: newExperiment,
                      onNewExperiment: newExperiment,
                      onOpenHistory: openHistory,
                    ),
                  ],
                ),
        ),
      ),
    ),
  );

  void goTo(int next) {
    if (loading || (next > stage && !form.currentState!.validate())) return;
    FocusScope.of(context).unfocus();
    setState(() {
      forward = next > stage;
      stage = next;
      error = null;
    });
    if (scroll.hasClients && scroll.offset > 0) {
      scroll.animateTo(
        0,
        duration: const Duration(milliseconds: 240),
        curve: Curves.easeOutCubic,
      );
    }
  }

  Widget _builder() {
    const names = ['Algae', 'Flavour', 'Formula', 'Targets', 'Review'];
    final steps = fixedProof ? [0, 3, 4] : [0, 1, 2, 3, 4];
    final current = steps.indexOf(stage);
    final duration = MediaQuery.disableAnimationsOf(context)
        ? Duration.zero
        : const Duration(milliseconds: 320);
    return Form(
      key: form,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            'Design a better algae bar',
            style: algaType(
              MediaQuery.sizeOf(context).width < 600 ? 32 : 46,
              tracking: -0.035,
              height: 1.06,
            ),
          ),
          const SizedBox(height: 24),
          Row(
            children: [
              for (final step in steps)
                Expanded(
                  child: Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 3),
                    child: Column(
                      children: [
                        AnimatedContainer(
                          duration: duration,
                          height: 5,
                          decoration: BoxDecoration(
                            color: step <= stage
                                ? AlgaColors.forest
                                : AlgaColors.paper,
                            borderRadius: BorderRadius.circular(6),
                          ),
                        ),
                        const SizedBox(height: 8),
                        FittedBox(
                          fit: BoxFit.scaleDown,
                          child: Text(
                            names[step],
                            style: algaType(
                              14,
                              weight: step == stage ? 700 : 400,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
            ],
          ),
          const SizedBox(height: 20),
          AlgaCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                AnimatedSize(
                  alignment: Alignment.topCenter,
                  duration: duration,
                  curve: Curves.easeOutCubic,
                  child: TweenAnimationBuilder<double>(
                    key: ValueKey(stage),
                    tween: Tween(begin: 0, end: 1),
                    duration: duration,
                    curve: Curves.easeOutCubic,
                    builder: (_, value, child) => Opacity(
                      opacity: value,
                      child: Transform.translate(
                        offset: Offset((forward ? 24 : -24) * (1 - value), 0),
                        child: child,
                      ),
                    ),
                    child: _page(),
                  ),
                ),
                const SizedBox(height: 20),
                const Divider(height: 1),
                const SizedBox(height: 18),
                Row(
                  children: [
                    if (current > 0)
                      TextButton.icon(
                        onPressed: loading
                            ? null
                            : () => goTo(steps[current - 1]),
                        icon: const Icon(Icons.arrow_back_rounded, size: 18),
                        label: const Text('Back'),
                      ),
                    const Spacer(),
                    if (stage == 4)
                      Flexible(
                        flex: 5,
                        child: FilledButton(
                          onPressed:
                              loading ||
                                  checking ||
                                  feasibility?['can_run'] != true
                              ? null
                              : submit,
                          child: Text(loading ? 'Running…' : 'Run screening'),
                        ),
                      )
                    else
                      FilledButton.icon(
                        onPressed: () => goTo(steps[current + 1]),
                        iconAlignment: IconAlignment.end,
                        icon: const Icon(Icons.arrow_forward_rounded, size: 18),
                        label: const Text('Continue'),
                      ),
                  ],
                ),
                if (error != null)
                  Padding(
                    padding: const EdgeInsets.only(top: 18),
                    child: AlgaNotice(text: error!),
                  ),
                if (loading)
                  Padding(
                    padding: const EdgeInsets.only(top: 18),
                    child: Column(
                      children: [
                        const LinearProgressIndicator(
                          minHeight: 6,
                          borderRadius: BorderRadius.all(Radius.circular(3)),
                        ),
                        const SizedBox(height: 10),
                        Text(
                          'Retrieving evidence and screening candidates. The first local run may take longer.',
                          style: algaType(15, weight: 500),
                        ),
                      ],
                    ),
                  ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _page() => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      if (stage == 0) ...[
        _step(
          'Algae source',
          'Select the primary algae source for this experiment.',
        ),
        const SizedBox(height: 18),
        if (fixedProof)
          const AlgaNotice(
            text: 'Fixed proof uses spirulina at 2% inclusion and a 45 g ingredient input.',
          )
        else
          LayoutBuilder(
            builder: (context, c) => Wrap(
              spacing: 12,
              runSpacing: 12,
              children: [
                _choice(
                  'spirulina',
                  'Spirulina',
                  'Primary source',
                  Icons.spa_outlined,
                  algae == 'spirulina',
                  c.maxWidth,
                ),
                _choice(
                  'chlorella',
                  'Chlorella',
                  'Alternative source',
                  Icons.grass,
                  algae == 'chlorella',
                  c.maxWidth,
                ),
                _choice(
                  'blend',
                  'Blend',
                  'Combined sources',
                  Icons.blur_on,
                  algae == 'blend',
                  c.maxWidth,
                ),
              ],
            ),
          ),
        const SizedBox(height: 20),
        SwitchListTile.adaptive(
          contentPadding: EdgeInsets.zero,
          title: Text(
            'Compare base, algae, and flavour versions',
            style: algaType(17, weight: 600),
          ),
          subtitle: Text(
            'Fixed comparison · experimental estimates',
            style: algaType(14, weight: 400, color: AlgaColors.muted),
          ),
          value: fixedProof,
          onChanged: loading ? null : (v) => change(() => fixedProof = v),
        ),
        if (fixedProof)
          Padding(
            padding: const EdgeInsets.only(top: 8),
            child: Text(
              'Each version uses 45 g of ingredients. The Algae version and Flavour version include 2% spirulina. The Flavour version adds cinnamon while reducing oats. Nutrition targets apply to the Flavour version; exclusions apply to all three. Finished serving size is unknown.',
              style: algaType(15, weight: 400, height: 1.55),
            ),
          ),
      ] else if (stage == 1) ...[
        _step('Flavour direction', 'Select the intended flavour direction.'),
        const SizedBox(height: 18),
        if (!fixedProof)
          LayoutBuilder(
            builder: (context, c) => Wrap(
              spacing: 12,
              runSpacing: 12,
              children: [
                _choice(
                  'cocoa-spice',
                  'Cocoa + spice',
                  'Warm and familiar',
                  Icons.coffee_outlined,
                  flavour == 'cocoa-spice',
                  c.maxWidth,
                  isFlavour: true,
                ),
                _choice(
                  'vanilla',
                  'Vanilla',
                  'Mild profile',
                  Icons.local_florist_outlined,
                  flavour == 'vanilla',
                  c.maxWidth,
                  isFlavour: true,
                ),
                _choice(
                  'citrus',
                  'Citrus',
                  'Bright notes',
                  Icons.wb_sunny_outlined,
                  flavour == 'citrus',
                  c.maxWidth,
                  isFlavour: true,
                ),
              ],
            ),
          )
        else
          const Text('Cocoa + spice', style: TextStyle(fontSize: 16)),
      ] else if (stage == 2) ...[
        _step('Formula', 'Set the core formulation parameters.'),
        const SizedBox(height: 20),
        if (!fixedProof)
          LayoutBuilder(
            builder: (context, c) {
              final a = _rangeControl(
                'Algae inclusion',
                '${inclusion.round()}%',
                inclusion,
                1,
                15,
                14,
                (v) => change(() => inclusion = v),
              );
              final b = _rangeControl(
                'Serving size',
                '${serving.round()} g',
                serving,
                40,
                50,
                10,
                (v) => change(() => serving = v),
              );
              return c.maxWidth < 510
                  ? Column(children: [a, const SizedBox(height: 12), b])
                  : Row(
                      children: [
                        Expanded(child: a),
                        const SizedBox(width: 25),
                        Expanded(child: b),
                      ],
                    );
            },
          )
        else
          const Text(
            'Spirulina 2% · 45 g ingredient input',
            style: TextStyle(fontSize: 16),
          ),
        const SizedBox(height: 40),
        if (!fixedProof)
          DropdownButtonFormField<String>(
            isExpanded: true,
            initialValue: proteinSource,
            decoration: const InputDecoration(labelText: 'Protein source'),
            items: const [
              DropdownMenuItem(
                value: 'auto',
                child: Text('Compare all sources'),
              ),
              DropdownMenuItem(value: 'milk', child: Text('Milk protein')),
              DropdownMenuItem(value: 'plant', child: Text('Plant protein')),
            ],
            onChanged: loading
                ? null
                : (v) {
                    if (v != null) change(() => proteinSource = v);
                  },
          ),
      ] else if (stage == 3) ...[
        Text(
          'Nutrition targets',
          style: algaType(22, weight: 600, height: 1.15),
        ),
        const SizedBox(height: 4),
        Text(
          'Optional limits per serving',
          style: algaType(15, weight: 400, color: AlgaColors.muted),
        ),
        const SizedBox(height: 16),
        _target('Minimum protein', 'g', protein, 50),
        _target('Maximum energy', 'kcal', energy, 1000, positive: true),
        _target('Maximum sugar', 'g', sugar, 50),
        const Text(
          'Sugar includes naturally occurring sugars. Estimated ranges are rounded and may come from different recipes.',
          style: TextStyle(fontSize: 13, color: AlgaColors.muted, height: 1.5),
        ),
        const SizedBox(height: 40),
        Text('Exclusions', style: algaType(22, weight: 600, height: 1.15)),
        const SizedBox(height: 4),
        Text(
          'Choose how to apply your exclusions',
          style: algaType(15, weight: 400, color: AlgaColors.muted),
        ),
        const SizedBox(height: 12),
        DropdownButtonFormField<String>(
          key: const Key('exclusion-mode'),
          initialValue: exclusionMode,
          isExpanded: true,
          borderRadius: BorderRadius.circular(14),
          items: const [
            DropdownMenuItem(
              value: 'ingredient_preference',
              child: Text('Omit ingredients (preference)'),
            ),
            DropdownMenuItem(
              value: 'verified_free_from',
              child: Text('Require verified free-from'),
            ),
          ],
          onChanged: loading
              ? null
              : (value) => change(() => exclusionMode = value!),
        ),
        const SizedBox(height: 12),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            for (final value in [
              'peanut',
              'tree_nut',
              'sesame',
              'oats',
              'coconut',
              'milk',
              'soy',
            ])
              FilterChip(
                label: Text(
                  value.replaceAll('_', ' '),
                  style: algaType(
                    14,
                    weight: 600,
                    color: exclusions.contains(value)
                        ? Colors.white
                        : AlgaColors.ink,
                  ),
                ),
                selected: exclusions.contains(value),
                onSelected: loading
                    ? null
                    : (v) => change(
                        () => v
                            ? exclusions.add(value)
                            : exclusions.remove(value),
                      ),
                shape: const StadiumBorder(),
                side: BorderSide.none,
                backgroundColor: AlgaColors.pale,
                selectedColor: AlgaColors.ink,
                checkmarkColor: AlgaColors.lime,
              ),
          ],
        ),
        const SizedBox(height: 6),
        Text(
          exclusionMode == 'ingredient_preference'
              ? 'Omits the selected foods from the recipe. For an allergy, choose verified free-from; preferences do not check supplier cross-contact.'
              : 'Requires verified absence, including supplier cross-contact. Current supplier data cannot confirm this for selected exclusions.',
          style: const TextStyle(
            fontSize: 13,
            color: AlgaColors.muted,
            height: 1.5,
          ),
        ),
        const SizedBox(height: 18),

        _feasibilityNotice(),
      ] else ...[
        Text(
          'Live experiment brief',
          style: algaType(28, tracking: -0.02, height: 1.1),
        ),
        const SizedBox(height: 6),
        Text(
          'Review your choices before running the screening.',
          style: algaType(16, weight: 400, color: AlgaColors.muted),
        ),
        const SizedBox(height: 20),
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
          decoration: BoxDecoration(
            color: AlgaColors.deep,
            borderRadius: BorderRadius.circular(20),
          ),
          child: Column(
            children: [
              _summary(
                'Algae source',
                fixedProof ? 'Spirulina' : _title(algae),
                Icons.spa_outlined,
              ),
              _summary(
                'Algae inclusion',
                fixedProof ? '2%' : '${inclusion.round()}%',
                Icons.percent,
              ),
              _summary(
                'Serving size',
                fixedProof ? '45 g' : '${serving.round()} g',
                Icons.inventory_2_outlined,
              ),
              _summary(
                'Flavour direction',
                fixedProof ? 'Cocoa + spice' : _title(flavour),
                Icons.local_florist_outlined,
              ),
              _summary(
                'Protein source',
                fixedProof
                    ? 'Fixed comparison'
                    : switch (proteinSource) {
                        'plant' => 'Plant',
                        'milk' => 'Milk',
                        _ => 'Compare all',
                      },
                Icons.grain,
              ),
            ],
          ),
        ),
        const SizedBox(height: 18),
        Text('Nutrition targets', style: algaType(17, weight: 600)),
        const SizedBox(height: 6),
        Text(
          [
            if (protein.text.trim().isNotEmpty)
              'Protein ≥ ${protein.text.trim()} g',
            if (energy.text.trim().isNotEmpty)
              'Energy ≤ ${energy.text.trim()} kcal',
            if (sugar.text.trim().isNotEmpty) 'Sugar ≤ ${sugar.text.trim()} g',
            if ([
              protein,
              energy,
              sugar,
            ].every((field) => field.text.trim().isEmpty))
              'No limits set',
          ].join(' · '),
        ),
        const SizedBox(height: 16),
        Text('Exclusions', style: algaType(17, weight: 600)),
        const SizedBox(height: 6),
        Text(
          exclusions.isEmpty
              ? 'None'
              : exclusions.map((item) => item.replaceAll('_', ' ')).join(', '),
        ),
        _feasibilityNotice(),
        const AlgaNotice(
          text: 'Computational experiment · not production approved',
        ),
      ],
    ],
  );

  Widget _feasibilityNotice() {
    if (checking) {
      return const Column(
        children: [
          LinearProgressIndicator(),
          SizedBox(height: 8),
          Text('Checking your targets with the server…'),
          Text('This can take a minute. We’ll retry once if it times out.'),
        ],
      );
    }
    if (checkError != null) {
      return Column(
        children: [
          Text(checkError!),
          TextButton(
            onPressed: scheduleCheck,
            child: const Text('Check again'),
          ),
        ],
      );
    }
    if (feasibility == null) return const SizedBox.shrink();
    final ready = feasibility!['can_run'] == true;
    final reasons = (feasibility!['messages'] as List? ?? []).cast<String>();
    final messages = <InlineSpan>[];
    void addDetail(String body, {String? label}) {
      if (messages.isNotEmpty) messages.add(const TextSpan(text: '\n\n'));
      if (label != null) {
        messages.add(
          TextSpan(
            text: '$label: ',
            style: const TextStyle(fontWeight: FontWeight.bold),
          ),
        );
      }
      messages.add(TextSpan(text: body));
    }

    for (final reason in reasons.skip(ready ? 0 : 1)) {
      addDetail(reason);
    }
    final ranges = feasibility?['margins'] as Map? ?? {};
    for (final entry in ranges.entries) {
      final value = entry.value as Map;
      final label = switch (entry.key) {
        'min_protein_g' => 'Protein (g)',
        'max_energy_kcal' => 'Energy (kcal)',
        _ => 'Sugar (g)',
      };
      addDetail(
        value['min'] == null
            ? 'Unknown for this configuration.'
            : 'Approximately ${(value['min'] as num).toStringAsFixed(2)}–${(value['max'] as num).toStringAsFixed(2)} per serving across recipes, before combining nutrition targets.',
        label: label,
      );
      if (value['guidance'] != null) {
        addDetail('${value['guidance']}', label: label);
      }
    }
    for (final note in feasibility?['notes'] as List? ?? []) {
      addDetail('$note');
    }
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        ListTile(
          contentPadding: EdgeInsets.zero,
          leading: Icon(ready ? Icons.check_circle_outline : Icons.tune),
          title: Text(ready ? 'Ready to screen' : 'Adjust your choices'),
          subtitle: !ready && reasons.isNotEmpty ? Text(reasons.first) : null,
        ),
        ExpansionTile(
          title: const Text('Screening details'),
          children: [
            Padding(
              padding: const EdgeInsets.all(16),
              child: Text.rich(TextSpan(children: messages)),
            ),
          ],
        ),
        if (checkError != null)
          TextButton(
            onPressed: scheduleCheck,
            child: const Text('Check again'),
          ),
      ],
    );
  }

  Widget _step(String title, String subtitle) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Text(title, style: algaType(28, tracking: -0.02, height: 1.1)),
      const SizedBox(height: 6),
      Text(subtitle, style: algaType(16, weight: 400, color: AlgaColors.muted)),
    ],
  );

  Widget _choice(
    String value,
    String title,
    String subtitle,
    IconData icon,
    bool selected,
    double available, {
    bool isFlavour = false,
  }) {
    final width = available < 510 ? available : (available - 24) / 3;
    final fg = selected ? Colors.white : AlgaColors.ink;
    if (available < 510) {
      return Material(
        color: selected ? AlgaColors.ink : AlgaColors.pale,
        borderRadius: BorderRadius.circular(18),
        child: ListTile(
          contentPadding: const EdgeInsets.symmetric(
            horizontal: 12,
            vertical: 6,
          ),
          leading: Image.asset(
            'assets/ingredients/$value.png',
            width: 54,
            height: 54,
            fit: BoxFit.contain,
          ),
          title: Text(title, style: algaType(16, weight: 600, color: fg)),
          subtitle: Text(subtitle, style: algaType(13, color: fg)),
          trailing: Icon(
            selected
                ? Icons.radio_button_checked
                : Icons.radio_button_unchecked,
            size: 18,
            color: selected ? AlgaColors.lime : AlgaColors.muted,
          ),
          onTap: () =>
              change(() => isFlavour ? flavour = value : algae = value),
        ),
      );
    }
    return InkWell(
      borderRadius: BorderRadius.circular(20),
      onTap: loading
          ? null
          : () => change(() => isFlavour ? flavour = value : algae = value),
      child: Container(
        width: width,
        height: 200,
        padding: const EdgeInsets.fromLTRB(16, 14, 16, 16),
        decoration: BoxDecoration(
          color: selected ? AlgaColors.ink : AlgaColors.pale,
          borderRadius: BorderRadius.circular(20),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(
                  selected
                      ? Icons.radio_button_checked
                      : Icons.radio_button_unchecked,
                  color: selected ? AlgaColors.lime : AlgaColors.muted,
                  size: 20,
                ),
              ],
            ),
            Expanded(
              child: Center(
                child: Image.asset(
                  'assets/ingredients/$value.png',
                  width: 140,
                  height: 104,
                  cacheWidth: 320,
                  fit: BoxFit.contain,
                  errorBuilder: (_, _, _) =>
                      Icon(icon, color: AlgaColors.green, size: 42),
                ),
              ),
            ),
            Text(title, style: algaType(18, weight: 600, color: fg)),
            Text(
              subtitle,
              style: algaType(
                14,
                weight: 400,
                color: selected ? const Color(0xffd6e4dc) : AlgaColors.muted,
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _rangeControl(
    String title,
    String valueText,
    double value,
    double min,
    double max,
    int divisions,
    ValueChanged<double> onChanged,
  ) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      Row(
        children: [
          Expanded(child: Text(title, style: algaType(16, weight: 600))),
          Text(valueText, style: algaType(24, weight: 600, tracking: -0.02)),
        ],
      ),
      Slider(
        value: value,
        min: min,
        max: max,
        divisions: divisions,
        onChanged: loading ? null : onChanged,
      ),
      Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(
            '$min${title == 'Algae inclusion' ? '%' : ' g'}',
            style: const TextStyle(fontSize: 13, color: AlgaColors.muted),
          ),
          Text(
            '$max${title == 'Algae inclusion' ? '%' : ' g'}',
            style: const TextStyle(fontSize: 13, color: AlgaColors.muted),
          ),
        ],
      ),
    ],
  );

  Widget _summary(String label, String value, IconData icon) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 8),
    child: Row(
      children: [
        Icon(icon, size: 18, color: AlgaColors.lime),
        const SizedBox(width: 12),
        Expanded(
          child: Text(
            label,
            style: algaType(15, weight: 400, color: Colors.white),
          ),
        ),
        Flexible(
          child: Text(
            value,
            textAlign: TextAlign.end,
            style: algaType(16, weight: 600, color: AlgaColors.lime),
          ),
        ),
      ],
    ),
  );

  Widget _target(
    String label,
    String unit,
    TextEditingController controller,
    double maximum, {
    bool positive = false,
  }) => Padding(
    padding: const EdgeInsets.only(bottom: 12),
    child: TextFormField(
      controller: controller,
      enabled: !loading,
      keyboardType: const TextInputType.numberWithOptions(decimal: true),
      decoration: InputDecoration(
        labelText: label,
        suffixText: unit,
        hintText: 'Optional',
      ),
      validator: (text) {
        if (text == null || text.trim().isEmpty) return null;
        final value = double.tryParse(text.trim());
        if (value == null ||
            !value.isFinite ||
            value < 0 ||
            value > maximum ||
            (positive && value == 0)) {
          return 'Enter ${positive ? 'more than 0' : '0'} to $maximum, or leave blank.';
        }
        return null;
      },
    ),
  );

  String _title(String value) => value == 'cocoa-spice'
      ? 'Cocoa + spice'
      : value[0].toUpperCase() + value.substring(1);
}
