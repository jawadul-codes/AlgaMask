# Smart Sourcing

Smart Sourcing is a Flutter concept preview that takes a selected AlgaMask
formulation and shows how a user could compare ingredient availability and
estimated purchasing costs. Recipe ingredients and quantities come from the
screening result. Supermarket prices, stock and market distances are simulated
and labelled as a concept preview.

Live supermarket APIs, maps, GPS, checkout and payments are not part of this
implementation.

## Product objective

After screening, users still need a practical sourcing answer: which example
supermarket can supply the selected recipe, what packages to buy, what the
illustrative basket would cost, and where else to look if an ingredient is
missing. Smart Sourcing extends formulation screening toward that purchasing
decision without changing scientific results.

## User journey

1. Design an experiment and run screening.
2. Review eligible recipe options.
3. Choose **Find ingredients** on a recipe card.
4. Compare three simulated supermarket catalogues for Dhaka, Bangladesh.
5. Inspect package prices, availability and the recommended basket.
6. Select a supermarket and use the shopping list.
7. If an ingredient is missing from every example catalogue, review three
   alternative market previews.
8. Return to the original screening result.

## Application integration

Each eligible candidate card on the screening report and on a reopened history
report includes **Find ingredients**. The action is omitted when:

- the run has no eligible recipe
- generation failed or returned insufficient data
- ingredient identifiers or quantities are missing
- the same ingredient identifier appears more than once
- the formulation is a comparison control

Opening Smart Sourcing does not submit a new experiment, repeat retrieval or
invoke generation. Back navigation returns to the original report. Header
**New experiment** starts a new experiment, and header **History** opens
experiment history.

## Ingredient extraction

Smart Sourcing reads structured formulation data:

- `run_id`
- recipe `id` and display name
- `ingredient_id`
- `grams`
- interpretation `ingredient_names`
- request protein source and exclusions

Quantities are not parsed from rendered text. The original formulation is not
rewritten.

Supported screening forms include spirulina powder, chlorella powder, dry oats,
dried dates, cocoa powder, cinnamon powder, vanilla extract, raw orange peel,
beverage whey isolate, Myprotein AU whey and Myprotein UK pea-fava. Unknown
identifiers stay unmatched.

## Ingredient mapping

Mapping uses exact `IF-*` identifiers. Substring matching is not used.
Spirulina is not replaced with chlorella. Whey is not replaced with plant
protein. Unsweetened cocoa is not replaced with a sweetened chocolate product.
`IF-ORANGE-PEEL` is raw orange peel. Dried peel, citrus oil, extract, juice
and other citrus ingredients are not accepted as substitutes. When a product
declares a form or product family, both must match the reviewed mapping.

If no compatible simulated product exists, the ingredient is marked unmatched
or unavailable and the original recipe identity is preserved.

## Sample catalogue

The illustrative catalogue lives in
`apps/flutter/assets/sourcing/catalogue.json`, separate from scientific
datasets. It contains:

- Shwapno, Meena Bazar and Agora as plain-text example supermarket names
- simulated package sizes and BDT prices
- coverage differences, including spirulina missing from Agora, chlorella
  available only at Meena Bazar, and raw orange peel missing from all three
- three fictional alternative markets with illustrative distances

These names do not indicate a partnership, endorsement or live inventory.

## Calculations

All purchasing arithmetic is deterministic. Catalogue BDT prices are converted
to integer poisha exactly once (1 BDT = 100 poisha). Whole-taka rounding is
not applied before package, usage or basket calculations. Values with more
than two decimal places round half away from zero to the nearest poisha.
Null prices stay unknown. Negative and non-finite prices are rejected.

- Required packages = ceil(required grams / package grams)
- Purchase cost = packages × package price
- Recipe usage cost = (required grams / package grams) × package price
- Remaining quantity = packages × package size − required quantity
- Price per 100 g = (package price / package grams) × 100
- Basket purchase cost = sum of package purchase costs
- Recipe ingredient cost = sum of proportional usage costs

Usage cost and purchase cost are shown separately. A 20 g oats requirement
cannot be bought as 20 g when the example catalogue only offers a 500 g pack.

Unknown prices stay unknown and are not treated as zero. Incomplete baskets
are labelled **Available items subtotal**.

## Recommendation

A supermarket is classified as a complete basket, partial basket or no
compatible products.

- Fully available and fully priced baskets are preferred to incomplete baskets.
- Among fully priced complete baskets, recommend the lowest purchase cost.
- If no complete basket exists, prefer the highest ingredient coverage.
- For equal coverage, prefer greater price completeness. A basket with an
  unknown price is not treated as cheaper merely because the unknown amount
  is omitted from the known subtotal.
- Remaining equal-coverage baskets are grouped by their canonical available
  ingredient set (sorted ingredient IDs). Monetary subtotals are compared
  only inside a group where every available item is fully priced.
- Incomparable groups are ordered by that canonical ingredient-set key, not
  by mixing cost with supermarket name. This keeps ranking transitive and
  independent of quote order. A more expensive equivalent of the same
  available set never outranks a cheaper fully priced match.
- Remaining ties use supermarket name, then supermarket ID.
- When price comparison is uncertain, the label says so and does not claim
  the cheapest price.
- Price differences are calculated only between complete baskets and are
  described as estimated differences using illustrative prices.
- A partial basket is never described as a complete recipe purchase.
- Ranking copies the quote list before sorting and does not mutate caller
  input.

## Availability and missing ingredients

Statuses always include text: Available, Unavailable, Availability unknown,
No compatible product. Colour is not the only indicator.

If an ingredient is missing at the selected supermarket but present at another
example supermarket, the screen names that supermarket and lets the user
inspect it. If it is missing everywhere, Smart Sourcing keeps the original
ingredient and quantity and shows alternative markets. Unavailable ingredients
are not automatically substituted.

## Alternative markets

When at least one recipe ingredient is missing from all three example
catalogues, the screen shows up to three distinct fictional markets sorted by
illustrative distance. Distances are labelled illustrative. Availability is
labelled unverified. The schematic drawing is an illustrative location preview,
not a geographic map. No GPS or browser location permission is requested.

## Shopping list

The shopping list is generated from the selected recipe, selected supermarket
and calculated package requirements. Users can check available items, see
progress, reset the list and switch supermarkets. Unavailable items cannot be
marked as sourced. Shopping-list state is isolated by run, recipe and
supermarket. No backend database is added.

## Accessibility and responsiveness

The screen uses the existing AlgaMask shell, Urbanist typography and green
palette. Layouts were checked at phone, tablet and desktop widths. Currency is
shown with `৳` and a `BDT` fallback. Statuses have readable labels. Controls
are keyboard reachable through standard Flutter buttons and checkboxes.

## Scientific integrity

Smart Sourcing does not change ingredient quantities, nutrition values,
protein source, exclusions, ranking, evidence, LangGraph traces or experiment
history. A catalogue match is a representative simulated product, not an
allergen-free or food-safety approval.

## Demonstration

1. Start the backend and Flutter client as described in the README.
2. Run a screening, for example spirulina, citrus, 7% inclusion, 44 g serving.
3. Open a recipe card and choose **Find ingredients**.
4. Compare the three example supermarkets and the recommended basket.
5. Select a supermarket, review usage cost versus purchase cost, and check
   shopping-list items.
6. For a citrus recipe, inspect raw orange peel as missing from all three
   example catalogues and review the three alternative markets.
7. Return to the screening result, open another recipe, then reopen the run
   from history and confirm **Find ingredients** is still available.

Cocoa-spice recipes can demonstrate complete baskets. Citrus recipes
demonstrate the missing-everywhere path because raw orange peel has no
simulated supermarket product.

## Limitations

- Prices, availability, package sizes and distances are simulated.
- Matches are identifier-based and limited to the local catalogue.
- Retail products are representative examples, not verified equivalents.
- No live supermarket, map, location or checkout service is connected.
- No GPS location is collected. Suggested markets do not guarantee ingredient stock.
- Duplicate recipe ingredient identifiers cannot produce a sourcing recommendation.
- Alternative markets are fictional preview records.

See also [architecture](SMART_SOURCING_ARCHITECTURE.md),
[test results](SMART_SOURCING_TEST_RESULTS.md) and
[business opportunity](SMART_SOURCING_BUSINESS_OPPORTUNITY.md).
