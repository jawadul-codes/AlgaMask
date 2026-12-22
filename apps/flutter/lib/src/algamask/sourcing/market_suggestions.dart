import 'sourcing_models.dart';

/// Deterministic alternative-market preview. Distances are illustrative only.
class MarketSuggestions {
  const MarketSuggestions();

  List<MarketSuggestion> suggest({
    required List<AlternativeMarket> markets,
    required List<RecipeIngredient> missingIngredients,
    int limit = 3,
  }) {
    if (missingIngredients.isEmpty) return const [];
    final missingIds = {
      for (final ingredient in missingIngredients) ingredient.ingredientId,
    };
    final unique = <String, AlternativeMarket>{};
    for (final market in markets) {
      unique.putIfAbsent(market.id, () => market);
    }
    final ranked = unique.values.toList()
      ..sort((a, b) {
        final distance = a.illustrativeDistanceKm.compareTo(
          b.illustrativeDistanceKm,
        );
        if (distance != 0) return distance;
        return a.name.compareTo(b.name);
      });

    final suggestions = <MarketSuggestion>[];
    for (final market in ranked) {
      final relevant = [
        for (final ingredient in missingIngredients)
          if (market.ingredientIds.contains(ingredient.ingredientId) ||
              market.ingredientIds.isEmpty)
            ingredient,
      ];
      if (relevant.isEmpty && missingIds.isNotEmpty) {
        // Keep a market only when it is tagged for at least one missing item.
        continue;
      }
      suggestions.add(
        MarketSuggestion(
          market: market,
          missingIngredients: relevant.isEmpty ? missingIngredients : relevant,
        ),
      );
      if (suggestions.length >= limit) break;
    }
    return suggestions;
  }
}
