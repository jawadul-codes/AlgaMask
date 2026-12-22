import 'package:flutter/material.dart';

import '../../design.dart';
import '../sourcing_models.dart';

class MarketPreview extends StatelessWidget {
  const MarketPreview({
    super.key,
    required this.suggestions,
    required this.missingIngredients,
  });

  final List<MarketSuggestion> suggestions;
  final List<RecipeIngredient> missingIngredients;

  @override
  Widget build(BuildContext context) {
    if (missingIngredients.isEmpty) return const SizedBox.shrink();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text('Nearby market preview', style: algaType(22, weight: 700)),
        const SizedBox(height: 6),
        Text(
          'Example alternative markets based on the example location Dhaka, Bangladesh. Illustrative distances only. Availability unverified.',
          style: algaType(14, color: AlgaColors.muted, height: 1.4),
        ),
        const SizedBox(height: 8),
        Text(
          missingIngredients.length == 1
              ? '${missingIngredients.first.displayName} is unavailable in the three example supermarket catalogues. Explore alternative markets where you could check availability.'
              : 'Some ingredients are unavailable in the three example supermarket catalogues: ${missingIngredients.map((item) => item.displayName).join(', ')}.',
          style: algaType(14, height: 1.4),
        ),
        const SizedBox(height: 16),
        if (suggestions.isEmpty)
          const AlgaNotice(
            text: 'No alternative market preview records are available for these missing ingredients.',
          )
        else ...[
          const _SchematicMap(),
          const SizedBox(height: 16),
          LayoutBuilder(
            builder: (context, constraints) {
              final wide = constraints.maxWidth >= 900;
              return Wrap(
                spacing: 12,
                runSpacing: 12,
                children: [
                  for (var i = 0; i < suggestions.length; i++)
                    SizedBox(
                      width: wide
                          ? (constraints.maxWidth - 24) / 3
                          : constraints.maxWidth,
                      child: _MarketCard(index: i + 1, suggestion: suggestions[i]),
                    ),
                ],
              );
            },
          ),
        ],
      ],
    );
  }
}

class _MarketCard extends StatelessWidget {
  const _MarketCard({required this.index, required this.suggestion});
  final int index;
  final MarketSuggestion suggestion;

  @override
  Widget build(BuildContext context) {
    final market = suggestion.market;
    return AlgaCard(
      padding: const EdgeInsets.all(18),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('Alternative market $index', style: algaType(13, color: AlgaColors.muted)),
          const SizedBox(height: 4),
          Text(market.name, style: algaType(18, weight: 700)),
          Text(market.category, style: algaType(14)),
          const SizedBox(height: 8),
          Text('Example area: ${market.area}', style: algaType(13, color: AlgaColors.muted)),
          Text(
            'Illustrative distance: ${market.illustrativeDistanceKm.toStringAsFixed(1)} km',
            style: algaType(14, weight: 600),
          ),
          const SizedBox(height: 8),
          Text(
            'Check for: ${suggestion.missingIngredients.map((item) => item.displayName).join(', ')}',
            style: algaType(14),
          ),
          const SizedBox(height: 6),
          Text(
            'Availability unverified',
            style: algaType(13, weight: 700, color: AlgaColors.amber),
          ),
        ],
      ),
    );
  }
}

class _SchematicMap extends StatelessWidget {
  const _SchematicMap();

  @override
  Widget build(BuildContext context) => Semantics(
    label: 'Illustrative location preview. This is not a geographic map.',
    child: AlgaCard(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            'Illustrative location preview',
            style: algaType(14, weight: 700),
          ),
          const SizedBox(height: 8),
          SizedBox(
            height: 140,
            child: CustomPaint(painter: _SchematicPainter()),
          ),
          Text(
            'Schematic markers for the example shopping area. Not a live map and not GPS verified.',
            style: algaType(12, color: AlgaColors.muted),
          ),
        ],
      ),
    ),
  );
}

class _SchematicPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final street = Paint()
      ..color = AlgaColors.line
      ..strokeWidth = 6
      ..style = PaintingStyle.stroke;
    canvas.drawLine(Offset(16, size.height * 0.7), Offset(size.width - 16, size.height * 0.35), street);
    canvas.drawLine(Offset(size.width * 0.2, 16), Offset(size.width * 0.55, size.height - 16), street);
    void marker(Offset offset, Color color, String label) {
      canvas.drawCircle(offset, 12, Paint()..color = color);
      final text = TextPainter(
        text: TextSpan(
          text: label,
          style: const TextStyle(color: Colors.white, fontSize: 11, fontWeight: FontWeight.w700),
        ),
        textDirection: TextDirection.ltr,
      )..layout();
      text.paint(canvas, offset - Offset(text.width / 2, text.height / 2));
    }

    marker(Offset(size.width * 0.18, size.height * 0.62), AlgaColors.ink, 'S');
    marker(Offset(size.width * 0.42, size.height * 0.38), AlgaColors.green, '1');
    marker(Offset(size.width * 0.64, size.height * 0.52), AlgaColors.green, '2');
    marker(Offset(size.width * 0.82, size.height * 0.28), AlgaColors.green, '3');
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}
