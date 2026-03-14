import 'package:flutter/material.dart';
import '../api_client.dart';
import '../models.dart';

class ProductDetailScreen extends StatefulWidget {
  final Product product;
  final int storeId;

  const ProductDetailScreen({
    super.key,
    required this.product,
    required this.storeId,
  });

  @override
  State<ProductDetailScreen> createState() => _ProductDetailScreenState();
}

class _ProductDetailScreenState extends State<ProductDetailScreen> {
  final _api = ApiClient();
  late Future<Availability> _availFuture;
  bool _voting = false;
  String? _voteMessage;

  @override
  void initState() {
    super.initState();
    _loadAvailability();
  }

  void _loadAvailability() {
    _availFuture = _api.fetchAvailability(widget.product.id, widget.storeId);
  }

  Future<void> _vote(int vote) async {
    setState(() => _voting = true);
    final error = await _api.submitVote(
      productId: widget.product.id,
      storeId: widget.storeId,
      vote: vote,
    );
    setState(() {
      _voting = false;
      _voteMessage = error ?? (vote == 1 ? 'Thanks! Marked as Available.' : 'Thanks! Marked as Not Available.');
      _loadAvailability(); // refresh availability after vote
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(widget.product.name)),
      body: FutureBuilder<Availability>(
        future: _availFuture,
        builder: (context, snap) {
          return SingleChildScrollView(
            padding: const EdgeInsets.all(20),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                // Product image
                if (widget.product.imageUrl != null)
                  ClipRRect(
                    borderRadius: BorderRadius.circular(16),
                    child: Image.network(widget.product.imageUrl!,
                        height: 200, fit: BoxFit.cover,
                        errorBuilder: (_, __, ___) =>
                            const SizedBox(height: 0)),
                  ),
                const SizedBox(height: 20),

                // Availability status card
                if (snap.connectionState == ConnectionState.waiting)
                  const Center(child: CircularProgressIndicator())
                else if (snap.hasData)
                  _AvailabilityCard(availability: snap.data!)
                else
                  _ErrorCard(message: '${snap.error}'),

                const SizedBox(height: 28),
                const Divider(),
                const SizedBox(height: 12),

                // Vote question
                const Text(
                  'Is this product available in the store?',
                  style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
                  textAlign: TextAlign.center,
                ),
                const SizedBox(height: 20),

                // Vote buttons
                if (_voting)
                  const Center(child: CircularProgressIndicator())
                else
                  Row(
                    children: [
                      Expanded(
                        child: _VoteButton(
                          label: 'YES',
                          icon: Icons.check_circle_outline,
                          color: Colors.green,
                          onTap: () => _vote(1),
                        ),
                      ),
                      const SizedBox(width: 16),
                      Expanded(
                        child: _VoteButton(
                          label: 'NO',
                          icon: Icons.cancel_outlined,
                          color: Colors.red,
                          onTap: () => _vote(0),
                        ),
                      ),
                    ],
                  ),

                // Feedback message
                if (_voteMessage != null) ...[
                  const SizedBox(height: 16),
                  Container(
                    padding: const EdgeInsets.symmetric(
                        horizontal: 16, vertical: 10),
                    decoration: BoxDecoration(
                      color: _voteMessage!.startsWith('Thanks')
                          ? Colors.green.shade50
                          : Colors.orange.shade50,
                      borderRadius: BorderRadius.circular(8),
                      border: Border.all(
                        color: _voteMessage!.startsWith('Thanks')
                            ? Colors.green.shade200
                            : Colors.orange.shade200,
                      ),
                    ),
                    child: Text(
                      _voteMessage!,
                      textAlign: TextAlign.center,
                      style: TextStyle(
                        color: _voteMessage!.startsWith('Thanks')
                            ? Colors.green.shade800
                            : Colors.orange.shade800,
                      ),
                    ),
                  ),
                ],
              ],
            ),
          );
        },
      ),
    );
  }
}

// ── Sub-widgets ───────────────────────────────────────────────────────────────

class _AvailabilityCard extends StatelessWidget {
  final Availability availability;
  const _AvailabilityCard({required this.availability});

  @override
  Widget build(BuildContext context) {
    final status = availability.ruleStatus;
    final color = status == 'AVAILABLE'
        ? Colors.green
        : status == 'UNAVAILABLE'
            ? Colors.red
            : Colors.orange;
    final icon = status == 'AVAILABLE'
        ? Icons.check_circle
        : status == 'UNAVAILABLE'
            ? Icons.cancel
            : Icons.help_outline;
    final label = status == 'AVAILABLE'
        ? 'Available'
        : status == 'UNAVAILABLE'
            ? 'Not Available'
            : 'Unknown';

    final mlText = availability.mlProbability != null
        ? 'ML confidence: ${(availability.mlProbability! * 100).toStringAsFixed(0)}%'
        : null;

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: color.withOpacity(0.1),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: color.withOpacity(0.4)),
      ),
      child: Column(
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Icon(icon, color: color, size: 28),
              const SizedBox(width: 8),
              Text(label,
                  style: TextStyle(
                      fontSize: 20,
                      fontWeight: FontWeight.bold,
                      color: color)),
            ],
          ),
          const SizedBox(height: 10),
          Text(
            '${availability.yesCount} yes  ·  ${availability.noCount} no  ·  ${availability.totalVotes} total votes',
            style: const TextStyle(fontSize: 13, color: Colors.black54),
          ),
          if (mlText != null) ...[
            const SizedBox(height: 4),
            Text(mlText,
                style: const TextStyle(fontSize: 12, color: Colors.black45)),
          ],
        ],
      ),
    );
  }
}

class _VoteButton extends StatelessWidget {
  final String label;
  final IconData icon;
  final Color color;
  final VoidCallback onTap;

  const _VoteButton({
    required this.label,
    required this.icon,
    required this.color,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return ElevatedButton.icon(
      onPressed: onTap,
      icon: Icon(icon),
      label: Text(label, style: const TextStyle(fontSize: 18)),
      style: ElevatedButton.styleFrom(
        backgroundColor: color,
        foregroundColor: Colors.white,
        padding: const EdgeInsets.symmetric(vertical: 18),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      ),
    );
  }
}

class _ErrorCard extends StatelessWidget {
  final String message;
  const _ErrorCard({required this.message});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.red.shade50,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: Colors.red.shade200),
      ),
      child: Text('Could not load availability.\n$message',
          style: TextStyle(color: Colors.red.shade800)),
    );
  }
}
