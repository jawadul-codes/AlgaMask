import 'sourcing_models.dart';

const fallbackIngredientNames = {
  'IF-SPI-PWD': 'Spirulina powder',
  'IF-CHL-PWD': 'Chlorella powder',
  'IF-OAT-DRY': 'Dry oats',
  'IF-DATE-DRIED': 'Dried dates',
  'IF-COCOA-PWD': 'Cocoa powder',
  'IF-CINN-PWD': 'Cinnamon powder',
  'IF-VAN-EXT': 'Vanilla extract',
  'IF-ORANGE-PEEL': 'Raw orange peel',
  'IF-WHEY-PWD': 'Whey protein powder isolate (beverage reference)',
  'IF-MP-WHEY-AU': 'Myprotein unflavoured whey (AU reference)',
  'IF-MP-PEAFAVA-UK': 'Myprotein unflavoured pea-fava (UK reference)',
};

bool canOfferSourcing({
  required Map result,
  required Map formulation,
  bool isControl = false,
}) {
  if (isControl) return false;
  if (result['status'] != 'report_ready') return false;
  final ingredients = formulation['ingredients'];
  if (ingredients is! List || ingredients.isEmpty) return false;
  final seen = <String>{};
  for (final item in ingredients) {
    if (item is! Map) return false;
    final id = item['ingredient_id'];
    final grams = item['grams'];
    if (id is! String || id.trim().isEmpty) return false;
    if (!seen.add(id)) return false;
    if (grams is! num || !grams.isFinite || grams <= 0) return false;
  }
  return true;
}

String resolveIngredientName(Map result, String ingredientId) {
  final names = (result['interpretation'] as Map?)?['ingredient_names'];
  if (names is Map && names[ingredientId] != null) {
    return '${names[ingredientId]}';
  }
  return fallbackIngredientNames[ingredientId] ??
      ingredientId.replaceAll('_', ' ');
}

String recipeDisplayName(Map result, Map formulation) {
  final id = '${formulation['id'] ?? ''}';
  final names = (result['interpretation'] as Map?)?['display_names'];
  if (names is Map && names[id] != null) return '${names[id]}';
  final candidates = result['formulations'] as List? ?? [];
  final index = candidates.indexWhere((item) => item is Map && item['id'] == id);
  if (index >= 0) return 'Recipe option ${index + 1}';
  return id.isEmpty ? 'Selected recipe' : id;
}

SourcingRecipe extractRecipe({
  required Map result,
  required Map formulation,
}) {
  final ingredients = <RecipeIngredient>[];
  for (final item in formulation['ingredients'] as List? ?? const []) {
    if (item is! Map) continue;
    final id = '${item['ingredient_id'] ?? ''}';
    final grams = item['grams'];
    if (id.isEmpty || grams is! num) continue;
    ingredients.add(
      RecipeIngredient(
        ingredientId: id,
        displayName: resolveIngredientName(result, id),
        grams: grams.toDouble(),
      ),
    );
  }
  final request = result['request'] as Map? ?? const {};
  return SourcingRecipe(
    runId: result['run_id']?.toString(),
    recipeId: '${formulation['id'] ?? 'recipe'}',
    displayName: recipeDisplayName(result, formulation),
    ingredients: List.unmodifiable(ingredients),
    proteinSource: request['protein_source']?.toString(),
    exclusions: [
      for (final item in request['exclusions'] as List? ?? const []) '$item',
    ],
    algae: request['algae']?.toString(),
    flavour: request['flavour']?.toString(),
  );
}

/// Snapshot used to prove the original formulation was not rewritten.
Map<String, dynamic> snapshotFormulation(Map formulation) => {
  'id': formulation['id'],
  'total_g': formulation['total_g'],
  'ingredients': [
    for (final item in formulation['ingredients'] as List? ?? const [])
      if (item is Map)
        {'ingredient_id': item['ingredient_id'], 'grams': item['grams']},
  ],
};
