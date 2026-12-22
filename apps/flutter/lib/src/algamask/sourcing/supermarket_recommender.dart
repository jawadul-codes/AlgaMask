import 'sourcing_models.dart';

/// Deterministic supermarket ranking. Incomplete baskets never beat complete ones.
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
      );
    }

    final partial = [...quotes]..sort(_comparePartial);
    final winner = partial.first;
    if (winner.availableCount == 0) {
      return SourcingRecommendation(
        quotes: quotes,
        label: 'No complete basket available',
      );
    }
    final tied = [
      for (final quote in partial)
        if (quote.availableCount == winner.availableCount &&
            quote.availableItemsSubtotalPoisha ==
                winner.availableItemsSubtotalPoisha)
          quote.supermarket.id,
    ];
    return SourcingRecommendation(
      quotes: quotes,
      supermarketId: winner.supermarket.id,
      label: winner.availableCount == winner.requiredCount
          ? 'Most ingredients available'
          : 'Best partial match',
      tiedSupermarketIds: tied,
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
    final aCost = a.availableItemsSubtotalPoisha;
    final bCost = b.availableItemsSubtotalPoisha;
    if (aCost != null && bCost != null && aCost != bCost) {
      return aCost.compareTo(bCost);
    }
    if (aCost == null && bCost != null) return 1;
    if (aCost != null && bCost == null) return -1;
    return a.supermarket.name.compareTo(b.supermarket.name);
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
