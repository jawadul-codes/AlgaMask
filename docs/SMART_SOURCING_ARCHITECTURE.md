# Smart Sourcing architecture

Smart Sourcing is a Flutter-only concept preview. It reads the selected
formulation already held by the report screen and loads a local simulated
catalogue. It does not add backend routes, RAG queries, LLM calls or live
retail services.

## Implemented flow

```mermaid
flowchart TD
  screening[Existing screening results]
  recipe[Selected formulation]
  extract[Ingredient extraction]
  map[Exact ingredient mapping]
  repo[SampleSourcingRepository]
  calc[Purchasing calculator]
  compare[Supermarket comparison]
  recommend[Recommendation engine]
  markets[Alternative market preview]
  list[Interactive shopping list]
  future[Future API integration boundary]

  screening --> recipe
  recipe --> extract
  extract --> map
  map --> repo
  repo --> calc
  calc --> compare
  compare --> recommend
  compare --> list
  compare --> markets
  repo -.-> future
```

## Module boundaries

| Layer | Files | Responsibility |
| --- | --- | --- |
| Presentation | `smart_sourcing_screen.dart`, `widgets/` | Responsive comparison, shopping list, disclosures |
| Extraction | `ingredient_extractor.dart` | Read structured recipe ingredients and display names; reject duplicate IDs |
| Mapping | `ingredient_mapper.dart` | Exact `IF-*` to canonical sourcing ingredient |
| Catalogue | `sample_sourcing_repository.dart`, `assets/sourcing/catalogue.json` | Local simulated supermarkets, products and markets |
| Abstraction | `sourcing_repository.dart` | Replaceable data source for a future authorized API |
| Calculation | `sourcing_calculator.dart` | One-time BDT-to-poisha conversion, package counts, unit prices |
| Recommendation | `supermarket_recommender.dart` | Complete-basket first ranking that does not reward unknown prices; partial baskets use a transitive total order (coverage, price completeness, canonical available set, comparable subtotal, name, ID) |
| Markets | `market_suggestions.dart` | Distinct markets sorted by illustrative distance |

`report_view.dart` only adds the **Find ingredients** action and navigation.

## Repository abstraction

```dart
abstract class SourcingRepository {
  Future<SourcingCatalogue> loadCatalogue();
  Future<List<Supermarket>> getSupermarkets();
  Future<List<ProductOffer>> getProductOffers(List<String> ingredientIds);
  Future<List<AlternativeMarket>> getAlternativeMarkets(
    List<String> missingIngredientIds,
  );
}
```

The current implementation is `SampleSourcingRepository`. A future
`ApiSourcingRepository` could supply authorized retail data without rewriting
the comparison UI.

## Future live API data requirements

These fields are future architecture considerations. They are not implemented
and do not currently exist as live services:

- retailer identifier
- product identifier
- product name
- compatible ingredient form
- package quantity and unit
- current product price and currency
- stock status
- store location
- data timestamp
- product URL
- supplier verification information

## Integrity boundaries

- Scientific datasets, nutrition calculations and screening remain unchanged.
- Simulated retail records stay in `assets/sourcing/`.
- Opening Smart Sourcing adds no backend, RAG, LLM, map or supermarket calls.
- Duplicate recipe ingredient identifiers return no recommendation and leave the original recipe unchanged.
- Products that name an unknown supermarket are rejected when the catalogue is parsed.
