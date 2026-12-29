# SORTSMART | HACKnSKY 2027
**Track — Sustainability & Climate Tech**  
**Proposed title — SortSmart | Which items should we check first?**

## Application abstract

Chalakkudy Municipality reported 100% household coverage for dry waste pickup in three consecutive annual reports. What fraction of that material arrived clean enough to use? Coverage alone cannot answer that.

We built a photo check for households and collectors with limited review time. The model can confuse cardboard with paper while still choosing the same dry collection route. A mix-up with food changes where the item belongs. SortSmart ranks photos by the combined model score for competing routes. After pickup, a household can see its collector’s note, contaminant weight and the change at the next audited handover for that material.

The before-and-after feature records a participant’s first decision, reveals advice and records the final choice. An independent reviewer then sees the photos with all answers hidden. We count changes toward and away from their assessment. An uncertain reviewer can abstain. No household outcomes have been collected yet.

On 2,109 public test examples, material accuracy rose from 94.31% to 95.59%. Among 93 material errors, 51 would change the proposed route. At 105 checks, the two rankings flagged 24 versus 33 of those 51. Eighteen remained outside the route-based queue.

Performance was weaker outdoors. On 433 cropped Indian test items, the general model identified 253 correctly. When explicitly limited to five dry materials, the general model got 272 right and a specialist trained on Indian crops got 353 right. Always guessing plastic would get 336 right. This separate experiment cannot establish local household accuracy.

Our proposed field trial pairs handovers from the same households and compares contaminant kg per 100 kg of audited dry material. Only destination evidence can support diversion claims. The prototype runs locally on ordinary computers.

## What makes this different

[Evidence, prior work and validation plan](Innovation.md) · [Per-example records](replay.csv)

|Checks allowed|Lowest material confidence|Highest route uncertainty|Additional route errors flagged|
|---:|---:|---:|---:|
|105|24|33|9|
|210|34|42|8|
|421|45|49|4|
|632|48|50|2|
|843|50|51|1|
|1,054|51|51|0|

The advantage narrows as more reviews are available. The 105-item example illustrates the lowest tested budget. The benchmark reuses a public test partition from the previous model. Outdoor litter improved from 29/42 to 31/42 correct on TACO. The assumed routes require local confirmation.

## Why this problem fits the track

The proposed new measurement links the same batch across the household, collector and destination. A scan, a pickup, or a transfer alone never proves recycling. The software measures an evidence gap. It does not assert that the municipality lacks internal audit systems.

## Published figures you can defend

Kerala State Pollution Control Board, annual reports on implementation of Solid Waste Management Rules. Thrissur district, municipal row 2. Report labels vary between Chalakkudy and Chalak kudy.

| Financial year | Dry collection, households | Dry collection, non-residential premises | Estimated generation (t/day) | Collected (t/day) | Processed (t/day) | Original |
|---|---:|---:|---:|---:|---:|---|
|2023–24|100%|60.5%|17.556|17.556|17.556|[PDF p. 19](https://kspcb.kerala.gov.in/fileViewer/a21GUXF4eGgreDluOXE0T0pjb1E2OWpUdURjZU9RODRlWldqcWJ4a1BNZUVrbGhmL0FCMm8zYk9Nay9Nclc4Sg%2A%2A/0?raw=1#page=19)|
|2024–25|100%|83%|17.56|30.39|30.39|[PDF p. 26](https://kspcb.kerala.gov.in/fileViewer/a21GUXF4eGgreDluOXE0T0pjb1E2OGF3OWFYQThGUlBORnBnbXhIRVJqSFZhQ0oyMDdjbDExSGRaOFBOUkpjNnB3RTYzS0ZmZnlqbjRuL2x0aGwvY2c9PQ%2A%2A/0?raw=1#page=26)|
|2025–26|100%|83%|18.66|13.06|13.06|[PDF p. 23](https://kspcb.kerala.gov.in/fileViewer/a21GUXF4eGgreDluOXE0T0pjb1E2OFNqTC95bTNOTVhYbzB2NDJjY2phVWE3bzM3ZnRYdmh3bndwNEFlOVloa3F6QWUvZ1FEanZMNXlmSy9Ed1lwdlE9PQ%2A%2A/0?raw=1#page=23)|

[Official KSPCB report directory](https://kspcb.kerala.gov.in/activities/waste-management/solid-waste) · [Kudumbashree Haritha Karma Sena](https://www.kudumbashree.org/pages/347)

**Interpretation.** Non-residential coverage rose 22.5 percentage points between the first two reports, then held steady. Reported household coverage remained at 100%. Estimated generation uses population. In 2024–25, reported collection exceeded the estimate by 12.83 tonnes/day. This comparison needs clarification of boundaries, definitions and reporting periods. Avoid interpreting these tonnages as savings, verified recycling, or a measured effect of this software. The published rows do not supply audited household contamination rates. The earlier suggested DOI 10.5281/zenodo.10408149 is unrelated to waste.

## A measurable pilot

1. Obtain local agreement and opt-in participation. Use anonymous household codes and the same households for both periods. Coordinate with an existing collector or authorized auditor. Never require households to open hazardous or sanitary waste.
2. Before guidance, collect one full service cycle of dry-stream audit results. Then provide category guidance, repeat for the same duration, and preserve the same audit method and material boundary. Record missed pickups and missing weights separately.
3. Aggregate each household's existing weigh records for each period. Enter two rows per code in paired-audits.csv, period before or after, dates YYYY-MM-DD, audited kilograms, contaminant kilograms and distinct evidence references. Use only measured quantities. Run **python pilot.py paired-audits.csv** from this folder.
4. Report 100 × total contaminants / total dry stream for both periods and the difference in percentage points. Disclose household count, dropouts, audit coverage, dates and receipts for verified destinations. A before/after pilot alone cannot isolate causation. Where practical add an untreated comparison group.
5. If the pilot has not run, present the published context, model evaluation and pilot plan separately. Claim no local improvement. Disclose prototype development and AI assistance according to event rules. Confirm any restrictions on prebuilt components before the offline round.

## Reviewer demo

Open Local evidence, choose a review budget and compare both queues. Open Photo check → Before & after. Have a reviewer independently judge two real items. Label this a live exercise. Show the published coverage trend and the tonnage discrepancy. Explain which measurements require future collector audits. Never invent a pickup or destination receipt for the pitch.
