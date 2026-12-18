# Stage 3 - Geography Master

Stage 3 maintains the verified geography hierarchy:

`Country -> State -> District -> City/Town/Village -> Locality -> Bus Stop`

**Status: BLOCKED for complete real-world geography.** The hierarchy, evidence
fields, admin verification workflow, APIs, and import tooling are implemented
and tested. The bundled records are only a small candidate sample: there are
no administrator-verified bus stops, and the available locations do not
provide complete authoritative coverage.

## Data rules

- No real-world coordinates or locations are created unless an authoritative source supplies them.
- Source URLs must use HTTP or HTTPS.
- Coordinate-bearing records require separate GPS provenance and source names.
- Public APIs expose only active, administrator-verified records with verified parents.
- Admin edits reset verification decisions and require re-verification.
- Rejected records are inactive and excluded from public APIs.

## Local data

Place sourced JSON in `backend/data/geography/`:

- `countries.json`
- `states.json`
- `districts.json`
- `cities.json`
- `towns.json`
- `villages.json`
- `localities.json`
- `bus_stops.json`

The tracked candidate files currently contain 1 country, 2 states, 2
districts, 2 cities, 2 localities, and 2 bus stops. Coverage is limited to
Hyderabad and Vijayawada; towns and villages are empty. This is not complete
statewide coverage. The names and stop points are sourced from ISO 3166-1 and
OpenStreetMap (ODbL), with source IDs, per-record source links, licenses,
retrieval dates, and coordinate provenance recorded in each JSON record.
OSM is community-maintained; the points remain unverified candidates and one
OSM stop contains a `fixme=precise tag`. See [the data README](../backend/data/README.md)
for counts, attribution, limitations, and the per-record source details.

Parent relationships use stable JSON IDs, not Django primary keys. Records
include explicit `UNVERIFIED` status, source-access dates, and license details.
Unknown coordinates remain null. No real-world record is considered public
master data until an administrator checks the source, confirms its parent
hierarchy, and records verification evidence in Django.

## Commands

```powershell
Set-Location backend
python manage.py validate_geography_data
python manage.py import_geography_data
```

Validation is read-only and checks source evidence, IDs, duplicate records,
parent references, and coordinate ranges. Imports run transactionally and
repeat-safely; they skip administrator-controlled decisions and do not set
verification or pickup-approval flags.

## APIs

- `GET /api/v1/geography/countries/`
- `GET /api/v1/geography/states/`
- `GET /api/v1/geography/districts/`
- `GET /api/v1/geography/cities/`
- `GET /api/v1/geography/towns/`
- `GET /api/v1/geography/villages/`
- `GET /api/v1/geography/locations/`
- `GET /api/v1/geography/stops/`
- `GET /api/v1/geography/pickup-points/`
- `GET /api/v1/geography/search/?q=<query>`

Public lists support `search`, parent IDs, `kind`, `page`, and `page_size` where applicable.

Only authenticated administrators may create, update, verify, or reject records through `/api/v1/geography/admin/`.

For UI demonstration only, `python manage.py seed_geography_demo` creates 15 visibly synthetic records in each geography category. The isolated `GET /api/v1/geography/demo/` endpoint returns these unverified records and does not change verified public lists or booking choices.

The bundled `backend/data/geography/geography_telangan_andhra_pradesh.csv` is also explicitly demo-only data. Import it with `python manage.py import_geography_csv_demo`. Its `source_type` is retained on every geography model, and its bus stops are available as unverified candidates in the `csv_stops` collection returned by the demo endpoint. They are excluded from public verified geography and approved pickup APIs; their blank coordinates remain blank.

The shared JSON set currently contains **0 verified bus stops**. Its two OSM
bus-stop records are not approved pickup points. The demo CSV is not an
authoritative substitute for verified shared data.

Authenticated passengers may save a selection of two such CSV candidates with:

```text
GET  /api/v1/bookings/journey-requests/
POST /api/v1/bookings/journey-requests/
```

The POST body contains `pickup_stop` and `destination_stop` database IDs. Requests are stored per user in SQLite and listed only to their owner. A CSV candidate selection is explicitly marked as a demo journey request, not a booking. Verified journey selections require both stops to be administrator-verified and approved pickups.

The endpoint rejects requests from non-passenger roles and returns the existing
saved request when the same passenger repeats the same ordered stop pair. This
is an idempotent saved selection; it does not reserve a seat or create a ticket.
