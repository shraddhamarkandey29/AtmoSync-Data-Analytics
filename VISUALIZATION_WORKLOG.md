# AtmoSync visualization work log

This log tracks the visualization-only delivery in dependency order. A task is
marked complete only after its stated outcome is in place.

## Task 1 — Map the existing visualization flow

**Status:** Complete

- Apache Superset 6.1.0 is already containerized, with the Snowflake SQLAlchemy
  driver pinned in the Superset image.
- `scripts/deploy.ps1` registers the five supplied Snowflake views and checks
  read access before saving the connection.
- The current dashboard builder reads PostgreSQL marts; it does not yet use the
  Snowflake datasets.
- The local `.env` exists and is Git-ignored. Its Snowflake password is still a
  placeholder, so no Snowflake connection has been registered from this
  checkout yet.
- An untracked `.vscode/` directory was present at the start and is outside this
  task's changes.

**Outcome:** The visualization flow was mapped before changing the connection
or dashboards.

## Task 2 — Connect Superset to Snowflake

**Status:** Complete

- Added a visualization-only Docker entry point so Superset can run without
  starting the Kafka, API, worker, or PostgreSQL marts.
- Extended registration to support Snowflake-only mode and keep the Snowflake
  connection read-only.
- Added a separate ignored `.env.visualization` configuration for the supplied
  Snowflake credentials and generated Superset secrets.
- Isolated the new deployment after finding existing metadata (six dashboards,
  46 charts, two connections, and one user). Its database volume remains
  untouched.
- The Snowflake account is configured using the identifier from the supplied
  account hostname.
- The original project was left stopped after its stored database password
  differed from the local `.env`; its metadata volume was preserved.

**Completion evidence:** Superset reports `access_check: passed` for all five
views and exposes them as datasets in the isolated `AtmoSync Snowflake`
connection. The original Superset metadata volume is unchanged.

## Task 3 — Build the Snowflake dashboard

**Status:** Complete

The registered schemas contain aggregate weather and shipment summaries. They
do not include timestamps, container identifiers, live telemetry, market
prices, or reroute recommendations, so this dashboard will describe the
available shipment, risk, weather, and zone summaries without presenting them
as real-time arbitrage signals.

### Profile findings

- `SHIPMENT_OVERVIEW` is a single summary row: 14,398 records across 6 unique
  shipments; 13,050 trainable, 1,195 incomplete, and 1,348 guardrail records.
- `CITY_WEATHER_SUMMARY` has 21 city rows across 8 countries, with no nulls in
  the profiled fields. `COUNTRY_WEATHER_SUMMARY` has 8 country rows.
- `SHIPMENT_RISK_SUMMARY` has four rows for risk codes 0, 1, 2, and one row
  without a risk code. The dashboard will retain that missing category as
  “Unclassified.”
- `SHIPMENT_ZONE_SUMMARY` is one wide row with nine zone averages and no unit
  column.
- None of the supplied views has a time field, so trend charts are not
  appropriate for this source set.

### Planned visual treatment

- One headline KPI and a shipment-count bar that keeps related measures in one
  query.
- A risk mix donut and compact risk detail table.
- A country temperature heatmap, city weather bubble chart, cargo-zone bar, and
  country record treemap.
- Clear source descriptions, stable natural titles, and a note that aggregates
  do not provide live shipment or arbitrage signals.

**Completion evidence:** The published dashboard is available at
`/superset/dashboard/shipment-climate-overview/` with 8 panels across 7 chart
types: KPI, horizontal bar, donut, detail table, heatmap, bubble, and treemap.
The render review confirmed the shipment KPI and Snowflake-backed quality and
risk summaries loaded. The corrected city bubble chart no longer shows the
previous metric error. All five supplied Snowflake views are represented,
along with four lightweight virtual datasets for chart-ready reshaping.

**Load reduction:** The prior layout had 12 charts. The new layout has 8
panels, uses row limits suited to the small summaries, skips unchanged virtual
dataset metadata refreshes, and runs the detailed profile only with `-Profile`.
The `-SkipRegistration` path applies chart-only edits directly to the running
Superset service, without restarting containers or reconnecting to Snowflake.

## Task 4 — Document operation and handoff

**Status:** Complete

**Completion evidence:** The README and this log describe how to start the
visualization stack, open the dashboard, and understand that refresh is manual
with a five-minute Superset data-query cache.

## Task 5 — Update Superset admin password

**Status:** Complete

The `rushi` Superset admin password was reset in the isolated metadata
database. The local ignored `.env.visualization` was updated to match; the
password value is not recorded in tracked files.

**Completion evidence:** The Superset password reset command completed
successfully.

## Task 6 — Share the dashboard over the private network

**Status:** Stopped at user request

- The LAN bind was briefly applied; the user then asked to stop and not expose
  the dashboard. The LAN binding was reverted, and the README instructions for
  LAN access were removed.
- The Compose port is restored to localhost; no shareable network endpoint is
  being provided.

**Completion evidence:** Superset health returned HTTP 200 at `127.0.0.1:8091`;
the host's Wi-Fi address refused TCP connections on port 8091. Docker reports
the service published on `127.0.0.1:8091` only.

## Task 7 — Prepare a secure public deployment package

**Status:** Complete — deployment package prepared; public host not provisioned

- Analysis confirmed the dashboard can be rebuilt on a fresh host from the five
  Snowflake views; the current local metadata volume is not part of the
  repository and should not be copied to a public server.
- The planned public topology uses a single Linux host, Caddy HTTPS, Superset
  login, private metadata/cache services, and the existing Snowflake read-only
  registration path.
- Local Superset remains loopback-bound. No public host, DNS record, or cloud
  resource has been provisioned.
- Added a public Compose overlay, Caddy HTTPS reverse proxy, private environment
  template, deployment validator/script, and a Linux VM runbook. `.env.public`
  remains ignored and absent from this checkout.
- The runbook creates a signed-in HTTPS team experience. It does not grant the
  anonymous Public role access and accurately describes the Snowflake data as
  aggregate summaries rather than live telemetry or arbitrage signals.

**Verification:** Six environment-validator tests and Python compilation pass.
The Compose merge and ports were checked with a temporary fake environment:
Superset is bound to `127.0.0.1`, Caddy publishes TCP 80/443 and UDP 443, and
the metadata database and Redis publish no host ports. Bash syntax and Caddyfile
syntax were validated in isolated tool containers. A further image-based
Superset runtime-config check could not run because Docker Desktop denied local
Docker API access during this pass. The public `up` command was not run; TLS,
DNS, and viewer sign-in require a real host and domain.

## Git handoff

No commit or push will be made without the user's approval.
