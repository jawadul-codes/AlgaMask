import 'dart:convert';
import 'dart:io';

import 'package:algamask/src/algamask/sourcing/ingredient_extractor.dart';
import 'package:algamask/src/algamask/sourcing/ingredient_mapper.dart';
import 'package:algamask/src/algamask/sourcing/market_suggestions.dart';
import 'package:algamask/src/algamask/sourcing/sample_sourcing_repository.dart';
import 'package:algamask/src/algamask/sourcing/sourcing_calculator.dart';
import 'package:algamask/src/algamask/sourcing/sourcing_engine.dart';
import 'package:algamask/src/algamask/sourcing/sourcing_models.dart';
import 'package:algamask/src/algamask/sourcing/supermarket_recommender.dart';
import 'package:flutter_test/flutter_test.dart';

Map<String, dynamic> catalogueJson() =>
    jsonDecode(File('assets/sourcing/catalogue.json').readAsStringSync())
        as Map<String, dynamic>;

Map<String, dynamic> cloneCatalogue() =>
    jsonDecode(jsonEncode(catalogueJson())) as Map<String, dynamic>;

SourcingRecipe recipeOf(List<List<Object>> items, {String id = 'S-review'}) =>
    SourcingRecipe(
      recipeId: id,
      displayName: id,
      ingredients: [
        for (final item in items)
          RecipeIngredient(
            ingredientId: item[0] as String,
            displayName: item[0] as String,
            grams: (item[1] as num).toDouble(),
          ),
      ],
    );

SupermarketQuote quote({
  required String id,
  required String name,
  required BasketKind kind,
  required int available,
  required int required,
  int unknownPriceCount = 0,
  int? completeCost,
  int? subtotal,
  List<LineQuote> lines = const [],
}) => SupermarketQuote(
  supermarket: Supermarket(
    id: id,
    name: name,
    area: 'Dhaka',
    currency: 'BDT',
    catalogueId: id,
    isSimulated: true,
    dataSource: 'illustrative_catalogue',
  ),
  lines: lines,
  kind: kind,
  availableCount: available,
  missingCount: required - available,
  unknownPriceCount: unknownPriceCount,
  packageCount: available,
  basketPurchaseCostPoisha: completeCost,
  availableItemsSubtotalPoisha: subtotal,
  recipeUsageCostPoisha: subtotal,
);

LineQuote line(String id, {required bool available, int? cost}) => LineQuote(
  ingredient: RecipeIngredient(ingredientId: id, displayName: id, grams: 1),
  status: available
      ? AvailabilityStatus.available
      : AvailabilityStatus.unavailable,
  mapping: null,
  purchaseCostPoisha: cost,
);

void main() {
  final engine = SourcingEngine();
  const recommender = SupermarketRecommender();

  group('unknown price recommendation', () {
    test('independent oats/dates/peel fixture selects Meena Bazar', () {
      final json = cloneCatalogue();
      for (final product in json['products'] as List) {
        if (product is Map &&
            product['supermarket_id'] == 'shop_shwapno' &&
            product['ingredient_id'] == 'IF-OAT-DRY') {
          product['package_price_bdt'] = null;
        }
      }
      final comparison = engine.compareWithCatalogue(
        recipeOf([
          ['IF-OAT-DRY', 20],
          ['IF-DATE-DRIED', 10],
          ['IF-ORANGE-PEEL', 1],
        ]),
        parseCatalogue(json),
      );
      final shwapno = comparison.quotes.firstWhere(
        (item) => item.supermarket.id == 'shop_shwapno',
      );
      final meena = comparison.quotes.firstWhere(
        (item) => item.supermarket.id == 'shop_meena',
      );
      final agora = comparison.quotes.firstWhere(
        (item) => item.supermarket.id == 'shop_agora',
      );
      expect(shwapno.availableCount, 2);
      expect(shwapno.unknownPriceCount, 1);
      expect(shwapno.availableItemsSubtotalPoisha, 28000);
      expect(meena.availableCount, 2);
      expect(meena.unknownPriceCount, 0);
      expect(meena.availableItemsSubtotalPoisha, 61000);
      expect(agora.availableItemsSubtotalPoisha, 82000);
      expect(comparison.recommendation.supermarketId, 'shop_meena');
      expect(comparison.recommendation.label, contains('Best partial match'));
      expect(
        comparison.recommendation.label,
        isNot(contains('Best estimated basket')),
      );
      expect(comparison.quotes.every((item) => !item.isComplete), isTrue);
    });

    test('complete fully priced basket beats cheaper partial basket', () {
      final result = recommender.recommend([
        quote(
          id: 'p',
          name: 'Partial Shop',
          kind: BasketKind.partial,
          available: 2,
          required: 3,
          subtotal: 1000,
        ),
        quote(
          id: 'c',
          name: 'Complete Shop',
          kind: BasketKind.complete,
          available: 3,
          required: 3,
          completeCost: 50000,
          subtotal: 50000,
        ),
      ]);
      expect(result.supermarketId, 'c');
    });

    test('equal coverage prefers greater price completeness', () {
      final result = recommender.recommend([
        quote(
          id: 's',
          name: 'Shwapno',
          kind: BasketKind.partial,
          available: 2,
          required: 3,
          unknownPriceCount: 1,
          subtotal: 28000,
        ),
        quote(
          id: 'm',
          name: 'Meena Bazar',
          kind: BasketKind.partial,
          available: 2,
          required: 3,
          subtotal: 61000,
        ),
      ]);
      expect(result.supermarketId, 'm');
    });

    test(
      'multiple unknown prices still lose to a fully priced equal basket',
      () {
        final result = recommender.recommend([
          quote(
            id: 's',
            name: 'Shwapno',
            kind: BasketKind.partial,
            available: 3,
            required: 4,
            unknownPriceCount: 2,
            subtotal: 10000,
          ),
          quote(
            id: 'm',
            name: 'Meena Bazar',
            kind: BasketKind.partial,
            available: 3,
            required: 4,
            subtotal: 40000,
          ),
        ]);
        expect(result.supermarketId, 'm');
      },
    );

    test('all unknown prices do not invent a cheapest basket', () {
      final result = recommender.recommend([
        quote(
          id: 's',
          name: 'Shwapno',
          kind: BasketKind.partial,
          available: 2,
          required: 2,
          unknownPriceCount: 2,
        ),
        quote(
          id: 'a',
          name: 'Agora',
          kind: BasketKind.partial,
          available: 2,
          required: 2,
          unknownPriceCount: 2,
        ),
      ]);
      expect(result.supermarketId, 'a');
      expect(result.label, contains('price comparison incomplete'));
      expect(
        result.explanation,
        contains('Unknown prices are not treated as zero'),
      );
    });

    test('all known partial prices compare the fully priced subtotals', () {
      final result = recommender.recommend([
        quote(
          id: 's',
          name: 'Shwapno',
          kind: BasketKind.partial,
          available: 2,
          required: 3,
          subtotal: 61000,
          lines: [
            line('IF-OAT-DRY', available: true, cost: 35000),
            line('IF-DATE-DRIED', available: true, cost: 26000),
            line('IF-ORANGE-PEEL', available: false),
          ],
        ),
        quote(
          id: 'a',
          name: 'Agora',
          kind: BasketKind.partial,
          available: 2,
          required: 3,
          subtotal: 82000,
          lines: [
            line('IF-OAT-DRY', available: true, cost: 58000),
            line('IF-DATE-DRIED', available: true, cost: 24000),
            line('IF-ORANGE-PEEL', available: false),
          ],
        ),
      ]);
      expect(result.supermarketId, 's');
    });

    test('higher coverage wins even when that basket has unknown prices', () {
      final result = recommender.recommend([
        quote(
          id: 's',
          name: 'Shwapno',
          kind: BasketKind.partial,
          available: 3,
          required: 4,
          unknownPriceCount: 1,
          subtotal: 10000,
        ),
        quote(
          id: 'm',
          name: 'Meena Bazar',
          kind: BasketKind.partial,
          available: 2,
          required: 4,
          subtotal: 90000,
        ),
      ]);
      expect(result.supermarketId, 's');
    });

    test('equal counts with different ingredient sets do not compare cost', () {
      final result = recommender.recommend([
        quote(
          id: 's',
          name: 'Shwapno',
          kind: BasketKind.partial,
          available: 2,
          required: 3,
          subtotal: 90000,
          lines: [
            line('IF-OAT-DRY', available: true, cost: 45000),
            line('IF-DATE-DRIED', available: true, cost: 45000),
            line('IF-SPI-PWD', available: false),
          ],
        ),
        quote(
          id: 'm',
          name: 'Meena Bazar',
          kind: BasketKind.partial,
          available: 2,
          required: 3,
          subtotal: 10000,
          lines: [
            line('IF-OAT-DRY', available: true, cost: 5000),
            line('IF-SPI-PWD', available: true, cost: 5000),
            line('IF-DATE-DRIED', available: false),
          ],
        ),
      ]);
      // Dates+oats sorts before oats+spirulina. Shwapno is more expensive, so
      // a cost comparison would have picked Meena Bazar.
      expect(result.supermarketId, 's');
      expect(result.label, contains('price comparison incomplete'));
    });

    test(
      'equal complete costs and equal partial ranks use supermarket name',
      () {
        final complete = recommender.recommend([
          quote(
            id: 'm',
            name: 'Meena Bazar',
            kind: BasketKind.complete,
            available: 2,
            required: 2,
            completeCost: 10000,
            subtotal: 10000,
          ),
          quote(
            id: 'a',
            name: 'Agora',
            kind: BasketKind.complete,
            available: 2,
            required: 2,
            completeCost: 10000,
            subtotal: 10000,
          ),
        ]);
        expect(complete.supermarketId, 'a');
        expect(complete.tiedSupermarketIds, containsAll(['a', 'm']));

        final partial = recommender.recommend([
          quote(
            id: 's',
            name: 'Shwapno',
            kind: BasketKind.partial,
            available: 2,
            required: 3,
            subtotal: 20000,
          ),
          quote(
            id: 'a',
            name: 'Agora',
            kind: BasketKind.partial,
            available: 2,
            required: 3,
            subtotal: 20000,
          ),
        ]);
        expect(partial.supermarketId, 'a');
      },
    );

    test('zero-price products remain known prices', () {
      final json = cloneCatalogue();
      (json['products'] as List).first['package_price_bdt'] = 0;
      final parsed = parseCatalogue(json);
      expect(parsed.products.first.packagePricePoisha, 0);
      final comparison = engine.compareWithCatalogue(
        recipeOf([
          ['IF-OAT-DRY', 20],
        ]),
        parsed,
      );
      final shwapno = comparison.quotes.firstWhere(
        (item) => item.supermarket.id == 'shop_shwapno',
      );
      expect(shwapno.unknownPriceCount, 0);
      expect(shwapno.availableItemsSubtotalPoisha, 0);
    });

    test('all supermarkets missing an ingredient stays incomplete', () {
      final comparison = engine.compareWithCatalogue(
        recipeOf([
          ['IF-ORANGE-PEEL', 1],
        ]),
        parseCatalogue(catalogueJson()),
      );
      expect(
        comparison.quotes.every((item) => item.availableCount == 0),
        isTrue,
      );
      expect(comparison.recommendation.supermarketId, isNull);
      expect(
        comparison.missingEverywhere.single.ingredientId,
        'IF-ORANGE-PEEL',
      );
      expect(comparison.marketSuggestions, hasLength(3));
    });
  });

  group('decimal price precision', () {
    const cases = <List<num>>[
      [0.01, 1],
      [0.10, 10],
      [1.25, 125],
      [99.99, 9999],
      [100.50, 10050],
      [320.75, 32075],
      [999.95, 99995],
      [1234.56, 123456],
      [0, 0],
    ];

    test(
      'catalogue parsing preserves poisha and does not round to whole taka',
      () {
        for (final entry in cases) {
          final json = cloneCatalogue();
          (json['products'] as List).first['package_price_bdt'] = entry[0];
          final parsed = parseCatalogue(json).products.first;
          expect(parsed.packagePricePoisha, entry[1], reason: '${entry[0]}');
          expect(offerPricePoisha(parsed), entry[1]);
          expect(bdtToPoisha(entry[0]), entry[1]);
        }
      },
    );

    test('null, negative and non-finite prices stay rejected or unknown', () {
      expect(bdtToPoisha(null), isNull);
      expect(bdtToPoisha(-1), isNull);
      expect(bdtToPoisha(double.nan), isNull);
      expect(bdtToPoisha(double.infinity), isNull);

      final unknown = cloneCatalogue();
      (unknown['products'] as List).first['package_price_bdt'] = null;
      expect(parseCatalogue(unknown).products.first.packagePricePoisha, isNull);

      final negative = cloneCatalogue();
      (negative['products'] as List).first['package_price_bdt'] = -0.5;
      expect(() => parseCatalogue(negative), throwsA(isA<SourcingException>()));

      final infinite = cloneCatalogue();
      (infinite['products'] as List).first['package_price_bdt'] =
          double.infinity;
      expect(() => parseCatalogue(infinite), throwsA(isA<SourcingException>()));
    });

    test(
      'more than two decimal places round half away from zero to poisha',
      () {
        expect(decimalBdtToPoisha('1.254'), 125);
        expect(decimalBdtToPoisha('1.255'), 126);
        expect(decimalBdtToPoisha('1.256'), 126);
      },
    );

    test('decimal package prices flow through purchase, usage and ranking', () {
      final json = cloneCatalogue();
      for (final product in json['products'] as List) {
        if (product is Map && product['ingredient_id'] == 'IF-OAT-DRY') {
          if (product['supermarket_id'] == 'shop_shwapno') {
            product['package_price_bdt'] = 320.75;
          } else if (product['supermarket_id'] == 'shop_meena') {
            product['package_price_bdt'] = 320;
          }
        }
      }
      final comparison = engine.compareWithCatalogue(
        recipeOf([
          ['IF-OAT-DRY', 20],
        ]),
        parseCatalogue(json),
      );
      final shwapno = comparison.quotes.firstWhere(
        (item) => item.supermarket.id == 'shop_shwapno',
      );
      expect(shwapno.lines.first.offer!.packagePricePoisha, 32075);
      expect(shwapno.basketPurchaseCostPoisha, 32075);
      expect(shwapno.lines.first.usageCostPoisha, 1283);
      expect(comparison.recommendation.supermarketId, 'shop_meena');

      final twoPacks = quotePackage(
        requiredGrams: 600,
        packageSize: 500,
        packageUnit: 'g',
        packagePricePoisha: 32075,
      );
      expect(twoPacks.packageCount, 2);
      expect(twoPacks.purchaseCostPoisha, 64150);

      expect(formatBdtFromPoisha(32075), '৳320.75');
      expect(formatBdtFromPoisha(32075, fallback: true), 'BDT 320.75');
    });

    test('tiny quantities and mixed integer prices stay deterministic', () {
      final tiny = quotePackage(
        requiredGrams: 0.0004,
        packageSize: 50,
        packageUnit: 'g',
        packagePricePoisha: 18000,
      );
      expect(tiny.packageCount, 1);
      expect(tiny.usageCostPoisha, 0);

      final mixed = engine.compareWithCatalogue(
        recipeOf([
          ['IF-OAT-DRY', 20],
          ['IF-DATE-DRIED', 11],
        ]),
        parseCatalogue(catalogueJson()),
      );
      final shwapno = mixed.quotes.firstWhere(
        (item) => item.supermarket.id == 'shop_shwapno',
      );
      expect(shwapno.basketPurchaseCostPoisha, 60000);
    });

    test('oversized and invalid numeric inputs are rejected', () {
      expect(() => parseBdtToPoisha(2000000000), throwsArgumentError);
      final oversized = cloneCatalogue();
      (oversized['products'] as List).first['package_price_bdt'] = 2000000000;
      expect(
        () => parseCatalogue(oversized),
        throwsA(isA<SourcingException>()),
      );

      final text = cloneCatalogue();
      (text['products'] as List).first['package_price_bdt'] = '320.75';
      expect(() => parseCatalogue(text), throwsA(isA<SourcingException>()));
    });
  });

  group('ingredient form compatibility', () {
    test('raw orange peel mapping matches the scientific form', () {
      final mapper = IngredientMapper(parseCatalogue(catalogueJson()).mappings);
      final mapping = mapper.map('IF-ORANGE-PEEL')!;
      expect(mapping.canonicalName, 'Raw orange peel');
      expect(mapping.productFamily, 'raw_orange_peel');
      expect(mapping.form, 'raw');
    });

    test('dried peel, oil, extract and juice are not accepted as raw peel', () {
      final json = cloneCatalogue();
      (json['products'] as List).addAll([
        {
          'product_id': 'sw_dried_peel',
          'supermarket_id': 'shop_shwapno',
          'ingredient_id': 'IF-ORANGE-PEEL',
          'product_name': 'Dried orange peel',
          'package_size': 50,
          'package_unit': 'g',
          'package_price_bdt': 120,
          'availability': 'available',
          'is_simulated': true,
          'form': 'dried',
          'compatible_product_family': 'dried_orange_peel',
        },
        {
          'product_id': 'sw_orange_oil',
          'supermarket_id': 'shop_shwapno',
          'ingredient_id': 'IF-ORANGE-PEEL',
          'product_name': 'Citrus oil',
          'package_size': 50,
          'package_unit': 'g',
          'package_price_bdt': 220,
          'availability': 'available',
          'is_simulated': true,
          'form': 'oil',
          'compatible_product_family': 'citrus_oil',
        },
      ]);
      final comparison = engine.compareWithCatalogue(
        recipeOf([
          ['IF-ORANGE-PEEL', 1],
        ]),
        parseCatalogue(json),
      );
      expect(
        comparison.quotes
            .firstWhere((item) => item.supermarket.id == 'shop_shwapno')
            .lines
            .first
            .isAvailable,
        isFalse,
      );
    });

    test(
      'spirulina, chlorella, whey, plant protein and extract stay distinct',
      () {
        final mapper = IngredientMapper(
          parseCatalogue(catalogueJson()).mappings,
        );
        expect(mapper.map('IF-SPI-PWD')!.form, 'powder');
        expect(mapper.map('IF-CHL-PWD')!.form, 'powder');
        expect(mapper.map('IF-VAN-EXT')!.form, 'extract');
        expect(mapper.map('IF-WHEY-PWD')!.form, 'isolate');
        expect(mapper.map('IF-MP-WHEY-AU')!.productFamily, 'whey_unflavoured');
        expect(
          mapper.map('IF-MP-PEAFAVA-UK')!.productFamily,
          'plant_protein_unflavoured',
        );
        expect(
          mapper.wouldBeIncompatibleSubstitution('IF-SPI-PWD', 'IF-CHL-PWD'),
          isTrue,
        );
        expect(
          mapper.wouldBeIncompatibleSubstitution(
            'IF-WHEY-PWD',
            'IF-MP-PEAFAVA-UK',
          ),
          isTrue,
        );
        expect(
          mapper.wouldBeIncompatibleSubstitution(
            'IF-WHEY-PWD',
            'IF-MP-WHEY-AU',
          ),
          isTrue,
        );
        expect(
          mapper.wouldBeIncompatibleSubstitution('IF-VAN-EXT', 'IF-COCOA-PWD'),
          isTrue,
        );
        expect(mapper.map('IF-UNMAPPED'), isNull);
      },
    );

    test(
      'incompatible units and unmapped IDs cannot produce a successful basket',
      () {
        final json = cloneCatalogue();
        (json['products'] as List).first['package_unit'] = 'ml';
        expect(() => parseCatalogue(json), throwsA(isA<SourcingException>()));

        final comparison = engine.compareWithCatalogue(
          recipeOf([
            ['IF-UNKNOWN-FORM', 2],
          ]),
          parseCatalogue(catalogueJson()),
        );
        expect(
          comparison.quotes.first.lines.first.status,
          AvailabilityStatus.unmatched,
        );
        expect(comparison.recommendation.supermarketId, isNull);
      },
    );
  });

  group('edge cases', () {
    test('empty recipe and empty catalogue do not recommend a basket', () {
      final emptyRecipe = engine.compareWithCatalogue(
        recipeOf(const []),
        parseCatalogue(catalogueJson()),
      );
      expect(emptyRecipe.recommendation.supermarketId, isNull);

      final empty = cloneCatalogue();
      empty['products'] = [];
      final comparison = engine.compareWithCatalogue(
        recipeOf([
          ['IF-OAT-DRY', 20],
        ]),
        parseCatalogue(empty),
      );
      expect(
        comparison.quotes.every((item) => item.availableCount == 0),
        isTrue,
      );
      expect(comparison.recommendation.supermarketId, isNull);
    });

    test('duplicate supermarket or product IDs are rejected', () {
      final shops = cloneCatalogue();
      (shops['supermarkets'] as List).add(
        (shops['supermarkets'] as List).first,
      );
      expect(() => parseCatalogue(shops), throwsA(isA<SourcingException>()));

      final products = cloneCatalogue();
      (products['products'] as List).add((products['products'] as List).first);
      expect(() => parseCatalogue(products), throwsA(isA<SourcingException>()));
    });

    test('multiple offers use the first compatible available product', () {
      final json = cloneCatalogue();
      (json['products'] as List).insert(0, {
        'product_id': 'sw_oats_250',
        'supermarket_id': 'shop_shwapno',
        'ingredient_id': 'IF-OAT-DRY',
        'product_name': 'Rolled oats small pack',
        'package_size': 250,
        'package_unit': 'g',
        'package_price_bdt': 180,
        'availability': 'available',
        'is_simulated': true,
      });
      final comparison = engine.compareWithCatalogue(
        recipeOf([
          ['IF-OAT-DRY', 20],
        ]),
        parseCatalogue(json),
      );
      expect(
        comparison.quotes
            .firstWhere((item) => item.supermarket.id == 'shop_shwapno')
            .lines
            .first
            .offer!
            .productId,
        'sw_oats_250',
      );
    });

    test(
      'failed, insufficient-data and control formulations cannot open sourcing',
      () {
        expect(
          canOfferSourcing(
            result: {'status': 'failed', 'formulations': []},
            formulation: {
              'id': 'S1',
              'ingredients': [
                {'ingredient_id': 'IF-OAT-DRY', 'grams': 20},
              ],
            },
          ),
          isFalse,
        );
        expect(
          canOfferSourcing(
            result: {
              'status': 'insufficient_data',
              'formulations': [
                {
                  'id': 'S1',
                  'ingredients': [
                    {'ingredient_id': 'IF-OAT-DRY', 'grams': 20},
                  ],
                },
              ],
            },
            formulation: {
              'id': 'S1',
              'ingredients': [
                {'ingredient_id': 'IF-OAT-DRY', 'grams': 20},
              ],
            },
          ),
          isFalse,
        );
        expect(
          canOfferSourcing(
            result: {'status': 'report_ready', 'formulations': []},
            formulation: {
              'id': 'B0',
              'ingredients': [
                {'ingredient_id': 'IF-OAT-DRY', 'grams': 44},
              ],
            },
            isControl: true,
          ),
          isFalse,
        );
      },
    );

    test('duplicate recipe ingredient IDs cannot produce a successful recommendation', () {
      expect(
        canOfferSourcing(
          result: {'status': 'report_ready'},
          formulation: {
            'id': 'S1',
            'ingredients': [
              {'ingredient_id': 'IF-OAT-DRY', 'grams': 20},
              {'ingredient_id': 'IF-OAT-DRY', 'grams': 10},
            ],
          },
        ),
        isFalse,
      );

      final duplicate = recipeOf([
        ['IF-OAT-DRY', 20],
        ['IF-OAT-DRY', 10],
      ]);
      final comparison = engine.compareWithCatalogue(
        duplicate,
        parseCatalogue(catalogueJson()),
      );
      expect(comparison.recommendation.supermarketId, isNull);
      expect(comparison.quotes, isEmpty);
      expect(comparison.recipe.ingredients, hasLength(2));
      expect(comparison.recipe.ingredients.first.grams, 20);
      expect(comparison.recipe.ingredients.last.grams, 10);
      expect(
        comparison.recommendation.explanation,
        contains('Duplicate ingredient identifiers'),
      );
    });

    test('a missing supermarket record is rejected', () {
      final json = cloneCatalogue();
      (json['products'] as List).first['supermarket_id'] = 'shop_missing';
      expect(() => parseCatalogue(json), throwsA(isA<SourcingException>()));
      expect(
        () => parseCatalogue(json),
        throwsA(
          predicate(
            (error) =>
                error is SourcingException &&
                error.toString().contains('unknown supermarket'),
          ),
        ),
      );
    });

    test('equal market distances use name as a deterministic tie-break', () {
      const suggestions = MarketSuggestions();
      const missing = [
        RecipeIngredient(
          ingredientId: 'IF-ORANGE-PEEL',
          displayName: 'Raw orange peel',
          grams: 0.88,
        ),
      ];
      final ranked = suggestions.suggest(
        markets: const [
          AlternativeMarket(
            id: 'mkt_zulu',
            name: 'Zulu Ingredient Shop',
            category: 'Shop',
            area: 'Dhaka',
            illustrativeDistanceKm: 2.0,
            ingredientIds: ['IF-ORANGE-PEEL'],
            isSimulated: true,
          ),
          AlternativeMarket(
            id: 'mkt_alpha',
            name: 'Alpha Ingredient Shop',
            category: 'Shop',
            area: 'Dhaka',
            illustrativeDistanceKm: 2.0,
            ingredientIds: ['IF-ORANGE-PEEL'],
            isSimulated: true,
          ),
          AlternativeMarket(
            id: 'mkt_bravo',
            name: 'Bravo Ingredient Shop',
            category: 'Shop',
            area: 'Dhaka',
            illustrativeDistanceKm: 2.0,
            ingredientIds: ['IF-ORANGE-PEEL'],
            isSimulated: true,
          ),
        ],
        missingIngredients: missing,
      );
      expect(ranked.map((item) => item.market.name).toList(), [
        'Alpha Ingredient Shop',
        'Bravo Ingredient Shop',
        'Zulu Ingredient Shop',
      ]);
      expect(
        ranked.every((item) => item.market.illustrativeDistanceKm == 2.0),
        isTrue,
      );
    });
  });
}
