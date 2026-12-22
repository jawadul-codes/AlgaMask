import 'package:flutter/material.dart';

import '../../design.dart';

const conceptPreviewShort =
    'Concept preview · Prices and availability are illustrative. Live supermarket integration is planned.';

const conceptPreviewExpanded =
    'AlgaMask is exploring supermarket partnerships to connect formulation screening with ingredient sourcing. The prices, stock information and market locations shown here are simulated for demonstration. No live inventory is queried and no GPS location is collected.';

class SimulationNotice extends StatelessWidget {
  const SimulationNotice({super.key, this.expanded = true});
  final bool expanded;

  @override
  Widget build(BuildContext context) => Semantics(
    container: true,
    label: conceptPreviewShort,
    child: AlgaNotice(
      text: expanded
          ? '$conceptPreviewShort $conceptPreviewExpanded'
          : conceptPreviewShort,
    ),
  );
}
