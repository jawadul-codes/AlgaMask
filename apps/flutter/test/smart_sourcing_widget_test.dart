import 'dart:convert';
import 'dart:io';

import 'package:algamask/src/algamask/history_screen.dart';
import 'package:algamask/src/algamask/report_view.dart';
import 'package:algamask/src/algamask/sourcing/sample_sourcing_repository.dart';
import 'package:algamask/src/algamask/sourcing/smart_sourcing_screen.dart';
import 'package:algamask/src/algamask/api_client.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

Map<String, dynamic> catalogueJson() =>
    jsonDecode(File('assets/sourcing/catalogue.json').readAsStringSync())
        as Map<String, dynamic>;

Map<String, dynamic> sourcingResult({
  String status = 'report_ready',
  String flavour = 'cocoa-spice',
  List<Map<String, dynamic>>? formulations,
}) {
  final options =
      formulations ??
      [
        {
          'id': 'S25-1',
          'total_g': 44,
          'ingredients': [
            {'ingredient_id': 'IF-OAT-DRY', 'grams': 20.0},
            {'ingredient_id': 'IF-DATE-DRIED', 'grams': 11.0},
            {'ingredient_id': 'IF-SPI-PWD', 'grams': 3.08},
            {'ingredient_id': 'IF-COCOA-PWD', 'grams': 0.44},
            {'ingredient_id': 'IF-CINN-PWD', 'grams': 0.44},
            {'ingredient_id': 'IF-MP-WHEY-AU', 'grams': 9.04},
          ],
        },
        {
          'id': 'S25-2',
          'total_g': 44,
          'ingredients': [
            {'ingredient_id': 'IF-OAT-DRY', 'grams': 18.0},
            {'ingredient_id': 'IF-DATE-DRIED', 'grams': 13.2},
            {'ingredient_id': 'IF-SPI-PWD', 'grams': 3.08},
            {'ingredient_id': 'IF-ORANGE-PEEL', 'grams': 0.88},
            {'ingredient_id': 'IF-MP-PEAFAVA-UK', 'grams': 8.92},
          ],
        },
      ];
  return {
    'run_id': 'run-widget',
    'status': status,
    'mode': 'rag_development',
    'request': {
      'algae': 'spirulina',
      'flavour': flavour,
      'serving_g': 44,
      'protein_source': 'auto',
      'exclusions': ['peanut'],
    },
    'interpretation': {
      'ingredient_names': {
        'IF-OAT-DRY': 'Dry oats',
        'IF-DATE-DRIED': 'Dried dates',
        'IF-SPI-PWD': 'Spirulina powder',
        'IF-COCOA-PWD': 'Cocoa powder',
        'IF-CINN-PWD': 'Cinnamon powder',
        'IF-ORANGE-PEEL': 'Raw orange peel',
        'IF-MP-WHEY-AU': 'Myprotein unflavoured whey (AU reference)',
        'IF-MP-PEAFAVA-UK': 'Myprotein unflavoured pea-fava (UK reference)',
      },
      'display_names': {'S25-1': 'Recipe option 1', 'S25-2': 'Recipe option 2'},
    },
    'impact': {
      'nutrition': {
        'S25-1': {
          'per_serving': {
            'protein_g': 15.19,
            'energy_kcal': 152.19,
            'sugar_g': 7.44,
          },
        },
        'S25-2': {
          'per_serving': {
            'protein_g': 14.2,
            'energy_kcal': 148.0,
            'sugar_g': 8.1,
          },
        },
      },
    },
    'controls': [],
    'formulations': options,
    'evidence': [
      {'source_title': 'Study', 'chunk_id': 'C1', 'source_id': 'SRC1'},
    ],
    'trace': [
      {'agent': 'Chemistry', 'status': 'ok'},
    ],
    'limitations': ['Experimental'],
  };
}

Future<void> pumpReport(WidgetTester tester, Map<String, dynamic> result) async {
  await tester.pumpWidget(
    MaterialApp(
      home: Scaffold(
        body: SingleChildScrollView(
          child: ReportView(
            result: result,
            reportUri: Uri.parse('http://localhost/report'),
          ),
        ),
      ),
    ),
  );
}

Future<void> pumpSourcing(
  WidgetTester tester, {
  required Map<String, dynamic> result,
  required Map formulation,
  Size size = const Size(1280, 900),
  SampleSourcingRepository? repository,
}) async {
  tester.view.physicalSize = size;
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.resetPhysicalSize);
  addTearDown(tester.view.resetDevicePixelRatio);
  await tester.pumpWidget(
    MaterialApp(
      home: SmartSourcingScreen(
        key: ValueKey('sourcing-${formulation['id']}'),
        result: result,
        formulation: formulation,
        repository:
            repository ?? SampleSourcingRepository(catalogueJson: catalogueJson()),
      ),
    ),
  );
  await tester.pumpAndSettle();
}

void main() {
  setUp(() {
    SharedPreferences.setMockInitialValues({});
  });

  testWidgets('G01 Find ingredients is visible on valid recipe cards', (
    tester,
  ) async {
    await pumpReport(tester, sourcingResult());
    expect(find.text('Find ingredients'), findsNWidgets(2));
  });

  testWidgets('G02 no purchasing button for invalid formulations', (tester) async {
    await pumpReport(
      tester,
      sourcingResult(
        formulations: [
          {'id': 'S25-1', 'total_g': 44, 'ingredients': []},
        ],
      ),
    );
    expect(find.text('Find ingredients'), findsNothing);

    await pumpReport(tester, sourcingResult(status: 'generation_failed'));
    expect(find.text('Find ingredients'), findsNothing);

    await pumpReport(tester, sourcingResult(status: 'insufficient_data'));
    expect(find.text('Find ingredients'), findsNothing);

    await pumpReport(
      tester,
      sourcingResult(
        formulations: [
          {
            'id': 'S25-1',
            'total_g': 44,
            'ingredients': [
              {'ingredient_id': 'IF-OAT-DRY', 'grams': 20.0},
              {'ingredient_id': 'IF-OAT-DRY', 'grams': 10.0},
            ],
          },
        ],
      ),
    );
    expect(find.text('Find ingredients'), findsNothing);
  });

  testWidgets('G03-G10 sourcing screen shows recipe, shops, disclosure and list', (
    tester,
  ) async {
    final result = sourcingResult();
    await pumpSourcing(
      tester,
      result: result,
      formulation: result['formulations'][0] as Map,
    );
    expect(find.text('Smart Sourcing'), findsOneWidget);
    expect(find.textContaining('Concept preview'), findsWidgets);
    expect(find.text('Recipe option 1'), findsWidgets);
    expect(find.text('Shwapno'), findsWidgets);
    expect(find.text('Meena Bazar'), findsWidgets);
    expect(find.text('Agora'), findsWidgets);
    expect(find.textContaining('Best estimated basket'), findsWidgets);
    expect(find.text('Ingredient comparison'), findsOneWidget);
    expect(find.text('Purchasing summary'), findsOneWidget);
    expect(find.textContaining('Shopping progress'), findsWidgets);
    expect(find.textContaining('Dry oats'), findsWidgets);
    expect(find.textContaining('৳'), findsWidgets);
    expect(find.textContaining('BDT'), findsWidgets);
    expect(find.textContaining('No live inventory is queried'), findsWidgets);
    expect(find.textContaining('No GPS location is collected'), findsWidgets);
    expect(
      find.textContaining('Suggested markets do not guarantee ingredient stock'),
      findsOneWidget,
    );
    expect(find.textContaining('not live inventory'), findsWidgets);
  });

  testWidgets('unknown-price fixture explains incomplete price comparison', (
    tester,
  ) async {
    final json = catalogueJson();
    for (final product in json['products'] as List) {
      if (product is Map &&
          product['supermarket_id'] == 'shop_shwapno' &&
          product['ingredient_id'] == 'IF-OAT-DRY') {
        product['package_price_bdt'] = null;
      }
    }
    final result = sourcingResult(
      flavour: 'citrus',
      formulations: [
        {
          'id': 'S25-2',
          'total_g': 44,
          'ingredients': [
            {'ingredient_id': 'IF-OAT-DRY', 'grams': 20.0},
            {'ingredient_id': 'IF-DATE-DRIED', 'grams': 10.0},
            {'ingredient_id': 'IF-ORANGE-PEEL', 'grams': 1.0},
          ],
        },
      ],
    );
    await pumpSourcing(
      tester,
      result: result,
      formulation: result['formulations'][0] as Map,
      repository: SampleSourcingRepository(catalogueJson: json),
    );
    expect(find.textContaining('Best partial match'), findsWidgets);
    expect(find.textContaining('Meena Bazar'), findsWidgets);
    expect(find.textContaining('unknown price'), findsWidgets);
    expect(
      find.textContaining('Unknown prices are not treated as zero'),
      findsWidgets,
    );
    expect(
      find.textContaining('This is not a complete recipe purchase'),
      findsWidgets,
    );
    expect(find.textContaining('BDT 610'), findsWidgets);
  });

  testWidgets('G11 alternative markets appear for citrus missing peel', (
    tester,
  ) async {
    final result = sourcingResult(flavour: 'citrus');
    await pumpSourcing(
      tester,
      result: result,
      formulation: result['formulations'][1] as Map,
    );
    expect(find.text('Nearby market preview'), findsOneWidget);
    expect(find.text('Green Basket Specialty Ingredients'), findsOneWidget);
    expect(find.text('Dhaka Nutrition Counter'), findsOneWidget);
    expect(find.text('Bengal Ingredient Supply'), findsOneWidget);
    expect(find.textContaining('Illustrative distance'), findsWidgets);
    expect(find.text('Availability unverified'), findsWidgets);
    expect(find.text('Illustrative location preview'), findsOneWidget);
  });

  for (final size in [
    const Size(320, 720),
    const Size(360, 740),
    const Size(390, 844),
    const Size(768, 1024),
    const Size(1024, 900),
    const Size(1280, 900),
    const Size(1366, 900),
    const Size(1920, 1080),
  ]) {
    testWidgets('G12-G16 layout at ${size.width}px has no overflow', (
      tester,
    ) async {
      final result = sourcingResult();
      await pumpSourcing(
        tester,
        result: result,
        formulation: result['formulations'][0] as Map,
        size: size,
      );
      expect(tester.takeException(), isNull);
      expect(find.text('Smart Sourcing'), findsOneWidget);
    });
  }

  testWidgets('G17-G21 long names, large currency and text scaling', (
    tester,
  ) async {
    tester.platformDispatcher.textScaleFactorTestValue = 1.4;
    addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
    final result = sourcingResult();
    await pumpSourcing(
      tester,
      result: result,
      formulation: result['formulations'][0] as Map,
      size: const Size(390, 844),
    );
    expect(
      find.textContaining('Myprotein unflavoured whey (AU reference)'),
      findsWidgets,
    );
    expect(find.textContaining('৳'), findsWidgets);
    expect(tester.takeException(), isNull);
  });

  testWidgets('G25-G27 loading, error and empty states', (tester) async {
    final result = sourcingResult();
    tester.view.physicalSize = const Size(800, 900);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    await tester.pumpWidget(
      MaterialApp(
        home: SmartSourcingScreen(
          key: const ValueKey('sourcing-error'),
          result: result,
          formulation: result['formulations'][0] as Map,
          repository: SampleSourcingRepository(rawJson: '{bad'),
        ),
      ),
    );
    expect(find.byType(LinearProgressIndicator), findsOneWidget);
    await tester.pumpAndSettle();
    expect(find.text('Smart Sourcing could not load'), findsOneWidget);

    await pumpSourcing(
      tester,
      result: result,
      formulation: {'id': 'S25-1', 'ingredients': []},
    );
    expect(find.textContaining('does not include ingredient quantities'), findsOneWidget);
  });

  testWidgets('F shopping list interactions and supermarket switching', (
    tester,
  ) async {
    final result = sourcingResult();
    await pumpSourcing(
      tester,
      result: result,
      formulation: result['formulations'][0] as Map,
    );
    expect(find.textContaining('0 of'), findsWidgets);
    await tester.ensureVisible(find.byType(Checkbox).first);
    await tester.tap(find.byType(Checkbox).first);
    await tester.pumpAndSettle();
    expect(find.textContaining('1 of'), findsWidgets);
    await tester.tap(find.byType(Checkbox).first);
    await tester.pumpAndSettle();
    expect(find.textContaining('0 of'), findsWidgets);
    await tester.ensureVisible(find.byType(Checkbox).first);
    await tester.tap(find.byType(Checkbox).first);
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text('Reset list'));
    await tester.tap(find.text('Reset list'));
    await tester.pumpAndSettle();
    expect(find.textContaining('0 of'), findsWidgets);

    await tester.ensureVisible(find.text('View availability').first);
    await tester.tap(find.text('View availability').first);
    await tester.pumpAndSettle();
    expect(find.textContaining('Available items subtotal'), findsWidgets);
    expect(find.textContaining('Unavailable'), findsWidgets);
  });

  testWidgets('F10 switching recipes isolates shopping list state', (tester) async {
    final result = sourcingResult();
    await pumpSourcing(
      tester,
      result: result,
      formulation: result['formulations'][0] as Map,
    );
    await tester.ensureVisible(find.byType(Checkbox).first);
    await tester.tap(find.byType(Checkbox).first);
    await tester.pumpAndSettle();
    expect(find.textContaining('1 of'), findsWidgets);

    await pumpSourcing(
      tester,
      result: result,
      formulation: result['formulations'][1] as Map,
    );
    expect(find.text('Recipe option 2'), findsWidgets);
    expect(find.textContaining('0 of'), findsWidgets);
  });

  testWidgets('G28 return to original result preserves report', (tester) async {
    final result = sourcingResult();
    await pumpReport(tester, result);
    await tester.ensureVisible(find.text('Find ingredients').first);
    await tester.tap(find.text('Find ingredients').first);
    await tester.pumpAndSettle();
    expect(find.text('Smart Sourcing'), findsOneWidget);
    await tester.tap(find.text('Back to screening results'));
    await tester.pumpAndSettle();
    expect(find.text('Recipe option found'), findsOneWidget);
    expect(find.text('Find ingredients'), findsNWidgets(2));
    expect(find.textContaining('15.19 g'), findsOneWidget);
  });

  testWidgets('G29 open Smart Sourcing from experiment history', (tester) async {
    final client = _HistorySourcingClient();
    await tester.pumpWidget(MaterialApp(home: HistoryScreen(client: client)));
    await tester.pumpAndSettle();
    await tester.tap(find.text('spirulina · report ready'));
    await tester.pumpAndSettle();
    expect(find.text('Find ingredients'), findsOneWidget);
    await tester.ensureVisible(find.text('Find ingredients'));
    await tester.tap(find.text('Find ingredients'));
    await tester.pumpAndSettle();
    expect(find.text('Smart Sourcing'), findsOneWidget);
    expect(find.text('Recipe option 1'), findsWidgets);
  });

  testWidgets('G30 header History from Smart Sourcing returns to history list', (
    tester,
  ) async {
    final client = _HistorySourcingClient();
    await tester.pumpWidget(MaterialApp(home: HistoryScreen(client: client)));
    await tester.pumpAndSettle();
    await tester.tap(find.text('spirulina · report ready'));
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text('Find ingredients'));
    await tester.tap(find.text('Find ingredients'));
    await tester.pumpAndSettle();
    expect(find.text('Smart Sourcing'), findsOneWidget);
    await tester.tap(find.byTooltip('Experiment history'));
    await tester.pumpAndSettle();
    expect(find.text('Smart Sourcing'), findsNothing);
    expect(find.text('Reopen a report or inspect a saved attempt.'), findsOneWidget);
    expect(find.text('Find ingredients'), findsNothing);
  });

  testWidgets('G31 header New experiment from Smart Sourcing leaves the report', (
    tester,
  ) async {
    var startedNew = false;
    final result = sourcingResult();
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: SingleChildScrollView(
            child: ReportView(
              result: result,
              reportUri: Uri.parse('http://localhost/report'),
              onNewExperiment: () => startedNew = true,
            ),
          ),
        ),
      ),
    );
    await tester.ensureVisible(find.text('Find ingredients').first);
    await tester.tap(find.text('Find ingredients').first);
    await tester.pumpAndSettle();
    expect(find.text('Smart Sourcing'), findsOneWidget);
    await tester.tap(find.byTooltip('New experiment'));
    await tester.pumpAndSettle();
    expect(find.text('Smart Sourcing'), findsNothing);
    expect(startedNew, isTrue);
  });

  testWidgets(
    'G33 header New experiment from history-opened sourcing starts a new experiment',
    (tester) async {
      var startedNew = false;
      final client = _HistorySourcingClient();
      await tester.pumpWidget(
        MaterialApp(
          home: Builder(
            builder: (context) => Scaffold(
              body: TextButton(
                onPressed: () async {
                  final requestedNew = await Navigator.of(context).push<bool>(
                    MaterialPageRoute<bool>(
                      builder: (_) => HistoryScreen(client: client),
                    ),
                  );
                  if (requestedNew == true) startedNew = true;
                },
                child: const Text('Open history'),
              ),
            ),
          ),
        ),
      );
      await tester.tap(find.text('Open history'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('spirulina · report ready'));
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.text('Find ingredients'));
      await tester.tap(find.text('Find ingredients'));
      await tester.pumpAndSettle();
      expect(find.text('Smart Sourcing'), findsOneWidget);
      await tester.tap(find.byTooltip('New experiment'));
      await tester.pumpAndSettle();
      expect(find.text('Smart Sourcing'), findsNothing);
      expect(find.text('Open history'), findsOneWidget);
      expect(startedNew, isTrue);
    },
  );

  testWidgets('G32 header History from a report opens experiment history', (
    tester,
  ) async {
    var openedHistory = false;
    final result = sourcingResult();
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: SingleChildScrollView(
            child: ReportView(
              result: result,
              reportUri: Uri.parse('http://localhost/report'),
              onOpenHistory: () => openedHistory = true,
            ),
          ),
        ),
      ),
    );
    await tester.ensureVisible(find.text('Find ingredients').first);
    await tester.tap(find.text('Find ingredients').first);
    await tester.pumpAndSettle();
    expect(find.text('Smart Sourcing'), findsOneWidget);
    await tester.tap(find.byTooltip('Experiment history'));
    await tester.pumpAndSettle();
    expect(find.text('Smart Sourcing'), findsNothing);
    expect(openedHistory, isTrue);
  });

  testWidgets('H integrity: sourcing does not change nutrition or submit a run', (
    tester,
  ) async {
    final result = sourcingResult();
    final before = jsonEncode(result);
    await pumpReport(tester, result);
    await tester.ensureVisible(find.text('Find ingredients').first);
    await tester.tap(find.text('Find ingredients').first);
    await tester.pumpAndSettle();
    expect(find.textContaining('Concept preview'), findsWidgets);
    expect(find.textContaining('Live supermarket'), findsWidgets);
    expect(find.textContaining('official supermarket partner'), findsNothing);
    expect(find.textContaining('Order successfully placed'), findsNothing);
    await tester.tap(find.text('Back to screening results'));
    await tester.pumpAndSettle();
    expect(jsonEncode(result), before);
    expect(find.textContaining('15.19 g'), findsOneWidget);
    expect(find.textContaining('peanut'), findsWidgets);
  });
}

class _HistorySourcingClient extends ApiClient {
  @override
  Future<List<Map<String, dynamic>>> history({
    int offset = 0,
    String? status,
    String? algae,
    String? since,
    String? until,
  }) async => [
    {
      'run_id': 'run-widget',
      'created_at': '2026-10-23',
      'status': 'report_ready',
      'state': 'completed',
      'algae': 'spirulina',
      'attempt': 1,
    },
  ];

  @override
  Future<Map<String, dynamic>> loadRun(String id) async => sourcingResult(
    formulations: [
      {
        'id': 'S25-1',
        'total_g': 44,
        'ingredients': [
          {'ingredient_id': 'IF-OAT-DRY', 'grams': 20.0},
          {'ingredient_id': 'IF-SPI-PWD', 'grams': 3.08},
        ],
      },
    ],
  );
}
