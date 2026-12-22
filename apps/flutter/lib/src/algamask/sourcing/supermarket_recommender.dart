import 'sourcing_models.dart';

/// Deterministic supermarket ranking. Incomplete baskets never beat complete ones.
/// Unknown prices never create a cost advantage.
///
/// Partial-basket total order:
/// 1. higher ingredient coverage
/// 2. fewer unknown prices
/// 3. canonical available ingredient set (sorted IDs)
/// 4. known subtotal only when the available sets match and every available
///    item is fully priced
/// 5. supermarket name
/// 6. supermarket ID
class SupermarketRecommender {
  const SupermarketRecommender();

  SourcingRecommendation recommend(List<SupermarketQuote> quotes) {
    if (quotes.isEmpty) {
      return const SourcingRecommendation(
        quotes: [],
        label: 'No complete basket available',
      );
    }

    final ranked = List<SupermarketQuote>.from(quotes)..sort(_compareQuotes);
    final winner = ranked.first;
    if (_isFullyPricedComplete(winner)) {
      final tied = [
        for (final quote in ranked)
          if (_sameCompleteRank(winner, quote)) quote.supermarket.id,
      ];
      return SourcingRecommendation(
        quotes: quotes,
        supermarketId: winner.supermarket.id,
        label: tied.length > 1
            ? 'Lowest complete basket cost · tie broken by supermarket name'
            : 'Best estimated basket',
        differences: _completeDifferences(ranked, winner),
        tiedSupermarketIds: tied,
        explanation: tied.length > 1
            ? 'Complete baskets have the same illustrative purchase cost. The supermarket name, then supermarket ID, is used only as a deterministic tie-break.'
            : 'Fully available and fully priced baskets are preferred. The lowest complete illustrative purchase cost is recommended.',
      );
    }

    if (winner.availableCount == 0) {
      return SourcingRecommendation(
        quotes: quotes,
        label: 'No complete basket available',
        explanation: 'No example supermarket can supply the selected recipe ingredients.',
      );
    }

    final tied = [
      for (final quote in ranked)
        if (_samePartialRank(quote, winner)) quote.supermarket.id,
    ];
    final uncertain = _priceComparisonUncertain(ranked, winner);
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

  bool _isFullyPricedComplete(SupermarketQuote quote) {
    return quote.isComplete &&
        quote.unknownPriceCount == 0 &&
        quote.basketPurchaseCostPoisha != null;
  }

  int _compareQuotes(SupermarketQuote a, SupermarketQuote b) {
    final aComplete = _isFullyPricedComplete(a);
    final bComplete = _isFullyPricedComplete(b);
    if (aComplete != bComplete) return aComplete ? -1 : 1;
    if (aComplete && bComplete) return _compareComplete(a, b);
    return _comparePartial(a, b);
  }

  int _compareComplete(SupermarketQuote a, SupermarketQuote b) {
    final cost = a.basketPurchaseCostPoisha!.compareTo(
      b.basketPurchaseCostPoisha!,
    );
    if (cost != 0) return cost;
    return _nameThenId(a, b);
  }

  int _comparePartial(SupermarketQuote a, SupermarketQuote b) {
    final coverage = b.availableCount.compareTo(a.availableCount);
    if (coverage != 0) return coverage;

    final completeness = a.unknownPriceCount.compareTo(b.unknownPriceCount);
    if (completeness != 0) return completeness;

    final setCmp = _canonicalAvailableSet(a)
        .compareTo(_canonicalAvailableSet(b));
    if (setCmp != 0) return setCmp;

    if (_canComparePartialCosts(a, b)) {
      final aCost = a.availableItemsSubtotalPoisha;
      final bCost = b.availableItemsSubtotalPoisha;
      if (aCost != null && bCost != null && aCost != bCost) {
        return aCost.compareTo(bCost);
      }
    }
    return _nameThenId(a, b);
  }

  int _nameThenId(SupermarketQuote a, SupermarketQuote b) {
    final name = a.supermarket.name.compareTo(b.supermarket.name);
    if (name != 0) return name;
    return a.supermarket.id.compareTo(b.supermarket.id);
  }

  String _canonicalAvailableSet(SupermarketQuote quote) {
    final ids = quote.availableIngredientIds.toList()..sort();
    return ids.join('\u001f');
  }

  bool _sameCompleteRank(SupermarketQuote a, SupermarketQuote b) {
    return _isFullyPricedComplete(a) &&
        _isFullyPricedComplete(b) &&
        a.basketPurchaseCostPoisha == b.basketPurchaseCostPoisha;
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
    return _canonicalAvailableSet(a) == _canonicalAvailableSet(b);
  }

  bool _canComparePartialCosts(SupermarketQuote a, SupermarketQuote b) {
    if (!_sameAvailableSet(a, b)) return false;
    if (a.unknownPriceCount != 0 || b.unknownPriceCount != 0) return false;
    return a.availableItemsSubtotalPoisha != null &&
        b.availableItemsSubtotalPoisha != null;
  }

  bool _priceComparisonUncertain(
    List<SupermarketQuote> ranked,
    SupermarketQuote winner,
  ) {
    for (final quote in ranked) {
      if (quote.supermarket.id == winner.supermarket.id) continue;
      if (quote.availableCount != winner.availableCount) continue;
      if (!_canComparePartialCosts(quote, winner)) return true;
    }
    return winner.unknownPriceCount > 0;
  }

  String _partialExplanation(SupermarketQuote winner, bool uncertain) {
    final coverage =
        'No complete basket is available. Ranking prefers higher ingredient coverage, then greater price completeness, then a canonical available-ingredient set, then known subtotal only inside an identical fully priced set, then supermarket name, then supermarket ID.';
    if (winner.unknownPriceCount > 0 || uncertain) {
      return '$coverage Unknown prices are not treated as zero and are not used to claim a cheaper basket. This is not a complete recipe purchase.';
    }
    return '$coverage Available-item costs are compared only when the same ingredients are fully priced. This is not a complete recipe purchase.';
  }

  List<PriceDifference> _completeDifferences(
    List<SupermarketQuote> ranked,
    SupermarketQuote winner,
  ) {
    final best = winner.basketPurchaseCostPoisha!;
    return [
      for (final quote in ranked)
        if (_isFullyPricedComplete(quote) &&
            quote.supermarket.id != winner.supermarket.id)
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
