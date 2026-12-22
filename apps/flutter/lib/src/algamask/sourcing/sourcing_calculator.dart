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

/// Maximum supported package price: 1,000,000,000 BDT, stored as poisha.
const maxPackagePricePoisha = 100000000000;

/// Convert a BDT amount to integer poisha exactly once.
///
/// Policy:
/// - `null` stays unknown.
/// - Negative and non-finite values are rejected by returning `null` here;
///   catalogue parsing rejects them before storage.
/// - Whole taka become `taka * 100`.
/// - Values with more than two decimal places round half away from zero to the
///   nearest poisha.
/// - Conversion uses the decimal digit string so Dart VM and Flutter web agree.
int? bdtToPoisha(num? bdt) {
  if (bdt == null) return null;
  if (!bdt.isFinite || bdt < 0) return null;
  try {
    return parseBdtToPoisha(bdt);
  } on ArgumentError {
    return null;
  }
}

int parseBdtToPoisha(num bdt) {
  if (!bdt.isFinite) {
    throw ArgumentError('Price must be a finite number.');
  }
  if (bdt < 0) {
    throw ArgumentError('Price cannot be negative.');
  }
  if (bdt is int) {
    return _checkedPoisha(bdt * 100);
  }
  return decimalBdtToPoisha(bdt.toString());
}

int decimalBdtToPoisha(String raw) {
  var text = raw.trim();
  if (text.isEmpty) {
    throw ArgumentError('Price is empty.');
  }
  if (text.startsWith('+')) text = text.substring(1);
  if (text.startsWith('-')) {
    throw ArgumentError('Price cannot be negative.');
  }
  if (text.contains('e') || text.contains('E')) {
    final parsed = num.tryParse(text);
    if (parsed == null || !parsed.isFinite || parsed < 0) {
      throw ArgumentError('Price is not a supported decimal value.');
    }
    if (parsed > maxPackagePricePoisha / 100) {
      throw ArgumentError('Price is too large.');
    }
    text = parsed.toStringAsFixed(8);
    text = text.replaceFirst(RegExp(r'0+$'), '').replaceFirst(RegExp(r'\.$'), '');
  }
  final parts = text.split('.');
  if (parts.length > 2 || parts[0].isEmpty && (parts.length == 1 || parts[1].isEmpty)) {
    throw ArgumentError('Price is not a supported decimal value.');
  }
  final wholeText = parts[0].isEmpty ? '0' : parts[0];
  if (!RegExp(r'^\d+$').hasMatch(wholeText)) {
    throw ArgumentError('Price is not a supported decimal value.');
  }
  final whole = int.parse(wholeText);
  var fraction = parts.length == 2 ? parts[1] : '';
  if (fraction.isNotEmpty && !RegExp(r'^\d+$').hasMatch(fraction)) {
    throw ArgumentError('Price is not a supported decimal value.');
  }
  var poishaFraction = 0;
  if (fraction.isNotEmpty) {
    final padded = fraction.padRight(2, '0');
    poishaFraction = int.parse(padded.substring(0, 2));
    if (padded.length > 2) {
      final remainder = padded.substring(2);
      final roundUp = remainder[0].compareTo('5') >= 0;
      if (roundUp) poishaFraction += 1;
    }
  }
  var poisha = whole * 100 + poishaFraction;
  if (poishaFraction >= 100) {
    poisha = (whole + 1) * 100 + (poishaFraction - 100);
  }
  return _checkedPoisha(poisha);
}

int _checkedPoisha(int poisha) {
  if (poisha < 0) {
    throw ArgumentError('Price cannot be negative.');
  }
  if (poisha > maxPackagePricePoisha) {
    throw ArgumentError('Price is too large.');
  }
  return poisha;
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
