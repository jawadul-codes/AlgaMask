# Algae foods research for AlgaMask

## Where to resume research

As of 18 December 2026, the development RAG has **38 peer-reviewed papers, 46 registered sources in total and 60 evidence passages**. Actual taste, texture and finished nutrition still need experimental verification.

Candidate rc.12 and index dev.11 add a [filled pasta study](https://doi.org/10.1016/j.foodqual.2020.103933).
The second highlight attributes preference for lemon and basil to masking in a spirulina-soy filling.
This indirect observation awaits human review. It cannot isolate citrus or establish a protein-bar dose.
See the [paired retrieval evaluation](HYBRID_RETRIEVAL.md).

**Prioritize experimental records.** Researchers should be able to save each attempt, compare estimated and measured outcomes, and mark successful trials while retaining failed attempts and recipe changes.

For the next literature search, focus on **chlorella in bars, spirulina–chlorella blends, and processing effects** on finished weight, moisture, texture and nutrition. Check the [source register](../data/reviewed/sources.csv) before reading papers, skip existing studies and follow promising new papers through their reference lists. Record which ingredient the algae replaced, the percentage basis and the finished yield when reported.

## Development RAG update · rc.11 and dev.10

The [candidate](../data/candidates/0.1.0-rc.11/REVIEW.md) adds eight papers and two new comparisons from the [Fanari dataset](https://doi.org/10.34810/data1050). These are indirect comparisons pending human review. Screening limits, composition values and trial records are unchanged.

### How to interpret the new evidence

| Research question | Comparison and scope |
|---|---|
| Does the protein source affect hardening? | [Dietrich et al. (2025), Table 1 and Figure 1](https://doi.org/10.1111/1750-3841.17663) used three replicate batches. After 42 days at 37 °C, hardness in the no-added-oil arms rose 7.2-fold for pea, 5.4-fold for whey and 4.4-fold for rice. Whey started harder. A larger fold change alone cannot rank the final force. Reference 5 led to [Banach et al. (2016)](https://doi.org/10.1111/1750-3841.13198), who found slower hardening with extruded milk protein concentrate than with toasted or untreated concentrate. The project uses different protein ingredients. |
| Can an algal ingredient be treated like a small addition of powder? | [Małecki et al. (2020), Tables 1 and 2b](https://doi.org/10.3390/foods9101467) used 38.18% protein ingredient in uncoated bars. After three weeks, measured hardness was 13.62 N with pea isolate, 34.53 N with whey concentrate and 288.50 N with whole algal protein. The species was unspecified. Keep this comparison outside species-specific results. |
| What do we know about storage in algae bars? | [Pourghasemian et al. (2026), abstract](https://doi.org/10.1007/s11694-026-04355-1) followed cold-processed bars for 28 days at 25 °C in PET containers protected from light. Fortified bars hardened more slowly. The intervention included phycocyanin and humidity was uncontrolled. This and the group's 2025 optimization paper do not independently establish the effect of whole spirulina in AlgaMask. |
| Did tasters prefer a different snack texture? | [Letras et al. (2022), methods and Figure 11](https://doi.org/10.1016/j.algal.2022.102863) tested a control and separate 5% chlorella and spirulina recipes replacing corn and rice flour. Among 33 untrained assessors, texture liking averaged 3.6, 4.1 and 4.5 out of seven, respectively. Taste averaged 5.1, 4.8 and 5.1. The supplier codes belong to the study materials. They do not identify a project purchase. |
| Can a carrier change sensory acceptance? | [Djihad et al. (2024), abstract](https://doi.org/10.1016/j.algal.2024.103727) report the highest sensory scores for pear snacks with chlorella in a pea-protein and carrageenan carrier. The 6% pertains to encapsulation. [Abd El Maged et al. (2025), Figure 3](https://doi.org/10.1007/s11130-025-01437-1) compared equal 400 mg spirulina extract amounts in free and quinoa-carried forms in set yoghurt with 18 assessors. No carrier-only arm isolated the mechanism. Their reference 21 led to [Nourmohammadi et al. (2020)](https://doi.org/10.1002/jsfa.10576), who reported improved acceptance of encapsulated spirulina in stirred yoghurt. Neither result quantifies masking by cocoa, vanilla or citrus in bars. |

[Akshay et al. (2025), abstract, methods and Figure 5](https://epubs.icar.org.in/index.php/IJF/article/download/166590/62864) also cite Nourmohammadi in reference 11. The conflicting 0.5% and 0.3% free-powder levels and different capsule composition prevent a matched-dose interpretation. This paper remains outside the index.

### New comparisons from existing measurements

In the original [CORA v3.1 sensory file](https://doi.org/10.34810/data1050), group by sample and average the indicated column. The control has 100 ratings and each enriched sample has 50. All entries used here are populated. The 0–10 numbers describe intensity. Repeated ratings cannot be counted as distinct people.

| Attribute and sample codes | Control | 2.5% | 5% |
|---|---:|---:|---:|
| Dry grass, White chlorella · Dry_grass_t, C/WC25/WC50 | 0.845 | 2.23 | 2.57 |
| Dry grass, Honey chlorella · Dry_grass_t, C/HC25/HC50 | 0.845 | 2.77 | 3.18 |
| Dry grass, Smooth chlorella · Dry_grass_t, C/SC25/SC50 | 0.845 | 2.67 | 2.63 |
| Sweetness, spirulina · Sweet_t, C/SP25/SP50 | 5.555 | 5.04 | 4.85 |

The syrup amount was held constant. A change in perceived sweetness cannot establish a change in sugar content. Keep these means alongside the moisture and force results below.

### Report selection and next search

The [report selector](../services/algamask/agents/retrieve.py) gives each species a sensory comparison and reserves a masking limitation. It selects protein, processing, texture and flavour studies according to recipe context. When considering new passages, record [treatment design, topic and confirmed input levels](../services/algamask/evidence_scope.py). For a blend, the individual comparison uses half the total inclusion. A numerical match still leaves differences in matrix and processing.

Use the optional `topic` filter on `POST /rag/search` for `bar_sensory`, `bar_texture`, `protein`, `processing`, `storage`, `flavour` or `masking_limit`. Recognized requests for missing project measurements return `insufficient_evidence` with an explanation in `missing_evidence` and background papers in `related_hits`. Wording recognition is heuristic. A literature match cannot certify a project measurement. The [38 reference questions](../data/reviewed/retrieval_evaluations.csv) and [safety fixtures](../tests/fixtures/rag_safety_cases.json) are engineering checks.

The highest priority remains a matched 50:50 blend bar with both single-species controls at the same total dose. Seek weighed inputs and cooled yield, measured wet-basis nutrition, sensory intensity and liking, and force measurements over time with explicit test conditions. The new snack study contains separate arms. The sole joint treatment indexed so far remains the wheat bread study below.

## Development RAG update · rc.10 and dev.9

The [candidate](../data/candidates/0.1.0-rc.10/REVIEW.md) adds ten journal papers, one conference abstract and a new calculation from the existing Fanari dataset. The [12 new passages](../data/reviewed/evidence_chunks.csv) are indirect comparisons awaiting scientific review. The ingredient calculator, dose limits and trial records are unchanged.

**Use the blend search for joint treatments.** The API and command line accept `species=blend`. Two linked materials alone may describe parallel recipes. The current filter checks the explicit joint treatment list and both species links. The one qualifying joint treatment is [Sukhikh’s wheat bread](https://doi.org/10.3390/app122412563). No verified comparison establishes a blend advantage in an oat–date bar.

| Search and citation trail | What entered the index and why |
|---|---|
| Chlorella bars | [Vala et al., P014](https://actaportuguesadenutricao.pt/wp-content/uploads/2021/11/ACTA-26.pdf#page=126) is labelled as a conference abstract. The 5% [Fanari comparison](https://doi.org/10.34810/data1050) uses the two groups whose hardness agrees with the paper. The conflicting 2.5% values remain outside the index. |
| Processing in bars | [Milkova-Tomova et al., Table 1 and Figure 2](https://doi.org/10.5272/jimab.2025314.6576) tested 3% of each species separately in prune bars. The drying-time range is usable despite conflicting shrinkage units. [Pourghasemian et al., 2025](https://doi.org/10.1016/j.afres.2025.101259) report 5.29% lower hardness for an optimized brown rice bar with spirulina and phycocyanin together. Keep this abstract-level result separate from the 2026 storage paper. |
| Texture across foods | [Sukhikh ref. 33](https://doi.org/10.3390/app122412563) and [Batista cracker ref. 15](https://doi.org/10.3390/foods8120611) both lead to [Gouveia’s butter cookies](https://doi.org/10.1016/j.ifset.2007.03.026). Cookie penetration firmness increased, whereas the cracker study found no significant hardness change for either algae species versus control. The cracker tests used ten measurements per condition and reported variable brittle fracture. The different foods and tests preclude a pooled hardness estimate. |
| Chlorella treatment and water | [Qazi et al., wheat bread, Table 5](https://doi.org/10.3390/foods10123078) separates 50 g portions from freeze-dried analysis. Its ref. 8 and Batista cracker ref. 19 lead to [Graça et al.](https://doi.org/10.1016/j.lwt.2017.11.024), where water absorption varied with chlorella. [Qazi et al., gluten-free bread, Table 4](https://doi.org/10.3390/foods11030397) reports triplicate wet-basis composition. Its ref. 8 led to [Diprat et al.](https://doi.org/10.1016/j.lwt.2020.109974), whose *C. sorokiniana* displaced pea flour. These are distinct species, denominators and processing conditions. |
| Yield and time | [Fratelli et al.](https://doi.org/10.3389/frfst.2023.1258219) specify the dough weight and the 48-hour timing of the loss measurement. The reconstruction below illustrates why a cooled weight is needed. |

**Other leads screened.** [Jarrahzadeh et al., Table 3](https://jbiotechintel.com/index.php/biotechintel/article/download/35/82) combined equal extracts in a lemon drink. The sensory scale and article classification need clarification, and there were no single-species controls. [El-Desoki et al.](https://doi.org/10.1016/j.meafoo.2026.100328) tested six separate ice milk treatments despite discussing combined use. [Uribe-Wandurraga et al.](https://doi.org/10.1007/s11947-020-02544-4) reported printing accuracy and conjectured consumer response. Neither printing precision nor colour alone establishes liking. Cesur’s composition discrepancy is documented below.

**Verification.** [All 28 retrieval questions](../output/rag/rc10-dev9-evaluation.json) returned the intended passage first. These are targeted regression checks. They do not estimate accuracy on unseen questions. The current candidate passed manifest verification and 99 scoped checks, including real-model reports for both species and their blend. The general retrieval unit tests now use the configured default candidate because historical rc.1 failed its original checksum for `EXTRACTIONS_REVIEW.md`. Historical snapshots were left intact and 50 historical integration cases were excluded from this run.

## Processing and finished yield · 14 December 2026

**Weigh the cooled batch before converting nutrition estimates to finished portions.** The closest new oat-bar study reports moisture and composition, but the weights in its recipe and methods refer to different stages. No verified finished yield for AlgaMask emerged from this search. A separate [sweet food masking review](SWEET_FOOD_MASKING.md) covers cocoa and cinnamon.

### Oat bars made with each species separately

[Berra Cesur (2025), Bursa Uludağ University MSc thesis, §3.3 and Tables 3.1, 3.2, 4.1 and 4.6](https://acikerisim.uludag.edu.tr/bitstreams/d25d7c00-885a-4287-9085-3dc6817f7456/download) compared three oat, almond and hazelnut bars. The fortified recipes reduced all five base ingredients, including olive oil and gum arabic. The oven treatment was 4–5 minutes at 120–130 °C. The study varied formulation under a common process, so differences cannot be attributed to heating alone.

| Recipe | Powder per stated 20 g formula | Moisture (%) | Protein (%) | Calculated kcal/100 g | Texture liking out of 9 |
|---|---:|---:|---:|---:|---:|
| Control | 0 g | 18.74 | 17.40 | 471.37 | 6.38 |
| Spirulina | 8.33 g | 8.66 | 18.30 | 536.69 | 6.75 |
| Chlorella | 7.98 g | 6.94 | 18.40 | 547.38 | 6.50 |

**Hold for clarification.** The 16 panellists rated texture preference. No instrumental force can be derived from those scores. The formula rows total 20.49, 20.28 and 20.03 g. Using the stated 20 g denominator gives nominal inclusions of 41.65% and 39.90%. Yet the spirulina alone would supply 8.33 × 0.60 = 5.00 g protein before processing, already above the 3.66 g implied by 20 g at the reported 18.30%. The same check gives 4.39 versus 3.68 g for chlorella. These comparisons assume a common mass basis. The methods describe 15 g portions **before** heating. Dividing 15 by 20 would misstate portioning as a 75% yield. Retain the reported results for audit only.

**Reference check.** Cesur cites Fanari, already represented in the register. The other promising citation attributed to Grzelak-Błaszczyk et al. gives *Applied Sciences* 11(11), 4791. [The publisher’s article at that location](https://www.mdpi.com/2076-3417/11/11/4791) concerns flaxseed biscuits. I could not verify the cited algae cereal-bar study and excluded it.

### A measured processing comparison with known starting mass

[Frontiers in Food Science and Technology (2023), §§2.4–2.5 and Tables 1 and 3](https://doi.org/10.3389/frfst.2023.1258219) compared 220 g dough pieces baked at 160 °C for 60 minutes. Whole spirulina or residual biomass after pigment extraction replaced 3 parts of 100 parts flour. Water varied by treatment. Whole spirulina was about 1.87% of total dough by the ingredient table. The authors measured loss and crumb moisture in triplicate and calculated loss after 48 hours.

| Wheat bread | Reported loss | Implied mass from 220 g | Crumb moisture | Firmness at 0 → 48 h |
|---|---:|---:|---:|---:|
| Control | 30.57% | 152.7 g | 39.72% | 1.97 → 4.39 N |
| Whole spirulina | 28.57% | 157.1 g | 40.57% | 2.12 → 4.17 N |
| Residual biomass | 29.52% | 155.1 g | 39.68% | 3.00 → 5.15 N |

The implied masses equal 220 g × (1 − fractional loss). These are reconstructions from the reported loss, not separately weighed portions. The whole-spirulina comparison differed by 4.4 g in retained mass despite no statistically detectable difference in crumb moisture. Record the weighing time and water added for every trial. A crumb sample alone cannot establish the yield of a whole batch.

Following the paper’s contrasting result to [Montevecchi et al. (2022), Food Research International, abstract](https://pubmed.ncbi.nlm.nih.gov/35761619/) confirmed 1% and 2% spirulina in semi-whole wheat flour and reported retention of essential amino acid concentrations on a dry-weight basis after baking. The abstract supplies no paired weights to verify the cited loss percentage. Neither study provides a yield factor for a pressed oat–date bar.

## Chlorella bars and equal blends · 14 December 2026

**Record powder identity and batch alongside inclusion.** At 5% of the same rice bar recipe, Honey and Smooth chlorella differed by about 35% in mean hardness despite similar prawn-taste ratings. The available equal-blend comparison used bread. I found no matched test of whether blending improves an oat–date bar.

This targeted follow-up checked the [source register](../data/reviewed/sources.csv), searched English and Portuguese bar literature, traced references from a blend experiment and reanalysed the archived bar data. I retained identifiable food comparisons and separated conference results from full papers. Products that tested the species separately cannot establish a blend effect. The rc.10 decisions above identify which comparisons entered the development index.

### What changes when chlorella replaces rice?

[Fanari et al. (2023), methods and Tables 3–5](https://doi.org/10.1016/j.jff.2023.105768) held glucose syrup at 402 g per 536 g input. Algae displaced 0, 13.5 or 26.8 g of the original 134 g puffed rice. The study labels these 0%, 2.5% and 5% of total input. The researchers pressed the warm mix, chilled it for two hours at 4 °C and cut it. The input weight and piece dimensions do not give recovered batch mass.

I calculated the following means from [Fanari, Castellari, Comaposada, Guerrero & Claret Coma, CORA v3.1, CC BY 4.0](https://doi.org/10.34810/data1050). Each arrow goes from **2.5% to 5%**. The control has one value.

| Powder | Water (%) | Water activity | Hardness (N) | Prawn taste (0–10) |
|---|---:|---:|---:|---:|
| Control | 13.89 | 0.692 | 662.2 | 0.14 |
| White | 12.87 → 12.24 | 0.673 → 0.678 | 703.6 → 698.7 | 1.36 → 1.90 |
| Honey | 12.30 → 12.39 | 0.665 → 0.677 | 647.3 → 822.9 | 1.77 → 2.69 |
| Smooth | 12.61 → 12.10 | 0.683 → 0.678 | 684.8 → 610.6 | 1.96 → 2.71 |
| Spirulina | 12.77 → 13.01 | 0.682 → 0.675 | 691.1 → 686.5 | 1.65 → 2.11 |

Honey at 5% exceeded Smooth at 5% by 212.4 N, or 34.8% relative to Smooth. The three batch means ranged from 782–884 N for Honey and 538–655 N for Smooth. Table 5 places these formulations in different significance groups. Table 3 reports an ingredient-by-level interaction for hardness. The rise for Honey and fall for Smooth help explain why one general dose rule would be misleading. The taste means describe intensity. They establish neither preference nor sensory equivalence.

**Reproduction and discrepancies.** Group the original `Energybars_IRTA_Profuture_` CSVs by nonblank `Sample` and average each column across rows. Use `M_aw` for Water_content and Water_activity (6 readings per recipe), `Texture` for Hardness (30 pieces except WC25 with 29) and `Sensory` for Prawn_t (50 repeated ratings per fortified recipe, 100 control). For the ranges, group hardness by Sample and Batch first. There were three independent production batches per recipe. Table 5 gives 703.1, 657.8 and 673.7 N for WC25, HC25 and SC25, respectively. The raw means above differ beyond rounding. Check analysis exclusions or model adjustments before reusing those three values. The 5% Honey–Smooth comparison agrees with the published table to within 0.1 N per mean.

Hardness units follow Table 5. The deposit readme leaves the unit unspecified. Differences and percentages use unrounded means.

### What the reference search added

| Primary source and design | Findings and limits |
|---|---|
| [Vala et al. (2021), Acta Portuguesa de Nutrição 26, poster P014](https://actaportuguesadenutricao.pt/wp-content/uploads/2021/11/ACTA-26.pdf#page=126). Three bar bases, white, yellow and lime-green heterotrophic chlorella, 4% and 8% by weight. | Consumers preferred 4% in the initial screen. At 4% in the selected sesame–rice base, yellow ranked highest. This open abstract adds the colour comparison to the [restricted thesis](https://repositorio.ulisboa.pt/entities/publication/1c5467ff-63f8-4a15-9e4b-5dd128009498). Count them as one research project. Panel size, effect sizes, displacement, yield and numerical texture results remain unresolved. Do not equate yellow with Fanari’s Honey without product confirmation. |
| [Sukhikh et al. (2022), Applied Sciences 12, 12563, §§2.2–2.4 and Tables 4, 6–8](https://doi.org/10.3390/app122412563). Equal dry weights of spirulina and chlorella replaced wheat flour at nominal 0/1/3/5%. | Day-one weights were 49.4/47.8/47.1/50.2 g and crumb moisture was 28.0/29.8/32.4/39.2%. At 5% the authors described slight fishy odour and sourness. Table 7 says n = 3 while methods mention ten loaves for weight. Table 4 totals 100 kg including 93 kg control flour and omits added water. Preserve the nominal levels. Starting piece masses and mass yield cannot be inferred. Single-species results were unpublished, so a blend advantage remains untested in the displayed data. |
| Sukhikh reference **33** → [Gouveia et al. (2007), Innovative Food Science & Emerging Technologies 8, 433–436, Fig. 4](https://doi.org/10.1016/j.ifset.2007.03.026) · [full text](https://www.academia.edu/13391824/Chlorella_vulgaris_biomass_used_as_colouring_source_in_traditional_butter_cookies). Butter cookies with 0/0.5/1/2/3% chlorella by weight, baked 35 minutes at 125 °C. | Firmness increased significantly with dose in penetration testing (five measurements in duplicate). The 15 untrained tasters give limited evidence about taste. Ingredient displacement and finished yield are unclear. This is a closer sweet-food texture comparison than bread, but its trend cannot predict every powder in a pressed bar. The bread discussion associates chlorella with ref. 34, which actually studied *Isochrysis*. |

### A comparison that would resolve the blend question

Keep the existing cinnamon experiment separate. For a follow-up, use the same oat–date base and fixed flavouring across four 45 g inputs. Compare a control with 0.90 g spirulina, 0.90 g chlorella, and 0.45 g of each in the blend. Remove 0.90 g oats in each fortified version. This 2% design matches the project's starting level and is a proposed test. Weigh each batch before processing and after cooling, recording trim separately. Calculate saleable yield as cooled usable mass divided by input mass. Compare firmness at the same elapsed time and score off-flavour and overall liking separately. Keep measured protein per 100 g of finished product distinct from estimates per 45 g input.

Prepared 11 December 2026. This targeted literature search prioritizes primary experiments on spirulina or chlorella in foods, author-deposited datasets, and papers that distinguish a measured sensory response from a proposed mechanism. For bar studies, preference went to identifiable recipes, comparators, algae levels and panel methods. Powder and other-food studies can inform ingredient selection and explain processing effects. The project's closest comparison is a 2% spirulina oat–date bar with fixed cocoa and added cinnamon. [AlgaMask first experiment](FIRST_RELEASE_SCOPE.md)

## How much algae can the bar carry? · 14 December 2026

**Use 2% spirulina as the first comparison for the oat–date recipe.** That represents 0.90 g in 45 g of ingredients. Compare it with the control, then consider a 4% variant (1.80 g) if texture and acceptance hold. Treat 6% (2.70 g) as an experimental comparison. In one cereal bar it increased cutting force by about half and reduced overall liking. In a peanut and soy recipe, raising the level from 4% to 6% added only 1.05 percentage points of fresh protein. These are prototype choices. The studies establish neither a universal maximum nor a verified dose for this recipe. [Damasceno et al., Tables 1, 3 and 6](https://doi.org/10.30612/agrarian.v10i37.7026) · [Doiphode and Mane, Tables 4–6](https://ijaers.com/uploads/issue_files/31IJAERS-0820214-Effectof.pdf)

### What AlgaMask calculates for a 45 g input

I ran the [nutrition calculator](../services/algamask/nutrition.py) on the [fixed experiment](../services/algamask/experiments.py) and selected [recipe grid](../services/algamask/formulation_engine.py) combinations using the [candidate composition records](../data/candidates/0.1.0-rc.9/reviewed/ingredient_nutrition.csv). Values refer to the ingredients before preparation. All nutrients except energy are in grams. A dash means that at least one ingredient lacks a value.

| Recipe | Algae, g | kcal | Protein | Carbohydrate | Sugars | Fat | Fibre |
|---|---:|---:|---:|---:|---:|---:|---:|
| B0 · oats, dates, cocoa | 0 | 156.1 | 4.53 | 31.37 | 8.87 | 2.17 | 4.50 |
| A0 · 2% spirulina | 0.90 | 155.3 | 4.93 | 30.97 | 8.89 | 2.18 | 4.45 |
| A1 · 2% spirulina plus cinnamon | 0.90 | 154.7 | 4.89 | 31.03 | 8.90 | 2.16 | 4.64 |
| Grid · 2% spirulina | 0.90 | 155.4 | 4.86 | 31.07 | 8.89 | 2.13 | 4.52 |
| Grid · 4% spirulina | 1.80 | 154.6 | 5.26 | 30.68 | 8.91 | 2.14 | 4.46 |
| Grid · 6% spirulina | 2.70 | 153.8 | 5.66 | 30.29 | 8.93 | 2.15 | 4.40 |
| Grid · 2.5% chlorella | 1.125 | 156.2 | 4.90 | 30.81 | 8.87 | 2.15 | — |
| Grid · 5% chlorella | 2.25 | 156.1 | 5.33 | 30.15 | 8.86 | 2.18 | — |
| Grid · 2% spirulina and 20% reference pea–fava powder | 0.90 | 151.9 | 10.97 | 25.14 | 8.80 | 1.62 | 3.74 |
| Grid · 2% spirulina and 20% reference whey powder | 0.90 | 154.5 | 11.42 | 25.23 | 8.96 | 1.62 | — |

The grid examples hold dried dates at 13.50 g, cocoa at 0.45 g and cinnamon at 0.45 g. Algae and any added protein powder displace oats. The protein powders each replace 9 g of oats in their respective rows. The fixed recipes use 0.90 g cocoa, and only A1 adds 0.45 g cinnamon. Reference products are examples with unverified lot composition. Chlorella rows are arithmetic scenarios. No new study establishes acceptance for these concentrations in an oat–date bar or for a 50:50 blend.

**The displaced ingredient matters.** In A0, 0.90 g spirulina supplies about 0.52 g protein and replaces about 0.12 g from oats. Net gain over B0 is 0.90 × (57.47 − 13.15) ÷ 100 = **0.40 g**. In the grid, increasing spirulina from 2% to 6% adds about 0.80 g. Using 20% pea–fava powder at 2% spirulina adds about 6.11 g compared with the same grid base without powder.

**Finished mass remains unknown.** Record total input, cooled batch weight, usable yield and actual piece weight. For a homogeneous batch with only water loss, estimate a nutrient per piece as batch nutrient total × piece weight ÷ finished batch weight. For example, if 450 g of A0 input produces 420 g, ten equal 42 g pieces retain about 4.93 g protein each. A 45 g portion of that batch would contain about 5.28 g. This is a hypothetical yield. Discarded solids, nutrient loss or uneven portions require separate accounting. Dry-basis results require matching moisture before conversion. Keep missing nutrients unknown.

### Four new sources selected for retrieval

| Source and recipe | What the researchers tested | Why retain it and where it stops |
|---|---|---|
| [Doiphode and Mane, 2021](https://doi.org/10.22161/ijaers.88.31) · peanut, Bengal gram, soy isolate, oats, honey and syrup | At nominal 0/2/4/6% spirulina, fresh protein was 12.72/13.75/14.78/15.83%, fat 9.15/9.17/9.19/9.21% and crude fibre 3.06/2.94/2.80/2.67%. | Direct example of a protein gain accompanied by a fibre trade-off. At 4%, ingredient substitution predicts +2.07 points against +2.06 reported. The fixed 86% and stated oat range cannot accommodate the 6% arm at 100%. Crude fibre differs from dietary fibre. No shelf-life inference. |
| [Damasceno et al., 2017](https://ojs.ufgd.edu.br/agrarian/article/download/7026/4299/24256) · chilled oat, rice, raisin and flax bars | The [related thesis, Table 2](https://repositorio.uft.edu.br/handle/11612/291) adds 0/1/3/6 g per unchanged 100 g base. Reported protein rose from 10.8 to 15.3%. Cutting force rose from 12.58 to 19.06 N. Overall liking among 60 people was 6.8/6.4/6.0/5.8 out of 9. | The 1 g arm overlapped the control in liking and protein. The 3 g and 6 g arms gained protein and lost liking. Six grams in 106 g is 5.66% before processing. Count both reports once. Fibre differs between them, so withhold fibre, carbohydrate and energy. Avoid scaling the mixed-basis table to a wet serving. |
| [Kumar et al., 2018, Tables 1–2](https://doi.org/10.12944/CRNFSJ.6.3.26) · peanut, Bengal gram and corn flake bars | V1–V4 used 6 g spirulina in 80 g (7.5%). Jaggery and liquid glucose varied. Triplicate analyses reported 12.44–12.57 g protein and 10.23–18.96 g moisture per 100 g. V1 gave 12.57 g protein, 9.07 g fat and 62.59 g carbohydrate by difference per 100 g. | Useful at a fixed algae dose for separating binder and moisture effects. The control also changed peanuts and jaggery. Do not attribute the entire protein difference to spirulina. The earlier exclusion for isolated taste masking still stands. |
| [Oliveira et al., 2023, Tables 1–2](https://doi.org/10.3389/frfst.2023.1265828) · printed, baked oat and corn starch snacks | Chlorella displaced equal parts flour and starch at 0/2/6/12/18% of dough. Triplicate dry-matter protein was 9.48/12.52/14.53/19.48/24.39 g per 100 g. The nitrogen factors were 6.25 for snacks and 4.78 for biomass. | The indexed comparison uses control, 2% and 6% to illustrate the measurement basis. The dough included 46% water. Neither a high dry-weight concentration nor successful printing establishes a viable bar dose. |

### Reference checks and limits

Screening used the [rc.8 source register](../data/candidates/0.1.0-rc.8/reviewed/sources.csv), paper titles, DOI matches and known study overlaps. Existing RAG studies and the article accompanying the existing energy-bar dataset were excluded from new evidence. The local, Git-ignored `pre-rag research/nutrition/reference-screen.csv` records **311 citation entries** across eight bibliographies. These include repeated citations, metadata and abbreviated keys. This was a relevance screen with selected full-text follow-up. It does not represent 311 full-text reviews.

- [Câmara, 2020](https://doi.org/10.34117/bjdv6n6-164) (23 references) led to Damasceno (33), then [Morais, 2006](https://repositorio.furg.br/bitstreams/b9106777-147b-4d16-b570-27257db222b2/download) (19). Morais used a flour denominator in cookies. Câmara's abstract reports grams without a verified batch denominator. Both remain outside the index. The [Vala thesis](https://repositorio.ulisboa.pt/entities/publication/1c5467ff-63f8-4a15-9e4b-5dd128009498) describes 4% and 8% chlorella and favours 4% in a sesame and rice recipe. Its restricted full text prevents a complete check.
- Doiphode (20 references) led to Kumar (25 after removing link-only CrossRef entries). Other bar references concern ingredients and storage without a comparable algae treatment.
- Oliveira (71 references) led to [Oliveira, 2022](https://doi.org/10.1016/j.algal.2022.102879) (41) and [Batista, 2019](https://doi.org/10.3390/foods8120611) (79). The former concerns dough printability and the latter wheat crackers. Neither sets bar limits. The cracker paper also distinguishes percentage of energy from protein from grams of protein per 100 g. These are distinct from the earlier cookie study.

### Development verification

The [rc.9 candidate](../data/candidates/0.1.0-rc.9/REVIEW.md) and dev.8 index contain 37 passages from a register of 26 sources. The four new comparisons are indirect, extracted and pending human review. [All 16 retrieval questions](../data/reviewed/retrieval_evaluations.csv) ranked their intended passage first in the offline index. These checks measure retrieval accuracy only. [Recipe retrieval](../services/algamask/agents/retrieve.py) reserves space for species-specific comparisons and keeps them separate from required masking evidence. Blends retrieve separate studies for each species. The comparisons do not change ingredient composition, search limits, dose approvals or production eligibility.

In the integration checks, the development API cited comparisons for each requested species and retained separate masking evidence. Older indexes can still run without the optional comparison passages. All 388 backend tests passed in an isolated copy with the historical files restored to Git's line endings. In this Windows checkout, several older files have CRLF line endings that fail their original checksums. The current candidate and index passed in both locations.

The remaining inventory describes earlier work in rc.6 and rc.8.

## Bar formulations and sensory panels

| Study and project coverage | What was measured | How to use the data |
|---|---|---|
| Fanari et al., 2023. Energy bars with spirulina and three chlorella ingredients. New to the current source register and supplemental packet. | A plain control and bars containing 2.5% or 5% algae were compared for sensory attributes, colour, texture, water activity, moisture and nutrition. Spirulina increased marine/fishy flavours and grassy taste. Chlorella contributed umami or fishy notes depending on the material. | Start here for matching formulation IDs to sensory and physical measurements across both algae. The authors deposited the data separately in 2024. The catalogue specifies CC BY 4.0. [Paper](https://doi.org/10.1016/j.jff.2023.105768) · [CORA dataset](https://doi.org/10.34810/data1050) · [Dataset metadata](https://b2find.eudat.eu/dataset/caf7c5c8-f1ff-5071-9614-4296109961f7) |
| Lucas et al., 2020. Spirulina snack bars for schoolchildren. Already in the supplemental packet. | Spirulina replaced oat flakes at 0, 2 or 6 g per 100 g input. The remaining ingredients were held constant. Fifty children assessed the bars. Flavour ratings showed no statistically detectable difference across recipes. | Table 1 gives ingredient weights, Table 2 gives composition and Figure 3 shows panel scores. Preserve the dry basis for the protein values. The syrup-bound recipe and child panel limit transfer to AlgaMask's date bar and intended users. [Paper, tables and figures](https://www.scielo.br/j/cta/a/QdmGJF4kWcRXhydHxpWfWnm/?lang=en) |
| Ottombrino et al., 2025. Spirulina fruit cereal bars. Already in the supplemental packet. | Nine expert assessors profiled enriched fruit, nut and puffed-wheat bars at 0.2%, 1% and 2% spirulina. Citrus dominated at the lowest level and red or dried fruit dominated at the higher levels. The discussion and Table 5 identify a slight seaweed note in the 1% bar. | Extract the sensory attributes and panel means. A control appears in the nutrition tables, while the descriptive sensory comparison covers the three enriched bars. Fruit, syrup and nuts occur together in the recipes, so the experiment cannot identify which ingredient caused the profile. Underlying data are available from the authors on reasonable request. [Paper and data statement](https://onlinelibrary.wiley.com/doi/full/10.1002/fsn3.70154) |
| Kumar et al., 2018. Spirulina nutrition bars. New to the current register and supplemental packet. | Twenty trained panellists evaluated seven variants and a control. Two variants scored about 8.0/9 for taste and flavour versus 8.23 for the control. Recipes varied in jaggery, liquid glucose and other ingredients. | Tables 1 and 4 link recipes to panel results. The authors propose sweetener masking as an explanation. Several ingredients changed together, which limits attribution to any one sweetener. [Paper and tables](https://doi.org/10.12944/CRNFSJ.6.3.26) |

The first two sensory profiles illustrate why recipe context belongs in every indexed passage. A formulator searching for fishy flavour could retrieve both the energy-bar result and the fruit-bar result. Those experiments used different algae levels, bar ingredients and panel comparisons. Neither tested a matched pair of AlgaMask bars with and without a specific masking ingredient. [Fanari et al.](https://doi.org/10.1016/j.jff.2023.105768) · [Ottombrino et al.](https://doi.org/10.1002/fsn3.70154)

## Flavour ingredients and storage

| Study and project coverage | Finding | Scope for the site |
|---|---|---|
| Wahdan and Alfionita, 2018. Cinnamon in spirulina foods. Already indexed. | A 60-person preference panel and trained aroma assessors evaluated cookies, flakes and dried noodles. The study selected different cinnamon levels for cookies and for the other two foods. | Cite this for a matrix-dependent cinnamon effect. The local methods audit records the dose-basis caveats. A matched trial would be needed to estimate the effect of 1% cinnamon in AlgaMask's bar. [Paper](https://doi.org/10.22146/jfs.35546) · [Methods audit](METHODS_SOURCE_AUDIT.md) |
| Souiy et al., 2022. Spirulina cereal bars flavoured with neroli. Already in the supplemental packet. | Authors tested an optimized sweetener mixture with neroli at 20 µL per 100 g and spirulina at 2 g per 100 g. The tested formulations were reported stable over 60 days at room temperature. | Extract ingredient form, storage period and physical outcomes. The comparison adds spirulina to an already flavoured base, so it cannot isolate neroli's masking effect at a fixed algae dose. Neroli essential oil and raw orange peel are distinct ingredients. [Paper](https://doi.org/10.1016/j.lwt.2022.113955) |

Coverage labels above refer to the checked-in development candidate and extraction packet at the time of this search. An extracted source can exist before an evidence passage reaches the index. [Candidate sources](../data/candidates/0.1.0-rc.6/reviewed/sources.csv) · [Indexed evidence passages](../data/candidates/0.1.0-rc.6/reviewed/evidence_chunks.csv) · [Supplemental extraction packet](../data/extractions/day2_sources.json)

## Processing, ingredient choice and comparisons in other foods

| Study and project coverage | Design and result | What AlgaMask can use |
|---|---|---|
| Grahl et al., 2020. New to the candidate register and supplemental packet. | Twelve trained assessors and 420 consumers across three countries evaluated spirulina–soy pasta fillings. Consumers preferred lemon–basil over tomato and beet–ginger. Liking declined as the proportion of extrudate rose. | Evidence for comparing flavour combinations in savoury foods. The 10%, 30% and 50% treatments describe extrudate in the filling. They cannot be entered as percentages of spirulina powder in a whole bar. [Paper](https://doi.org/10.1016/j.foodqual.2020.103933) |
| Ughetti et al., 2024. New to the candidate register and supplemental packet. | The authors measured volatile compounds in spirulina from one strain after different drying treatments and after storage. Air-dried material developed more acids and esters during storage. Thermal drying shifted the aldehyde profile. | Index powder processing, storage interval and analytical method with each observation. These measurements explain variation in the starting ingredient. Consumer liking requires a separate sensory measurement. [Open paper and supplementary materials](https://www.mdpi.com/2297-8739/11/6/180) |
| Van De Walle et al., 2024. Paper and dataset already identified in the supplemental packet. | Five drying methods for heterotrophic chlorella were compared using a trained sensory panel, volatile analysis and functional measurements. Pulse combustion drying increased cacao odour and freeze drying yielded lower odour intensity. | The companion data relate powder processing to sensory responses and water-holding properties. The catalogue lists CC BY-NC 4.0. Its noncommercial condition matters for reuse on a commercial site. [Paper](https://doi.org/10.1016/j.foodres.2024.114142) · [Dataset](https://doi.org/10.34810/data1436) · [Licence record](https://b2find.eudat.eu/dataset/e2c34cfd-e31b-5cd9-9140-4e31f73bd593) |
| Melcher et al., 2025. Already in the candidate source register. | Eight commercial chlorella powders, including Algomed, were compared for nutrient composition and sensory properties. The panel rated powder suspended in water on a 0–5 intensity scale. | Match the named product and measured nutrients to the source tables. Keep the sensory scores attached to the water suspension. For product-specific nutrition, lot identity and allergen declarations, use the purchased ingredient's specification. [Paper, tables and supplements](https://doi.org/10.3389/frfst.2025.1534438) · [Project ingredient coverage](../data/candidates/0.1.0-rc.6/REVIEW.md) |
| Pourghasemian et al., 2026. New to the candidate register and supplemental packet. | Cold-processed protein bars were monitored for 28 days at 25 °C in PET containers. The spirulina and phycocyanin formulations showed slower hardening than the control under the tested conditions. | Extract time, temperature, packaging and hardness for a finished-bar texture comparison. Separate whole spirulina from the pigment ingredient. A sensory shelf life for the project's recipe remains unmeasured. [Publisher abstract](https://link.springer.com/article/10.1007/s11694-026-04355-1) |

## Development RAG decisions · 11 December 2026

The development index now contains **33 passages**, up from 23. Ten new passages draw on nine sources. Eight sources were added to the register and one existing source (Melcher) gained a passage. Eligibility required an inspectable source, a traceable comparison, a measured outcome and enough context to prevent the answer from implying that another recipe validates AlgaMask's bar. Each addition is marked **extracted**, pending scientific review. Publicly reported panel data remain separate from the project's own trial tables. [Candidate review](../data/candidates/0.1.0-rc.8/REVIEW.md) · [Indexed passages](../data/candidates/0.1.0-rc.8/reviewed/evidence_chunks.csv)

| Decision | Evidence and reason |
|---|---|
| **Include two Fanari dataset passages** | The released sample codes join recipes directly to sensory observations. From the original Sensory CSV, group by sample and take the unweighted arithmetic mean across repeated ratings. Dry-grass taste was 0.845, 1.73 and 2.04 for control, 2.5% spirulina and 5% spirulina respectively. At 5% chlorella, prawn taste averaged 1.90 (White), 2.69 (Honey) and 2.71 (Smooth) versus 0.14 in control. Both use the published 0–10 intensity scale. These are descriptive means over 100 control and 50 ratings per fortified sample. No liking or significance inference was made. The nutrition file contains ingredient values, so it was excluded from finished-bar composition. Credit for the data goes to Fanari, Castellari, Comaposada, Guerrero and Claret Coma, CORA v3.1, CC BY 4.0. [Dataset](https://doi.org/10.34810/data1050) · [Paper](https://doi.org/10.1016/j.jff.2023.105768) |
| **Include Lucas and Ottombrino** | Lucas Figure 3 supplies consumer liking after a defined oat replacement. Ottombrino Table 5 supplies descriptive flavour intensity and the 1% seaweed exception. The two measures answer different questions even when both papers use the word “sensory.” [Lucas](https://doi.org/10.1590/fst.06719) · [Ottombrino](https://doi.org/10.1002/fsn3.70154) |
| **Include Melcher, Ughetti and Van De Walle** | Melcher Figure 3 distinguishes commercial powder profiles in water. Ughetti §3.3 separates volatile measurements after drying and storage from perceived flavour. Van De Walle Figure 5a supplies a trained-panel comparison of cacao odour between drying methods. Only a factual paper summary enters the corpus for the last study. Its CC BY-NC 4.0 dataset stays in the local archive. [Melcher](https://doi.org/10.3389/frfst.2025.1534438) · [Ughetti](https://doi.org/10.3390/separations11060180) · [Van De Walle](https://doi.org/10.1016/j.foodres.2024.114142) · [Companion data](https://doi.org/10.34810/data1436) |
| **Include Niccolai, found through Ottombrino** | Table 2 and Figure 5 in this crostini study distinguish colour liking from taste and smell. At 2% spirulina the 35 untrained adults rated colour lower than control, while tests detected no difference in liking for taste, smell or texture. The result belongs to baked crostini. [Niccolai](https://doi.org/10.1038/s41598-019-55840-1) |
| **Include Batista, cited by Fanari, Lucas and Niccolai** | Figure 8 compares four cookies at 2% or 6% spirulina or chlorella. A plain control was absent from that sensory comparison. The note preserves the discrepancy between the 41 people in the methods and 40 in the figure. Multiple citations of this experiment count as one panel. [Batista](https://doi.org/10.1016/j.algal.2017.07.017) |
| **Include Bolanho, cited by Batista and Niccolai** | With chocolate chips and vanilla held constant, aroma liking decreased at 5 g of spirulina per 100 g flour in the composite-flour cookies (Table 4). This adds a controlled comparison near the site's cocoa/vanilla use case, while preserving the flour denominator. The design cannot tell us whether vanilla or chocolate caused masking. [Bolanho, pp. 172–173 and Table 4](https://www.vup.sk/en/index.php?article=1925&mainID=1&navID=34&version=2&volume=53) |

### Sources retained outside the new index

- **Cinnamon and the Kumar nutrition bars.** The existing cinnamon passage already carries the material, panel and matrix limitations. Kumar's bars vary sweeteners and other ingredients together. The reported liking scores are useful reading, but adding a second claim about sweetener masking would give the site no isolated comparison. [Cinnamon audit](METHODS_SOURCE_AUDIT.md) · [Kumar](https://doi.org/10.12944/CRNFSJ.6.3.26)
- **Öztürk and Özgün, 2025.** Fifteen semi-trained panellists compared artisan chocolates. The shell, filling, placement of spirulina and shape varied. Tables 4–5 support a preference among finished confections. In the first index build, that passage outranked the evidence-gap passage for the question about a cocoa, cinnamon, vanilla or citrus masking trial. It cannot answer that question, so it was left in the archive. All original evaluation questions and thresholds were retained. [Paper](https://doi.org/10.21325/jotags.2025.1547)
- **Grahl.** The German National Library copy of the author's thesis includes the full pasta study as Paper III. Figures 7.2–7.3 separate trained sensory profiling from consumer liking. Consumer preference favoured lemon–basil, but increasing the fraction of spirulina–soy extrudate also reduced the flavour base in the filling. Retained as a comparison of savoury pasta recipes. It would be misleading for a citrus-bar search to interpret this as an effect of orange peel at a fixed algae dose. [Author's full chapter](https://d-nb.info/1213520517/34) · [Journal article](https://doi.org/10.1016/j.foodqual.2020.103933)
- **Souiy and Pourghasemian.** The available publisher records describe a neroli cereal bar and protein-bar hardening, respectively. The archive contains metadata or article landing pages. Full article downloads could not be confirmed through the publisher or alternative deposit routes checked. No new indexed dosage, shelf-life or masking claim relies on them. [Souiy](https://doi.org/10.1016/j.lwt.2022.113955) · [Pourghasemian](https://doi.org/10.1007/s11694-026-04355-1)
- **Additional chocolate-bar lead.** Barmare and Battalwar compared whey-based spirulina bars with different nuts, seeds and coatings. Their abstract reports a preference for a chocolate-coated almond variant, but the publisher PDF could not be fetched. The available record does not establish that cocoa reduced a named off-note. [Publisher record](https://www.foodsciencejournal.com/archives/2023/vol8/issue2/8034)
- **Date-paste bars and prune drying.** The date-bar study replaces honey with date paste and contains no algae intervention. It cannot validate AlgaMask's dried-date form or an algae off-note. The prune study separately tested 3% spirulina and chlorella with temperature and layer thickness varied. Its shrinkage definition uses a percentage while parts of the report use millimetres. Its sweetened prune matrix and that reporting discrepancy make a project drying or sensory threshold unjustified. [Date-paste study](https://doi.org/10.3390/foods10050918) · [Prune-bar study](https://doi.org/10.5272/jimab.2025314.6576)

### Archive and verification

The Git-ignored `pre-rag research/` directory contains the full seed papers obtained in PDF, XML or publisher HTML, additional reference papers, supplements, both CORA metadata records, original CSVs and their readmes. All **17 original dataset files** matched their deposit MD5 checksums, including both readmes. Use the original CSVs for reproduction. Dataverse also emits tab-delimited representations with different bytes. The energy-bar panel IDs are repeated across sessions; an observation count is not a participant count.

The final pair is **rc.8 / dev.7**. All **12 development retrieval questions** returned the expected passage at rank one, including the eight earlier questions and four new ones about food-specific outcomes. The actual development API loaded the pair offline and produced reports for spirulina, chlorella and blend using an isolated database. Intervention retrieval can include related-food studies on the other species, so the species and matrix stated in the passage still matter. These checks verify retrieval for the named questions. Validation of cinnamon in the 2% spirulina oat–date–cocoa bar still requires its matched trial. [Evaluation results](../output/rag/rc8-dev7-evaluation.json) · [First experimental comparison](FIRST_RELEASE_SCOPE.md)


The existing dataset, publication and real-model integration checks scoped to rc.8 passed (40 checks). Running the same integration fixtures for the historical rc.4, rc.5 and rc.6 pairs produced 30 setup errors. Comparing their checkout files against their original manifests confirmed pre-existing hash mismatches, including the review reports. The new candidate had zero mismatches. Historical snapshots were left intact.
