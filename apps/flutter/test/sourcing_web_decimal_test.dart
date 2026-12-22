import 'package:algamask/src/algamask/sourcing/sourcing_calculator.dart';
import 'package:flutter_test/flutter_test.dart';

/// Decimal money conversion must stay identical on Dart VM and Flutter web.
/// This file avoids dart:io so `flutter test --platform chrome` can run it.
void main() {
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

  test('decimal BDT prices convert to exact poisha', () {
    for (final entry in cases) {
      expect(bdtToPoisha(entry[0]), entry[1], reason: '${entry[0]}');
      expect(parseBdtToPoisha(entry[0]), entry[1]);
    }
  });

  test('null, negative and non-finite prices stay unknown or rejected', () {
    expect(bdtToPoisha(null), isNull);
    expect(bdtToPoisha(-1), isNull);
    expect(bdtToPoisha(double.nan), isNull);
    expect(bdtToPoisha(double.infinity), isNull);
    expect(() => parseBdtToPoisha(-0.5), throwsArgumentError);
    expect(() => parseBdtToPoisha(double.infinity), throwsArgumentError);
  });

  test('more than two decimal places round half away from zero', () {
    expect(decimalBdtToPoisha('1.254'), 125);
    expect(decimalBdtToPoisha('1.255'), 126);
    expect(decimalBdtToPoisha('1.256'), 126);
  });

  test('decimal package prices flow through purchase and usage costs', () {
    final onePack = quotePackage(
      requiredGrams: 20,
      packageSize: 500,
      packageUnit: 'g',
      packagePricePoisha: 32075,
    );
    expect(onePack.packageCount, 1);
    expect(onePack.purchaseCostPoisha, 32075);
    expect(onePack.usageCostPoisha, 1283);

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
    expect(formatBdtFromPoisha(64150), '৳641.50');
  });
}
