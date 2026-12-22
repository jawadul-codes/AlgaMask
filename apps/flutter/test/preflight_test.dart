import 'dart:async';

import 'package:algamask/src/algamask/api_client.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

http.Response ready() => http.Response(
  '{"can_run":true,"messages":[],"margins":{},"notes":[]}',
  200,
);

void main() {
  for (final status in [502, 503, 504]) {
    test('recover from gateway $status once with the same brief', () async {
      final requests = <String>[];
      final client = ApiClient(
        client: MockClient((request) async {
          requests.add(request.body);
          if (requests.length == 1)
            return http.Response('<html>starting</html>', status);
          return ready();
        }),
      );
      addTearDown(client.close);
      expect((await client.preflight({'serving_g': 44}))['can_run'], true);
      expect(requests.length, 2);
      expect(requests.first, requests.last);
    });
  }

  test('persistent gateway outage stops after two attempts', () async {
    var calls = 0;
    final client = ApiClient(
      client: MockClient((_) async {
        calls++;
        return http.Response('', 502);
      }),
    );
    addTearDown(client.close);
    await expectLater(client.preflight({}), throwsA(isA<ApiFailure>()));
    expect(calls, 2);
  });
  for (final delay in [20, 65]) {
    testWidgets('preflight recovers from a ${delay}s first response', (
      tester,
    ) async {
      var calls = 0;
      final client = ApiClient(
        client: MockClient((request) async {
          await Future<void>.delayed(
            Duration(seconds: ++calls == 1 ? delay : 1),
          );
          return ready();
        }),
      );
      addTearDown(client.close);
      String? result;
      client
          .preflight({})
          .then(
            (_) => result = 'ready',
            onError: (Object e) => result = 'failed',
          );
      await tester.pump();
      var seconds = 0;
      while (result == null && seconds < 125) {
        await tester.pump(const Duration(seconds: 1));
        seconds++;
      }
      await tester.pump(const Duration(seconds: 70));
      expect(result, 'ready');
      expect(seconds, delay == 20 ? 20 : 61);
      expect(calls, delay == 20 ? 1 : 2);
    });
  }

  testWidgets('two timeouts stop and allow a fresh manual check', (
    tester,
  ) async {
    var calls = 0;
    final client = ApiClient(
      client: MockClient((request) async {
        if (++calls <= 2) return Completer<http.Response>().future;
        return ready();
      }),
    );
    addTearDown(client.close);
    final failed = expectLater(
      client.preflight({}),
      throwsA(isA<ApiFailure>()),
    );
    await tester.pump();
    await tester.pump(const Duration(seconds: 60));
    expect(calls, 2);
    await tester.pump(const Duration(seconds: 60));
    expect(calls, 2);
    await failed;
    expect((await client.preflight({}))['can_run'], true);
    expect(calls, 3);
  });

  test(
    'server errors are neither retried nor cached and edits miss cache',
    () async {
      var calls = 0;
      final client = ApiClient(
        client: MockClient((request) async {
          if (++calls == 1) return http.Response('{"detail":"offline"}', 503);
          return ready();
        }),
      );
      addTearDown(client.close);
      await expectLater(
        client.preflight({'serving_g': 44}),
        throwsA(isA<ApiFailure>()),
      );
      expect(calls, 1);
      await client.preflight({'serving_g': 44});
      await client.preflight({'serving_g': 45});
      expect(calls, 3);
    },
  );

  test('three identical checks reuse a response', () async {
    var calls = 0;
    final client = ApiClient(
      client: MockClient((request) async {
        calls++;
        return ready();
      }),
    );
    addTearDown(client.close);
    for (var i = 0; i < 3; i++) {
      await client.preflight({'serving_g': 44});
    }
    expect(calls, 1);
  });
}
