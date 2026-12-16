import 'package:flutter/material.dart';

import '../services/metrics_service.dart';
import '../design_system/myagent_tokens.dart';

class MetricsPanel extends StatefulWidget {
  const MetricsPanel({super.key});

  @override
  State<MetricsPanel> createState() => _MetricsPanelState();
}

class _MetricsPanelState extends State<MetricsPanel> {
  Map<String, dynamic>? metrics;
  bool loading = true;

  @override
  void initState() {
    super.initState();
    loadMetrics();
  }

  Future<void> loadMetrics() async {
    setState(() {
      loading = true;
    });

    final result = await MetricsService.getRequestMetrics();

    if (!mounted) return;

    setState(() {
      metrics = result;
      loading = false;
    });
  }

  String value(String key) => metrics?[key]?.toString() ?? '—';

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(24),
      color: MyAgentTokens.background,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Expanded(
                child: Text(
                  'Request Metrics',
                  style: TextStyle(
                    fontSize: 24,
                    fontWeight: FontWeight.w700,
                  ),
                ),
              ),
              IconButton(
                onPressed: loading ? null : loadMetrics,
                icon: const Icon(Icons.refresh_rounded),
                tooltip: 'Refresh metrics',
              ),
            ],
          ),
          const SizedBox(height: 8),
          const Text(
            'Read-only observability for the shared backend request lifecycle.',
            style: TextStyle(color: Colors.white54),
          ),
          const SizedBox(height: 24),
          if (loading)
            const Center(child: CircularProgressIndicator())
          else if (metrics == null)
            const Text(
              'Metrics unavailable',
              style: TextStyle(color: Colors.white54),
            )
          else
            Wrap(
              spacing: 12,
              runSpacing: 12,
              children: [
                _MetricCard('Total', value('total_requests')),
                _MetricCard('Completed', value('completed_requests')),
                _MetricCard('Failed', value('failed_requests')),
                _MetricCard('Cancelled', value('cancelled_requests')),
                _MetricCard('Queued', value('queued_requests')),
                _MetricCard('Running', value('running_requests')),
                _MetricCard(
                  'Average duration',
                  '${value('average_duration_seconds')} s',
                ),
              ],
            ),
        ],
      ),
    );
  }
}

class _MetricCard extends StatelessWidget {
  final String label;
  final String value;

  const _MetricCard(this.label, this.value);

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: 180,
      child: Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                label,
                style: const TextStyle(color: Colors.white54, fontSize: 12),
              ),
              const SizedBox(height: 8),
              Text(
                value,
                style: const TextStyle(
                  fontSize: 20,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
