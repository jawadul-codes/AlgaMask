import 'ingredient_mapper.dart';
import 'market_suggestions.dart';
import 'sample_sourcing_repository.dart';
import 'sourcing_calculator.dart';
import 'sourcing_models.dart';
import 'sourcing_repository.dart';
import 'supermarket_recommender.dart';

class SourcingComparison {
  const SourcingComparison({
    required this.recipe,
    required this.catalogue,
    required this.recommendation,
    required this.missingEverywhere,
    required this.marketSuggestions,
  });

  final SourcingRecipe recipe;
  final SourcingCatalogue catalogue;
  final SourcingRecommendation recommendation;
  final List<RecipeIngredient> missingEverywhere;
  final List<MarketSuggestion> marketSuggestions;

  List<SupermarketQuote> get quotes => recommendation.quotes;
}

class SourcingEngine {
  SourcingEngine({
    SourcingRepository? repository,
    this.recommender = const SupermarketRecommender(),
    this.markets = const MarketSuggestions(),
  }) : repository = repository ?? SampleSourcingRepository();

  final SourcingRepository repository;
  final SupermarketRecommender recommender;
  final MarketSuggestions markets;

  Future<SourcingComparison> compare(SourcingRecipe recipe) async {
    final catalogue = await repository.loadCatalogue();
    return compareWithCatalogue(recipe, catalogue);
  }

  bool _hasDuplicateIngredientIds(SourcingRecipe recipe) {
    final seen = <String>{};
    for (final ingredient in recipe.ingredients) {
      if (!seen.add(ingredient.ingredientId)) return true;
    }
    return false;
  }

  SourcingComparison compareWithCatalogue(
    SourcingRecipe recipe,
    SourcingCatalogue catalogue,
  ) {
    if (_hasDuplicateIngredientIds(recipe)) {
      return SourcingComparison(
        recipe: recipe,
        catalogue: catalogue,
        recommendation: SourcingRecommendation(
          quotes: const [],
          label: 'No complete basket available',
          explanation:
              'Duplicate ingredient identifiers cannot produce a sourcing recommendation. The original recipe is unchanged.',
        ),
        missingEverywhere: const [],
        marketSuggestions: const [],
      );
    }
    final mapper = IngredientMapper(catalogue.mappings);
    final quotes = [
      for (final supermarket in catalogue.supermarkets)
        quoteSupermarket(
          recipe: recipe,
          supermarket: supermarket,
          products: catalogue.products,
          mapper: mapper,
        ),
    ];
    final recommendation = recommender.recommend(quotes);
    final missingEverywhere = [
      for (final ingredient in recipe.ingredients)
        if (quotes.every(
          (quote) => quote.lines
              .where((line) => line.ingredient.ingredientId == ingredient.ingredientId)
              .every((line) => !line.isAvailable),
        ))
          ingredient,
    ];
    final suggestions = missingEverywhere.isEmpty
        ? const <MarketSuggestion>[]
        : markets.suggest(
            markets: catalogue.markets,
            missingIngredients: missingEverywhere,
          );
    return SourcingComparison(
      recipe: recipe,
      catalogue: catalogue,
      recommendation: recommendation,
      missingEverywhere: missingEverywhere,
      marketSuggestions: suggestions,
    );
  }

  SupermarketQuote quoteSupermarket({
    required SourcingRecipe recipe,
    required Supermarket supermarket,
    required List<ProductOffer> products,
    required IngredientMapper mapper,
  }) {
    final lines = [
      for (final ingredient in recipe.ingredients)
        quoteLine(
          ingredient: ingredient,
          supermarket: supermarket,
          products: products,
          mapper: mapper,
        ),
    ];
    final available = lines.where((line) => line.isAvailable).toList();
    final unknownPrices = available
        .where((line) => !line.hasKnownPurchaseCost)
        .length;
    final purchaseValues = [
      for (final line in available) line.purchaseCostPoisha,
    ];
    final usageValues = [for (final line in available) line.usageCostPoisha];
    final knownPurchase = isCompleteKnownTotal(purchaseValues)
        ? sumKnown(purchaseValues)
        : null;
    final availableSubtotal = sumKnown(purchaseValues);
    final usage = sumKnown(usageValues);
    final missing = lines.length - available.length;
    final kind = available.isEmpty
        ? BasketKind.none
        : missing == 0 && unknownPrices == 0
        ? BasketKind.complete
        : BasketKind.partial;
    return SupermarketQuote(
      supermarket: supermarket,
      lines: lines,
      kind: kind,
      availableCount: available.length,
      missingCount: missing,
      unknownPriceCount: unknownPrices,
      packageCount: available.fold<int>(
        0,
        (sum, line) => sum + (line.packageCount ?? 0),
      ),
      basketPurchaseCostPoisha: kind == BasketKind.complete ? knownPurchase : null,
      availableItemsSubtotalPoisha: availableSubtotal,
      recipeUsageCostPoisha: usage,
    );
  }

  LineQuote quoteLine({
    required RecipeIngredient ingredient,
    required Supermarket supermarket,
    required List<ProductOffer> products,
    required IngredientMapper mapper,
  }) {
    final mapping = mapper.map(ingredient.ingredientId);
    if (mapping == null) {
      return LineQuote(
        ingredient: ingredient,
        status: AvailabilityStatus.unmatched,
        mapping: null,
        note:
            'No compatible simulated product is mapped for ${ingredient.displayName}. The original recipe ingredient is unchanged.',
      );
    }

    ProductOffer? offer;
    for (final product in products) {
      if (product.supermarketId != supermarket.id) continue;
      if (!mapper.isCompatibleProduct(ingredient.ingredientId, product)) {
        continue;
      }
      offer = product;
      break;
    }

    if (offer == null || offer.availability == AvailabilityStatus.unavailable) {
      return LineQuote(
        ingredient: ingredient,
        status: AvailabilityStatus.unavailable,
        mapping: mapping,
        offer: offer,
        note:
            '${ingredient.displayName} is unavailable in the ${supermarket.name} example catalogue.',
      );
    }
    if (offer.availability == AvailabilityStatus.unknown) {
      return LineQuote(
        ingredient: ingredient,
        status: AvailabilityStatus.unknown,
        mapping: mapping,
        offer: offer,
        note:
            'Example availability is unknown for ${ingredient.displayName} at ${supermarket.name}.',
      );
    }

    try {
      final quote = quotePackage(
        requiredGrams: ingredient.grams,
        packageSize: offer.packageSize,
        packageUnit: offer.packageUnit,
        packagePricePoisha: offerPricePoisha(offer),
      );
      return LineQuote(
        ingredient: ingredient,
        status: AvailabilityStatus.available,
        mapping: mapping,
        offer: offer,
        packageCount: quote.packageCount,
        purchaseCostPoisha: quote.purchaseCostPoisha,
        usageCostPoisha: quote.usageCostPoisha,
        remainingGrams: quote.remainingGrams,
        pricePer100gPoisha: quote.pricePer100gPoisha,
        note: offer.hasKnownPrice
            ? 'Representative simulated package for ${mapping.canonicalName}.'
            : 'Package price is unknown and is excluded from verified totals.',
      );
    } on ArgumentError catch (error) {
      return LineQuote(
        ingredient: ingredient,
        status: AvailabilityStatus.unmatched,
        mapping: mapping,
        offer: offer,
        note: '$error',
      );
    }
  }
}

List<Supermarket> alternativesForIngredient({
  required SourcingComparison comparison,
  required String ingredientId,
  required String selectedSupermarketId,
}) {
  return [
    for (final quote in comparison.quotes)
      if (quote.supermarket.id != selectedSupermarketId &&
          quote.lines.any(
            (line) =>
                line.ingredient.ingredientId == ingredientId && line.isAvailable,
          ))
        quote.supermarket,
  ];
}
