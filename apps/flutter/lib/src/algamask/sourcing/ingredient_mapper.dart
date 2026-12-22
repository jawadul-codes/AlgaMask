import 'sourcing_models.dart';

/// Exact identifier mapping. Substring matching is intentionally unused.
class IngredientMapper {
  IngredientMapper(Iterable<IngredientMapping> mappings)
    : _byId = {for (final mapping in mappings) mapping.ingredientId: mapping};

  final Map<String, IngredientMapping> _byId;

  IngredientMapping? map(String ingredientId) => _byId[ingredientId];

  bool isCompatibleFamily(String ingredientId, String productIngredientId) =>
      ingredientId == productIngredientId && _byId.containsKey(ingredientId);

  /// Products may declare form and family. When present, both must match the
  /// reviewed mapping. A dried-peel, oil, extract or juice offer cannot stand
  /// in for raw orange peel even if it reuses the same identifier.
  bool isCompatibleProduct(String ingredientId, ProductOffer offer) {
    final mapping = map(ingredientId);
    if (mapping == null) return false;
    if (offer.ingredientId != ingredientId) return false;
    if (wouldBeIncompatibleSubstitution(ingredientId, offer.ingredientId)) {
      return false;
    }
    if (offer.form != null &&
        offer.form!.trim().isNotEmpty &&
        offer.form!.trim().toLowerCase() != mapping.form.toLowerCase()) {
      return false;
    }
    if (offer.productFamily != null &&
        offer.productFamily!.trim().isNotEmpty &&
        offer.productFamily!.trim() != mapping.productFamily) {
      return false;
    }
    return true;
  }

  static const blockedSubstitutions = {
    'IF-SPI-PWD': {'IF-CHL-PWD'},
    'IF-CHL-PWD': {'IF-SPI-PWD'},
    'IF-WHEY-PWD': {'IF-MP-PEAFAVA-UK', 'IF-SOY-ISO', 'IF-MP-WHEY-AU'},
    'IF-MP-WHEY-AU': {'IF-MP-PEAFAVA-UK', 'IF-SOY-ISO', 'IF-WHEY-PWD'},
    'IF-MP-PEAFAVA-UK': {'IF-WHEY-PWD', 'IF-MP-WHEY-AU', 'IF-SOY-ISO'},
    'IF-COCOA-PWD': {'IF-DATE-DRIED'},
    'IF-OAT-DRY': {'IF-RICE-PUFF'},
    'IF-ORANGE-PEEL': {
      'IF-VAN-EXT',
      'IF-COCOA-PWD',
      'IF-CINN-PWD',
    },
    'IF-VAN-EXT': {'IF-COCOA-PWD', 'IF-CINN-PWD', 'IF-ORANGE-PEEL'},
  };

  bool wouldBeIncompatibleSubstitution(String recipeId, String productId) {
    if (recipeId == productId) return false;
    return blockedSubstitutions[recipeId]?.contains(productId) ?? true;
  }
}
