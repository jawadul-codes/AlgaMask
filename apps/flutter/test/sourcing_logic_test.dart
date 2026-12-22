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

SourcingCatalogue catalogue() => parseCatalogue(catalogueJson());

Map<String, dynamic> recipeResult({
  required List<Map<String, dynamic>> formulations,
  String algae = 'spirulina',
  String flavour = 'cocoa-spice',
  String protein = 'auto',
  List<String> exclusions = const [],
  String status = 'report_ready',
}) => {
  'run_id': 'run-1',
  'status': status,
  'request': {
    'algae': algae,
    'flavour': flavour,
    'protein_source': protein,
    'exclusions': exclusions,
    'serving_g': 44,
  },
  'interpretation': {
    'ingredient_names': {
      'IF-OAT-DRY': 'Dry oats',
      'IF-DATE-DRIED': 'Dried dates',
      'IF-SPI-PWD': 'Spirulina powder',
      'IF-CHL-PWD': 'Chlorella powder',
      'IF-COCOA-PWD': 'Cocoa powder',
      'IF-CINN-PWD': 'Cinnamon powder',
      'IF-VAN-EXT': 'Vanilla extract',
      'IF-ORANGE-PEEL': 'Raw orange peel',
      'IF-WHEY-PWD': 'Whey protein powder isolate (beverage reference)',
      'IF-MP-WHEY-AU': 'Myprotein unflavoured whey (AU reference)',
      'IF-MP-PEAFAVA-UK': 'Myprotein unflavoured pea-fava (UK reference)',
    },
    'display_names': {
      for (var i = 0; i < formulations.length; i++)
        formulations[i]['id']: 'Recipe option ${i + 1}',
    },
  },
  'formulations': formulations,
  'controls': [
    {
      'id': 'B0',
      'ingredients': [
        {'ingredient_id': 'IF-OAT-DRY', 'grams': 44},
      ],
    },
  ],
};

Map<String, dynamic> option(
  String id,
  List<List<Object>> items,
) => {
  'id': id,
  'total_g': 44,
  'ingredients': [
    for (final item in items) {'ingredient_id': item[0], 'grams': item[1]},
  ],
};

SourcingRecipe extract(Map result, Map formulation) =>
    extractRecipe(result: result, formulation: formulation);

void main() {
  final engine = SourcingEngine();
  final sample = catalogue();

  group('A ingredient extraction', () {
    final formulations = [
      option('S1', [
        ['IF-OAT-DRY', 20.0],
        ['IF-DATE-DRIED', 11.0],
        ['IF-SPI-PWD', 3.08],
        ['IF-COCOA-PWD', 0.44],
        ['IF-CINN-PWD', 0.44],
        ['IF-MP-WHEY-AU', 9.04],
      ]),
      option('S2', [
        ['IF-OAT-DRY', 18.5],
        ['IF-DATE-DRIED', 13.2],
        ['IF-SPI-PWD', 3.08],
        ['IF-VAN-EXT', 0.88],
        ['IF-MP-PEAFAVA-UK', 8.34],
      ]),
      option('S3', [
        ['IF-OAT-DRY', 16.0],
        ['IF-DATE-DRIED', 15.4],
        ['IF-CHL-PWD', 1.54],
        ['IF-SPI-PWD', 1.54],
        ['IF-ORANGE-PEEL', 0.88],
      ]),
    ];
    final result = recipeResult(formulations: formulations, algae: 'blend');

    test('A01-A03 extract each recipe option independently', () {
      for (var i = 0; i < 3; i++) {
        final extracted = extract(result, formulations[i]);
        expect(extracted.recipeId, formulations[i]['id']);
        expect(extracted.displayName, 'Recipe option ${i + 1}');
        expect(extracted.ingredientCount, formulations[i]['ingredients'].length);
      }
    });

    test('A04-A06 preserve quantities, identifiers and display names', () {
      final extracted = extract(result, formulations[0]);
      expect(extracted.ingredients.map((item) => item.ingredientId), [
        'IF-OAT-DRY',
        'IF-DATE-DRIED',
        'IF-SPI-PWD',
        'IF-COCOA-PWD',
        'IF-CINN-PWD',
        'IF-MP-WHEY-AU',
      ]);
      expect(extracted.ingredients[2].grams, 3.08);
      expect(extracted.ingredients[3].grams, 0.44);
      expect(extracted.ingredients[0].displayName, 'Dry oats');
      expect(extracted.ingredients[2].displayName, 'Spirulina powder');
    });

    test('A07-A12 map spirulina, chlorella, blend, flavour and proteins', () {
      final mapper = IngredientMapper(sample.mappings);
      expect(mapper.map('IF-SPI-PWD')!.canonicalName, 'Spirulina powder');
      expect(mapper.map('IF-CHL-PWD')!.canonicalName, 'Chlorella powder');
      expect(mapper.map('IF-ORANGE-PEEL')!.form, 'raw');
      expect(mapper.map('IF-ORANGE-PEEL')!.canonicalName, 'Raw orange peel');
      expect(mapper.map('IF-VAN-EXT')!.productFamily, 'vanilla_extract');
      expect(mapper.map('IF-MP-WHEY-AU')!.productFamily, 'whey_unflavoured');
      expect(
        mapper.map('IF-MP-PEAFAVA-UK')!.productFamily,
        'plant_protein_unflavoured',
      );
      expect(
        mapper.wouldBeIncompatibleSubstitution('IF-SPI-PWD', 'IF-CHL-PWD'),
        isTrue,
      );
    });

    test('A13 unknown identifier stays unmatched', () {
      final unknown = option('S9', [
        ['IF-UNKNOWN-FORM', 2.0],
      ]);
      final extracted = extract(recipeResult(formulations: [unknown]), unknown);
      final comparison = engine.compareWithCatalogue(extracted, sample);
      expect(
        comparison.quotes.first.lines.first.status,
        AvailabilityStatus.unmatched,
      );
    });

    test('A14 missing ingredient information cannot open sourcing', () {
      expect(
        canOfferSourcing(
          result: recipeResult(formulations: [option('S1', [])]),
          formulation: option('S1', []),
        ),
        isFalse,
      );
      expect(
        canOfferSourcing(
          result: recipeResult(
            formulations: [
              option('S1', [
                ['IF-OAT-DRY', 20],
              ]),
            ],
            status: 'generation_failed',
          ),
          formulation: option('S1', [
            ['IF-OAT-DRY', 20],
          ]),
        ),
        isFalse,
      );
      expect(
        canOfferSourcing(
          result: recipeResult(
            formulations: [
              option('S1', [
                ['IF-OAT-DRY', 20],
              ]),
            ],
            status: 'insufficient_data',
          ),
          formulation: option('S1', [
            ['IF-OAT-DRY', 20],
          ]),
        ),
        isFalse,
      );
      expect(
        canOfferSourcing(
          result: recipeResult(
            formulations: [
              option('S1', [
                ['IF-OAT-DRY', 20],
                ['IF-OAT-DRY', 10],
              ]),
            ],
          ),
          formulation: option('S1', [
            ['IF-OAT-DRY', 20],
            ['IF-OAT-DRY', 10],
          ]),
        ),
        isFalse,
      );
    });

    test('A15 historical recipe extraction uses stored grams', () {
      final historical = option('H1', [
        ['IF-OAT-DRY', 22.125],
        ['IF-WHEY-PWD', 4.4],
      ]);
      final extracted = extract(
        recipeResult(formulations: [historical], protein: 'milk'),
        historical,
      );
      expect(extracted.ingredients[0].grams, 22.125);
      expect(extracted.proteinSource, 'milk');
    });

    test('A16 original formulation remains unchanged', () {
      final formulation = option('S1', [
        ['IF-OAT-DRY', 20.0],
        ['IF-SPI-PWD', 3.08],
      ]);
      final before = snapshotFormulation(formulation);
      extract(recipeResult(formulations: [formulation]), formulation);
      engine.compareWithCatalogue(
        extract(recipeResult(formulations: [formulation]), formulation),
        sample,
      );
      expect(snapshotFormulation(formulation), before);
    });
  });

  group('B catalogue', () {
    test('B01-B05 catalogue loads with valid shops, products and mappings', () async {
      final repo = SampleSourcingRepository(catalogueJson: catalogueJson());
      final loaded = await repo.loadCatalogue();
      expect(loaded.supermarkets, hasLength(3));
      expect(loaded.products.map((item) => item.productId).toSet().length, loaded.products.length);
      expect(
        loaded.products.every(
          (item) => loaded.supermarkets.any((shop) => shop.id == item.supermarketId),
        ),
        isTrue,
      );
      expect(loaded.mappings.any((item) => item.ingredientId == 'IF-OAT-DRY'), isTrue);
      expect(loaded.isSimulated, isTrue);
    });

    test('B06 missing catalogue file is handled safely', () async {
      final repo = SampleSourcingRepository(assetPath: 'assets/sourcing/missing.json');
      expect(repo.loadCatalogue(), throwsA(isA<SourcingException>()));
    });

    test('B07 malformed JSON is handled safely', () async {
      final repo = SampleSourcingRepository(rawJson: '{not json');
      expect(repo.loadCatalogue(), throwsA(isA<SourcingException>()));
    });

    test('B08-B12 invalid package, price and unit are rejected; unknown price preserved', () {
      Map<String, dynamic> clone() =>
          jsonDecode(jsonEncode(catalogueJson())) as Map<String, dynamic>;

      final invalidSize = clone();
      (invalidSize['products'] as List).first['package_size'] = -5;
      expect(() => parseCatalogue(invalidSize), throwsA(isA<SourcingException>()));

      final zeroSize = clone();
      (zeroSize['products'] as List).first['package_size'] = 0;
      expect(() => parseCatalogue(zeroSize), throwsA(isA<SourcingException>()));

      final negative = clone();
      (negative['products'] as List).first['package_price_bdt'] = -10;
      expect(() => parseCatalogue(negative), throwsA(isA<SourcingException>()));

      final unknown = clone();
      (unknown['products'] as List).first['package_price_bdt'] = null;
      expect(parseCatalogue(unknown).products.first.packagePricePoisha, isNull);

      final unit = clone();
      (unit['products'] as List).first['package_unit'] = 'ml';
      expect(() => parseCatalogue(unit), throwsA(isA<SourcingException>()));
    });

    test('B13-B15 simulated markers preserved; unknown and incompatible products unmatched', () {
      expect(sample.products.every((item) => item.isSimulated), isTrue);
      expect(sample.supermarkets.every((item) => item.isSimulated), isTrue);
      final mapper = IngredientMapper(sample.mappings);
      expect(mapper.map('IF-NOT-REAL'), isNull);
      expect(
        mapper.wouldBeIncompatibleSubstitution('IF-COCOA-PWD', 'IF-DATE-DRIED'),
        isTrue,
      );
    });
  });

  group('C price calculations', () {
    test('C01-C10 package, usage, remainder and unit price', () {
      final smaller = quotePackage(
        requiredGrams: 20,
        packageSize: 500,
        packageUnit: 'g',
        packagePricePoisha: 30000,
      );
      expect(smaller.packageCount, 1);
      expect(smaller.purchaseCostPoisha, 30000);
      expect(smaller.usageCostPoisha, 1200);
      expect(smaller.remainingGrams, 480);
      expect(smaller.pricePer100gPoisha, 6000);

      final equal = quotePackage(
        requiredGrams: 500,
        packageSize: 500,
        packageUnit: 'g',
        packagePricePoisha: 30000,
      );
      expect(equal.packageCount, 1);
      expect(equal.remainingGrams, 0);

      final multiple = quotePackage(
        requiredGrams: 500.1,
        packageSize: 500,
        packageUnit: 'g',
        packagePricePoisha: 30000,
      );
      expect(multiple.packageCount, 2);

      final fractional = quotePackage(
        requiredGrams: 0.44,
        packageSize: 100,
        packageUnit: 'g',
        packagePricePoisha: 24000,
      );
      expect(fractional.packageCount, 1);
      expect(fractional.usageCostPoisha, 106);

      final tiny = quotePackage(
        requiredGrams: 0.0004,
        packageSize: 50,
        packageUnit: 'g',
        packagePricePoisha: 18000,
      );
      expect(tiny.packageCount, 1);
      expect(tiny.usageCostPoisha, 0);
    });

    test('C11-C20 basket totals, conversion, unknown prices and rounding', () {
      final recipe = extract(
        recipeResult(
          formulations: [
            option('S1', [
              ['IF-OAT-DRY', 20],
              ['IF-DATE-DRIED', 11],
            ]),
          ],
        ),
        option('S1', [
          ['IF-OAT-DRY', 20],
          ['IF-DATE-DRIED', 11],
        ]),
      );
      final comparison = engine.compareWithCatalogue(recipe, sample);
      final shwapno = comparison.quotes.firstWhere(
        (quote) => quote.supermarket.id == 'shop_shwapno',
      );
      expect(shwapno.basketPurchaseCostPoisha, 60000);
      expect(shwapno.recipeUsageCostPoisha, 1280 + 1232);

      final kg = quotePackage(
        requiredGrams: 20,
        packageSize: 1,
        packageUnit: 'kg',
        packagePricePoisha: 58000,
      );
      expect(kg.packageCount, 1);
      expect(kg.remainingGrams, 980);

      expect(
        () => quotePackage(
          requiredGrams: 20,
          packageSize: 500,
          packageUnit: 'ml',
          packagePricePoisha: 100,
        ),
        throwsArgumentError,
      );

      expect(sumKnown([100, null, 50]), 150);
      expect(isCompleteKnownTotal([100, null]), isFalse);
      expect(formatBdtFromPoisha(125000), '৳1,250');
      expect(shwapno.basketPurchaseCostPoisha! >= 0, isTrue);
      expect(shwapno.recipeUsageCostPoisha!.isFinite, isTrue);
    });
  });

  group('D recommendation', () {
    SupermarketQuote quote({
      required String id,
      required String name,
      required BasketKind kind,
      required int available,
      required int required,
      int? completeCost,
      int? subtotal,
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
      lines: const [],
      kind: kind,
      availableCount: available,
      missingCount: required - available,
      unknownPriceCount: 0,
      packageCount: available,
      basketPurchaseCostPoisha: completeCost,
      availableItemsSubtotalPoisha: subtotal,
      recipeUsageCostPoisha: subtotal,
    );

    const recommender = SupermarketRecommender();

    test('D01-D02 cheapest complete basket wins over cheaper partial', () {
      final result = recommender.recommend([
        quote(
          id: 'a',
          name: 'Agora',
          kind: BasketKind.partial,
          available: 5,
          required: 6,
          subtotal: 10000,
        ),
        quote(
          id: 's',
          name: 'Shwapno',
          kind: BasketKind.complete,
          available: 6,
          required: 6,
          completeCost: 184000,
          subtotal: 184000,
        ),
        quote(
          id: 'm',
          name: 'Meena Bazar',
          kind: BasketKind.complete,
          available: 6,
          required: 6,
          completeCost: 197000,
          subtotal: 197000,
        ),
      ]);
      expect(result.supermarketId, 's');
      expect(result.differences.single.absolutePoisha, 13000);
      expect(result.differences.single.percentOfHigher, closeTo(6.598, 0.01));
    });

    test('D03-D09 partial, ties, incomplete and empty catalogues', () {
      final partial = recommender.recommend([
        quote(
          id: 'a',
          name: 'Agora',
          kind: BasketKind.partial,
          available: 4,
          required: 6,
          subtotal: 90000,
        ),
        quote(
          id: 's',
          name: 'Shwapno',
          kind: BasketKind.partial,
          available: 5,
          required: 6,
          subtotal: 120000,
        ),
      ]);
      expect(partial.supermarketId, 's');
      expect(partial.label, 'Best partial match');

      final tie = recommender.recommend([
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
          id: 's',
          name: 'Agora',
          kind: BasketKind.complete,
          available: 2,
          required: 2,
          completeCost: 10000,
          subtotal: 10000,
        ),
      ]);
      expect(tie.supermarketId, 's');
      expect(tie.tiedSupermarketIds, containsAll(['s', 'm']));

      final none = recommender.recommend([
        quote(
          id: 'a',
          name: 'Agora',
          kind: BasketKind.none,
          available: 0,
          required: 3,
          subtotal: 0,
        ),
      ]);
      expect(none.supermarketId, isNull);
    });

    test('D10-D15 differences, unknown totals, recipe changes and determinism', () {
      final cocoa = extract(
        recipeResult(
          formulations: [
            option('S1', [
              ['IF-OAT-DRY', 20],
              ['IF-DATE-DRIED', 11],
              ['IF-SPI-PWD', 3.08],
              ['IF-COCOA-PWD', 0.44],
              ['IF-CINN-PWD', 0.44],
            ]),
          ],
        ),
        option('S1', [
          ['IF-OAT-DRY', 20],
          ['IF-DATE-DRIED', 11],
          ['IF-SPI-PWD', 3.08],
          ['IF-COCOA-PWD', 0.44],
          ['IF-CINN-PWD', 0.44],
        ]),
      );
      final citrus = extract(
        recipeResult(
          formulations: [
            option('S2', [
              ['IF-OAT-DRY', 20],
              ['IF-DATE-DRIED', 11],
              ['IF-SPI-PWD', 3.08],
              ['IF-ORANGE-PEEL', 0.88],
            ]),
          ],
          flavour: 'citrus',
        ),
        option('S2', [
          ['IF-OAT-DRY', 20],
          ['IF-DATE-DRIED', 11],
          ['IF-SPI-PWD', 3.08],
          ['IF-ORANGE-PEEL', 0.88],
        ]),
      );
      final first = engine.compareWithCatalogue(cocoa, sample);
      final second = engine.compareWithCatalogue(cocoa, sample);
      final third = engine.compareWithCatalogue(citrus, sample);
      expect(first.recommendation.supermarketId, second.recommendation.supermarketId);
      expect(first.quotes.any((quote) => quote.isComplete), isTrue);
      expect(third.quotes.every((quote) => !quote.isComplete), isTrue);
      expect(third.missingEverywhere.single.ingredientId, 'IF-ORANGE-PEEL');

      final unknownWins = recommender.recommend([
        quote(
          id: 's',
          name: 'Shwapno',
          kind: BasketKind.complete,
          available: 2,
          required: 2,
          completeCost: 20000,
          subtotal: 20000,
        ),
        SupermarketQuote(
          supermarket: const Supermarket(
            id: 'm',
            name: 'Meena Bazar',
            area: 'Dhaka',
            currency: 'BDT',
            catalogueId: 'm',
            isSimulated: true,
            dataSource: 'illustrative_catalogue',
          ),
          lines: const [],
          kind: BasketKind.partial,
          availableCount: 2,
          missingCount: 0,
          unknownPriceCount: 1,
          packageCount: 2,
          basketPurchaseCostPoisha: null,
          availableItemsSubtotalPoisha: 1000,
        ),
      ]);
      expect(unknownWins.supermarketId, 's');
    });
  });

  group('E availability and markets', () {
    test('E01-E06 availability coverage across the sample catalogue', () {
      final oats = engine.compareWithCatalogue(
        extract(
          recipeResult(
            formulations: [
              option('S1', [
                ['IF-OAT-DRY', 20],
              ]),
            ],
          ),
          option('S1', [
            ['IF-OAT-DRY', 20],
          ]),
        ),
        sample,
      );
      expect(oats.quotes.every((quote) => quote.availableCount == 1), isTrue);

      final spirulina = engine.compareWithCatalogue(
        extract(
          recipeResult(
            formulations: [
              option('S1', [
                ['IF-SPI-PWD', 3],
              ]),
            ],
          ),
          option('S1', [
            ['IF-SPI-PWD', 3],
          ]),
        ),
        sample,
      );
      expect(
        spirulina.quotes
            .firstWhere((quote) => quote.supermarket.id == 'shop_agora')
            .missingCount,
        1,
      );

      final chlorella = engine.compareWithCatalogue(
        extract(
          recipeResult(
            formulations: [
              option('S1', [
                ['IF-CHL-PWD', 3],
              ]),
            ],
            algae: 'chlorella',
          ),
          option('S1', [
            ['IF-CHL-PWD', 3],
          ]),
        ),
        sample,
      );
      expect(
        chlorella.quotes.where((quote) => quote.availableCount == 1),
        hasLength(1),
      );

      final peel = engine.compareWithCatalogue(
        extract(
          recipeResult(
            formulations: [
              option('S1', [
                ['IF-ORANGE-PEEL', 0.88],
              ]),
            ],
            flavour: 'citrus',
          ),
          option('S1', [
            ['IF-ORANGE-PEEL', 0.88],
          ]),
        ),
        sample,
      );
      expect(peel.missingEverywhere, hasLength(1));
      expect(peel.marketSuggestions, hasLength(3));
    });

    test('E05 unknown availability stays distinct', () {
      final json = jsonDecode(jsonEncode(catalogueJson())) as Map<String, dynamic>;
      (json['products'] as List).first['availability'] = 'unknown';
      final loaded = parseCatalogue(json);
      final comparison = engine.compareWithCatalogue(
        extract(
          recipeResult(
            formulations: [
              option('S1', [
                ['IF-OAT-DRY', 20],
              ]),
            ],
          ),
          option('S1', [
            ['IF-OAT-DRY', 20],
          ]),
        ),
        loaded,
      );
      expect(
        comparison.quotes
            .firstWhere((quote) => quote.supermarket.id == 'shop_shwapno')
            .lines
            .first
            .status,
        AvailabilityStatus.unknown,
      );
    });

    test('E08-E13 market sorting, limits, duplicates and grouping', () {
      const suggestions = MarketSuggestions();
      final missing = [
        const RecipeIngredient(
          ingredientId: 'IF-ORANGE-PEEL',
          displayName: 'Raw orange peel',
          grams: 0.88,
        ),
        const RecipeIngredient(
          ingredientId: 'IF-SPI-PWD',
          displayName: 'Spirulina powder',
          grams: 3,
        ),
      ];
      final markets = [
        ...sample.markets,
        sample.markets.first,
        const AlternativeMarket(
          id: 'extra',
          name: 'Fourth Market',
          category: 'Shop',
          area: 'Dhaka',
          illustrativeDistanceKm: 4.8,
          ingredientIds: ['IF-ORANGE-PEEL'],
          isSimulated: true,
        ),
      ];
      final ranked = suggestions.suggest(
        markets: markets,
        missingIngredients: missing,
      );
      expect(ranked, hasLength(3));
      expect(ranked.map((item) => item.market.id).toSet(), hasLength(3));
      expect(
        ranked.first.market.illustrativeDistanceKm <=
            ranked[1].market.illustrativeDistanceKm,
        isTrue,
      );
      expect(ranked.first.missingIngredients, hasLength(2));
      expect(
        suggestions.suggest(markets: sample.markets.take(2).toList(), missingIngredients: missing),
        hasLength(2),
      );
      expect(
        suggestions.suggest(markets: sample.markets, missingIngredients: const []),
        isEmpty,
      );
    });
  });
}
