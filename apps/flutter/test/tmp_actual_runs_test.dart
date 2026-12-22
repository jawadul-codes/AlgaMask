import 'dart:convert';
import 'dart:io';

import 'package:algamask/src/algamask/sourcing/ingredient_extractor.dart';
import 'package:algamask/src/algamask/sourcing/sample_sourcing_repository.dart';
import 'package:algamask/src/algamask/sourcing/sourcing_calculator.dart';
import 'package:algamask/src/algamask/sourcing/sourcing_engine.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  final catalogue = parseCatalogue(
    jsonDecode(File('assets/sourcing/catalogue.json').readAsStringSync())
        as Map<String, dynamic>,
  );
  final engine = SourcingEngine();
  final runs = Directory('../../var/smart-sourcing-review')
      .listSync()
      .whereType<File>()
      .where((file) => file.path.endsWith('-run.json'))
      .toList()
    ..sort((a, b) => a.path.compareTo(b.path));

  test('saved screening runs stay compatible with Smart Sourcing', () {
    expect(runs, isNotEmpty);
    for (final file in runs) {
      final result =
          jsonDecode(file.readAsStringSync()) as Map<String, dynamic>;
      final formulations = result['formulations'] as List? ?? const [];
      expect(result['status'], 'report_ready', reason: file.path);
      expect(formulations, isNotEmpty, reason: file.path);
      for (final raw in formulations) {
        final formulation = Map<String, dynamic>.from(raw as Map);
        expect(
          canOfferSourcing(result: result, formulation: formulation),
          isTrue,
          reason: '${file.path} ${formulation['id']}',
        );
        final recipe = extractRecipe(result: result, formulation: formulation);
        expect(recipe.ingredients, isNotEmpty);
        for (final ingredient in recipe.ingredients) {
          expect(ingredient.ingredientId, startsWith('IF-'));
          expect(ingredient.grams, greaterThan(0));
          expect(ingredient.displayName, isNot(equals(ingredient.ingredientId)));
        }
        final comparison = engine.compareWithCatalogue(recipe, catalogue);
        expect(comparison.quotes, hasLength(3));
        for (final quote in comparison.quotes) {
          expect(quote.lines, hasLength(recipe.ingredients.length));
          for (final line in quote.lines) {
            if (line.offer?.packagePricePoisha != null) {
              expect(
                formatBdtFromPoisha(line.offer!.packagePricePoisha),
                isNot(contains('null')),
              );
            }
          }
        }
        final ids = recipe.ingredients.map((item) => item.ingredientId).toSet();
        if (ids.contains('IF-ORANGE-PEEL')) {
          expect(
            comparison.missingEverywhere.map((item) => item.ingredientId),
            contains('IF-ORANGE-PEEL'),
          );
          expect(comparison.marketSuggestions, hasLength(3));
          final peel = recipe.ingredients.firstWhere(
            (item) => item.ingredientId == 'IF-ORANGE-PEEL',
          );
          expect(peel.displayName, 'Raw orange peel');
        }
        // ignore: avoid_print
        print(
          '${file.uri.pathSegments.last} ${recipe.recipeId} '
          'recommend=${comparison.recommendation.supermarketId} '
          'label=${comparison.recommendation.label} '
          'missing=${comparison.missingEverywhere.map((item) => item.ingredientId).join(',')} '
          'markets=${comparison.marketSuggestions.length}',
        );
      }
    }
  });
}
