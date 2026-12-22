import 'dart:convert';

import 'package:flutter/services.dart';

import 'sourcing_calculator.dart';
import 'sourcing_models.dart';
import 'sourcing_repository.dart';

// Public constructor names stay `bundle` and `catalogueJson` for tests.

const sampleCatalogueAsset = 'assets/sourcing/catalogue.json';

const allowedPackageUnits = {'g', 'gram', 'grams', 'kg', 'kilogram', 'kilograms'};

class SampleSourcingRepository implements SourcingRepository {
  SampleSourcingRepository({
    AssetBundle? bundle,
    this.assetPath = sampleCatalogueAsset,
    Map<String, dynamic>? catalogueJson,
    this.rawJson,
  }) : _bundle = bundle, // ignore: prefer_initializing_formals
       _catalogueJson = catalogueJson; // ignore: prefer_initializing_formals

  final AssetBundle? _bundle;
  final String assetPath;
  final Map<String, dynamic>? _catalogueJson;
  final String? rawJson;
  SourcingCatalogue? _cached;
  static SourcingCatalogue? _sharedAssetCatalogue;
  static Future<SourcingCatalogue>? _sharedAssetLoad;

  bool get _usesDefaultAsset =>
      _catalogueJson == null &&
      rawJson == null &&
      _bundle == null &&
      assetPath == sampleCatalogueAsset;

  @override
  Future<SourcingCatalogue> loadCatalogue() async {
    if (_cached != null) return _cached!;
    if (_usesDefaultAsset && _sharedAssetCatalogue != null) {
      _cached = _sharedAssetCatalogue;
      return _cached!;
    }
    try {
      if (_usesDefaultAsset) {
        _sharedAssetLoad ??= _loadParsedCatalogue();
        _cached = await _sharedAssetLoad;
        _sharedAssetCatalogue = _cached;
        return _cached!;
      }
      _cached = await _loadParsedCatalogue();
      return _cached!;
    } on SourcingException {
      _sharedAssetLoad = null;
      rethrow;
    } catch (error) {
      _sharedAssetLoad = null;
      throw SourcingException(
        'The sample supermarket catalogue could not be loaded. $error',
      );
    }
  }

  Future<SourcingCatalogue> _loadParsedCatalogue() async {
    final decoded = await _readJson();
    return parseCatalogue(decoded);
  }

  Future<Map<String, dynamic>> _readJson() async {
    if (_catalogueJson != null) return _catalogueJson;
    final source =
        rawJson ??
        await (_bundle ?? rootBundle).loadString(assetPath);
    final decoded = jsonDecode(source);
    if (decoded is! Map<String, dynamic>) {
      throw SourcingException('Catalogue JSON must be an object.');
    }
    return decoded;
  }

  @override
  Future<List<Supermarket>> getSupermarkets() async =>
      (await loadCatalogue()).supermarkets;

  @override
  Future<List<ProductOffer>> getProductOffers(List<String> ingredientIds) async {
    final ids = ingredientIds.toSet();
    return [
      for (final product in (await loadCatalogue()).products)
        if (ids.contains(product.ingredientId)) product,
    ];
  }

  @override
  Future<List<AlternativeMarket>> getAlternativeMarkets(
    List<String> missingIngredientIds,
  ) async {
    final ids = missingIngredientIds.toSet();
    return [
      for (final market in (await loadCatalogue()).markets)
        if (market.ingredientIds.any(ids.contains)) market,
    ];
  }
}

SourcingCatalogue parseCatalogue(Map<String, dynamic> json) {
  if (json['is_simulated'] != true) {
    throw SourcingException('Sample catalogue must be marked as simulated.');
  }
  final supermarketRows = json['supermarkets'];
  final productRows = json['products'];
  final mappingRows = json['ingredient_mapping'];
  final marketRows = json['markets'];
  if (supermarketRows is! List ||
      productRows is! List ||
      mappingRows is! List ||
      marketRows is! List) {
    throw SourcingException('Catalogue JSON is missing required lists.');
  }

  final supermarkets = <Supermarket>[];
  final supermarketIds = <String>{};
  for (final row in supermarketRows) {
    if (row is! Map) {
      throw SourcingException('Supermarket records must be objects.');
    }
    final id = '${row['id'] ?? ''}';
    if (id.isEmpty || !supermarketIds.add(id)) {
      throw SourcingException('Supermarket identifiers must be unique.');
    }
    supermarkets.add(
      Supermarket(
        id: id,
        name: '${row['name'] ?? id}',
        area: '${row['area'] ?? ''}',
        currency: '${row['currency'] ?? 'BDT'}',
        catalogueId: '${row['catalogue_id'] ?? id}',
        isSimulated: row['is_simulated'] == true,
        dataSource: '${row['data_source'] ?? 'illustrative_catalogue'}',
        accentHex: row['accent']?.toString(),
      ),
    );
  }

  final mappings = <IngredientMapping>[];
  final mappingIds = <String>{};
  for (final row in mappingRows) {
    if (row is! Map) {
      throw SourcingException('Ingredient mappings must be objects.');
    }
    final id = '${row['ingredient_id'] ?? ''}';
    if (id.isEmpty || !mappingIds.add(id)) {
      throw SourcingException('Ingredient mapping identifiers must be unique.');
    }
    mappings.add(
      IngredientMapping(
        ingredientId: id,
        canonicalName: '${row['canonical_name'] ?? id}',
        productFamily: '${row['compatible_product_family'] ?? id}',
        form: '${row['form'] ?? 'unknown'}',
      ),
    );
  }

  final products = <ProductOffer>[];
  final productIds = <String>{};
  for (final row in productRows) {
    if (row is! Map) {
      throw SourcingException('Product records must be objects.');
    }
    products.add(_parseProduct(row, supermarketIds, productIds));
  }

  final markets = <AlternativeMarket>[];
  for (final row in marketRows) {
    if (row is! Map) {
      throw SourcingException('Market records must be objects.');
    }
    final distance = row['illustrative_distance_km'];
    if (distance is! num || !distance.isFinite || distance < 0) {
      throw SourcingException('Market distances must be finite and non-negative.');
    }
    markets.add(
      AlternativeMarket(
        id: '${row['id'] ?? ''}',
        name: '${row['name'] ?? 'Alternative market'}',
        category: '${row['category'] ?? 'Market'}',
        area: '${row['area'] ?? ''}',
        illustrativeDistanceKm: distance.toDouble(),
        ingredientIds: [
          for (final id in row['ingredient_ids'] as List? ?? const []) '$id',
        ],
        isSimulated: row['is_simulated'] == true,
      ),
    );
  }

  return SourcingCatalogue(
    supermarkets: List.unmodifiable(supermarkets),
    products: List.unmodifiable(products),
    mappings: List.unmodifiable(mappings),
    markets: List.unmodifiable(markets),
    exampleShoppingArea:
        '${json['example_shopping_area'] ?? 'Dhaka, Bangladesh'}',
    isSimulated: true,
    dataSource: '${json['data_source'] ?? 'illustrative_catalogue'}',
  );
}

ProductOffer _parseProduct(
  Map row,
  Set<String> supermarketIds,
  Set<String> productIds,
) {
  final productId = '${row['product_id'] ?? ''}';
  if (productId.isEmpty || !productIds.add(productId)) {
    throw SourcingException('Product identifiers must be unique.');
  }
  final supermarketId = '${row['supermarket_id'] ?? ''}';
  if (!supermarketIds.contains(supermarketId)) {
    throw SourcingException('Product $productId has an unknown supermarket.');
  }
  final size = row['package_size'];
  if (size is! num || !size.isFinite || size <= 0) {
    throw SourcingException('Product $productId has an invalid package size.');
  }
  final unit = '${row['package_unit'] ?? ''}'.trim().toLowerCase();
  if (!allowedPackageUnits.contains(unit)) {
    throw SourcingException('Product $productId has an invalid measurement unit.');
  }
  final rawPrice = row['package_price_bdt'];
  int? pricePoisha;
  if (rawPrice == null) {
    pricePoisha = null;
  } else if (rawPrice is! num) {
    throw SourcingException('Product $productId has an invalid price.');
  } else {
    try {
      pricePoisha = parseBdtToPoisha(rawPrice);
    } on ArgumentError {
      throw SourcingException('Product $productId has an invalid price.');
    }
  }
  return ProductOffer(
    productId: productId,
    supermarketId: supermarketId,
    ingredientId: '${row['ingredient_id'] ?? ''}',
    productName: '${row['product_name'] ?? productId}',
    packageSize: size.toDouble(),
    packageUnit: unit,
    packagePricePoisha: pricePoisha,
    availability: parseAvailability(row['availability']),
    isSimulated: row['is_simulated'] == true,
    form: row['form']?.toString(),
    productFamily: row['compatible_product_family']?.toString() ??
        row['product_family']?.toString(),
  );
}

AvailabilityStatus parseAvailability(dynamic value) {
  switch ('$value') {
    case 'available':
      return AvailabilityStatus.available;
    case 'unavailable':
      return AvailabilityStatus.unavailable;
    case 'unknown':
      return AvailabilityStatus.unknown;
    default:
      return AvailabilityStatus.unknown;
  }
}

int? offerPricePoisha(ProductOffer offer) => offer.packagePricePoisha;
