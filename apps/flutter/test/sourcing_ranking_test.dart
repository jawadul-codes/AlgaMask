import 'dart:math';

import 'package:algamask/src/algamask/sourcing/sourcing_models.dart';
import 'package:algamask/src/algamask/sourcing/supermarket_recommender.dart';
import 'package:flutter_test/flutter_test.dart';

/// Independent reproduction of the three-supermarket partial ranking defect.
///
/// A sells oats at 900, B sells dates at 100, C sells oats at 100.
/// A and C share an identical fully priced ingredient set, so C must always
/// outrank the more expensive equivalent A. B is incomparable with A and C.
///
/// Ranking policy (total order): complete fully priced baskets first; then
/// higher coverage; then fewer unknown prices; then canonical available
/// ingredient set; then known subtotal only inside an identical fully priced
/// set; then supermarket name; then supermarket ID.
SupermarketQuote shop({
  required String id,
  required String name,
  required List<LineQuote> lines,
  required int subtotal,
  int unknownPriceCount = 0,
  BasketKind kind = BasketKind.partial,
  int? completeCost,
}) {
  final available = lines.where((line) => line.isAvailable).length;
  return SupermarketQuote(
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
    missingCount: lines.length - available,
    unknownPriceCount: unknownPriceCount,
    packageCount: available,
    basketPurchaseCostPoisha: completeCost,
    availableItemsSubtotalPoisha: subtotal,
    recipeUsageCostPoisha: subtotal,
  );
}

LineQuote priced(String id, int cost) => LineQuote(
  ingredient: RecipeIngredient(ingredientId: id, displayName: id, grams: 1),
  status: AvailabilityStatus.available,
  mapping: null,
  purchaseCostPoisha: cost,
);

LineQuote unknownPrice(String id) => LineQuote(
  ingredient: RecipeIngredient(ingredientId: id, displayName: id, grams: 1),
  status: AvailabilityStatus.available,
  mapping: null,
);

LineQuote missing(String id) => LineQuote(
  ingredient: RecipeIngredient(ingredientId: id, displayName: id, grams: 1),
  status: AvailabilityStatus.unavailable,
  mapping: null,
);

String? winnerOf(
  SupermarketRecommender recommender,
  List<SupermarketQuote> quotes,
) {
  return recommender.recommend(quotes).supermarketId;
}

void main() {
  const recommender = SupermarketRecommender();

  late SupermarketQuote a;
  late SupermarketQuote b;
  late SupermarketQuote c;

  setUp(() {
    a = shop(
      id: 'A',
      name: 'Supermarket A',
      subtotal: 900,
      lines: [priced('IF-OAT-DRY', 900), missing('IF-DATE-DRIED')],
    );
    b = shop(
      id: 'B',
      name: 'Supermarket B',
      subtotal: 100,
      lines: [missing('IF-OAT-DRY'), priced('IF-DATE-DRIED', 100)],
    );
    c = shop(
      id: 'C',
      name: 'Supermarket C',
      subtotal: 100,
      lines: [priced('IF-OAT-DRY', 100), missing('IF-DATE-DRIED')],
    );
  });

  test('six permutations of A, B and C recommend the same supermarket', () {
    final orders = <String, List<SupermarketQuote>>{
      'ABC': [a, b, c],
      'ACB': [a, c, b],
      'BAC': [b, a, c],
      'BCA': [b, c, a],
      'CAB': [c, a, b],
      'CBA': [c, b, a],
    };
    final winners = <String, String?>{};
    for (final entry in orders.entries) {
      winners[entry.key] = recommender.recommend(entry.value).supermarketId;
    }

    expect(
      winners.values.toSet(),
      hasLength(1),
      reason: 'order-dependent winners: $winners',
    );
    expect(
      winners.values,
      isNot(contains('A')),
      reason:
          'A is a more expensive oats equivalent of C and must never win: $winners',
    );
    // Dates (`IF-DATE-DRIED`) sorts before oats. B is the only dates shop, so
    // the documented incomparable-group policy selects B in every permutation.
    expect(winners.values, everyElement(equals('B')));
  });

  test(
    'C outranks the more expensive equivalent A regardless of quote order',
    () {
      expect(winnerOf(recommender, [a, c]), 'C');
      expect(winnerOf(recommender, [c, a]), 'C');
    },
  );

  test('input quote list and line order are not mutated by recommendation', () {
    final firstLines = [priced('IF-OAT-DRY', 900), missing('IF-DATE-DRIED')];
    final mutableA = shop(
      id: 'A',
      name: 'Supermarket A',
      subtotal: 900,
      lines: firstLines,
    );
    final input = [mutableA, b, c];
    final originalIds = input.map((quote) => quote.supermarket.id).toList();
    recommender.recommend(input);
    expect(input.map((quote) => quote.supermarket.id).toList(), originalIds);
    expect(identical(input[0].lines, firstLines), isTrue);
    expect(firstLines[0].ingredient.ingredientId, 'IF-OAT-DRY');
    expect(firstLines[1].ingredient.ingredientId, 'IF-DATE-DRIED');
  });

  test('identical available sets ignore line order when ranking', () {
    final cReversed = shop(
      id: 'C',
      name: 'Supermarket C',
      subtotal: 100,
      lines: [missing('IF-DATE-DRIED'), priced('IF-OAT-DRY', 100)],
    );
    expect(winnerOf(recommender, [a, b, cReversed]), 'B');
    expect(winnerOf(recommender, [cReversed, a]), 'C');
  });

  test('identical supermarket names with different IDs break ties by ID', () {
    final first = shop(
      id: 'agora-east',
      name: 'Twin Mart',
      subtotal: 100,
      lines: [priced('IF-OAT-DRY', 100)],
    );
    final second = shop(
      id: 'agora-west',
      name: 'Twin Mart',
      subtotal: 100,
      lines: [priced('IF-OAT-DRY', 100)],
    );
    expect(winnerOf(recommender, [second, first]), 'agora-east');
    expect(winnerOf(recommender, [first, second]), 'agora-east');
  });

  test(
    'four supermarkets with three ingredient sets stay order-independent',
    () {
      final d = shop(
        id: 'D',
        name: 'Supermarket D',
        subtotal: 50,
        lines: [missing('IF-OAT-DRY'), priced('IF-DATE-DRIED', 50)],
      );
      final e = shop(
        id: 'E',
        name: 'Supermarket E',
        subtotal: 200,
        lines: [priced('IF-SPI-PWD', 200), missing('IF-OAT-DRY')],
      );
      final quotes = [a, b, c, d, e];
      final ids = <String?>{};
      void addShuffle(List<int> order) {
        ids.add(winnerOf(recommender, [for (final i in order) quotes[i]]));
      }

      addShuffle([0, 1, 2, 3, 4]);
      addShuffle([4, 3, 2, 1, 0]);
      addShuffle([2, 0, 4, 1, 3]);
      addShuffle([3, 4, 0, 2, 1]);
      addShuffle([1, 4, 3, 0, 2]);
      expect(ids, equals({'D'}));
    },
  );

  test('pairwise winners are transitive across A, B and C', () {
    final shops = [a, b, c];
    for (final x in shops) {
      for (final y in shops) {
        for (final z in shops) {
          final xy = winnerOf(recommender, [x, y]);
          final yz = winnerOf(recommender, [y, z]);
          if (xy == x.supermarket.id && yz == y.supermarket.id) {
            expect(
              winnerOf(recommender, [x, z]),
              x.supermarket.id,
              reason:
                  '${x.supermarket.id} <= ${y.supermarket.id} <= ${z.supermarket.id}',
            );
          }
        }
      }
    }
  });

  test('seeded random permutations keep the same winner', () {
    final rng = Random(20261222);
    final quotes = [a, b, c];
    for (var i = 0; i < 64; i++) {
      final shuffled = [...quotes]..shuffle(rng);
      expect(winnerOf(recommender, shuffled), 'B');
    }
  });

  test('unknown prices are not treated as cheaper or as available', () {
    final cheapUnknown = shop(
      id: 'U',
      name: 'Unknown Mart',
      subtotal: 10,
      unknownPriceCount: 1,
      lines: [priced('IF-OAT-DRY', 10), unknownPrice('IF-DATE-DRIED')],
    );
    final fullyPriced = shop(
      id: 'K',
      name: 'Known Mart',
      subtotal: 500,
      lines: [priced('IF-OAT-DRY', 250), priced('IF-DATE-DRIED', 250)],
    );
    expect(winnerOf(recommender, [cheapUnknown, fullyPriced]), 'K');
    expect(winnerOf(recommender, [fullyPriced, cheapUnknown]), 'K');
  });

  test('missing ingredients are not treated as cheaper baskets', () {
    final missingMore = shop(
      id: 'M',
      name: 'Missing Mart',
      subtotal: 20,
      lines: [
        priced('IF-OAT-DRY', 20),
        missing('IF-DATE-DRIED'),
        missing('IF-SPI-PWD'),
      ],
    );
    final fuller = shop(
      id: 'F',
      name: 'Fuller Mart',
      subtotal: 800,
      lines: [
        priced('IF-OAT-DRY', 400),
        priced('IF-DATE-DRIED', 400),
        missing('IF-SPI-PWD'),
      ],
    );
    expect(winnerOf(recommender, [missingMore, fuller]), 'F');
    expect(winnerOf(recommender, [fuller, missingMore]), 'F');
  });

  test('complete baskets outrank cheaper partial baskets', () {
    final complete = shop(
      id: 'P',
      name: 'Complete Mart',
      kind: BasketKind.complete,
      completeCost: 9000,
      subtotal: 9000,
      lines: [priced('IF-OAT-DRY', 4500), priced('IF-DATE-DRIED', 4500)],
    );
    final partial = shop(
      id: 'Q',
      name: 'Partial Mart',
      subtotal: 50,
      lines: [priced('IF-OAT-DRY', 50), missing('IF-DATE-DRIED')],
    );
    expect(winnerOf(recommender, [partial, complete]), 'P');
    expect(winnerOf(recommender, [complete, partial]), 'P');
  });
}
