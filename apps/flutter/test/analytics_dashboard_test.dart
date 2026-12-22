import 'dart:async';

import 'package:algamask/src/algamask/api_client.dart';
import 'package:algamask/src/algamask/analytics/analytics_screen.dart';
import 'package:algamask/src/algamask/history_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

Map<String, dynamic> summary({int ready = 1, bool empty = false}) => {
  'total': empty ? 0 : ready,
  'outcomes': empty
      ? <String, int>{}
      : {
          'report_ready': ready,
          'insufficient_data': 0,
          'generation_failed': 0,
          'technical_failure': 0,
          'processing': 0,
          'unknown': 0,
        },
  'algae': empty ? <String, int>{} : {'spirulina': ready},
  'activity': empty
      ? []
      : [
          {'period': '2026-12-22', 'count': ready},
        ],
  'missing_timestamps': 0,
  'grouping': 'daily',
  'timezone': 'UTC',
  'scope': {},
  'generated_at': '2026-12-22T12:00:00Z',
};

class DashboardClient extends ApiClient {
  Map<String, dynamic> data = summary();
  bool fail = false;
  final requests = <Map<String, String?>>[];
  final pending = <Completer<Map<String, dynamic>>>[];
  bool deferred = false;
  @override
  Future<Map<String, dynamic>> analytics({
    String? algae,
    String? status,
    String? since,
    String? until,
  }) async {
    requests.add({
      'algae': algae,
      'status': status,
      'since': since,
      'until': until,
    });
    if (deferred) {
      final c = Completer<Map<String, dynamic>>();
      pending.add(c);
      return c.future;
    }
    if (fail) throw ApiFailure('Offline');
    return data;
  }

  @override
  Future<List<Map<String, dynamic>>> history({
    int offset = 0,
    String? status,
    String? algae,
    String? since,
    String? until,
  }) async => [];
}

Future<void> dashboard(
  WidgetTester tester,
  DashboardClient client,
  double width, {
  bool history = false,
  double scale = 1,
}) async {
  tester.view.physicalSize = Size(width, 1200);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.resetPhysicalSize);
  addTearDown(tester.view.resetDevicePixelRatio);
  addTearDown(client.close);
  await tester.pumpWidget(
    MaterialApp(
      builder: (context, child) => MediaQuery(
        data: MediaQuery.of(context)
            .copyWith(textScaler: TextScaler.linear(scale)),
        child: child!,
      ),
      home: history
          ? HistoryScreen(client: client)
          : Scaffold(
              body: SingleChildScrollView(
                padding: const EdgeInsets.symmetric(horizontal: 28),
                child: AnalyticsScreen(client: client),
              ),
            ),
    ),
  );
  await tester.pumpAndSettle();
  if (history) {
    await tester.tap(find.text('Analytics'));
    await tester.pumpAndSettle();
  }
}

void main() {
  for (final width in [
    320.0,
    360.0,
    375.0,
    390.0,
    412.0,
    600.0,
    768.0,
    1024.0,
    1280.0,
    1440.0,
    1920.0,
  ]) {
    for (final history in [false, true]) {
      testWidgets('dashboard width $width history=$history', (tester) async {
        await dashboard(tester, DashboardClient(), width, history: history);
        expect(tester.takeException(), null);
        expect(find.text('Reports ready: 1'), findsOneWidget);
      });
    }
  }
  for (final count in [0, 1, 10, 1000000000]) {
    testWidgets('Reports ready counts reports: $count', (tester) async {
      final client = DashboardClient()..data = summary(ready: count);
      await dashboard(tester, client, 320, scale: 2);
      expect(tester.takeException(), null);
      expect(find.text('Reports ready: $count'), findsOneWidget);
      expect(find.textContaining('Recipe options:'), findsNothing);
    });
  }
  testWidgets('empty, error, refresh and recovery', (tester) async {
    final client = DashboardClient()..data = summary(empty: true);
    await dashboard(tester, client, 320);
    expect(find.text('No experiments match these filters.'), findsOneWidget);
    client.fail = true;
    await tester.tap(find.text('Refresh analytics'));
    await tester.pumpAndSettle();
    expect(find.textContaining('Analytics unavailable:'), findsOneWidget);
    client.fail = false;
    client.data = summary(ready: 10);
    await tester.tap(find.text('Refresh analytics'));
    await tester.pumpAndSettle();
    expect(find.text('Reports ready: 10'), findsOneWidget);
    expect(tester.takeException(), null);
  });
  testWidgets('stale responses ignored; filters, refresh and reset', (
    tester,
  ) async {
    final client = DashboardClient();
    await dashboard(tester, client, 600);
    await tester.tap(find.byType(DropdownButton<String>).first);
    await tester.pumpAndSettle();
    await tester.tap(find.text('spirulina').last);
    await tester.pumpAndSettle();
    expect(client.requests.last['algae'], 'spirulina');
    client.deferred = true;
    await tester.tap(find.text('Refresh analytics'));
    await tester.pump();
    expect(find.byType(LinearProgressIndicator), findsOneWidget);
    await tester.tap(find.text('Reset'));
    await tester.pump();
    expect(client.requests.last['algae'], null);
    client.pending.last.complete(summary(ready: 10));
    await tester.pumpAndSettle();
    client.pending.first.complete(summary(ready: 1));
    await tester.pumpAndSettle();
    expect(find.text('Reports ready: 10'), findsOneWidget);
  });

  testWidgets(
    'date selection uses UTC date fields and refresh preserves them',
    (tester) async {
      final client = DashboardClient();
      await dashboard(tester, client, 600);
      await tester.tap(find.text('Date range (UTC)'));
      await tester.pumpAndSettle();
      await tester.tap(find.byTooltip('Switch to input'));
      await tester.pumpAndSettle();
      final fields = find.byType(TextField);
      await tester.enterText(fields.at(0), '12/01/2026');
      await tester.enterText(fields.at(1), '12/22/2026');
      await tester.tap(find.text('OK'));
      await tester.pumpAndSettle();
      expect(client.requests.last['since'], '2026-12-01');
      expect(client.requests.last['until'], '2026-12-22');
      await tester.tap(find.text('Refresh analytics'));
      await tester.pumpAndSettle();
      expect(client.requests.last['since'], '2026-12-01');
      await tester.tap(find.text('Reset'));
      await tester.pumpAndSettle();
      expect(client.requests.last['since'], null);
      expect(client.requests.last['until'], null);
    },
  );
  testWidgets('long outcome selection at 320 px', (tester) async {
    final client = DashboardClient();
    await dashboard(tester, client, 320, scale: 2);
    await tester.tap(find.byType(DropdownButton<String>).last);
    await tester.pumpAndSettle();
    await tester.tap(find.text('generation_failed').last);
    await tester.pumpAndSettle();
    expect(client.requests.last['status'], 'generation_failed');
    await tester.tap(find.text('Refresh analytics'));
    await tester.pumpAndSettle();
    expect(client.requests.last['status'], 'generation_failed');
    expect(tester.takeException(), null);
  });
}
