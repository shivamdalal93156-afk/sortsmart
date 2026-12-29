# SortSmart · Chalakudy
From household waste to measurable environmental impact.

[Round 1 application and local findings](research/Round-1.md) · [Model documentation](MODEL.md) · [Public evidence page](http://127.0.0.1:5173/#/Evidence)

## Hosted application

[Open SortSmart](https://sortsmart-chalakudy.vercel.app/) · [Public photo check](https://sortsmart-chalakudy.vercel.app/#/Evidence)

Vercel builds the React client and serves FastAPI under /api. Production uses a separate Neon Postgres database via psycopg2. The first invocation acquires a database lock to initialise the schema. Supply DATABASE_URL, ADMIN_EMAIL, ADMIN_PASSWORD and a strong JWT_SECRET as production secrets. Never commit environment files. The ONNX graph is exported from the same checkpoint as the local PyTorch model. From backend run **python -m training.export DATA** with the original data and ONNX installed. It checks the output against PyTorch on a held-out photo.

The public checker processes single-item images in memory. Signed-in scanner images are stored in the database. Avoid personal or identifying images. Services are subject to free usage limits. Collection tasks are internal requests to staff enrolled by the project administrator. There is no municipal dispatch integration. Operators must confirm local acceptance rules and pickup schedules before onboarding.

## Run the installed real-data workspace

Use PowerShell in this folder. The launcher checks the dedicated local database cluster and starts missing services.

```powershell
.\start.ps1
Select-String -Path backend/.env -Pattern '^ADMIN_PASSWORD='
```

Open [Route check and local evidence](http://127.0.0.1:5173/#/Evidence). No credentials are required there. The public photo check performs inference in memory. The signed-in household scanner stores photos privately. Avoid identifiable images. Read [the research and novelty assessment](research/Innovation.md).

The installed administrator is admin@sortsmart.local with the locally generated password shown by the command above. Keep .env private. Real mode starts with municipal ward names and no resident data. Schedules remain unconfirmed. No external pickup service is connected. Only enter authorized real observations. The old test database is isolated. Automated demo fixtures remain for regression testing only.

## Clean installation

Use Python 3.12–3.14, PostgreSQL 16+ and Node 22.12+ with npm. Tested here with Python 3.14, PostgreSQL 18 and Node 24. Create an empty PostgreSQL database with a dedicated owner. In PowerShell from this directory run

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_hex(32)); print(secrets.token_urlsafe(18))"
```

Put the two generated values into JWT_SECRET and ADMIN_PASSWORD respectively. Set DATABASE_URL to your own postgresql+psycopg2 connection string. The local .env overrides shell settings. Keep it out of deployments. Start the backend in this terminal.

```powershell
python -m alembic upgrade head
python -m app.seed
python -m uvicorn app.main:app --host 127.0.0.1 --port 8018
```

Start the frontend in another terminal from SORTSMART.

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev -- --host 127.0.0.1 --port 5173
```

The Vite proxy connects /api to 8018. For separate hosting use frontend as Vercel root, build with npm run build, output dist, and set VITE_API_URL to the HTTPS API URL ending in /api. Use backend as Render root, install requirements, run migrations and seed once and use the Procfile command. Set FRONTEND to the exact web origin. That separate-host configuration is optional and untested. The current deployment uses the root vercel.json.

## System and evidence boundaries

React, TypeScript, Router, Axios, Tailwind and Recharts consume FastAPI. SQLAlchemy and Alembic manage relational records and private JPEGs. No hardware or mapping service is required. bcrypt hashes passwords. JWT bearer sessions last eight hours in session storage. Public registration creates households only. API dependencies check roles and household or assignment ownership. Assigned workers see pickup addresses while the task is active. The local single-process throttle permits 20 login, registration, image or assistant requests per route and IP per minute.

Use separate databases for demo and real mode. Seed binds each database to its mode. Demo includes four example households and 224 synthetic entries. Browser tests create additional demo users. For real mode use a fresh database with MODE=real, ADMIN_EMAIL and ADMIN_PASSWORD (at least 10 bytes), then seed. Verify the 37 seeded wards and replace general example guidance with approved instructions under Rules before onboarding. The separate Evidence page cites KSPCB municipal figures. Local services, collection schedules and compliance status have not been verified. Household weights are self-reports. An admin enters a verification reference and is responsible for checking the receipt. The software does not independently authenticate receipts.

Admin Imports accepts UTF-8 CSV with the header source,day,scope,unit,verified,kind,value. Use ISO dates, one numeric observation per source, day, scope, unit and kind. Kinds are audit, survey, collection, recycling and ward. Require verified=yes as the uploader's attestation. Imports preserve provenance as reference observations and are excluded from transactional statistics. There is no automated detection of synthetic content in an uploaded file.

## Measurements

All weights use kg with three decimal places. The ledger is the denominator. Each tracked batch is locked. One request, pickup and audit per batch. Accepted plus rejected equals the batch. Final destinations share a single mass budget protected by a PostgreSQL row lock. Collection and intermediate MCF / sorting events receive no diversion credit.

|Measure|Definition|
|---|---|
|Sorting accuracy|100 × sum(correct kg) / sum(audited kg)|
|Contamination|100 × sum(contaminants) / sum(audited recyclable stream)|
|Diversion|100 × sum(verified reused + recycled + composted) / sum(generated)|
|Audit coverage|100 × audited / generated|
|Completion|100 × fully completed / all requests excluding cancelled|
|Participation|100 × households with records / households in current filter cohort|
|Reduction|100 × (baseline − current) / baseline, also available per resident using current household sizes|
|Relative change|100 × (current − baseline) / baseline. Rate subtraction is in percentage points.|

The dashboard uses ledger generation dates, including later verification attributed to that batch. The comparison baseline defaults to the immediately preceding equal-length interval. A custom start retains its duration. Zero denominators and missing comparisons display a dash. Periods with fewer logged days can bias results. Current household membership applies to both periods. No causal or carbon savings are asserted.

## Optional AI

The included ten-class scanner and extractive MiniLM assistant work offline without a login to any external service. No API key is required for the core product. Without backend/waste.pt, Scanner reports an unavailable model and saves manual labels. Set LLM_URL to a trusted OpenAI-compatible chat completions endpoint, LLM_MODEL and LLM_KEY to enable the optional assistant. It receives the question, published rules, applicable schedules and role-scoped 28-day aggregate data. No general document ingestion or vector index is included. Obtain approval before routing real household information to a provider.

Download [TrashNet](https://github.com/garythung/trashnet) and extract its material folders under DATA/trashnet. For [TACO](https://github.com/pedropro/TACO) use its download instructions, put annotations.json and the batch folders under DATA/taco, and copy training/taco-map.json into DATA. Review category mappings before training. Unmapped TACO objects are skipped. Add consented local images with DATA/local.csv columns file,label,group, relative paths and exact labels from app/ml/class_mapping.py. Supply DATA/groups.csv with file,group for different images of the same item, scene or capture session. Related frames must share a group. Exact duplicates assigned to different groups stop training. TACO boxes from one frame remain together. Review licenses and class coverage, especially sanitary and hazardous items. Unsupported classes must be labelled manually.

```powershell
cd backend
python -m pip install -r training/requirements.txt
python -m training.train DATA 8
```

The first training run retrieves pretrained MobileNetV3 weights. An approximately 70/15/15 group split reserves the test set. Validation macro F1 chooses the checkpoint. Restart the API to load waste.pt. Admin Imports displays evaluation.json with per-class precision, recall, macro F1, confusion counts and confidence bins. The bundled checkpoint uses validation temperature scaling. See MODEL.md for its exact training recipe. The alternate training command above overwrites the installed model and uses a different evaluation format. Use a separate copy for experiments.

## Verification and next steps

```powershell
cd backend
# Only on an isolated test database with MODE=demo and DEMO_PASSWORD configured
python -m pytest -q
cd ../frontend
npm.cmd run build
cd ..
python -m pip install playwright python-dotenv
python browser_test.py
```

The Chrome smoke test needs local Chrome and both servers on their default ports. Use a dedicated synthetic demo. API tests use rollback transactions. Tested paths include authentication, ownership, manual image feedback, ledger CRUD, pickup, audits, destination caps, empty baselines, CSV validation, role navigation and mobile scanner layout.

**Implemented foundation** — relational persistence, role workspaces, editable guide, quiz progress, pickup tracking, audits, verification, complaints, reference imports, period reports, manual scanner and optional integrations.

**Next phase** — obtain approved local disposal rules, paired household audit records and consented images. Validate on local material and Malay­alam guidance. Expand coaching, independent evidence review and configurable ward alerts. Before public deployment add account recovery, distributed throttling, retention controls, small-group privacy protections, immutable migration snapshots, broader pagination, accessibility and concurrency tests. The current baseline migration creates tables from present ORM metadata. Freeze it before evolving the schema. No connection to Harithamithra or Haritha Karma Sena is assumed.
