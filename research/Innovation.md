# Which item should a collector check first?

A wrong label can still send a material to the right collection bag. A missed battery has very different consequences. SortSmart uses the household's intended handover decision as a second unit of evaluation, alongside material accuracy. The prototype assumes a common dry stream for plastic, paper, cardboard, glass and metal. Confirm these groupings with local workers before using it for real sorting. Glass handling in particular may differ.

## What already exists

- Kerala's Harithamithram supports enrolment, service tracking and fees. SortSmart can sit before handover and after a weighed audit. There is no live integration or claim about what unpublished municipal software supports. [Information Kerala Mission](https://play.google.com/store/apps/details?id=in.gov.ikm.harithamithram)
- Camera classification and contamination detection exist commercially. AMCS describes vehicle-based vision. Our prototype works on individual user photos, so it cannot estimate the contents of an unopened bag. [AMCS Vision AI](https://www.amcsgroup.com/solutions/amcs-vision-ai/)
- Researchers have studied the severity of classification mistakes. Our contribution is a testable application to review time and collection routes, with a record of real handovers where available. There is no claim of a new mathematical algorithm or a world first. [Bertinetto et al., CVPR 2020](https://openaccess.thecvf.com/content_CVPR_2020/papers/Bertinetto_Making_Better_Mistakes_Leveraging_Class_Hierarchies_With_Deep_Networks_CVPR_2020_paper.pdf)

## What happened elsewhere

|Place and evidence|Measured outcome|Decision for SortSmart|
|---|---|---|
|Atlanta, USA, 2017 pilot involving 5,000 residents. Inspectors left item-specific feedback on recycling carts.|Program operator reports a 57% drop in contamination and a 27% increase in recyclable material. These are relative changes. No randomized estimate is assumed. [The Recycling Partnership](https://recyclingpartnership.org/recycling-atlanta-curbside/)|Show the collector's actual rejection note, kg and material guidance in Coach. Keep contamination separate from the rejection reason.|
|Sweden, two randomized municipal field trials with household feedback letters.|Residual waste fell 7–12% depending on treatment, largely through packaging recycling. This measured unsorted waste, a different outcome from recycling contamination. [Ek & Söderberg, Journal of Public Economics 238, 2024](https://doi.org/10.1016/j.jpubeco.2024.105191)|Show each household its own earlier audit and repeat the measurement. A comparison with neighbours should wait for consent, enough cases and comparable service.|

Neither effect is a forecast for Kerala. Neither study tested this scanner.

## What the reviewers can reproduce

1. Open Photo check. Select one close-up per item. No login or new equipment is required. A resident can use their own photos. The public check does not create pickup or audit records.
2. Route check adds model scores within the route of the highest-scoring material. It ranks items with the most score outside that route first. The five remaining routes are organic, residual, battery, electronic and sanitary. Training includes only batteries for the hazardous class. A low score outside the route never clears a material for handover.
3. On Local evidence, change the review budget. The comparison holds the model, images and number of checks fixed. Baseline orders by lowest top material score. Route check orders by highest outside score. A hit means that the proposed and labelled routes differ and the item appears in the queue. Every labelled example stays in the denominator. The public replay has no human decisions, labour times or weights. The public scanner rounds scores for display and sorting to six decimals, while the replay uses full model scores.
4. Inspect replay.csv ordered by test_index, starting at zero in split.json's test array. Sort by route_risk descending or confidence ascending, keeping original order for ties. Sum wrong_route in the first floor(N × budget / 100) rows. This comparison is independent of the scanner's separate mandatory manual review warning for special, residual and low-confidence suggestions.
5. Once collector data exist, open Coach. Look for the material with the largest contaminant mass on its most recent audited handover. Compare its last two batches. This is a reminder for one home. Use the matched-period protocol in Round-1.md for evaluation.

## What would disprove the idea?

Test whether collectors find more genuinely misrouted items in equal review time. Use consented photos, independent collector labels and a separate audit of unflagged items. Log seconds, correct changes, harmful changes and unresolved cases. Keep special handling outside any time cap. If route grouping disagrees with actual collection rules, revise the mapping and run a new evaluation. If more flags do not translate into cleaner material, test the value of collector feedback alone. To separate reminder effects from general changes, randomly stagger the rollout among consenting homes and compare the changes between groups.

## Local provenance

The ward list comes from Kerala State Election Commission municipality M08032, wards 1–37. The similarly named block B08091 is excluded. These electoral names establish geography only. No pickup schedules, operators or accepted materials are inferred. [SEC elected members](https://sec.kerala.gov.in/public/elercd/download/23cc3170-ceef-4030-a4a2-322f1648a4aa)


## Next experiments, in order

1. **Decision audit, implemented.** A participant makes a choice, views advice and makes a second choice. A reviewer sees only photos and item numbers. Export the results. Track changes in both directions and abstentions. This is the feature to show first.
2. **Local acceptance differences, proposed.** Have a supervisor approve two ward-specific lists with effective dates and sources. Identify items whose route changes across wards. Compare recommendations against worker decisions. Do not infer local rules from waste photos.
3. **Check the unflagged items, proposed.** Reserve a randomly selected portion of the review budget for unflagged items, recording selection probabilities. Compare missed errors with the priority-only queue. Report estimates with uncertainty.
4. **Handover outcomes, proposed.** Compare repeat measured contamination for the same residential routes. Track amount audited and missing pickups alongside the rate. Use original records and consent. A reduction driven by refusing more material should be visible in accepted mass.
