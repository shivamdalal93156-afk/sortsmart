# Getting Chalakudy audit evidence remotely

## First request

Send the text below to **secretarycmcchalakudy@gmail.com**. The municipal office lists **0480 2708152**. Ask for the health or sanitation section, the Haritha Karma Sena coordinator and the material collection facility records custodian. [Municipal directory](https://chalakudymunicipality.lsgkerala.gov.in/en/contact)

**Subject — Request for anonymised household dry waste audit records in Chalakudy**

Dear Municipal Secretary,

We are developing SortSmart, a student project on household waste segregation. We want to measure sorting quality without identifying residents. Could you forward this request to the health section or Haritha Karma Sena coordinator?

For Chalakudy Municipality, could you share any existing anonymised dry waste inspection sheets for two comparable collection cycles before and after a documented household awareness or feedback campaign between April 2023 and March 2026? We would appreciate a spreadsheet or redacted report with the campaign date, collection dates, stable anonymous household code if available, audited dry kg including contaminants, contaminant kg, and the definitions or weighing method used. Please indicate missed visits and any changes in material acceptance.

If household weights are unavailable, could you share existing residential route or ward summaries showing audited kg, contaminant kg or inspected and incorrectly sorted bin counts for comparable periods? Facility-only records are also useful if labelled separately with incoming weight, rejects, reasons, and whether commercial loads or old stock are included.

We do not need names, phone numbers, addresses, QR identifiers, photos, or access to any private system. Please omit identifying information. If only an aggregate report is shareable, that would be welcome. Please let us know whether we may cite the aggregate findings in a student presentation and how to credit the source.

If these measurements have never been recorded, would a local supervisor be willing to discuss a small remote pilot using existing collection rounds and weighing facilities?

Thank you,  
Shivam and the SortSmart team

## If records are unavailable

1. Ask the [Kerala Solid Waste Management Project](https://kswmp.org/?p=5468) at **spmukswmp@gmail.com** to route the request to the Thrissur district team. Ask for the Chalakkudy waste characterisation study, sampling sheets and follow-up survey if available. A social impact assessment listing does not guarantee these exist.
2. For existing public records, eligible Indian citizens can check the [Kerala RTI portal](https://rtiportal.kerala.gov.in/rti_public/index.php/guidelines). Confirm the relevant authority is selectable. A fee may apply. Request existing anonymised records only. No request has been submitted. Suggested wording follows.

> Please supply electronic copies of existing residential dry-waste segregation inspection summaries, Haritha Karma Sena audit sheets and material collection facility incoming and reject registers held for Chalakudy Municipality for April 2025 to March 2026. Please include available definitions, dates and records of awareness campaigns. Please redact personal identifiers. Ward or route summaries are sufficient. If these records are not maintained, please indicate which requested records are unavailable.

3. If there are no paired measurements, ask local staff to keep any household key themselves. Agree on the same material stream, equal windows and comparable pickup schedules. The historical audit lists different materials by month, so a January versus February comparison may be misleading. Record audited dry kg and contaminant kg from normal authorised checks. Never have residents open hazardous bags. Collect baseline first. Deliver SortSmart guidance to consenting participants, record when it was delivered, and repeat the audit. If feasible, randomly stagger guidance so a comparable group receives it later. Do not withhold safety instructions.
4. If weighing is unavailable, ask inspectors to record the count of incorrectly sorted bins divided by all inspected bins. This is a separate count-based outcome. Never convert it into kg. An online sorting quiz can test decisions, but cannot establish actual disposal.

## What can be claimed

|Records received|Reportable result|
|---|---|
|Stable anonymous household codes and measured weights for both periods|Matched household contamination change. Only call it a SortSmart pilot if the tool was actually used between periods.|
|Residential route or ward weights only|Aggregate change in that route or ward. Report changes in household mix or collection coverage.|
|Facility weights or sale receipts|Facility rejects or material sold. Rejection may reflect market or operational issues. No household contamination inference.|
|Published results from another intervention|External evidence for the approach. No attribution to this software.|

Use [paired-audits.csv](paired-audits.csv) only for verified paired household weights. Request one aggregate row per home per period. Store nonidentifying evidence references locally. Identify unmatched homes and missed pickups separately, report exclusions, and never fill missing measurements with zeros. Run **python pilot.py paired-audits.csv** from the research directory on the matched subset. The calculation is 100 × total contaminant kg / total audited dry kg in each period, followed by after minus before in percentage points. Pre/post change alone does not establish causation.

## Local evidence reviewed

- [2017–18 state audit, section 3-6, p. 21](https://ksad.kerala.gov.in/wp-content/uploads/2019/09/chalakkudy-17-18.pdf#page=21) records plastic collection in seven of the then 36 wards. This is historical ward coverage.
- [December 2021 report to the National Green Tribunal, section A.2](https://www.greentribunal.gov.in/sites/default/files/news_updates/10021_4.pdf#page=5) describes approximately 80% door-to-door arrangements for dry waste. The denominator is insufficiently specified for matching to later household coverage.
- [2023 municipal and market engineering paper, section 3.2](https://ijcrt.org/papers/IJCRT2305067.pdf) reports waste composition and a facility design. No paired household observations were identified.
- [2023–24 state audit, section 1-65, pp. 70–71](https://ksad.kerala.gov.in/wp-content/uploads/2025/05/Chalakkudy-mun-23-24-1.pdf#page=70) lists 14,300 occupied houses, 83% household use of Haritha Karma Sena and 120,673 kg of sorted plastic handed to an agency. The plastic figure does not establish final recycling. [KSPCB annual reports](https://kspcb.kerala.gov.in/activities/waste-management/solid-waste) report 100% household dry collection coverage for 2023–24. Reach, uptake and sorting quality are distinct.
- [2024–25 state audit, pp. 36–37](https://ksad.kerala.gov.in/wp-content/uploads/2026/05/Chalakkudy-mun-24-25.pdf#page=36) discusses recovery facility machinery. [State audit archive](https://ksad.kerala.gov.in/en/10201-2/) lists additional years. PDF text extraction is imperfect. No public matched contamination series was located in the material reviewed. Unpublished operational records may exist.

## External comparison

[Auckland Council, Onehunga](https://ourauckland.aucklandcouncil.govt.nz/media-centre/2026/september/targeted-onehunga-initiative-cuts-recycling-contamination/) reported 25% then 15% contamination by weight in truck audits. This is a decline of 10 percentage points or 40% relative. The route combined commercial and residential premises. The report supplies percentages, so no individual rows or kilogram totals can be reconstructed. Separately, an [Indian randomized trial](https://doi.org/10.1086/742220) reported increases of 45 percentage points for information and buckets and 60 points for the campaign with reminders under reliable separated collection. This was segregation behaviour, a different endpoint from contamination by weight. Neither programme used SortSmart.
