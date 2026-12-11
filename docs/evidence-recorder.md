<!-- SPDX-License-Identifier: Apache-2.0 -->

# Read-only Home Assistant evidence recorder

`tools/record_write_evidence.py` implements the offline-development portion of
[evidence and test tooling](hacs-review-14417.md#evidence-and-test-tooling).
It observes an explicitly configured HA instance; it **never executes an action**,
calls an HA service, opens a boiler SDK client, or discovers devices. UI/MCP
actions and physical observations remain separately approved operator work.

**A bounded live rehearsal has completed; no complete hardware claim is validated.**
See the [rehearsal result](#live-rehearsal-status) and
[cached REST timestamp investigation](#cached-rest-timestamp-investigation).
Separate [manual brief HA observations](brief-write-observations.md)
are supporting evidence, not this recorder's output. This tool
does not close the [Phase 1 operator gates](write-validation.md#operator-review-checklist-not-completed-by-drafting-this-document)
or authorize Phase 3. Its synthetic tests exercise local responses and loopback
HTTP only.

## Transport and privacy boundaries

- Only authenticated `GET /api/states/<explicit entity_id>` requests are sent.
  Allowed domains are sensor, number, select, climate. No bulk states, services,
  WebSocket commands, refresh actions, POSTs, redirects, cookies or environment
  proxies are used. The recorder does not increase the integration's boiler poll
  rate. Requests are serialized and bounded by per-request and total timeouts.
- Supply an explicit HTTP(S) HA origin with no credentials, path, query or fragment.
  Prefer HTTPS; on HTTP, the HA token travels in plaintext. Use only an explicitly
  authorized trusted connection. An HA token can have control privileges even
  though this tool does not use them; protect it accordingly.
- The token is read only from `HV_EVIDENCE_HA_TOKEN`, not an argument, plan or
  annotation. Inject it securely without putting its value in shell history,
  source files or published logs. Do not enable HTTP debug logging or traceback
  local-variable dumps. Error output never includes exception/network/input details.
- Private plan, annotations and output must be outside this repository. The
  output directory must not already exist and its parent must already exist.
  Created directory/files use private permissions (0700/0600). Existing paths
  are not overwritten. Keep input files equally private and out of release bundles.
- Only explicitly requested state/attribute fields are retained. Numeric values
  must be finite; enum states must match a configured allowlist. Unknown response
  fields and identifiers are discarded. Schedule observations retain only known
  window/weekday fields; this is not another protocol validator or serializer.
- Known token, origin, hostname and entity IDs are scrubbed from output; private
  free-text notes receive additional best-effort redaction of common identifiers.
  **Heuristic redaction is not a privacy guarantee.** Do not put secrets or
  identifying details in metadata, aliases, criteria, or notes. Arbitrary names,
  addresses and installation details cannot all be detected reliably.
- The public `summary.md` candidate deliberately omits metadata, state values,
  action arguments and all free-text notes. It contains only the procedure ID,
  counters and criterion statuses plus a template to complete manually. Human
  evidence and privacy review are mandatory before copying any record into docs.

## Configure a private plan

Use the existing project `.venv` (aiohttp is already a dependency). Create a plan
outside the repository with this exact schema. The example is **synthetic**, not
an approved operation or a promise that these entity IDs exist. Resolve actual
entities and required attributes during the separately authorized rehearsal.

```json
{
  "procedure": "N-4",
  "metadata": {
    "controller_model": "not_verified",
    "firmware": "not_verified",
    "ha_core": "not_verified",
    "integration_version": "not_verified",
    "sdk_version": "not_verified",
    "source_commit": "not_verified",
    "artifact": "not_verified"
  },
  "criteria": [
    "storage", "controller_use", "physical_response", "source_freshness"
  ],
  "signals": [
    {
      "alias": "comfort_target",
      "entity_id": "number.synthetic_comfort_target",
      "kind": "numeric",
      "allowed_values": [],
      "attributes": [],
      "required": true
    },
    {
      "alias": "circuit_mode",
      "entity_id": "sensor.synthetic_circuit_mode",
      "kind": "enum",
      "allowed_values": ["automatic", "continuous comfort heating"],
      "attributes": ["raw_value"],
      "required": true
    }
  ]
}
```

Metadata keys are mandatory, but the recorder cannot verify their truth; replace
`not_verified` from the installation/artifact worksheet before an evidence run.
Use non-identifying artifact descriptions rather than local paths or private URLs.
Claims and exact transition/criteria definitions live in the approved private run
sheet and [procedure specification](write-validation.md), not in inferred state
changes. Add required lifecycle criteria such as `expiry` or `target_persistence`
where material; none may be silently waived. At least the four criteria shown
are required. A criterion not observed keeps the run inconclusive.

There must be 1–16 signals, with unique lowercase aliases and at least one required
signal. `kind` is `numeric` or `enum`; numeric allowlists must be empty and enum
allowlists nonempty. Enum labels are explicit lowercase text, not guessed from
localized names. Allowed attribute names are:

`raw_value`, `minimum`, `maximum`, `increment`, `mode_id`, `program`, `temperature`,
`current_temperature`, `hvac_mode`, `preset_mode`, `unit_of_measurement`.

Requested missing or invalid attributes on required signals count as gaps. Only
ask for attributes the actual entity exposes. For example, HA number entities do
not necessarily expose `minimum`/`increment` under these names; use the matching
setting-readback entities if those observations are needed. Program values should
come from the readback sensor's `program` attribute. A sensor state `active` means
program applicability, not comfort demand.

## Run an explicitly authorized read-only session

After separate authorization, with the token securely present in the environment:

```bash
.venv/bin/python -B tools/record_write_evidence.py \
  --plan /path/to/private/plan.json \
  --ha-url https://ha.example.invalid:8123 \
  --annotations /path/to/private/annotations.jsonl \
  --output-dir /path/to/private/new-run \
  --duration 600 --interval 30 --timeout 10 --stale-seconds 90 \
  --allow-ha-read
```

Replace placeholders with approved configuration; the example hostname is not a
default. The annotation file may initially be absent or empty. A pure read-only
rehearsal has no action/criterion pass reports and is correctly **inconclusive**
as hardware evidence. Inspect whether required sources/attributes are available
and whether their timestamps support the planned observations.

Bounds: duration 1–86400 seconds, interval 1–3600 seconds, request timeout 0.1–60
seconds, and stale threshold 1–86400 seconds. At most 10000 planned state requests
and 10000 annotation events are accepted. Plans/annotations are limited to 256 KiB,
each HA response to 256 KiB, and `record.jsonl` to `--max-bytes` (16 KiB–10 MiB,
default 8 MiB). A reserved footer preserves termination information at the output
budget. Summary size is separately bounded by the finite criterion/template schema.
HTTP failures are recorded as gaps; there is no explicit retry or reauthentication
loop beyond the next scheduled observation. Stop to investigate repeated failures.

## Add operator annotations without executing actions

Recorder **version 2** implements the common
[show → approve → act → operator readback → verified closure procedure](observation-procedure.md).
Use the [private run sheet](write-run-sheet.md) for every route/class. Version 1
manual/free-text annotations are preserved as history, not silently upgraded to
version 2 readiness. The recorder still cannot execute or schedule any action.

During an approved run, append one JSON object **with a terminating newline** per
event to the private annotation file. Do not edit previously consumed bytes.
Incomplete trailing lines wait until the next read and prevent review readiness
if still incomplete at termination. Truncation, prefix rewriting, invalid events,
backward event times or timestamps outside the current run stop recording.

Every event requires UTC `time`, `kind`, and `note`. Record events in nondecreasing
event-time order, between the run start and ingestion time. Use real current UTC
timestamps, not the examples below. Event time and ingestion time are both saved;
monotonic elapsed time orders recorder events even if wall-clock time changes.

Kinds: `proposal`, `approval`, `action`, `operator_readback`, `closure`, `context`,
`unexpected`, `criterion`, `stop`, plus legacy `controller_ui`/`physical` notes.
Legacy free-text notes cannot satisfy structured controller/physical readback gates.
Private notes are not copied into the public candidate. Keep them non-identifying.

```json
{"time":"2026-12-09T12:00:00Z","kind":"proposal","note":"Synthetic schema example: card shown with current value, exact change, limits, observations, bounds and recovery.","service":"number.set_value","target_alias":"comfort_target","arguments":{"value":20.5},"previous_value":20.0,"previous_observed_at":"2026-12-09T11:59:59Z","previous_source":"ha_state","readback_deadline":"2026-12-09T12:01:40Z","restore_required":true,"restore_deadline":"2026-12-09T12:02:00Z","restoration_run":"N-4-synthetic-restore"}
{"time":"2026-12-09T12:00:05Z","kind":"approval","note":"Synthetic example: operator explicitly approved this shown test and its linked restoration."}
{"time":"2026-12-09T12:00:10Z","kind":"action","note":"Synthetic action executed separately through HA; this recorder did not execute it.","service":"number.set_value","target_alias":"comfort_target","arguments":{"value":20.5},"action_result":"accepted"}
{"time":"2026-12-09T12:00:40Z","kind":"operator_readback","note":"Synthetic example of a configured-target portal report; refresh time unavailable.","target_alias":"comfort_target","source":"vendor_cloud","source_time":null,"observed_value":20.5,"result":"observed"}
{"time":"2026-12-09T12:01:00Z","kind":"operator_readback","note":"Synthetic example: no discriminating physical observation; do not infer one from portal value.","target_alias":"comfort_target","source":"plant_observation","source_time":null,"observed_value":null,"result":"not_observed"}
{"time":"2026-12-09T12:01:51Z","kind":"closure","note":"Synthetic example: restoration action recorded in the separate referenced run; original independently read back.","restoration_run":"N-4-synthetic-restore","restoration_result":"verified","restored_value":20.0,"verified_at":"2026-12-09T12:01:50Z","verification_source":"sdk_read"}
{"time":"2026-12-09T12:01:55Z","kind":"criterion","note":"Synthetic example: physical observation missing; this example cannot become review-ready.","criterion":"physical_response","result":"not_observed"}
```

Examples are schema demonstrations, not completed observations. An action record
requires the service's exact supported argument keys, a configured signal alias,
and `action_result` of `accepted`, `refused`, `unknown`, or `unchanged`. For the
program service, record `circuit`, `kind`, `program`, `expected`, `preview_only`;
actual `device_id` is not retained. For climate record only the single supported
argument (`temperature`, `hvac_mode`, or `preset_mode`) or an empty object for
turn-on/off. The recorder interprets this as data only; it has no execution API.

Only one separately approved action is allowed per run. A `proposal` records the
shown current native value/source/time, exact service/alias/arguments, absolute
readback/restoration bounds and restoration-run reference. Its previous observation
must not be later than presentation; readback deadline must be later. Approval
must follow that proposal, and the action must match its service, alias and
arguments exactly and precede its deadline. A new proposal invalidates prior approval.
The tool records operator claims; it cannot attest that the card was truly shown.

`operator_readback` requires a configured signal alias, actual observed native
value (or null for not observed), `result`, and source. Controller sources are
`controller_ui`, `room_unit`, `vendor_cloud`; physical sources are
`plant_observation`, `physical_measurement`. HA/SDK reads are not human readback.
Record the actual observation time in `time`, plus source-provided sample/refresh
time in `source_time` or null when unknown. Ingestion time is saved separately.
Unknown refresh time does not prove freshness; justify the separate freshness
criterion honestly. Known pre-action source times, late readbacks and readbacks
after closure do not satisfy readiness. Controller readback must concern the
action's target alias. A contradiction stops the run failed.

A second action, including restoration, needs a new run. The original run's
`closure` links that restoration reference and reports result (`verified`,
`unknown`, `failed`), restored native value, verification time and source. For
read/verification sources, use `ha_state`, `sdk_read` or any above source. The
linked run must match the proposal, restored value must equal the captured
original, and verification must be after the action and within the approved
restoration bound. Missing, wrong-value, late or unknown verification cannot
make the record ready; failed restoration stops failed. The referenced record
must be inspected by a human: the recorder does not load/attest its contents.

An explicitly approved retained final configuration can declare
`restore_required:false`, with `restore_deadline:null` and `restoration_run:null`,
before approval. Explain that exact final-state decision in the card/note; it
does not authorize ignoring an existing restoration request or waiving criteria.
Otherwise restoration is required. An
unknown/refused/unchanged result stops this changed-write procedure inconclusively;
never use a later matching state to turn a lost response into a verified write.
No-change route procedures can still use the private observations for review,
but do not get a changed-write readiness result.

Criterion results are `observed`, `contradicted`, or `not_observed`. All configured
material criteria must be observed for review readiness; the tool has no automatic
"not applicable" waiver. Omit optional criteria only when the approved procedure
declares them nonmaterial before execution. Record reasoning for freshness,
expiry, persistence and physical corroboration, not checkmarks without evidence.
An `unexpected` event or contradiction stops with **failed**. `stop` ends the
session; Ctrl-C/cancellation preserves the private footer where possible.

## Interpret results and freshness

`record.jsonl` streams a start record, observations, operator annotations, and an
end record. It retains typed allowlisted values and sanitized private notes;
it is still private. `summary.md` is a structural publication candidate only.

- **ready_for_review:** shown proposal, explicit approval, one exactly matching
  accepted action, timely structured operator controller and physical readbacks,
  linked verified restoration (or explicit approved retention), every criterion
  marked observed, no required
  read/attribute gaps, and a normal/operator-stop ending. This is **not validated**;
  a human must assess the actual evidence and the procedure's material claim.
- **inconclusive:** no write (rehearsal), missing evidence, gaps, uncertain action,
  partial input, recorder error, interruption or unfulfilled criteria.
- **failed:** unexpected effect, contradicted criterion/readback, or reported failed restoration.

The footer and public candidate include procedure-step completeness independently
of criterion reports. Generic positive notes cannot fill missing protocol steps.

Exit code is 0 only for `ready_for_review`, otherwise 2. Do not automatically retry
a session or action based on exit status. Review failed/inconclusive private
records; approved follow-up observations or fixes require their own run plan.

Observation status separates valid, missing, unavailable, invalid and read_failed.
`last_reported` produces `recent_ha_report`, `cached_ha_report`, `old_ha_report`,
`clock_conflict` or `unknown`. Repeated identical HA report timestamps are cached
observations, not fresh measurements. `last_updated`/`last_changed` are retained
only as HA metadata. None of these timestamps proves a new boiler measurement;
record source-level freshness using controller UI or other available evidence.
Missing HA timestamp fields remain unknown rather than fabricated. Reported room
values can be stale despite successful HA and device HTTP requests.

Output/read-size/error limits never create a hardware pass. Summary and notes do
not prove that no live POST happened elsewhere; use existing offline wire tests
for the recorder/integration's software no-write assertions.

## Offline validation

```bash
HVCLIENT_LIVE=0 .venv/bin/python -B -m pytest -q tests/test_record_write_evidence.py
.venv/bin/python -m ruff check tools/record_write_evidence.py tests/test_record_write_evidence.py
```

Tests use fake clocks/readers and synthetic annotations, plus local loopback
HTTP handlers to check exact GET routes, authentication errors, response bounds
and redirect refusal. They do not contact a real HA instance or boiler, execute
services, or establish physical heating behavior. Live source freshness remains
an outstanding Phase 2 gate, separate from offline test success.

## Live rehearsal status

On **2026-12-11**, the operator authorized a bounded read-only rehearsal and
supplied private HA origin/token files. The token was injected into the recorder's
environment without displaying it. This was actual repository-recorder output,
not an MCP snapshot or SDK read. Private run reference: **REHEARSAL-1**.

| Item | Recorded result |
|---|---|
| UTC start / end | 19:20:56.930486 / 19:22:56.938842 |
| Bounds | 120 seconds, 30-second interval, 10-second request timeout, 90-second stale threshold |
| Reads | 16 valid samples: four each for comfort target, reduced target, runtime mode and regulation |
| Read/attribute gaps | 0; this counter does not mean source freshness passed |
| Values reported throughout | Comfort 20.0 °C, reduced 18.0 °C, continuous comfort mode (raw 3), comfort regulation (raw 1) |
| Freshness labels | 2 recent, 4 cached, 10 old HA reports |
| Report timestamp progression | None of the four entities' report timestamps advanced during the run |
| End / outcome | Normal duration stop after 120.01 seconds; **inconclusive** as write evidence, recorder exit code 2 |
| Actions / annotations | None; no service calls, refresh requests or boiler writes |

Comfort-target report age increased from about 253 to 343 seconds; reduced-target
report age from about 13,534 to 13,624 seconds. Runtime mode/regulation report ages
increased from about 2.25 to 92.27 seconds. These are **HA report ages**, not proof
of controller sample age or failed controller polling. Unchanged entity reports
need not establish a new device sample. Do not infer fresh polling from successful
GETs or stable values, or infer a fault from timestamps alone.

**Tooling connection and bounded recording are demonstrated.** Entity values and
required attributes are available, but the fresh-source observation gate remains
open. The no-write outcome/exit code is expected and not a transport failure.
Before a changed-write acceptance run, establish appropriate freshness provenance
or explicitly document the limitation; do not force-refresh, alter polling or
repeat/extend live access without separate authorization.

Earlier MCP/SDK observations remain separate manual evidence. This rehearsal
does not validate an HA write route, controller display, physical response,
lifecycle behavior or the full retained claims. Credentials and raw artifacts
remain private; revoke the test token when testing is finished. No publication
or release is authorized by this record.

### Cached REST timestamp investigation

The operator authorized follow-up investigation on 2026-12-11. **FRESHNESS-1**
performed four state GETs and one read-only `/api/template` POST, using only the
same four entities. The template read their live `last_reported` properties;
it invoked no service, state setter, device refresh or SDK write. Private results
were saved separately, without altering REHEARSAL-1.

HA Core [2026.12.1 state serialization](https://github.com/home-assistant/core/blob/2026.12.1/homeassistant/core.py)
caches `State._as_dict` and `as_dict_json`. Its unchanged-state branch updates the
live `last_reported` field and timestamp cache, but does not invalidate those
serialized representations. The
[REST state GET](https://github.com/home-assistant/core/blob/2026.12.1/homeassistant/components/api/__init__.py)
returns `state.as_dict_json`. Thus a REST `last_reported` can lag the live property
even while unchanged entity reports continue. The integration inherits the
[coordinator](https://github.com/home-assistant/core/blob/2026.12.1/homeassistant/helpers/update_coordinator.py)
default `always_update=True`; callbacks write entity state on successful updates.
This code explanation is corroborated by the installed HA comparison:

| Signal | REST last reported (UTC) | Live last reported (UTC) | Live report age at 19:25:49.155424 UTC |
|---|---|---|---|
| Comfort target 20.0 °C | 19:16:44.086283 | 19:21:44.092655 | 245.06 seconds |
| Reduced target 18.0 °C | 15:35:23.097035 | 19:21:44.092711 | 245.06 seconds |
| Runtime mode, continuous comfort | 19:20:54.763501 | 19:25:24.765546 | 24.39 seconds |
| Regulation, comfort heating | 19:20:54.763597 | 19:25:24.765583 | 24.39 seconds |

Values matched across REST and live reads. These findings demonstrate newer live
HA reports, not every controller poll or independently timed device samples.
Parameter report ages fit the integration's 300-second cadence; runtime ages fit
its 30-second cadence. A shared 90-second threshold is unsuitable for interpreting
unchanged 300-second parameter reports as polling failures.

**Interpretation correction:** REHEARSAL-1's 2 recent / 4 cached / 10 old labels
remain accurate descriptions of its **serialized REST fields**, not evidence
that live reporting stalled. Keep its raw output and inconclusive no-write outcome;
do not rewrite it or retrofit companion timestamps to individual old samples.

For future acceptance runs, separately capture bounded, explicitly authorized
live-property timestamp companions with alias, value, request/observation time,
and source. Use cadence-appropriate limits and require post-action corroboration
where material. The recorder currently reads only REST states and does not collect
this companion automatically. Neither a later live report nor a new HA timestamp
alone proves fresh controller data, physical response or write success. Do not
add force updates, refresh services or deployment changes to manufacture freshness.
The REST limitation is understood; run-specific freshness evidence remains required.

### First attempted recorded write session

The later explicitly approved select-route mode test is documented in
[brief-write-observations.md](brief-write-observations.md#later-select-route-observation-with-recorder-failure).
The private action driver passed scheduler deadlines with `+01:00` offsets to a
schema requiring UTC. The recorder stopped `recorder_error` after five valid reads,
before capturing the action. The HA change, operator FR35 report and verified
restoration remain separately recorded supporting evidence, not recorder success.
Keep the failed raw output. Normalize scheduler offsets to UTC and validate the
annotations before any action; a stopped recorder must block future recorded actions.
No corrected hardware replay was approved or performed as part of that fix.

### Separately approved corrected recorded session

The operator subsequently approved a fresh select-route test after a new baseline;
see the [corrected run](brief-write-observations.md#corrected-recorded-select-route-test).
UTC-normalized proposal, approval, action, operator-report context and verified
closure were captured. The recorder stopped normally after 120.01 seconds with
60 valid samples and zero read/attribute gaps, **without recorder_error**.
The previous failed run remains unchanged. This new run is still **inconclusive**:
the operator supplied FR35 mode corroboration without exact observation/sample
times or a physical report, so its context is not a fabricated structured readback.
The footer retains missing material criteria. Original mode/targets and later
runtime return were independently verified; the guarded timer was removed.

### Recorded numeric target session

A separately approved [comfort-target number test](brief-write-observations.md#recorded-comfort-target-number-test)
captured UTC proposal, approval, action, SDK-corroborated storage criterion,
operator cloud-report context and verified closure. It ended normally at operator
stop after 90.10 seconds with 60 valid samples and zero read/attribute gaps.
Original target, mode and reduced target were verified, and the fallback timer
was removed. Exact operator observation/refresh times and physical observations
were not supplied; context is not fabricated structured readback. The footer is
**inconclusive**, with storage observed but remaining material criteria missing.

### Recorded storage-only curve session

The separately approved [underfloor-slope smoke test](brief-write-observations.md#recorded-storage-only-underfloor-curve-test)
captured proposal, approval, action, observed storage criterion, exact cloud-report
context and verified linked closure. The recorder ended normally at operator stop
after 100.12 seconds with 66 valid samples and no read/attribute gaps. Original
slope/profile/peer/mode/targets were verified and the fallback removed. It remains
**inconclusive for full curve acceptance**: absence of useful demand was known,
and controller calculation, physical response and lifecycle behavior were not
validated. A storage-only objective does not waive the recorder's material gates.

### Recorded full daily-program session

The separately approved [daily-program test](brief-write-observations.md#recorded-daily-program-storagedisplay-test)
captured proposal, approval, full-program action/expected arguments, observed
storage criterion, private cloud-report context and verified full original closure.
It ended at operator stop after 110.12 seconds with 72 valid samples and zero
read/attribute gaps. The fallback restored before an early-restoration attempt;
the lock blocked duplicate action and the timer was removed after verification.
Household windows/full documents remain private. The report arrived during
restoration with actual observation/refresh time unknown; no structured timing
was fabricated. The footer remains **inconclusive** for full program acceptance:
permanent comfort was retained and natural automatic boundaries, physical response
and lifecycle behavior were not tested.

### Recorded DHW target session

The separately approved [DHW target test](brief-write-observations.md#recorded-dhw-target-number-test)
captured proposal, approval, action, observed storage criterion, exact cloud-report
context, verified linked restoration and stop. It ended normally at operator stop
after 100.10 seconds with 66 valid samples and zero read/attribute gaps. Original
target, cylinder applicability, inactive peer, mode and room targets were verified;
the fallback timer was removed. No charging/physical report or actual observation/
refresh times were supplied. The footer remains **inconclusive** for full DHW
acceptance; storage/display evidence does not establish charging or lifecycle use.

### Recorded reduced-target session

The separately approved [reduced-target number test](brief-write-observations.md#recorded-reduced-target-number-test)
captured proposal, approval, action, observed storage criterion, exact cloud-report
context, verified linked restoration and stop. It ended normally at operator stop
after 100.12 seconds with 66 valid samples and zero read/attribute gaps. Originals
and unchanged comfort/mode/profile/slope/DHW context were verified, and the timer
was removed. Actual observation/refresh times and physical observations were not
supplied. The footer remains **inconclusive** for full acceptance: permanent comfort
was retained, so reduced-phase target use, physical response and lifecycle behavior
were not tested.
