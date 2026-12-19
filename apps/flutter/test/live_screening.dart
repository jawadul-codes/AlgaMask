import 'package:algamask/src/algamask/api_client.dart';
import 'package:algamask/src/algamask/submission_keys.dart';
import 'package:flutter_test/flutter_test.dart';

class SessionKeys extends SubmissionKeys {
  final key = 'integration-${DateTime.now().microsecondsSinceEpoch}';
  @override
  Future<String> keyFor(String host, String body) async => key;
  @override
  Future<void> complete(String host, String body) async {}
}

void main() {
  test(
    'local preflight, screening, replay and history preserve agent events',
    () async {
      final api = ApiClient(keys: SessionKeys());
      addTearDown(api.close);
      final input = {'algae': 'spirulina'};
      expect((await api.preflight(input))['can_run'], true);
      final result = await api.run(input);
      expect(result['status'], 'report_ready');
      expect(result['timeline'], hasLength(6));
      expect((await api.run(input))['run_id'], result['run_id']);
      final saved = await api.loadRun(result['run_id']);
      expect(saved['timeline'], result['timeline']);
      expect(saved['formulations'], result['formulations']);
    },
    timeout: const Timeout(Duration(minutes: 3)),
  );
}
