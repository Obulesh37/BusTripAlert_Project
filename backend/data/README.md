# Shared Master Data

The JSON files in this directory are the version-controlled inputs to Django's
geography and route master tables. Runtime users, operator profiles, buses,
fleets, bookings, and user selections remain database records; they do not
belong in these files.

## Current coverage (2026-12-16)

| Dataset | Records | Coverage |
|---|---:|---|
| Countries | 1 | India |
| States | 2 | Andhra Pradesh and Telangana |
| Districts | 2 | NTR District and Hyderabad |
| Cities | 2 | Vijayawada and Hyderabad |
| Towns | 0 | No sourced records included |
| Villages | 0 | No sourced records included |
| Localities | 2 | Gagan Mahal and Hyderguda, sourced as OSM address labels |
| Bus stops | 2 | Two Hyderabad OSM candidates |
| Route candidates | 0 | No independently sourced bus route dataset available |
| Ordered route stops | 0 | No route memberships available |

This is a small, partial data sample, not statewide coverage. The 11 geography
records are sourced candidates, not administrator-verified master data. Both
stop points have coordinates from their OSM node records; one source node has
an OSM `fixme=precise tag`. Both points therefore require review. No stop is
verified or an approved pickup; no route is eligible or approved.

## Sources and attribution

- State, district, city, locality-address, and bus-stop candidates are from
  OpenStreetMap contributors. Data is licensed under the Open Database License
  1.0 (ODbL): <https://www.openstreetmap.org/copyright>.
- Stable OSM relation/node IDs and per-record links are stored in the JSON
  `id`, `code`, and `provenance`/`gps_provenance` fields. `source_accessed`
  records the retrieval date. The two locality IDs are local stable dataset
  keys because the OSM result supplies address labels rather than separate
  locality feature IDs.
- The India country name and alpha-2 code are sourced from ISO 3166-1:
  <https://www.iso.org/obp/ui/#iso:code:3166:IN>. Use is subject to ISO terms.
- OSM data is community-maintained and not a substitute for state gazettes,
  operator timetables, or administrator verification. Its use here does not
  assert current official boundaries, service status, or route suitability.

The sample deliberately does not claim complete Andhra Pradesh/Telangana
coverage. It contains no sourced APSRTC/TSRTC intercity timetable, no 30
candidate routes, and no 15-stop route. The bundled `sample_gtfs/` files are
synthetic demo fixtures and are not shared master data.

## JSON schema and import

Geography files are lists of records with a stable string `id`, source name,
source URL (`provenance`), access date, license, evidence notes, and explicit
`verification_status: "UNVERIFIED"`. Parent links use those stable IDs
(`country_id`, `state_id`, `district_id`, `city_id`, and optional
`locality_id`). Coordinates are nullable and require separate GPS provenance
when present.

Validate without database writes, then import in hierarchy order:

```powershell
cd backend
python manage.py validate_geography_data
python manage.py import_geography_data
```

Route files use a stable `unique_identifier` and refer to stops by stable
`geography_stop_code`, never by a machine-specific Django primary key:

```powershell
python manage.py validate_route_data
python manage.py import_route_data
```

Route imports are unowned by default. On an isolated local/staging database,
an administrator may explicitly assign every imported route in a reviewed
file to one active, approved operator profile by its exact license number:

```powershell
python manage.py import_route_data C:\path\to\reviewed\routes `
  --geography-path C:\path\to\reviewed\geography `
  --operator-license-number REPLACE_WITH_APPROVED_OPERATOR_LICENSE
```

Replace the final placeholder with the profile's exact license number. Use
this only when every route in that input is genuinely operated by that
profile. Split files by operator or create routes through the operator
workflow when ownership differs. The command rejects unknown, inactive, or
unapproved operators, cross-operator reassignment, and assignment of
administrator-decided or journey-used unowned routes. It never approves or
verifies a route. An administrator must still review all source evidence,
verify the route and every stop, then approve an eligible route.

The validator checks schema, source evidence, duplicate identities,
relationships, coordinates, route-stop references and ordering. Routes with
incomplete stop coverage are reported as candidates and can be imported, but
remain pending/unapproved. The 15-stop and 13-intermediate-stop thresholds are
reported as eligibility criteria and enforced again by the application before
approval or public use.

Imports are transactional and repeat-safe. They update unverified shared
candidates, skip unchanged rows, and preserve administrator verification,
rejection, deactivation, pickup approval, and route approval decisions. They
never mark a record verified or approved. If later authoritative route files
become available, add their provenance and license evidence and validate the
stop references against `geography/bus_stops.json` before import.

## Demonstration-only data

The geography CSV and `sample_gtfs/` content are explicitly marked
demonstration data. They are separate from the JSON shared master candidates.
Use `python manage.py import_geography_csv_demo` or
`python manage.py import_gtfs_demo` only for local UI/API demonstrations; these
commands do not create verified public locations or approved routes.
