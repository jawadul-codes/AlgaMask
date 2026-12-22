import 'package:flutter/material.dart';

import '../../design.dart';
import '../sourcing_calculator.dart';
import '../sourcing_models.dart';

class PurchasingSummary extends StatelessWidget {
  const PurchasingSummary({
    super.key,
    required this.recipe,
    required this.quote,
    required this.checkedCount,
  });

  final SourcingRecipe recipe;
  final SupermarketQuote quote;
  final int checkedCount;

  @override
  Widget build(BuildContext context) {
    final complete = quote.isComplete;
    return AlgaCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text('Purchasing summary', style: algaType(20, weight: 700)),
          const SizedBox(height: 12),
          _row('Selected recipe', recipe.displayName),
          _row('Selected supermarket', quote.supermarket.name),
          _row('Required ingredients', '${quote.requiredCount}'),
          _row('Available ingredients', '${quote.availableCount}'),
          _row('Missing ingredients', '${quote.missingCount}'),
          _row('Retail packages', '${quote.packageCount}'),
          _row(
            'Estimated ingredient usage cost',
            formatBdtFromPoisha(quote.recipeUsageCostPoisha),
          ),
          _row(
            complete
                ? 'Estimated basket purchase cost'
                : 'Available items subtotal',
            formatBdtFromPoisha(
              complete
                  ? quote.basketPurchaseCostPoisha
                  : quote.availableItemsSubtotalPoisha,
            ),
          ),
          if (!complete)
            Padding(
              padding: const EdgeInsets.only(top: 8),
              child: Text(
                'This is not the full cost of the selected recipe. Missing or unknown items are excluded from a complete-basket total.',
                style: algaType(13, color: AlgaColors.muted, height: 1.4),
              ),
            ),
          if (quote.unknownPriceCount > 0)
            Padding(
              padding: const EdgeInsets.only(top: 8),
              child: Text(
                '${quote.unknownPriceCount} available item${quote.unknownPriceCount == 1 ? '' : 's'} have an unknown price. Unknown prices are not treated as zero.',
                style: algaType(13, color: AlgaColors.amber, height: 1.4),
              ),
            ),
          const SizedBox(height: 8),
          _row(
            'Shopping progress',
            '$checkedCount of ${quote.availableCount} available items checked',
          ),
          const SizedBox(height: 8),
          Text(
            'Usage cost is the proportional cost of recipe quantities. Purchase cost is the cost of complete retail packages. Simulated values are not current supermarket offers.',
            style: algaType(13, color: AlgaColors.muted, height: 1.4),
          ),
        ],
      ),
    );
  }

  Widget _row(String label, String value) => Padding(
    padding: const EdgeInsets.only(bottom: 8),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Expanded(child: Text(label, style: algaType(14, color: AlgaColors.muted))),
        const SizedBox(width: 12),
        Flexible(
          child: Text(
            value,
            textAlign: TextAlign.right,
            style: algaType(14, weight: 700),
          ),
        ),
      ],
    ),
  );
}
