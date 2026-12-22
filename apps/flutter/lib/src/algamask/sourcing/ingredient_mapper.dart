import 'sourcing_models.dart';

/// Exact identifier mapping. Substring matching is intentionally unused.
class IngredientMapper {
  IngredientMapper(Iterable<IngredientMapping> mappings)
    : _byId = {for (final mapping in mappings) mapping.ingredientId: mapping};

  final Map<String, IngredientMapping> _byId;

  IngredientMapping? map(String ingredientId) => _byId[ingredientId];

  bool isCompatibleFamily(String ingredientId, String productIngredientId) =>
      ingredientId == productIngredientId && _byId.containsKey(ingredientId);

  static const blockedSubstitutions = {
    'IF-SPI-PWD': {'IF-CHL-PWD'},
    'IF-CHL-PWD': {'IF-SPI-PWD'},
    'IF-WHEY-PWD': {'IF-MP-PEAFAVA-UK', 'IF-SOY-ISO', 'IF-MP-WHEY-AU'},
    'IF-MP-WHEY-AU': {'IF-MP-PEAFAVA-UK', 'IF-SOY-ISO', 'IF-WHEY-PWD'},
    'IF-MP-PEAFAVA-UK': {'IF-WHEY-PWD', 'IF-MP-WHEY-AU', 'IF-SOY-ISO'},
    'IF-COCOA-PWD': {'IF-DATE-DRIED'},
    'IF-OAT-DRY': {'IF-RICE-PUFF'},
  };

  bool wouldBeIncompatibleSubstitution(String recipeId, String productId) {
    if (recipeId == productId) return false;
    return blockedSubstitutions[recipeId]?.contains(productId) ?? true;
  }
}
