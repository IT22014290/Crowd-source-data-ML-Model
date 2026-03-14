class Product {
  final int id;
  final String name;
  final String? category;
  final String? imageUrl;
  final bool isActive;

  const Product({
    required this.id,
    required this.name,
    this.category,
    this.imageUrl,
    required this.isActive,
  });

  factory Product.fromJson(Map<String, dynamic> j) => Product(
        id: j['id'],
        name: j['name'],
        category: j['category'],
        imageUrl: j['image_url'],
        isActive: j['is_active'] ?? true,
      );
}

class Availability {
  final int productId;
  final int storeId;
  final int yesCount;
  final int noCount;
  final int totalVotes;
  final double? voteRatio;
  final String ruleStatus;      // AVAILABLE | UNAVAILABLE | UNKNOWN
  final double? mlProbability;
  final String? mlStatus;

  const Availability({
    required this.productId,
    required this.storeId,
    required this.yesCount,
    required this.noCount,
    required this.totalVotes,
    this.voteRatio,
    required this.ruleStatus,
    this.mlProbability,
    this.mlStatus,
  });

  factory Availability.fromJson(Map<String, dynamic> j) => Availability(
        productId: j['product_id'],
        storeId: j['store_id'],
        yesCount: j['yes_count'],
        noCount: j['no_count'],
        totalVotes: j['total_votes'],
        voteRatio: (j['vote_ratio'] as num?)?.toDouble(),
        ruleStatus: j['rule_status'] ?? 'UNKNOWN',
        mlProbability: (j['ml_probability'] as num?)?.toDouble(),
        mlStatus: j['ml_status'],
      );
}
