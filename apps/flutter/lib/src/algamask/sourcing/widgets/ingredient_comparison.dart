import 'package:flutter/material.dart';

import '../../design.dart';
import '../sourcing_calculator.dart';
import '../sourcing_models.dart';

class IngredientComparison extends StatelessWidget {
  const IngredientComparison({super.key, required this.quotes});
  final List<SupermarketQuote> quotes;

  @override
  Widget build(BuildContext context) {
    if (quotes.isEmpty) {
      return const Text('No supermarket comparison is available.');
    }
    return LayoutBuilder(
      builder: (context, constraints) {
        if (constraints.maxWidth < 760) {
          return _stacked();
        }
        return _table();
      },
    );
  }

  Widget _table() {
    final ingredients = quotes.first.lines;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(
          'Package prices and availability. Normalized unit prices are shown per 100 g.',
          style: algaType(13, color: AlgaColors.muted),
        ),
        const SizedBox(height: 12),
        SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          child: Table(
            defaultColumnWidth: const IntrinsicColumnWidth(),
            children: [
              TableRow(
                children: [
                  _header('Ingredient'),
                  _header('Required'),
                  for (final quote in quotes) _header(quote.supermarket.name),
                ],
              ),
              for (var i = 0; i < ingredients.length; i++)
                TableRow(
                  children: [
                    _cell(ingredients[i].ingredient.displayName),
                    _cell(formatGrams(ingredients[i].ingredient.grams)),
                    for (final quote in quotes) _offerCell(quote.lines[i]),
                  ],
                ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _stacked() {
    return Column(
      children: [
        for (final line in quotes.first.lines)
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: AlgaCard(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    line.ingredient.displayName,
                    style: algaType(16, weight: 700),
                  ),
                  Text(
                    'Required ${formatGrams(line.ingredient.grams)}',
                    style: algaType(13, color: AlgaColors.muted),
                  ),
                  const SizedBox(height: 8),
                  for (final quote in quotes)
                    Padding(
                      padding: const EdgeInsets.only(bottom: 6),
                      child: Text(
                        '${quote.supermarket.name}: ${_offerText(_lineFor(quote, line.ingredient.ingredientId))}',
                        style: algaType(14),
                      ),
                    ),
                ],
              ),
            ),
          ),
      ],
    );
  }

  LineQuote _lineFor(SupermarketQuote quote, String ingredientId) =>
      quote.lines.firstWhere(
        (line) => line.ingredient.ingredientId == ingredientId,
      );

  Widget _header(String text) => Padding(
    padding: const EdgeInsets.fromLTRB(8, 8, 16, 8),
    child: Text(text, style: algaType(13, weight: 700)),
  );

  Widget _cell(String text) => Padding(
    padding: const EdgeInsets.fromLTRB(8, 10, 16, 10),
    child: Text(text, style: algaType(14)),
  );

  Widget _offerCell(LineQuote line) => Padding(
    padding: const EdgeInsets.fromLTRB(8, 10, 16, 10),
    child: Text(_offerText(line), style: algaType(13)),
  );

  String _offerText(LineQuote line) {
    if (line.status == AvailabilityStatus.unmatched) {
      return 'No compatible product';
    }
    if (line.status == AvailabilityStatus.unknown) {
      return 'Availability unknown';
    }
    if (!line.isAvailable || line.offer == null) return 'Unavailable';
    final offer = line.offer!;
    final price = formatBdtFromPoisha(
      offer.packagePriceBdt == null ? null : offer.packagePriceBdt! * 100,
    );
    final unit = line.pricePer100gPoisha == null
        ? ''
        : ' · ${formatBdtFromPoisha(line.pricePer100gPoisha)} / 100 g';
    return '$price · ${offer.packageSize.toStringAsFixed(offer.packageSize % 1 == 0 ? 0 : 1)} ${offer.packageUnit}$unit · Available';
  }
}
