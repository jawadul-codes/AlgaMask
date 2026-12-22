/// Deterministic purchasing arithmetic. Money is stored in poisha (1 BDT = 100).
library;

const gramsScale = 1000000; // micrograms

int gramsToMicrograms(double grams) {
  if (!grams.isFinite) {
    throw ArgumentError('Ingredient quantity must be finite.');
  }
  return (grams * gramsScale).round();
}

double microgramsToGrams(int micrograms) => micrograms / gramsScale;

int? bdtToPoisha(num? bdt) {
  if (bdt == null) return null;
  if (!bdt.isFinite) return null;
  return (bdt * 100).round();
}

int ceilDiv(int numerator, int denominator) {
  if (denominator <= 0) {
    throw ArgumentError('Package size must be positive.');
  }
  if (numerator <= 0) return 0;
  return (numerator + denominator - 1) ~/ denominator;
}

class PackageQuote {
  const PackageQuote({
    required this.packageCount,
    required this.purchaseCostPoisha,
    required this.usageCostPoisha,
    required this.remainingGrams,
    required this.pricePer100gPoisha,
  });

  final int packageCount;
  final int? purchaseCostPoisha;
  final int? usageCostPoisha;
  final double remainingGrams;
  final int? pricePer100gPoisha;
}

bool unitsCompatible(String recipeUnit, String packageUnit) {
  final recipe = recipeUnit.trim().toLowerCase();
  final pack = packageUnit.trim().toLowerCase();
  const mass = {'g', 'gram', 'grams', 'kg', 'kilogram', 'kilograms'};
  return mass.contains(recipe) && mass.contains(pack);
}

double packageSizeInGrams(double size, String unit) {
  final normalized = unit.trim().toLowerCase();
  if (normalized == 'kg' ||
      normalized == 'kilogram' ||
      normalized == 'kilograms') {
    return size * 1000;
  }
  if (normalized == 'g' || normalized == 'gram' || normalized == 'grams') {
    return size;
  }
  throw ArgumentError('Unsupported package unit: $unit');
}

PackageQuote quotePackage({
  required double requiredGrams,
  required double packageSize,
  required String packageUnit,
  required int? packagePricePoisha,
  String recipeUnit = 'g',
}) {
  if (!requiredGrams.isFinite || requiredGrams < 0) {
    throw ArgumentError('Required quantity must be a finite non-negative value.');
  }
  if (!packageSize.isFinite || packageSize <= 0) {
    throw ArgumentError('Package size must be a positive finite value.');
  }
  if (!unitsCompatible(recipeUnit, packageUnit)) {
    throw ArgumentError('Incompatible measurement units.');
  }
  if (packagePricePoisha != null && packagePricePoisha < 0) {
    throw ArgumentError('Price cannot be negative.');
  }

  final requiredUg = gramsToMicrograms(requiredGrams);
  final packageUg = gramsToMicrograms(packageSizeInGrams(packageSize, packageUnit));
  if (packageUg <= 0) {
    throw ArgumentError('Package size must be positive.');
  }
  final packages = requiredUg == 0 ? 0 : ceilDiv(requiredUg, packageUg);
  final remainingUg = packages * packageUg - requiredUg;
  final remaining = microgramsToGrams(remainingUg < 0 ? 0 : remainingUg);

  int? purchase;
  int? usage;
  int? per100;
  if (packagePricePoisha != null) {
    purchase = packages * packagePricePoisha;
    usage = ((requiredUg * packagePricePoisha) / packageUg).round();
    per100 = ((packagePricePoisha * gramsToMicrograms(100)) / packageUg).round();
    if (purchase < 0 || usage < 0 || per100 < 0) {
      throw StateError('Monetary totals cannot be negative.');
    }
  }

  return PackageQuote(
    packageCount: packages,
    purchaseCostPoisha: purchase,
    usageCostPoisha: usage,
    remainingGrams: remaining,
    pricePer100gPoisha: per100,
  );
}

int? sumKnown(Iterable<int?> values) {
  var total = 0;
  var sawUnknown = false;
  var sawValue = false;
  for (final value in values) {
    if (value == null) {
      sawUnknown = true;
      continue;
    }
    sawValue = true;
    total += value;
  }
  if (!sawValue) return sawUnknown ? null : 0;
  return total;
}

bool isCompleteKnownTotal(Iterable<int?> values) =>
    values.every((value) => value != null);

String formatBdtFromPoisha(int? poisha, {bool fallback = false}) {
  if (poisha == null) return 'Price unknown';
  final negative = poisha < 0;
  final absolute = poisha.abs();
  final taka = absolute ~/ 100;
  final remainder = absolute % 100;
  final grouped = _groupThousands(taka);
  final amount = remainder == 0
      ? grouped
      : '$grouped.${remainder.toString().padLeft(2, '0')}';
  final prefix = fallback ? 'BDT ' : '৳';
  return '${negative ? '-' : ''}$prefix$amount';
}

String _groupThousands(int value) {
  final digits = value.toString();
  final buffer = StringBuffer();
  for (var i = 0; i < digits.length; i++) {
    final remaining = digits.length - i;
    buffer.write(digits[i]);
    if (remaining > 1 && remaining % 3 == 1) buffer.write(',');
  }
  return buffer.toString();
}

String formatGrams(double grams) {
  if (!grams.isFinite) return 'unknown';
  if (grams == grams.roundToDouble() && grams.abs() >= 1) {
    return '${grams.toStringAsFixed(0)} g';
  }
  if (grams.abs() >= 1) return '${grams.toStringAsFixed(2)} g';
  return '${grams.toStringAsFixed(4)} g';
}
