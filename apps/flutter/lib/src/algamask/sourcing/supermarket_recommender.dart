import 'sourcing_models.dart';

/// Deterministic supermarket ranking. Incomplete baskets never beat complete ones.
/// Unknown prices never create a cost advantage.
class SupermarketRecommender {
  const SupermarketRecommender();

  SourcingRecommendation recommend(List<SupermarketQuote> quotes) {
    if (quotes.isEmpty) {
      return const SourcingRecommendation(
        quotes: [],
        label: 'No complete basket available',
      );
    }

    final complete = [
      for (final quote in quotes)
        if (quote.isComplete &&
            quote.unknownPriceCount == 0 &&
            quote.basketPurchaseCostPoisha != null)
          quote,
    ]..sort(_compareComplete);

    if (complete.isNotEmpty) {
      final bestCost = complete.first.basketPurchaseCostPoisha!;
      final tied = [
        for (final quote in complete)
          if (quote.basketPurchaseCostPoisha == bestCost) quote.supermarket.id,
      ];
      final winner = complete.first;
      return SourcingRecommendation(
        quotes: quotes,
        supermarketId: winner.supermarket.id,
        label: tied.length > 1
            ? 'Lowest complete basket cost · tie broken by supermarket name'
            : 'Best estimated basket',
        differences: _completeDifferences(complete, winner),
        tiedSupermarketIds: tied,
        explanation: tied.length > 1
            ? 'Complete baskets have the same illustrative purchase cost. The supermarket name is used only as a deterministic tie-break.'
            : 'Fully available and fully priced baskets are preferred. The lowest complete illustrative purchase cost is recommended.',
      );
    }

    final partial = [...quotes]..sort(_comparePartial);
    final winner = partial.first;
    if (winner.availableCount == 0) {
      return SourcingRecommendation(
        quotes: quotes,
        label: 'No complete basket available',
        explanation:
            'No example supermarket can supply the selected recipe ingredients.',
      );
    }

    final comparable = [
      for (final quote in partial)
        if (_samePartialRank(quote, winner)) quote,
    ];
    final tied = [for (final quote in comparable) quote.supermarket.id];
    final uncertain = _priceComparisonUncertain(partial, winner);
    final label = winner.availableCount == winner.requiredCount
        ? (uncertain
              ? 'Most ingredients available · price comparison incomplete'
              : 'Most ingredients available')
        : (uncertain
              ? 'Best partial match · price comparison incomplete'
              : 'Best partial match');
    return SourcingRecommendation(
      quotes: quotes,
      supermarketId: winner.supermarket.id,
      label: label,
      tiedSupermarketIds: tied,
      explanation: _partialExplanation(winner, uncertain),
    );
  }

  int _compareComplete(SupermarketQuote a, SupermarketQuote b) {
    final cost = a.basketPurchaseCostPoisha!.compareTo(
      b.basketPurchaseCostPoisha!,
    );
    if (cost != 0) return cost;
    return a.supermarket.name.compareTo(b.supermarket.name);
  }

  int _comparePartial(SupermarketQuote a, SupermarketQuote b) {
    final coverage = b.availableCount.compareTo(a.availableCount);
    if (coverage != 0) return coverage;

    final completeness = a.unknownPriceCount.compareTo(b.unknownPriceCount);
    if (completeness != 0) return completeness;

    if (_canComparePartialCosts(a, b)) {
      final aCost = a.availableItemsSubtotalPoisha;
      final bCost = b.availableItemsSubtotalPoisha;
      if (aCost != null && bCost != null && aCost != bCost) {
        return aCost.compareTo(bCost);
      }
    }
    return a.supermarket.name.compareTo(b.supermarket.name);
  }

  bool _samePartialRank(SupermarketQuote a, SupermarketQuote b) {
    if (a.availableCount != b.availableCount) return false;
    if (a.unknownPriceCount != b.unknownPriceCount) return false;
    if (!_sameAvailableSet(a, b)) return false;
    if (_canComparePartialCosts(a, b)) {
      return a.availableItemsSubtotalPoisha == b.availableItemsSubtotalPoisha;
    }
    return true;
  }

  bool _sameAvailableSet(SupermarketQuote a, SupermarketQuote b) {
    if (a.lines.isEmpty && b.lines.isEmpty) return true;
    final left = a.availableIngredientIds;
    final right = b.availableIngredientIds;
    return left.length == right.length && left.containsAll(right);
  }

  bool _canComparePartialCosts(SupermarketQuote a, SupermarketQuote b) {
    if (!_sameAvailableSet(a, b)) return false;
    if (a.unknownPriceCount != 0 || b.unknownPriceCount != 0) return false;
    return a.availableItemsSubtotalPoisha != null &&
        b.availableItemsSubtotalPoisha != null;
  }

  bool _priceComparisonUncertain(
    List<SupermarketQuote> partial,
    SupermarketQuote winner,
  ) {
    for (final quote in partial) {
      if (quote.supermarket.id == winner.supermarket.id) continue;
      if (quote.availableCount != winner.availableCount) continue;
      if (!_canComparePartialCosts(quote, winner)) return true;
    }
    return winner.unknownPriceCount > 0;
  }

  String _partialExplanation(SupermarketQuote winner, bool uncertain) {
    final coverage =
        'No complete basket is available. Ranking prefers higher ingredient coverage, then greater price completeness.';
    if (winner.unknownPriceCount > 0 || uncertain) {
      return '$coverage Unknown prices are not treated as zero and are not used to claim a cheaper basket. This is not a complete recipe purchase.';
    }
    return '$coverage Available-item costs are compared only when the same ingredients are fully priced. This is not a complete recipe purchase.';
  }

  List<PriceDifference> _completeDifferences(
    List<SupermarketQuote> complete,
    SupermarketQuote winner,
  ) {
    final best = winner.basketPurchaseCostPoisha!;
    return [
      for (final quote in complete)
        if (quote.supermarket.id != winner.supermarket.id)
          PriceDifference(
            otherSupermarketId: quote.supermarket.id,
            absolutePoisha: quote.basketPurchaseCostPoisha! - best,
            percentOfHigher: quote.basketPurchaseCostPoisha! == 0
                ? 0
                : ((quote.basketPurchaseCostPoisha! - best) /
                          quote.basketPurchaseCostPoisha!) *
                      100,
          ),
    ];
  }
}
