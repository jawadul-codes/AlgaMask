import 'sourcing_models.dart';

/// Future retail providers can implement this without rewriting the UI.
abstract class SourcingRepository {
  Future<SourcingCatalogue> loadCatalogue();

  Future<List<Supermarket>> getSupermarkets();

  Future<List<ProductOffer>> getProductOffers(List<String> ingredientIds);

  Future<List<AlternativeMarket>> getAlternativeMarkets(
    List<String> missingIngredientIds,
  );
}
