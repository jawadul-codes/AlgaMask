import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:algamask/src/algamask/analytics/calculations.dart';
import 'package:algamask/src/algamask/analytics/report_analytics.dart';

void main() {
  test('target direction, precision and unavailable values', () {
    expect(targetMargin(12, 10, minimum: true), 2);
    expect(targetMargin(12, 10), -2);
    expect(targetMargin(0, 0), 0);
    expect(targetMargin(null, 10), null);
    expect(finiteNumber(double.nan), null);
    expect(measured(null), 'Unavailable');
    expect(targetMargin(9.999, 10, minimum: true), lessThan(0));
  });
  for (final (durations, expected) in [
    ([null], 'Execution timing unavailable for this experiment.'),
    ([0], '0.00 ms recorded total'),
    ([2, 3], '5.00 ms recorded total'),
    ([2, null], '2.00 ms recorded for 1 of 2 events'),
  ]) {
    testWidgets('timing summary for $durations', (tester) async {
      final events = [
        for (final (index, value) in durations.indexed)
          {'sequence': index + 1, 'duration_ms': value},
      ];
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: SingleChildScrollView(
              child: ReportAnalytics(result: {'timeline': events}),
            ),
          ),
        ),
      );
      expect(find.textContaining(expected), findsOneWidget);
      if (durations.contains(null)) {
        expect(find.textContaining('ms recorded total'), findsNothing);
      }
    });
  }
  for (final width in [
    320.0,
    360.0,
    390.0,
    412.0,
    600.0,
    768.0,
    1024.0,
    1280.0,
    1440.0,
    1920.0,
  ]) {
    testWidgets('empty historical analytics at $width', (tester) async {
      tester.view.physicalSize = Size(width, 1000);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: SingleChildScrollView(child: ReportAnalytics(result: {})),
          ),
        ),
      );
      expect(
        find.text('Execution timing unavailable for this experiment.'),
        findsOneWidget,
      );
      expect(find.textContaining('ms recorded total'), findsNothing);
      expect(tester.takeException(), null);
    });
  }
  for (final width in [320.0, 390.0, 768.0, 1440.0, 1920.0]) {
    testWidgets('recorded RAG report at $width', (tester) async {
      tester.view.physicalSize = Size(width, 1200);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      final report = jsonDecode(
        File('test/fixtures/analytics_report.json').readAsStringSync(),
      ) as Map<String, dynamic>;
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: SingleChildScrollView(child: ReportAnalytics(result: report)),
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(tester.takeException(), null);
      expect(find.textContaining('8 retrieved notes'), findsOneWidget);
      await tester.tap(find.text('Energy'));
      await tester.pump();
      expect(find.text('149.55 kcal'), findsOneWidget);
      await tester.tap(find.text('Sugar'));
      await tester.pump();
      expect(find.text('Unavailable'), findsNWidgets(3));
    });
  }
}
