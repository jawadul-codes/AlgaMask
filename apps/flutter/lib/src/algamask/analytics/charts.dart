import 'package:flutter/material.dart';
import 'package:fl_chart/fl_chart.dart';

import '../design.dart';
import 'calculations.dart';

const chartColors = [
  AlgaColors.green,
  Color(0xff287c86),
  Color(0xffa76405),
  Color(0xff6c5791),
  Color(0xff586b35),
];

class ValueBars extends StatelessWidget {
  const ValueBars({super.key, required this.values, this.unit = ''});
  final Map<String, dynamic> values;
  final String unit;
  @override
  Widget build(BuildContext context) {
    final entries = values.entries.toList();
    return Column(
      children: [
        for (var i = 0; i < entries.length; i++) ...[
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 10),
            child: Wrap(
              spacing: 12,
              runSpacing: 4,
              crossAxisAlignment: WrapCrossAlignment.center,
              children: [
                Icon(
                  Icons.circle,
                  size: 12,
                  color: chartColors[i % chartColors.length],
                ),
                Text(entries[i].key),
                Text(measured(entries[i].value, unit)),
              ],
            ),
          ),
          if (finiteNumber(entries[i].value) != null)
            Semantics(
              label: '${entries[i].key}: ${measured(entries[i].value, unit)}',
              child: SizedBox(
                height: 42,
                child: RotatedBox(
                  quarterTurns: 1,
                  child: BarChart(
                    BarChartData(
                      minY: 0,
                      maxY:
                          values.values
                              .map(finiteNumber)
                              .whereType<double>()
                              .fold<double>(1, (a, b) => a > b ? a : b) *
                          1.05,
                      titlesData: const FlTitlesData(show: false),
                      borderData: FlBorderData(show: false),
                      gridData: const FlGridData(show: false),
                      barGroups: [
                        BarChartGroupData(
                          x: i,
                          barRods: [
                            BarChartRodData(
                              toY: finiteNumber(entries[i].value)!,
                              color: chartColors[i % chartColors.length],
                              width: 16,
                            ),
                          ],
                        ),
                      ],
                      barTouchData: BarTouchData(enabled: true),
                    ),
                    duration: Duration.zero,
                  ),
                ),
              ),
            ),
        ],
        if (entries.isEmpty) const Text('No measurements available.'),
      ],
    );
  }
}

class ChartSection extends StatelessWidget {
  const ChartSection({super.key, required this.title, required this.child});
  final String title;
  final Widget child;
  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 8),
    child: AlgaCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            title,
            style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold),
          ),
          const SizedBox(height: 12),
          child,
        ],
      ),
    ),
  );
}
