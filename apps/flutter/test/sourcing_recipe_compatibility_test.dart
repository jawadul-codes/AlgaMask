import 'dart:convert';
import 'dart:io';

import 'package:algamask/src/algamask/sourcing/ingredient_extractor.dart';
import 'package:algamask/src/algamask/sourcing/sample_sourcing_repository.dart';
import 'package:algamask/src/algamask/sourcing/sourcing_calculator.dart';
import 'package:algamask/src/algamask/sourcing/sourcing_engine.dart';
import 'package:flutter_test/flutter_test.dart';

Map<String, dynamic> loadFixture(String name) {
  final file = File('test/fixtures/smart_sourcing/$name');
  expect(file.existsSync(), isTrue, reason: file.path);
  return jsonDecode(file.readAsStringSync()) as Map<String, dynamic>;
}

void main() {
  final catalogue = parseCatalogue(
    jsonDecode(File('assets/sourcing/catalogue.json').readAsStringSync())
        as Map<String, dynamic>,
  );
  final engine = SourcingEngine();

  test('committed citrus fixture keeps raw orange peel missing', () {
    final result = loadFixture('citrus_spirulina.json');
    final formulation = Map<String, dynamic>.from(
      (result['formulations'] as List).first as Map,
    );
    expect(canOfferSourcing(result: result, formulation: formulation), isTrue);
    final recipe = extractRecipe(result: result, formulation: formulation);
    expect(recipe.ingredients, isNotEmpty);
    expect(
      recipe.ingredients.map((item) => item.ingredientId),
      contains('IF-ORANGE-PEEL'),
    );
    final peel = recipe.ingredients.firstWhere(
      (item) => item.ingredientId == 'IF-ORANGE-PEEL',
    );
    expect(peel.displayName, 'Raw orange peel');
    expect(peel.grams, greaterThan(0));
    final comparison = engine.compareWithCatalogue(recipe, catalogue);
    expect(comparison.quotes, hasLength(3));
    expect(
      comparison.missingEverywhere.map((item) => item.ingredientId),
      contains('IF-ORANGE-PEEL'),
    );
    expect(comparison.marketSuggestions, hasLength(3));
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
  });

  test('committed cocoa fixture produces supermarket quotes', () {
    final result = loadFixture('cocoa_spirulina.json');
    final formulation = Map<String, dynamic>.from(
      (result['formulations'] as List).first as Map,
    );
    expect(canOfferSourcing(result: result, formulation: formulation), isTrue);
    final recipe = extractRecipe(result: result, formulation: formulation);
    expect(
      recipe.ingredients.map((item) => item.ingredientId),
      containsAll(['IF-OAT-DRY', 'IF-SPI-PWD', 'IF-COCOA-PWD']),
    );
    final comparison = engine.compareWithCatalogue(recipe, catalogue);
    expect(comparison.quotes, hasLength(3));
    expect(comparison.recommendation.supermarketId, isNotNull);
    expect(
      comparison.missingEverywhere.map((item) => item.ingredientId),
      isNot(contains('IF-ORANGE-PEEL')),
    );
  });

  test('committed chlorella fixture preserves chlorella identity', () {
    final result = loadFixture('chlorella.json');
    final formulation = Map<String, dynamic>.from(
      (result['formulations'] as List).first as Map,
    );
    expect(canOfferSourcing(result: result, formulation: formulation), isTrue);
    final recipe = extractRecipe(result: result, formulation: formulation);
    expect(
      recipe.ingredients.map((item) => item.ingredientId),
      contains('IF-CHL-PWD'),
    );
    final comparison = engine.compareWithCatalogue(recipe, catalogue);
    expect(comparison.quotes, hasLength(3));
    expect(
      recipe.ingredients.map((item) => item.ingredientId),
      isNot(contains('IF-SPI-PWD')),
    );
  });

  test('committed plant-protein fixture keeps pea-fava identity', () {
    final result = loadFixture('plant_protein.json');
    final formulation = Map<String, dynamic>.from(
      (result['formulations'] as List).first as Map,
    );
    expect(canOfferSourcing(result: result, formulation: formulation), isTrue);
    final recipe = extractRecipe(result: result, formulation: formulation);
    expect(
      recipe.ingredients.map((item) => item.ingredientId),
      contains('IF-MP-PEAFAVA-UK'),
    );
    final comparison = engine.compareWithCatalogue(recipe, catalogue);
    expect(comparison.quotes, hasLength(3));
  });

  test('committed unmatched ingredient stays unmatched', () {
    final result = loadFixture('unmatched_ingredient.json');
    final formulation = Map<String, dynamic>.from(
      (result['formulations'] as List).first as Map,
    );
    expect(canOfferSourcing(result: result, formulation: formulation), isTrue);
    final recipe = extractRecipe(result: result, formulation: formulation);
    expect(
      recipe.ingredients.map((item) => item.ingredientId),
      contains('IF-UNKNOWN-XYZ'),
    );
    final comparison = engine.compareWithCatalogue(recipe, catalogue);
    expect(
      comparison.missingEverywhere.map((item) => item.ingredientId),
      contains('IF-UNKNOWN-XYZ'),
    );
    expect(
      recipe.ingredients
          .firstWhere((item) => item.ingredientId == 'IF-UNKNOWN-XYZ')
          .displayName,
      'Unknown experimental ingredient',
    );
  });

  test('committed duplicate ingredient fixture cannot be sourced', () {
    final result = loadFixture('duplicate_ingredient_ids.json');
    final formulation = Map<String, dynamic>.from(
      (result['formulations'] as List).first as Map,
    );
    expect(canOfferSourcing(result: result, formulation: formulation), isFalse);
    final recipe = extractRecipe(result: result, formulation: formulation);
    final comparison = engine.compareWithCatalogue(recipe, catalogue);
    expect(comparison.quotes, isEmpty);
    expect(comparison.recommendation.supermarketId, isNull);
    expect(
      comparison.recommendation.explanation,
      contains('Duplicate ingredient identifiers'),
    );
  });

  test('committed empty formulation cannot be sourced', () {
    final result = loadFixture('empty_formulation.json');
    final formulation = Map<String, dynamic>.from(
      (result['formulations'] as List).first as Map,
    );
    expect(canOfferSourcing(result: result, formulation: formulation), isFalse);
    final recipe = extractRecipe(result: result, formulation: formulation);
    expect(recipe.ingredients, isEmpty);
  });
}
