import 'package:flutter/material.dart';

import '../design.dart';
import 'ingredient_extractor.dart';
import 'sourcing_calculator.dart';
import 'sourcing_engine.dart';
import 'sourcing_models.dart';
import 'sourcing_repository.dart';
import 'widgets/ingredient_comparison.dart';
import 'widgets/market_preview.dart';
import 'widgets/purchasing_summary.dart';
import 'widgets/shopping_list.dart';
import 'widgets/simulation_notice.dart';
import 'widgets/supermarket_card.dart';

class SmartSourcingScreen extends StatefulWidget {
  const SmartSourcingScreen({
    super.key,
    required this.result,
    required this.formulation,
    this.repository,
    this.engine,
    this.onNew,
    this.onHistory,
  });

  final Map<String, dynamic> result;
  final Map formulation;
  final SourcingRepository? repository;
  final SourcingEngine? engine;
  final VoidCallback? onNew;
  final VoidCallback? onHistory;

  @override
  State<SmartSourcingScreen> createState() => _SmartSourcingScreenState();
}

class _SmartSourcingScreenState extends State<SmartSourcingScreen> {
  late SourcingRecipe recipe;
  late Map<String, dynamic> originalSnapshot;
  SourcingComparison? comparison;
  String? error;
  bool loading = true;
  String? selectedSupermarketId;
  final Map<String, Set<String>> _checkedByShop = {};

  @override
  void initState() {
    super.initState();
    _bindRecipe();
    _load();
  }

  @override
  void didUpdateWidget(covariant SmartSourcingScreen oldWidget) {
    super.didUpdateWidget(oldWidget);
    final previousId = '${oldWidget.formulation['id']}';
    final nextId = '${widget.formulation['id']}';
    if (previousId != nextId || oldWidget.result['run_id'] != widget.result['run_id']) {
      _checkedByShop.clear();
      _bindRecipe();
      _load();
    }
  }

  void _bindRecipe() {
    recipe = extractRecipe(result: widget.result, formulation: widget.formulation);
    originalSnapshot = snapshotFormulation(widget.formulation);
    comparison = null;
    selectedSupermarketId = null;
  }

  Future<void> _load() async {
    setState(() {
      loading = true;
      error = null;
    });
    try {
      final engine =
          widget.engine ?? SourcingEngine(repository: widget.repository);
      final loaded = await engine.compare(recipe);
      if (!mounted) return;
      setState(() {
        comparison = loaded;
        selectedSupermarketId =
            loaded.recommendation.supermarketId ??
            (loaded.quotes.isEmpty ? null : loaded.quotes.first.supermarket.id);
        loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        error = '$e';
        loading = false;
      });
    }
  }

  String get _shopKey =>
      '${recipe.isolationKey}::${selectedSupermarketId ?? 'none'}';

  Set<String> get _checked => _checkedByShop.putIfAbsent(_shopKey, () => <String>{});

  SupermarketQuote? get _selectedQuote {
    final quotes = comparison?.quotes ?? const <SupermarketQuote>[];
    for (final quote in quotes) {
      if (quote.supermarket.id == selectedSupermarketId) return quote;
    }
    return quotes.isEmpty ? null : quotes.first;
  }

  Future<void> _leaveThen(VoidCallback? action) async {
    final navigator = Navigator.of(context);
    final popped = await navigator.maybePop();
    if (!popped || !mounted) return;
    action?.call();
  }

  @override
  Widget build(BuildContext context) {
    return AlgaShell(
      selected: 'new',
      onNew: () => _leaveThen(widget.onNew),
      onHistory: () => _leaveThen(widget.onHistory),
      child: SingleChildScrollView(
        padding: const EdgeInsets.fromLTRB(28, 24, 28, 64),
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 1240),
            child: _body(context),
          ),
        ),
      ),
    );
  }

  Widget _body(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Align(
          alignment: Alignment.centerLeft,
          child: TextButton.icon(
            onPressed: () => Navigator.of(context).maybePop(),
            icon: const Icon(Icons.arrow_back, size: 18),
            label: const Text('Back to screening results'),
          ),
        ),
        const SizedBox(height: 8),
        Text('Smart Sourcing', style: algaType(34, weight: 800)),
        const SizedBox(height: 8),
        Text(
          'Compare ingredient availability and estimated shopping costs for your selected recipe.',
          style: algaType(16, color: AlgaColors.muted, height: 1.4),
        ),
        const SizedBox(height: 16),
        const SimulationNotice(),
        const SizedBox(height: 16),
        if (loading) const LinearProgressIndicator(),
        if (error != null) _errorCard(),
        if (!loading && error == null && recipe.ingredients.isEmpty)
          const AlgaNotice(
            text: 'This recipe does not include ingredient quantities, so Smart Sourcing cannot prepare a shopping comparison.',
          ),
        if (!loading &&
            error == null &&
            comparison != null &&
            recipe.ingredients.isNotEmpty)
          ..._content(),
      ],
    );
  }

  Widget _errorCard() => AlgaCard(
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text('Smart Sourcing could not load', style: algaType(20, weight: 700)),
        const SizedBox(height: 8),
        Text(error!, style: algaType(14, height: 1.4)),
        const SizedBox(height: 12),
        FilledButton(onPressed: _load, child: const Text('Try again')),
      ],
    ),
  );

  List<Widget> _content() {
    final data = comparison!;
    final selected = _selectedQuote;
    return [
      _recipeSummary(data),
      const SizedBox(height: 24),
      Text('Compare supermarkets', style: algaType(22, weight: 700)),
      const SizedBox(height: 6),
      Text(
        data.recommendation.label,
        style: algaType(15, weight: 600, color: AlgaColors.green),
      ),
      if (data.recommendation.explanation != null) ...[
        const SizedBox(height: 6),
        Text(
          data.recommendation.explanation!,
          style: algaType(13, color: AlgaColors.muted, height: 1.4),
        ),
      ],
      if (data.recommendation.differences.isNotEmpty) ...[
        const SizedBox(height: 6),
        for (final difference in data.recommendation.differences)
          Text(
            'Estimated difference using illustrative prices: ${formatBdtFromPoisha(difference.absolutePoisha)} (${difference.percentOfHigher.toStringAsFixed(1)}%) versus another complete basket.',
            style: algaType(13, color: AlgaColors.muted),
          ),
      ],
      const SizedBox(height: 14),
      _supermarketCards(data),
      const SizedBox(height: 24),
      Text('Ingredient comparison', style: algaType(22, weight: 700)),
      const SizedBox(height: 12),
      IngredientComparison(quotes: data.quotes),
      if (selected != null) ...[
        const SizedBox(height: 24),
        Text('Selected supermarket', style: algaType(22, weight: 700)),
        const SizedBox(height: 12),
        _missingNotes(data, selected),
        const SizedBox(height: 12),
        LayoutBuilder(
          builder: (context, constraints) {
            final wide = constraints.maxWidth >= 980;
            final list = ShoppingListPanel(
              quote: selected,
              checkedIds: _checked,
              onToggle: (id, checked) {
                setState(() {
                  if (checked) {
                    _checked.add(id);
                  } else {
                    _checked.remove(id);
                  }
                });
              },
              onReset: () => setState(_checked.clear),
            );
            final summary = PurchasingSummary(
              recipe: recipe,
              quote: selected,
              checkedCount: selected.lines
                  .where(
                    (line) =>
                        line.isAvailable &&
                        _checked.contains(line.ingredient.ingredientId),
                  )
                  .length,
            );
            if (!wide) {
              return Column(
                children: [summary, const SizedBox(height: 16), list],
              );
            }
            return Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(flex: 3, child: list),
                const SizedBox(width: 16),
                Expanded(flex: 2, child: summary),
              ],
            );
          },
        ),
      ],
      if (data.missingEverywhere.isNotEmpty) ...[
        const SizedBox(height: 24),
        MarketPreview(
          suggestions: data.marketSuggestions,
          missingIngredients: data.missingEverywhere,
        ),
      ],
      const SizedBox(height: 24),
      AlgaCard(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Future supermarket partnerships',
              style: algaType(20, weight: 700),
            ),
            const SizedBox(height: 8),
            Text(
              'This preview shows how authorized supermarket and supplier catalogues could later replace the simulated data. No live prices, inventory, checkout or partnership is active. No GPS location is collected. Suggested markets do not guarantee ingredient stock.',
              style: algaType(14, height: 1.45),
            ),
          ],
        ),
      ),
    ];
  }

  Widget _recipeSummary(SourcingComparison data) => LayoutBuilder(
    builder: (context, constraints) {
      final stacked = constraints.maxWidth < 760;
      final recipeCard = AlgaCard(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Selected recipe', style: algaType(13, color: AlgaColors.muted)),
            Text(recipe.displayName, style: algaType(22, weight: 700)),
            Text(
              '${recipe.ingredientCount} ingredients · ${recipe.recipeId}',
              style: algaType(14),
            ),
            if (recipe.runId != null)
              Text('Run ${recipe.runId}', style: algaType(13, color: AlgaColors.muted)),
            if (recipe.proteinSource != null)
              Text(
                'Protein source setting: ${recipe.proteinSource}',
                style: algaType(13, color: AlgaColors.muted),
              ),
            if (recipe.exclusions.isNotEmpty)
              Text(
                'Exclusions preserved: ${recipe.exclusions.join(', ')}',
                style: algaType(13, color: AlgaColors.muted),
              ),
          ],
        ),
      );
      final areaCard = AlgaCard(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Example shopping area',
              style: algaType(13, color: AlgaColors.muted),
            ),
            Text(
              data.catalogue.exampleShoppingArea,
              style: algaType(22, weight: 700),
            ),
            Text(
              'Illustrative catalogue · not live inventory',
              style: algaType(14),
            ),
          ],
        ),
      );
      if (stacked) {
        return Column(children: [recipeCard, const SizedBox(height: 12), areaCard]);
      }
      return Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Expanded(child: recipeCard),
          const SizedBox(width: 12),
          Expanded(child: areaCard),
        ],
      );
    },
  );

  Widget _supermarketCards(SourcingComparison data) => LayoutBuilder(
    builder: (context, constraints) {
      final columns = constraints.maxWidth >= 980
          ? 3
          : constraints.maxWidth >= 680
          ? 2
          : 1;
      final width = (constraints.maxWidth - 12 * (columns - 1)) / columns;
      return Wrap(
        spacing: 12,
        runSpacing: 12,
        children: [
          for (final quote in data.quotes)
            SizedBox(
              width: width,
              child: SupermarketCard(
                quote: quote,
                recommended:
                    quote.supermarket.id == data.recommendation.supermarketId,
                selected: quote.supermarket.id == selectedSupermarketId,
                recommendationLabel: data.recommendation.label,
                onSelect: () => setState(() {
                  selectedSupermarketId = quote.supermarket.id;
                }),
              ),
            ),
        ],
      );
    },
  );

  Widget _missingNotes(SourcingComparison data, SupermarketQuote selected) {
    final missing = selected.missingLines;
    if (missing.isEmpty) return const SizedBox.shrink();
    return AlgaCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('Missing ingredients', style: algaType(18, weight: 700)),
          const SizedBox(height: 8),
          for (final line in missing) ...[
            Text(
              '${line.ingredient.displayName} · ${formatGrams(line.ingredient.grams)} · ${_status(line.status)}',
              style: algaType(14, weight: 600),
            ),
            Text(
              line.note ?? 'Unavailable in this example catalogue.',
              style: algaType(13, color: AlgaColors.muted),
            ),
            ..._alternatives(data, selected, line),
            const SizedBox(height: 8),
          ],
        ],
      ),
    );
  }

  List<Widget> _alternatives(
    SourcingComparison data,
    SupermarketQuote selected,
    LineQuote line,
  ) {
    final others = alternativesForIngredient(
      comparison: data,
      ingredientId: line.ingredient.ingredientId,
      selectedSupermarketId: selected.supermarket.id,
    );
    if (others.isEmpty) {
      if (data.missingEverywhere.any(
        (item) => item.ingredientId == line.ingredient.ingredientId,
      )) {
        return [
          Text(
            '${line.ingredient.displayName} is unavailable in the three example supermarket catalogues.',
            style: algaType(13, color: AlgaColors.amber),
          ),
        ];
      }
      return const [];
    }
    return [
      for (final shop in others)
        TextButton(
          onPressed: () => setState(() => selectedSupermarketId = shop.id),
          child: Text('Inspect ${shop.name} for ${line.ingredient.displayName}'),
        ),
    ];
  }

  String _status(AvailabilityStatus status) {
    switch (status) {
      case AvailabilityStatus.available:
        return 'Available';
      case AvailabilityStatus.unavailable:
        return 'Unavailable';
      case AvailabilityStatus.unknown:
        return 'Availability unknown';
      case AvailabilityStatus.unmatched:
        return 'No compatible product';
    }
  }
}
