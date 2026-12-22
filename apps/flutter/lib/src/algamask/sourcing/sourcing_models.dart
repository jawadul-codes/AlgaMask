/// Strongly typed Smart Sourcing models. Retail values are simulated.
library;

enum AvailabilityStatus {
  available,
  unavailable,
  unknown,
  unmatched,
}

enum BasketKind { complete, partial, none }

class SourcingException implements Exception {
  SourcingException(this.message);
  final String message;
  @override
  String toString() => message;
}

class RecipeIngredient {
  const RecipeIngredient({
    required this.ingredientId,
    required this.displayName,
    required this.grams,
  });

  final String ingredientId;
  final String displayName;
  final double grams;

  Map<String, dynamic> toJson() => {
    'ingredient_id': ingredientId,
    'display_name': displayName,
    'grams': grams,
  };
}

class SourcingRecipe {
  const SourcingRecipe({
    required this.recipeId,
    required this.displayName,
    required this.ingredients,
    this.runId,
    this.proteinSource,
    this.exclusions = const [],
    this.algae,
    this.flavour,
  });

  final String? runId;
  final String recipeId;
  final String displayName;
  final List<RecipeIngredient> ingredients;
  final String? proteinSource;
  final List<String> exclusions;
  final String? algae;
  final String? flavour;

  int get ingredientCount => ingredients.length;

  String get isolationKey => '${runId ?? 'local'}::$recipeId';
}

class IngredientMapping {
  const IngredientMapping({
    required this.ingredientId,
    required this.canonicalName,
    required this.productFamily,
    required this.form,
  });

  final String ingredientId;
  final String canonicalName;
  final String productFamily;
  final String form;
}

class Supermarket {
  const Supermarket({
    required this.id,
    required this.name,
    required this.area,
    required this.currency,
    required this.catalogueId,
    required this.isSimulated,
    required this.dataSource,
    this.accentHex,
  });

  final String id;
  final String name;
  final String area;
  final String currency;
  final String catalogueId;
  final bool isSimulated;
  final String dataSource;
  final String? accentHex;
}

class ProductOffer {
  const ProductOffer({
    required this.productId,
    required this.supermarketId,
    required this.ingredientId,
    required this.productName,
    required this.packageSize,
    required this.packageUnit,
    required this.availability,
    required this.isSimulated,
    this.packagePricePoisha,
    this.form,
    this.productFamily,
  });

  final String productId;
  final String supermarketId;
  final String ingredientId;
  final String productName;
  final double packageSize;
  final String packageUnit;
  /// Integer poisha. Null means the simulated price is unknown.
  final int? packagePricePoisha;
  final AvailabilityStatus availability;
  final bool isSimulated;
  final String? form;
  final String? productFamily;

  bool get hasKnownPrice => packagePricePoisha != null;
}

class AlternativeMarket {
  const AlternativeMarket({
    required this.id,
    required this.name,
    required this.category,
    required this.area,
    required this.illustrativeDistanceKm,
    required this.ingredientIds,
    required this.isSimulated,
  });

  final String id;
  final String name;
  final String category;
  final String area;
  final double illustrativeDistanceKm;
  final List<String> ingredientIds;
  final bool isSimulated;
}

class SourcingCatalogue {
  const SourcingCatalogue({
    required this.supermarkets,
    required this.products,
    required this.mappings,
    required this.markets,
    required this.exampleShoppingArea,
    required this.isSimulated,
    required this.dataSource,
  });

  final List<Supermarket> supermarkets;
  final List<ProductOffer> products;
  final List<IngredientMapping> mappings;
  final List<AlternativeMarket> markets;
  final String exampleShoppingArea;
  final bool isSimulated;
  final String dataSource;
}

class LineQuote {
  const LineQuote({
    required this.ingredient,
    required this.status,
    required this.mapping,
    this.offer,
    this.packageCount,
    this.purchaseCostPoisha,
    this.usageCostPoisha,
    this.remainingGrams,
    this.pricePer100gPoisha,
    this.note,
  });

  final RecipeIngredient ingredient;
  final AvailabilityStatus status;
  final IngredientMapping? mapping;
  final ProductOffer? offer;
  final int? packageCount;
  final int? purchaseCostPoisha;
  final int? usageCostPoisha;
  final double? remainingGrams;
  final int? pricePer100gPoisha;
  final String? note;

  bool get isAvailable => status == AvailabilityStatus.available;
  bool get hasKnownPurchaseCost => purchaseCostPoisha != null;
}

class SupermarketQuote {
  const SupermarketQuote({
    required this.supermarket,
    required this.lines,
    required this.kind,
    required this.availableCount,
    required this.missingCount,
    required this.unknownPriceCount,
    required this.packageCount,
    this.basketPurchaseCostPoisha,
    this.availableItemsSubtotalPoisha,
    this.recipeUsageCostPoisha,
  });

  final Supermarket supermarket;
  final List<LineQuote> lines;
  final BasketKind kind;
  final int availableCount;
  final int missingCount;
  final int unknownPriceCount;
  final int packageCount;
  final int? basketPurchaseCostPoisha;
  final int? availableItemsSubtotalPoisha;
  final int? recipeUsageCostPoisha;

  int get requiredCount => lines.length;
  bool get isComplete => kind == BasketKind.complete;
  Set<String> get availableIngredientIds => {
    for (final line in lines)
      if (line.isAvailable) line.ingredient.ingredientId,
  };
  List<LineQuote> get missingLines =>
      lines.where((line) => !line.isAvailable).toList();
}

class PriceDifference {
  const PriceDifference({
    required this.otherSupermarketId,
    required this.absolutePoisha,
    required this.percentOfHigher,
  });

  final String otherSupermarketId;
  final int absolutePoisha;
  final double percentOfHigher;
}

class SourcingRecommendation {
  const SourcingRecommendation({
    required this.quotes,
    required this.label,
    this.supermarketId,
    this.differences = const [],
    this.tiedSupermarketIds = const [],
    this.explanation,
  });

  final List<SupermarketQuote> quotes;
  final String? supermarketId;
  final String label;
  final List<PriceDifference> differences;
  final List<String> tiedSupermarketIds;
  final String? explanation;

  SupermarketQuote? get recommended {
    if (supermarketId == null) return null;
    for (final quote in quotes) {
      if (quote.supermarket.id == supermarketId) return quote;
    }
    return null;
  }
}

class MarketSuggestion {
  const MarketSuggestion({
    required this.market,
    required this.missingIngredients,
  });

  final AlternativeMarket market;
  final List<RecipeIngredient> missingIngredients;
}
