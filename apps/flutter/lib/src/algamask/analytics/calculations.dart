double? finiteNumber(dynamic value) =>
    value is num && value.isFinite ? value.toDouble() : null;
String measured(dynamic value, [String unit = '']) {
  final n = finiteNumber(value);
  return n == null
      ? 'Unavailable'
      : '${n.toStringAsFixed(2)}${unit.isEmpty ? '' : ' $unit'}';
}

double? targetMargin(dynamic actual, dynamic target, {bool minimum = false}) {
  final a = finiteNumber(actual), t = finiteNumber(target);
  return a == null || t == null
      ? null
      : minimum
      ? a - t
      : t - a;
}

Map<String, dynamic> object(dynamic value) =>
    value is Map ? Map<String, dynamic>.from(value) : {};
List<Map<String, dynamic>> records(dynamic value) => value is List
    ? value.whereType<Map>().map((v) => Map<String, dynamic>.from(v)).toList()
    : [];
Map<String, int> counts(Iterable<String> values) {
  final result = <String, int>{};
  for (final value in values) {
    result[value] = (result[value] ?? 0) + 1;
  }
  return result;
}
