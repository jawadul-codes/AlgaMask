import 'package:flutter/material.dart';

import '../../design.dart';
import '../sourcing_calculator.dart';
import '../sourcing_models.dart';

class ShoppingListPanel extends StatelessWidget {
  const ShoppingListPanel({
    super.key,
    required this.quote,
    required this.checkedIds,
    required this.onToggle,
    required this.onReset,
  });

  final SupermarketQuote quote;
  final Set<String> checkedIds;
  final void Function(String ingredientId, bool checked) onToggle;
  final VoidCallback onReset;

  @override
  Widget build(BuildContext context) {
    final available = quote.lines.where((line) => line.isAvailable).toList();
    final checkedCount = available
        .where((line) => checkedIds.contains(line.ingredient.ingredientId))
        .length;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          children: [
            Expanded(
              child: Text(
                'Shopping progress: $checkedCount of ${available.length} available items checked',
                style: algaType(14, weight: 600),
              ),
            ),
            TextButton(onPressed: onReset, child: const Text('Reset list')),
          ],
        ),
        const SizedBox(height: 8),
        for (final line in quote.lines) _row(line),
      ],
    );
  }

  Widget _row(LineQuote line) {
    final available = line.isAvailable;
    final checked = checkedIds.contains(line.ingredient.ingredientId);
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Material(
        color: AlgaColors.pale,
        borderRadius: BorderRadius.circular(16),
        child: CheckboxListTile(
          value: available ? checked : false,
          onChanged: available
              ? (value) => onToggle(line.ingredient.ingredientId, value ?? false)
              : null,
          controlAffinity: ListTileControlAffinity.leading,
          title: Text(
            line.ingredient.displayName,
            style: algaType(16, weight: 700),
          ),
          subtitle: Text(_details(line), style: algaType(13, height: 1.4)),
          secondary: Text(
            _statusLabel(line.status),
            style: algaType(
              12,
              weight: 700,
              color: available ? AlgaColors.green : AlgaColors.amber,
            ),
          ),
        ),
      ),
    );
  }

  String _statusLabel(AvailabilityStatus status) {
    switch (status) {
      case AvailabilityStatus.available:
        return 'Available';
      case AvailabilityStatus.unavailable:
        return 'Unavailable';
      case AvailabilityStatus.unknown:
        return 'Availability unknown';
      case AvailabilityStatus.unmatched:
        return 'No compatible product';
    }
  }

  String _details(LineQuote line) {
    final required = 'Required: ${formatGrams(line.ingredient.grams)}';
    if (!line.isAvailable || line.offer == null) {
      return '$required\n${line.note ?? 'This ingredient is not in the selected example catalogue.'}';
    }
    final offer = line.offer!;
    return [
      required,
      'Buy: ${line.packageCount} × ${offer.packageSize.toStringAsFixed(offer.packageSize % 1 == 0 ? 0 : 1)} ${offer.packageUnit} · ${offer.productName}',
      'Illustrative package price: ${formatBdtFromPoisha(offer.packagePriceBdt == null ? null : offer.packagePriceBdt! * 100)}',
      'Estimated purchase cost: ${formatBdtFromPoisha(line.purchaseCostPoisha)}',
      'Estimated recipe usage: ${formatBdtFromPoisha(line.usageCostPoisha)}',
      if (line.remainingGrams != null)
        'Remaining after recipe use: ${formatGrams(line.remainingGrams!)}',
    ].join('\n');
  }
}
