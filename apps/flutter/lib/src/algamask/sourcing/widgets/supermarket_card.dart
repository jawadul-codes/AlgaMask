import 'package:flutter/material.dart';

import '../../design.dart';
import '../sourcing_calculator.dart';
import '../sourcing_models.dart';

class SupermarketCard extends StatelessWidget {
  const SupermarketCard({
    super.key,
    required this.quote,
    required this.recommended,
    required this.selected,
    required this.recommendationLabel,
    required this.onSelect,
  });

  final SupermarketQuote quote;
  final bool recommended;
  final bool selected;
  final String recommendationLabel;
  final VoidCallback onSelect;

  @override
  Widget build(BuildContext context) {
    final complete = quote.isComplete;
    final cost = complete
        ? quote.basketPurchaseCostPoisha
        : quote.availableItemsSubtotalPoisha;
    final costLabel = complete
        ? 'Estimated purchase cost'
        : 'Available items subtotal';
    return Semantics(
      button: true,
      selected: selected,
      label:
          '${quote.supermarket.name}. ${quote.availableCount} of ${quote.requiredCount} ingredients available. $costLabel ${formatBdtFromPoisha(cost, fallback: true)}.',
      child: Material(
        color: selected ? const Color(0xfff3f8f1) : AlgaColors.paper,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(24),
          side: BorderSide(
            color: recommended || selected ? AlgaColors.green : AlgaColors.line,
            width: recommended || selected ? 1.6 : 1,
          ),
        ),
        child: Padding(
          padding: const EdgeInsets.all(20),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                quote.supermarket.name,
                style: algaType(20, weight: 700),
              ),
              const SizedBox(height: 4),
              Text(
                'Example catalogue · ${quote.supermarket.area}',
                style: algaType(13, color: AlgaColors.muted),
              ),
              if (recommended) ...[
                const SizedBox(height: 10),
                Align(
                  alignment: Alignment.centerLeft,
                  child: Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 10,
                      vertical: 6,
                    ),
                    decoration: BoxDecoration(
                      color: AlgaColors.lime,
                      borderRadius: BorderRadius.circular(999),
                    ),
                    child: Text(
                      recommendationLabel,
                      style: algaType(12, weight: 700),
                    ),
                  ),
                ),
              ],
              const SizedBox(height: 14),
              Text(
                '${quote.availableCount} of ${quote.requiredCount} ingredients available',
                style: algaType(15, weight: 600),
              ),
              if (quote.missingCount > 0)
                Text(
                  '${quote.missingCount} ingredient${quote.missingCount == 1 ? '' : 's'} unavailable',
                  style: algaType(14, color: AlgaColors.amber),
                ),
              if (quote.unknownPriceCount > 0)
                Text(
                  '${quote.unknownPriceCount} available item${quote.unknownPriceCount == 1 ? '' : 's'} ${quote.unknownPriceCount == 1 ? 'has' : 'have'} an unknown price. The known subtotal excludes ${quote.unknownPriceCount == 1 ? 'that item' : 'those items'} and is not a cheaper complete basket.',
                  style: algaType(13, color: AlgaColors.amber, height: 1.35),
                ),
              const SizedBox(height: 12),
              Text(costLabel, style: algaType(13, color: AlgaColors.muted)),
              Text(
                formatBdtFromPoisha(cost),
                style: algaType(26, weight: 700),
              ),
              Text(
                formatBdtFromPoisha(cost, fallback: true),
                style: algaType(12, color: AlgaColors.muted),
              ),
              const SizedBox(height: 8),
              Text(
                complete
                    ? 'Complete example basket'
                    : quote.availableCount == 0
                    ? 'No compatible products'
                    : 'Partial example basket',
                style: algaType(13, weight: 600),
              ),
              const SizedBox(height: 14),
              FilledButton(
                onPressed: onSelect,
                child: Text(
                  selected
                      ? 'Selected supermarket'
                      : complete
                      ? 'Select supermarket'
                      : 'View availability',
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
