import 'package:flutter/material.dart';

import '../api_client.dart';
import 'calculations.dart';
import 'charts.dart';

class AnalyticsScreen extends StatefulWidget {
  const AnalyticsScreen({super.key, required this.client});
  final ApiClient client;
  @override
  State<AnalyticsScreen> createState() => _AnalyticsScreenState();
}

class _AnalyticsScreenState extends State<AnalyticsScreen> {
  String? algae, status, error;
  DateTimeRange? dates;
  Map<String, dynamic>? data;
  bool loading = true;
  int serial = 0;
  @override
  void initState() {
    super.initState();
    refresh();
  }

  Future<void> refresh() async {
    final id = ++serial;
    setState(() {
      loading = true;
      error = null;
    });
    try {
      final d = await widget.client.analytics(
        algae: algae,
        status: status,
        since: dates?.start.toIso8601String().split('T').first,
        until: dates?.end.toIso8601String().split('T').first,
      );
      if (mounted && id == serial) setState(() => data = d);
    } catch (e) {
      if (mounted && id == serial) setState(() => error = '$e');
    } finally {
      if (mounted && id == serial) setState(() => loading = false);
    }
  }

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      LayoutBuilder(
        builder: (context, constraints) => Wrap(
          spacing: 12,
          runSpacing: 8,
          children: [
            for (final field in ['algae', 'status'])
              SizedBox(
                width: constraints.maxWidth < 260 ? constraints.maxWidth : 260,
                child: DropdownButton<String>(
                  isExpanded: true,
                  itemHeight: null,
                  value: field == 'algae' ? algae : status,
                  hint: Text('All $field'),
                  items: [
                    DropdownMenuItem(value: null, child: Text('All $field')),
                    for (final v
                        in field == 'algae'
                            ? ['spirulina', 'chlorella', 'blend']
                            : [
                                'report_ready',
                                'insufficient_data',
                                'generation_failed',
                                'failed',
                                'interrupted',
                                'queued',
                                'running',
                              ])
                      DropdownMenuItem(value: v, child: Text(v)),
                  ],
                  onChanged: (v) {
                    setState(() {
                      if (field == 'algae') {
                        algae = v;
                      } else {
                        status = v;
                      }
                    });
                    refresh();
                  },
                ),
              ),
            TextButton(
              onPressed: () async {
                final d = await showDateRangePicker(
                  context: context,
                  firstDate: DateTime(2000),
                  lastDate: DateTime.now(),
                  initialDateRange: dates,
                );
                if (d != null && mounted) {
                  setState(() => dates = d);
                  refresh();
                }
              },
              child: const Text('Date range (UTC)'),
            ),
            TextButton(
              onPressed: () {
                setState(() {
                  algae = null;
                  status = null;
                  dates = null;
                });
                refresh();
              },
              child: const Text('Reset'),
            ),
            TextButton(
              onPressed: refresh,
              child: const Text('Refresh analytics'),
            ),
          ],
        ),
      ),
      if (loading)
        const LinearProgressIndicator()
      else if (error != null)
        Text('Analytics unavailable: $error')
      else if (data != null) ...[
        Wrap(
          spacing: 8,
          children: [
            for (final e in {
              'Total experiments': data!['total'],
              'Reports ready': object(data!['outcomes'])['report_ready'] ?? 0,
              'Insufficient data':
                  object(data!['outcomes'])['insufficient_data'] ?? 0,
              'Technical failures':
                  object(data!['outcomes'])['technical_failure'] ?? 0,
            }.entries)
              Container(
                margin: const EdgeInsets.only(bottom: 8),
                padding: const EdgeInsets.symmetric(
                  horizontal: 12,
                  vertical: 8,
                ),
                decoration: BoxDecoration(
                  border: Border.all(color: Theme.of(context).dividerColor),
                  borderRadius: BorderRadius.circular(16),
                ),
                child: Text('${e.key}: ${e.value}'),
              ),
          ],
        ),
        Text(
          '${data!['total']} experiments · all accessible local history · UTC',
        ),
        Text('Scope: ${data!['scope']} · Refreshed ${data!['generated_at']}'),
        if (data!['total'] == 0)
          const Text('No experiments match these filters.'),
        ChartSection(
          title: 'Screening outcomes',
          child: ValueBars(values: object(data!['outcomes'])),
        ),
        ChartSection(
          title: 'Algae screened',
          child: ValueBars(values: object(data!['algae'])),
        ),
        ChartSection(
          title: 'Experiment activity (${data!['grouping']}, UTC)',
          child: ValueBars(
            values: {
              for (final p in records(data!['activity']))
                '${p['period']}': p['count'],
            },
          ),
        ),
        Text(
          '${data!['missing_timestamps']} experiments have unavailable dates. Retries count once.',
        ),
      ],
    ],
  );
}
