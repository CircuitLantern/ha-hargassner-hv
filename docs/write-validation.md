<!-- SPDX-License-Identifier: Apache-2.0 -->

# Recorded write validation: procedures and capability matrix

## Status and scope

**Live-campaign scope update:** the
[focused review plan](hacs-review-14417.md#focused-validation-plan)
now controls test selection and submission readiness. The exhaustive matrix below
is an inventory/software-coverage checklist and a source of detailed recipes,
not a requirement for 71 live tests. Its blanket physical/per-route acceptance
criteria are superseded for the revised class-specific claims; historical records
and recorder outcomes remain unchanged. No physical heating acknowledgement or
hours-long room-temperature response is required for every test.

**Phase 1 specification with read-only HA inventory and operator-confirmed setup;
brief testing/restoration permission recorded; immediate-behavior smoke tests
and subsequent operator-observed mode/target tests recorded on 2026-12-11,
not full write validation. Further tests require explicit
per-test approval and operator plant readback.**
The selected remediation is to retain writes backed by recorded validation, as
described in the [HACS review plan](hacs-review-14417.md). This document inventories
the current implementation and defines procedures to collect that evidence.
Expected behavior below is a hypothesis derived from the code/documentation,
not an observed result. Every new operation starts **pending**.

Coverage includes all **26 write parameter names**, all **18 circuit/mode-ID
combinations**, and all HA write entry points. A procedure family is instantiated
for each named parameter, applicable profile, and entry point; a successful run
on one circuit/profile does not automatically validate another. The objective
is not every possible value or transition pair, nor universal safety or firmware
compatibility. Publish exactly the operations and conditions the records justify.

The [read-only recorder and its offline tests](evidence-recorder.md) implement
Phase 2 tooling. The [bounded live rehearsal](evidence-recorder.md#live-rehearsal-status)
completed with 16 valid reads and no read gaps; source freshness remains unresolved.
The [follow-up investigation](evidence-recorder.md#cached-rest-timestamp-investigation)
confirmed stale REST serialization despite newer live HA reports; future runs need
appropriate timestamp companions and per-action freshness corroboration.
Manual HA/SDK observations below remain separate from recorder output.
No HA connection, boiler read, write, installation,
restart, or publication is authorized by this document. Proposed transitions
must be instantiated and separately approved before execution.

## Installation and artifact worksheet

Complete privately before approving the first batch; publish only non-identifying
technical fields needed to evaluate the claim. Do not infer a controller model
from the integration name or infer current firmware from an old capture.

| Required field | Current status / source to obtain it |
|---|---|
| Controller model and variant | Operator confirms **Smart-HV 35** on 2026-12-10; source is operator identification, not the hard-coded HA model label |
| Current controller-reported firmware | HA device software metadata reports `smart_hv_3.4.0` on 2026-12-10; corroborate at controller and recheck at each run start |
| HA Core version | Authorized system-info read reports **2026.12.1** on 2026-12-10 |
| Installed integration version, SDK version, source commit | Marketplace update entity reports installed revision **`4518037`**; that repository commit declares integration 0.4.0 and SDK distribution 0.1.0. Installed SDK version and deployed file identity not independently verified |
| Installed artifact provenance | Installed-component export **exactly matches `4518037`**, not tag `0.4.0`; operator confirms Core restart after last update and no later edits. See [resolution](installation-verification.md#resolution--2026-12-11). Original installation date unknown; no new deployment/restart performed |
| Circuits 1, 2, A and physical mapping | Operator confirms active circuits **1 and 2** on 2026-12-10, corroborating existing HA controls. Circuit A has no active evidence and is not confirmed present; retain its coverage dependency |
| Radiator/underfloor profile per circuit | Operator confirms **underfloor emitters on both circuits**, consistent with active `A2a`/`A12a` readbacks and controls. Explicit A1/A11 selector metadata is not exposed in the inspected HA states; no profile changes permitted |
| Room feedback/FR35 and independent observation | Operator confirms **FR35 room units on both circuits**, consistent with reported room-temperature channels. Current validity, local influence, measurement uncertainty and independent observation still need run-start checks |
| DHW cylinders 1/A and charging applicability | Operator confirms **one DHW cylinder**, consistent with active target `2` and cylinder 1 temperature. Actual charging conditions need run-start checks; cylinder A is not established as applicable |
| Daily/weekly selection and controller-local clock | HA reports programs `3` and `6` active, supporting daily-kind applicability for circuits 1/2. D9 itself, full windows, controller clock and future natural boundary times are not verified here |
| External controls and concurrent users | Unknown; identify HA automations, room-unit commands, vendor clients and other changes that may confound a run |
| Observation permissions and operational limits | Operator permits brief circuit 1 mode changes (a couple of minutes) and setpoints a couple of degrees from current values, with restoration afterward. No longer-duration override or restart permission. Exact values, cumulative time bound, observer and recovery readiness remain run-sheet gates |
| HA entity/service availability and freshness evidence | Existing circuit 1/2 controls and diagnostics inspected through MCP. REHEARSAL-1 recorded 16 valid HA state reads with required attributes, but no advancing report timestamps; device-sample freshness remains unverified. Earlier brief HA service tests are separate partial evidence |

Model/firmware, profile, action, or observation-source disagreement blocks a run.
Record missing fields explicitly; do not substitute assumptions.

### Read-only inventory provenance — 2026-12-10

The operator explicitly authorized inspection through the connected HA MCP and
said physical setup details would be supplied separately. Reads were limited to
system information, installed integration/registry metadata and existing states
via read-only templates/context. The `hargassner_hv` entry was loaded. No services,
diagnostic enabling, options changes, direct boiler requests, restarts or writes
were performed. This is planning inventory, **not the recorder rehearsal or
evidence that a write has the intended physical effect**.

Retained facts above omit entity/device IDs, areas, unrelated devices, current
temperatures and private schedule windows. The device model string `Smart HV`
is **not independent model evidence**: `HargassnerEntity` supplies that constant
in `custom_components/hargassner_hv/entity.py`. Likewise, Marketplace's revision
is installation metadata, not proof of deployed source-file integrity or an SDK
version. Corroborate the actual controller model and artifact before live runs.
The declared SDK distribution version at the reported source revision is a
repository fact, not an observed installed version.

Readback metadata for circuit 1 targets `4`/`5` advertised native °C, range 0–30
and increment 0.5 during this inspection. This supports preparing a grid-aware
run sheet; it does **not** establish a safe target for this installation. Re-read
before execution and obtain operator-approved values. Number entities exposed
`min`/`max`/`step`, whereas setting sensors exposed `minimum`/`maximum`/`increment`.
Use the setting readbacks for the recorder's existing metadata allowlist rather
than silently expecting those attribute names on numbers.

### Operator confirmation and follow-up inventory — 2026-12-10

The operator supplied the physical facts now recorded in the worksheet and
permitted brief mode/setpoint testing with restoration. This supersedes the
earlier absence of physical information and blanket lack of action permission,
but **does not complete the run prerequisites or authorize extended lifecycle
tests**. At that confirmation stage no writes had been executed; later brief
tests are recorded below. No restart, installer-profile change,
DHW/threshold/curve/program edit or circuit 2/A action is included in this
first-batch permission.

Follow-up existing-state reads found the circuit 1 target setting sensors,
stored-mode `A1z` sensor, select, climate, `Hk1Status` runtime mode,
`Hk1Zustand` regulation state, calculated flow target, measured flow and reported
FR35 temperature all available. Runtime mode and stored mode agreed at this
snapshot. Setting reports were less than one minute old and channel reports
less than thirty seconds old; these are **HA report ages, not independently
timestamped controller samples**. A single snapshot does not establish polling
cadence, freshness after a command, or independent physical response.

The existing daily program exposes its full program attribute. Its actual
private windows were not copied into this document. D9 and A1/A11 selector
parameters did not appear in the inspected states, so they are not verified by
this read. The SDK can corroborate exposed parameter/configuration values and
firmware once its current endpoint is supplied; its typed `/info` model does
not itself expose a decoded product-model/emitters/FR35 inventory. Keep operator
identification distinct from protocol-derived facts.

### Direct corroboration and brief tests — 2026-12-11

The operator supplied the current SDK endpoint, installed-component copy,
restart/no-edit confirmation and readiness at the controller. Direct SDK reads
used the write-disabled default policy, `daqOnly=true`, bounded timeouts and no
read retries. Firmware remained `smart_hv_3.4.0`. Reads confirmed active `3`/`6`
and inactive `3a`/`6a` programs, active `A2a`/`A12a` slopes with inactive radiator
peers, and inactive circuit-A programs/slopes/DHW target. These corroborate
applicability, not independent physical identity or a D9/A1/A11 selector read.

Two separately approved short smoke tests and separately recorded restorations
ran through installed HA actions; see [sanitized results](brief-write-observations.md).
Private manual records retain approval/provenance and action/readback times;
they are **not repository-recorder output**. The operator subsequently reported
not paying attention at the plant, so independent physical observations are
**not observed** and neither full procedure becomes validated. Every subsequent
test must show the current value, obtain explicit per-test approval, and allow
the operator to read the actual plant before registering findings. Earlier broad
permission does not supersede this requirement.

## Capability inventory and procedure IDs

Statuses: **pending**, **validated**, **inconclusive**, **failed**. An absent
profile is a coverage dependency, not a validated result or automatic exclusion.
Each public result must link its procedure/run record and model/firmware scope.
No row has complete new claim-validation evidence; subsequent supporting
mode/target observations are linked in the evidence ledger.

### Numeric targets and shutdown thresholds

`N-<name>` identifies a `number.set_value` run. Room targets also require climate
route runs `T-<name>-<mode-id>` for their permanent and one-time modes.

| Parameter | Meaning / applicability | Procedure IDs | Status |
|---|---|---|---|
| `4` | Circuit 1 comfort room target | `N-4`, `T-4-3`, `T-4-4` | pending; historical storage-only evidence |
| `5` | Circuit 1 reduced room target | `N-5`, `T-5-2`, `T-5-5` | pending |
| `7` | Circuit 2 comfort room target | `N-7`, `T-7-3`, `T-7-4` | pending |
| `8` | Circuit 2 reduced room target | `N-8`, `T-8-2`, `T-8-5` | pending |
| `HP4` | Circuit A comfort room target | `N-HP4`, `T-HP4-3`, `T-HP4-4` | pending |
| `HP5` | Circuit A reduced room target | `N-HP5`, `T-HP5-2`, `T-HP5-5` | pending |
| `2` | DHW cylinder 1 target | `N-2` | pending |
| `HP2` | DHW cylinder A target | `N-HP2` | pending |
| `11` | Outdoor shutdown threshold | `N-11` | pending |
| `12` | Outdoor shutdown threshold during day setback | `N-12` | pending |
| `13` | Outdoor shutdown threshold during night setback | `N-13` | pending |

All use °C; `4`, `5`, `7`, `8`, `HP4`, `HP5` are FLOAT, and the remainder are
INTEGER. Use current native metadata/grid and operator-approved values, not the
historical limits of parameter `4` as universal bounds. Thresholds belong to
the numeric class but are not room or DHW targets.

### Heating curves

| Parameter | Circuit / existing profile | Read-only selector / inactive peer | Procedure ID | Status |
|---|---|---|---|---|
| `A2` | 1 / radiator | A1=1 / A2a | `C-A2` | pending |
| `A2a` | 1 / underfloor | A1=2 / A2 | `C-A2a` | pending |
| `A12` | 2 / radiator | A11=1 / A12a | `C-A12` | pending |
| `A12a` | 2 / underfloor | A11=2 / A12 | `C-A12a` | pending |
| `A62` | A / radiator | A61=1 / A62a | `C-A62` | pending |
| `A62a` | A / underfloor | A61=2 / A62 | `C-A62a` | pending |

Slopes are dimensionless FLOAT settings at PLUMBER level. Do not change circuit
type, activate the peer, or alter installer limits to make a row testable.

### Circuit modes: all six IDs per circuit

`M-<zone>-<id>-S` is a select run; `M-<zone>-<id>-H` is the canonical climate
run listed below. Each cell identifies both distinct HA routes, both pending.

| ID / operation | Circuit 1 (`A1z`) | Circuit 2 (`A11z`) | Circuit A (`A61z`) |
|---|---|---|---|
| 0 off | `M-1-0-S`, `M-1-0-H` | `M-2-0-S`, `M-2-0-H` | `M-A-0-S`, `M-A-0-H` |
| 1 automatic | `M-1-1-S`, `M-1-1-H` | `M-2-1-S`, `M-2-1-H` | `M-A-1-S`, `M-A-1-H` |
| 2 permanent reduced | `M-1-2-S`, `M-1-2-H` | `M-2-2-S`, `M-2-2-H` | `M-A-2-S`, `M-A-2-H` |
| 3 permanent comfort | `M-1-3-S`, `M-1-3-H` | `M-2-3-S`, `M-2-3-H` | `M-A-3-S`, `M-A-3-H` |
| 4 once comfort | `M-1-4-S`, `M-1-4-H` | `M-2-4-S`, `M-2-4-H` | `M-A-4-S`, `M-A-4-H` |
| 5 once reduced | `M-1-5-S`, `M-1-5-H` | `M-2-5-S`, `M-2-5-H` | `M-A-5-S`, `M-A-5-H` |

These exact DEVELOPER-level parameters are deliberately hidden (`active:false`);
this exception does not grant general developer access. A circuit must actually
exist with supported context. Off is a circuit command, not a boiler shutdown,
pump-stop guarantee, or safety interlock.

### Comfort programs

| Parameter | Circuit / kind | Inactive peer | Procedure ID | Status |
|---|---|---|---|---|
| `3` | 1 / daily | 3a | `P-3` | pending |
| `3a` | 1 / weekly | 3 | `P-3a` | pending |
| `6` | 2 / daily | 6a | `P-6` | pending |
| `6a` | 2 / weekly | 6 | `P-6a` | pending |
| `HP3` | A / daily | HP3a | `P-HP3` | pending |
| `HP3a` | A / weekly | HP3 | `P-HP3a` | pending |

These USER programs replace the full selected heating-circuit program, not a
single window or DHW schedule. D9 must already select the kind, the peer must be
inactive, and the circuit type must be supported. Daily serialization has two
slots; weekly replacement covers all seven ISO weekdays in one or two groups,
with at most two windows per day. Use the SDK limits, not a new serializer.

## HA entry-point coverage

Private run sheets resolve entity/device IDs; do not invent names from display
labels. Each route's outcome is recorded separately even if another route reaches
the same parameter. Setup/options, polling, and migration are not write actions.

| Entry point | Exact requested operation | Coverage |
|---|---|---|
| `number.set_value` | `value` on the opted-in number entity | All `N-*` and `C-*` rows |
| `select.select_option` | `option`: `off`, `automatic`, `permanent_reduced`, `permanent_comfort`, `once_comfort`, `once_reduced` | All `M-*-*-S` rows |
| `climate.set_hvac_mode` | `hvac_mode: off` or `auto` | Canonical `M-*-0-H`, `M-*-1-H` |
| `climate.set_preset_mode` | Matching permanent/once preset | Canonical `M-*-2-H` through `M-*-5-H` |
| `climate.set_hvac_mode` | `heat` from Off/Auto maps to mode 3; while in an override preserves it | `R-<zone>-heat-enter`, `R-<zone>-heat-preserve-<id>` for IDs 2–5 |
| `climate.set_preset_mode` | `none` during an override maps to automatic; Off/Auto remain unchanged | `R-<zone>-none-exit-<id>` for IDs 2–5; `R-<zone>-none-idle-<id>` for IDs 0–1 |
| `climate.turn_on` | Automatic, not a remembered preset | `R-<zone>-on` |
| `climate.turn_off` | Circuit off | `R-<zone>-off` |
| `climate.set_temperature` | `temperature` only; edits the opted-in comfort/reduced persistent target in modes 2–5 | All `T-*` rows |
| `hargassner_hv.set_circuit_program` | Device, circuit, kind, full program, full expected program, `preview_only:false` | All `P-*` rows; admin access required |
| Same program action, preview | `preview_only:true`; no parameter write | `Q-<program-name>` for all six programs; supporting software/preview evidence only |

Instantiate `R-*` IDs for each zone `1`, `2`, `A`. Also define
`R-<zone>-repeat-<id>-<route>` for each ID 0–5 and route `S`/`H`: a repeat of the
already-selected mode is not an expiry reset or a rearming mechanism. These
no-change checks do not count as validation of a changed-mode write. A climate
command whose requested ID is already stored but differs from runtime is refused
rather than forced; record that case as expected refusal, not a successful transition.

Target editing in Off/Auto is not supported by climate; separately named numbers
can still edit targets. Combined temperature/mode transitions are not a supported
multi-write operation. Retain offline tests for invalid requests, permissions,
stale/queued operations and uncertain responses; do not induce failures on a
live heating system to duplicate loopback coverage. Direct SDK, `hvctl`, and
`tools/set_parameter.py` are additional non-HA access paths to audit, not substitute
HA acceptance routes or extra live commands authorized here.

## Shared finite run procedure

Every operation and route inherits the mandatory
[supervised observation procedure](observation-procedure.md) and uses a private
[single-action run sheet](write-run-sheet.md). Show actual current state, obtain
explicit approval for that exact test, execute one change, register the operator's
actual readback, then restore and verify. This includes prerequisites, previews,
no-change checks and restoration; a batch or old permission is not next-test
approval. Class-specific and lifecycle criteria below remain additional gates.

### Run sheet and timing contract

Before approval, fill out one run sheet per procedure ID/route with:

- Identified model/firmware, artifact, circuit/profile, current native value/mode,
  program phase, permissions and exact HA action/arguments.
- The exact previous → requested transition, within both current metadata and
  operator-approved operational bounds. **No universal test target is prescribed.**
  An unchanged request is not evidence of a write. Prerequisite mode/program
  changes and any restoration are separate approved actions and records.
- Observation sources, expected controller use, expected physical/regulation
  consequence and acceptable measurement uncertainty under the recorded demand.
- Concrete UTC start/stop times and observation cadence, with an observer and
  explicit stop conditions. A sheet with unfilled bounds is not executable.

Proposed default bounds for operator review: **10 minutes baseline**, **2 minutes
for fresh storage/mode/UI agreement**, and **up to 60 minutes after the action**
for a relevant operational response. These are observation budgets, not promised
controller response times or HACS requirements. Adjust them *before* execution
for installation dynamics. Freshness must be demonstrated; waiting two minutes
does not refresh a five-minute parameter poll automatically.

For schedule/one-time procedures, calculate the needed boundary sequence from
the unchanged current program, then approve an absolute deadline beyond that
sequence with a stated allowance (proposed **10 minutes** for state observation).
If the sequence cannot be covered within the operator's approved window, defer
the run. For target/curve persistence, schedule a separate observation after a
normal authorized restart if relevant; never trigger a restart solely to finish
the sheet. Do not extend deadlines after seeing a disappointing outcome without
creating a new approved run.

### Lifecycle requirements selected for the retained claims

The following are planning decisions, not completed observations or additional
HACS mandates. They replace the open-ended instruction to decide materiality at
execution time. Select the matching requirements in the run sheet and recorder
criteria before approval; do not waive a material result after a run fails.

| Operation / retained claim | Material lifecycle evidence before marking validated | Restart treatment |
|---|---|---|
| M/R off | Observed circuit-off behavior under relevant conditions, with protection/heat-disposal limitations explicit; no expiry claim | Restart behavior must be reported as observed or not tested; no boiler/pump-stop or restart-safe shutdown claim |
| M/R automatic | Natural entry/exit demonstrating use of the selected existing program and targets | Report whether automatic selection/use survives a normal authorized restart; unresolved restart behavior must be explicit |
| M/R permanent comfort/reduced | Hold the selected override across a natural boundary that would otherwise select the opposite phase; targets/program unchanged | Observe normal-restart retention where feasible; do not claim persistent operating mode after restart without it |
| M/R once comfort/reduced | Full relevant phase sequence, controller-owned return to automatic, and unchanged persistent targets at return | Post-restart override continuation/expiry is a separate unverified claim until safely observed; never rearm an override for testing |
| N room targets / T in permanent modes | Correct selected-target use and later reuse after a separately approved return to automatic; the stored target remains unchanged | Persistent target storage makes restart retention a material open evidence item; arrange observation after a normal authorized restart or obtain reviewer clarification before asserting it |
| T in once modes | Correct target routing, persistent edited value at natural expiry, and subsequent scheduled use of that target | Same persistent-target restart requirement; natural expiry and restart are distinct sub-runs |
| N DHW targets | Correct charging/use under natural demand plus later target reuse | Persistent setting retention across a normal authorized restart is an open evidence item; no automatic reboot |
| N shutdown thresholds | Correct context-specific regulation transition and subsequent reuse under applicable natural conditions | Persistent threshold retention across a normal authorized restart is an open evidence item |
| C slopes | Predicted calculated-flow/regulation response and later use of the same slope/profile | Persistent slope retention across a normal authorized restart is an open evidence item |
| P daily/weekly programs | Natural entry/exit; weekly records also cover distinct groups/meaningful differing weekdays; later full-program use with D9 unchanged | Full-program retention and use across a normal authorized restart is an open evidence item |
| Q previews / R no-change checks | No changed-write or persistence claim; retain observed no-change behavior and offline no-POST proof separately | No new restart test required merely to validate a preview/no-change route |

For durable targets, thresholds, slopes and programs, restart persistence is
treated as material because the supported claim is a stored/persistent setting.
This is a deliberate maintainer-plan criterion, **not** a universal reviewer
requirement or permission to reboot. A normal restart opportunity can serve
multiple unchanged-setting observations if each has a traceable before/after
record; do not perform a restart per route. Mode behavior after restart must
always be reported honestly, but no blanket restart-continuation guarantee is
made for temporary modes. If restart evidence cannot safely be obtained and the
remaining limitation affects a retained claim, keep the gate open and seek
targeted clarification rather than quietly weakening the claim or removing writes.

Lifecycle deadlines depend on the actual unchanged program and normal restart
opportunities. They remain run-sheet inputs, not guessed dates. The recorder's
24-hour session cap may require multiple approved bounded sessions for weekly
or fuller-cycle observations; preserve their common procedure/run references.

### Execution steps

1. Prepare the worksheet and bounded read-only rehearsal; resolve entities privately,
   opted-in settings, source availability/freshness and appropriate conditions.
2. **Show** current native settings, source/time, exact proposed transition/HA
   arguments, expected observations and finite restoration/recovery arrangement.
   **Wait for explicit approval of this test**, recording the actual decision.
3. Recheck the baseline/context immediately before acting. Any material change
   requires a revised shown card and new approval. Execute exactly one approved
   HA action; record request/result times and arguments. No direct-SDK bypass.
4. **Ask the operator to read back the specified value/mode/plant behavior** after
   the action. Register their actual report and source/observation/refresh times
   (unknown when missing), not inferred or assumed readings. HA/SDK, cloud,
   controller/FR35 and independent physical observations have distinct scopes.
5. Observe only the explicitly approved lifecycle/boundaries; stop at the agreed
   deadline or unexpected/uncertain result. Do not wait indefinitely for a reply,
   retry uncertain writes or extend a run to obtain a better-looking result.
6. **Restore captured originals and verify** using a separately approved linked
   action/run, or retain the exact final configuration only when approved in advance.
   A one-off timed restoration requires explicit approval, state guards and execution
   reserve within the budget; never overwrite intervening changes. Record actual
   results, final-state verification and timer disposition, then review the summary.

### Classification

- **Validated:** all material criteria of the approved claim were observed,
  including storage, controller use and appropriate operational corroboration;
  relevant lifecycle criteria passed, with no unexplained confounder.
- **Failed:** reliable observations contradict a specified expected behavior,
  or reveal an unexpected effect. Stop, investigate and revalidate any fix;
  do not treat a failure as permission for repeated experimental commands.
- **Inconclusive:** missing/stale observations, inadequate demand, confounding
  changes, uncertain response, unavailable boundary or insufficient interval
  prevent a conclusion. A timeout alone is not proof of a controller defect.
- **Pending:** no approved/completed run, or a material lifecycle sub-run remains.

A protocol-level match can be recorded as a partial result without marking the
operation validated. Repeat observations where necessary to separate causal
behavior from coincidence; no universal repetition count is imposed.

## Procedure families: claims and discriminating observations

Every ID inherits the shared supervised approval/readback/closure procedure and
classification, including separate run sheets for every route. Additional criteria
below must be instantiated for the real installation before operator approval.

### M / R — circuit mode and climate route behavior

**Claim:** the requested circuit mode is stored and used by this controller;
the HA route implements its documented mapping without changing unrelated
targets, programs or boiler-wide configuration. Require a present circuit,
supported profile, healthy runtime channel, and conditions that distinguish
the intended response. For a changed-mode run both stored/runtime contexts must
permit a real transition; do not force writes past the unchanged-mode guards.

| Requested mode | Additional pass observations / lifecycle |
|---|---|
| Off (0) | UI/runtime show circuit off; observe the corresponding regulation behavior under recorded conditions. Protection/heat-disposal operation may still occur; do not claim boiler/pump shutdown. |
| Automatic (1) | UI/runtime show automatic; active program selects comfort/reduced appropriately. Observe a relevant natural boundary to demonstrate schedule use, not just a stored ID. |
| Permanent reduced (2) | Reduced target is selected/used with observable appropriate regulation/heat response; observe persistence across a natural entry into a comfort window. |
| Permanent comfort (3) | Comfort target is selected/used with observable appropriate regulation/heat response; observe persistence across a natural exit from a comfort window. |
| Once comfort (4) | Comfort target is used; record schedule phase at selection, an outside-comfort phase followed by entry into comfort, and actual controller-owned return to automatic. |
| Once reduced (5) | Reduced target is used; record schedule phase at selection, a comfort phase followed by its end, and actual controller-owned return to automatic. |

The once-mode sequences are [2.7.4 code-derived expectations](climate-development-plan.md#4-one-time-modes-are-controller-owned),
not fixed-duration guarantees on the deployed firmware. Depending on selection
phase they can span a fuller cycle. Contradictory clean observations require
investigation; do not implement HA timers to make results match expectations.
For once modes verify persistent targets are unchanged at return. A separately
approved target edit uses the T procedure, including its own expiry checks.

For `R-*` changed-mode routes apply the M criteria for the destination plus the
specific mapping in the entry-point table. No-change R routes require unchanged
stored target/mode, no unexpected runtime transition or rearming, and no observed
side effects during the agreed interval. Absence of a POST cannot be proved by
HA state alone; use offline wire tests for that software assertion rather than
capturing sensitive live authentication traffic.

### N / T — persistent room targets

**Claim:** this route edits only the intended persistent comfort/reduced target
and the controller actually uses the changed setting. Require the corresponding
target active in regulation for a meaningful response; number edits may be made
in other modes but that only proves storage until later use is observed.

Pass requires native value/grid agreement at UI/read-back, the correct target
used in regulation, unchanged other target and relevant context, and an observed
response that matches a prediction recorded before the action. Record calculated
flow target, actual flow/room observations, outdoor conditions, room-unit influence,
limits and demand; do not promise a room-temperature increase within an hour.
No valid room sensor or no demand requires a suitable alternative corroboration
or an inconclusive result, not invented room readings.

For `T-*-4` / `T-*-5`, verify the correct target is edited under the once preset,
remains stored after natural expiry, and is later used in its scheduled phase.
For `T-*-3` / `T-*-2`, verify permanent-mode routing and subsequent stored/use
persistence when automatic operation is separately approved. Assess restart
persistence separately if material; record not tested until safely observed.
HA unit conversion is an entry-point software concern: record native °C and HA
display units, and retain offline conversion tests rather than generalizing a
single live unit preference to all conversions.

### N — DHW targets (`2`, `HP2`)

**Claim:** the installed cylinder's target is stored and used in DHW regulation.
Require an active applicable cylinder/program and naturally occurring suitable
charging demand. Record cylinder measured temperature, controller-selected DHW
target/request, charging indication, available heat and appropriate physical
corroboration. Pass requires correct cylinder/UI agreement and the predicted
charging response under those conditions, without unrelated changes. Observe
later target use and assess restart persistence where material. No charging
demand, thermal limits, or another schedule masking the result is inconclusive.
Do not alter hygiene/protection settings or manufacture excessive demand.

### N — outdoor shutdown thresholds (`11`, `12`, `13`)

**Claim:** the specific threshold is stored and applied in its corresponding
normal/day-setback/night-setback regulation context. Require the correct phase
and relevant controller outdoor/averaged-temperature input; identify which input
and comparison/hysteresis applies from controller documentation/observations
before predicting a transition. Do not assume the instantaneous weather reading
is the value used by regulation.

Pass requires UI/storage agreement and the predicted regulation transition,
corroborated by appropriate circuit behavior under suitable conditions. Record
the corresponding shutdown reason rather than attributing any stopped heating
to this threshold. Protection, absent demand, another limit or unknown comparison
semantics makes attribution inconclusive. Wait for suitable conditions or obtain
another applicable installation; do not manipulate sensors or disable protection.

### C — heating-curve slopes

**Claim:** the active radiator/underfloor slope changes the calculated flow demand
and corresponding regulation as expected on this circuit/profile. Require the
correct existing selector/active peer contract, stable interpretable weather,
heat demand and no clipping limit masking the change. Record native slope,
outdoor input, room influence, comfort/reduced target, calculated flow target,
actual flow and appropriate physical observations.

Before execution predict direction and, where supported, expected magnitude or
range from the identified curve semantics. Pass requires UI/storage agreement,
the predicted calculated-target effect and corresponding operational response,
with peer/profile/limits unchanged. A changed number with unchanged clipped
demand is not validation. Observe later use and assess restart persistence where
material. Never reconfigure emitters or installer limits for a missing profile.

### P / Q — full comfort programs

**Claim (P):** the complete daily/weekly program is stored and actually controls
comfort/reduced windows in automatic operation on this circuit. Require the
matching existing D9 kind, supported circuit, inactive peer, known controller-local
date/time and a separately approved full replacement preserving all unintended
windows. Record the complete expected/current and proposed normalized programs
privately; publish only the necessary sanitized window details.

Pass requires controller UI and full read-back agreement, no unintended window/
weekday loss or global kind/mode change, and natural entry and exit transitions
with correct target use and appropriate heating corroboration. Weekly evidence
must cover each distinct replacement group and a meaningful differing-weekday
selection; one weekday does not validate all groups. Schedule as many bounded
sessions as needed, with explicit dates/deadlines before each session. Record
later program use and restart persistence where material. Do not change D9,
clocks or circuit mode implicitly. A preview Q validates metadata/normalization
only and cannot mark P validated; it must not change stored programs or operation.

## Observation source map and limitations

Resolve these to actual available HA entities during the read-only rehearsal;
the table does not guarantee they exist or refresh on a particular installation.

| Observation | Candidate source / limitation |
|---|---|
| Stored numeric/mode/program value | Number/select and disabled-by-default setting readback sensors; select may retain a command after once-mode expiry |
| Circuit runtime mode / regulation | `Hk<zone>Status` / `Hk<zone>Zustand` advanced diagnostics; mode and regulation are different enums, neither proves pump/heat delivery |
| Circuit calculated flow target | `Hk1Soll`, `Hk2Soll`, `HkASoll`; not measured flow or a room target |
| Circuit measured flow | `HkmHk1Fuehler`, `HkmHk2Fuehler`, `HkaHkFuehler` |
| Reported room temperature | `Hk<zone>Fr35RaumTemp`; missing/−1/stale is not valid temperature evidence |
| Outdoor / averaged input | `aussentemperatur`, `AussentempMittel`; identify the input actually used |
| DHW measured / requested | `HkmBoilerFuehler`, `HkaBoilerFuehler`, `BoilerAnforderung`; request is not measured cylinder temperature or proof of charging |
| Context, model, controller-local clock/UI | Operator checks at controller; HA does not expose every required field, and the diagnostics download intentionally omits installation snapshots |
| Physical corroboration | Timestamped operator UI/plant observations and existing independent measurements with their limitations; no wiring changes or safety claims |

Parameters normally poll every 300 seconds and channels every 30 seconds. HA
last-changed alone cannot establish device-sample age, and a room reading may
remain stale even after HTTP success. The recorder must record source freshness
or its absence; no competing live SDK client is assumed necessary or harmless.

## Batch plan and coverage dependencies

| Batch | Planned operations | Gate / missing conditions |
|---|---|---|
| 0: read-only preparation | Complete worksheet, resolve observations, review finite run sheets | Bounded recorder rehearsal completed; source freshness and per-test execution prerequisites remain open |
| 1: selected first validation batch | Circuit 1 permanent reduced/comfort M select/climate routes; `N-4`, `N-5`, `T-4-3`, `T-5-2` | HA controls/readbacks and operator-confirmed physical setup recorded on 2026-12-10; artifact, exact safe short-test conditions and longer lifecycle sessions still require resolution |
| 2: circuit route completion | Off/automatic, remaining R routes, and applicable circuits 2/A permanent/target routes | Protection/automatic schedule context; installed circuits and independent evidence |
| 3: once modes and persistent edits | All applicable once-mode M routes and T expiry/use checks | Existing program's required phase sequences and sufficient bounded observation sessions |
| 4: DHW and thresholds | `N-2`, `N-HP2`, `N-11`, `N-12`, `N-13` | Installed cylinders, demand, correct setback context and suitable natural outdoor conditions |
| 5: curves | All C rows on each existing matching profile | Radiator and underfloor evidence cannot both be obtained by changing one circuit type; find an authorized applicable installation/profile if absent |
| 6: programs | Q/P for all circuits and daily/weekly variants | Existing D9 selection and actual weekday boundaries; seek another applicable installation or future normal configuration opportunity for the inactive kind, not an implicit switch |
| 7: persistence and review | Material later-use/restart sub-runs; review results and artifacts | Normal safely authorized restart opportunities, evidence review, unresolved observations |

Batches can overlap when safe and approved; completing batch 1 does not remove
later capabilities or justify claiming them validated. Missing circuits, DHW,
profiles, kind selection or suitable demand remain named coverage dependencies.
Obtain applicable evidence through separately authorized installations/operators
or wait for natural conditions. If this cannot be done, seek targeted reviewer
clarification or a separate maintainer scope decision; do not force configuration
changes, silently waive criteria, or automatically switch to read-only release.

### Selected batch 1: concrete route order and approval gates

Circuit 1 is selected because both its mode and target routes/readbacks exist,
runtime mode/regulation observations are available, and parameter `4` has the
limited historical storage record. Circuit 2 can be a later replication batch.
HA-reported underfloor context makes radiator curves a separate coverage
dependency, not a reason to switch profiles. This selection does not certify the
physical mapping, authorize a mode/target edit, or preselect a safe numeric target.

The planning snapshot showed circuit 1 permanent comfort. Recheck at execution;
if it changed, revise and reapprove the affected run instead of silently adapting
the action. Each row is a separately approved run, not an automated script.

| Order | Procedure | Proposed route/transition | Additional unresolved inputs |
|---|---|---|---|
| 1 | `M-1-2-H` | Climate preset `permanent_reduced`, from confirmed permanent comfort to mode 2 | Operator permits reduced operation; full natural-boundary observation and physical response source |
| 2 | `N-5` | Number edit of reduced target while mode 2 is actually used | Exact operator-approved previous/requested native values, demand/prediction, later-use and restart sub-runs |
| 3 | `T-5-2` | Climate temperature edit of the reduced target in mode 2 | A distinct approved changed value after row 2; correct routing and later-use/persistence observations |
| 4 | `M-1-3-S` | Select `permanent_comfort`, from confirmed mode 2 to mode 3 | Operator permits comfort operation; applicable opposite-phase boundary and physical observation |
| 5 | `N-4` | Number edit of comfort target while mode 3 is actually used | Exact approved previous/requested values and later-use/restart observations |
| 6 | `T-4-3` | Climate temperature edit of comfort target in mode 3 | A distinct approved changed value after row 5; correct routing and later-use/persistence observations |
| 7 | `M-1-2-S` | Select `permanent_reduced`, from confirmed mode 3 to mode 2 | Separate authorization and complete destination-mode evidence; not an automatic restoration |
| 8 | `M-1-3-H` | Climate preset `permanent_comfort`, from confirmed mode 2 to mode 3 | Separate authorization and complete destination-mode evidence; desired final configuration must be confirmed |

Record any required return to automatic or target restoration as an additional
approved action/run. A no-op repeat of a value does not substitute for a changed
write. Use the shared 10-minute baseline / 2-minute fresh agreement / up-to-60-minute
response budgets as proposed relative bounds; fill actual UTC start/deadline and
natural-boundary/later-use sessions before approval. Do not cram eight routes
into one session or drop lifecycle evidence to meet a deadline.

### Brief-test permission versus full batch acceptance

The operator's couple-minute limit is insufficient for the above full eight-run
sequence with natural-boundary observations. Do **not** interpret it as approval
for eight extended overrides. Prepare a smaller immediate-behavior sub-run only
after artifact reconciliation, a bounded read-only rehearsal and recovery/observer
checks. It remains supporting evidence, not complete retained-claim validation.

Proposed short sub-run for confirmation:

1. Re-read stored/runtime mode, both targets, live grids and confounding controls;
   privately capture the original values. Abort on disagreement, fault, exceptional
   regulation or an intervening change. Baseline reads do not alter operation.
2. If the original is permanent comfort, propose a single climate change to
   permanent reduced, with restoration to the **captured original mode** within
   **120 seconds total away from it**. If the original differs, reapprove the
   exact transition; do not replace the original with a guessed default.
3. In a **separate** target sub-run, propose `original + 0.5 °C` on the currently
   used target through its number route, only if allowed by the current grid,
   comfort/reduced relationship and operator bounds. Confirm that exact value
   before execution. Restore the captured target within **120 seconds total
   away from it**. This is a proposed conservative increment, not a recorded run.
4. Observe fresh stored/runtime/UI agreement and record response/uncertainty;
   the short budget may yield **inconclusive** thermal-response evidence. Do not
   wait longer than approved to improve a result.
5. Each restoration is a separately recorded write action, explicitly authorized
   by the operator's restoration request. Verify its response and a fresh readback;
   confirm both original targets and mode afterward. An interrupted or uncertain
   command must not be retried blindly. Stop and involve the local observer for
   recovery; never overwrite an intervening change by another client.

Before this proposal is executable, confirm the exact UTC window, local observer
availability and ability to restore at the controller if remote access fails,
and whether the two-minute bound is per sub-run or cumulative. A remote action
cannot guarantee restoration during a network outage. No schedule boundary,
later-use or restart-persistence criterion may be marked observed from this
short test. Complete those in later separately authorized conditions or keep
the corresponding evidence/re-review gates open.

### Remaining operator inputs (no identifying details needed)

1. Circuit A presence/absence and run-start feedback/profile validity; model,
   circuits 1/2 emitters/FR35 and one-cylinder arrangement are already confirmed.
2. Installed fingerprint/private component copy, installation/last-Core-restart
   dates if known, and whether files were modified; reconcile the reported tag
   with HA's revision. GitHub installation method is already confirmed.
3. Exact short-test window and duration interpretation, physical observer/local
   recovery readiness, relevant concurrent clients, and confirmation of the
   proposed native-grid increment. Brief mode/target testing permission exists;
   longer lifecycle observations have not been approved.
4. Existing controller-local date/time, complete active program privately, relevant
   natural boundaries, and available observation windows. Do not post home schedule
   details publicly just to complete this worksheet.
5. Normal restart opportunities and explicit permission for any later restart
   observation; whether another client or automation may change relevant settings.

These inputs close specific run-readiness gates. Their absence is not a reason
to reopen the selected batch or pretend no planning work has been completed.

## Evidence ledger and release gate

| Existing evidence | Supported conclusion | Remaining gap |
|---|---|---|
| [Parameter 4 round trip, 2026-11-09](parameter-setter.md#live-validation--2026-11-09) | Standalone setter stored/read back 20.5 → 21.0 → 20.5 °C on a unit previously reporting 3.4.0 | No current model/firmware verification during run, HA path, physical/use or persistence observations |
| [Initial HA climate report](home-assistant.md#testing-and-validation-boundary) | User reported climate appeared to work | No operation-level actions, setup or discriminating outcomes |
| Offline SDK/HA tests and 2.7.4 analysis | Software/protocol semantics and safeguards | Not physical validation on the installed controller |

**New supporting observations:** [brief HA writes and operator-observed mode test](brief-write-observations.md).
These remain inconclusive for full retained claims and are not repository-recorder output. Use the
[public evidence template](hacs-review-14417.md#suggested-public-evidence-record)
for each completed ID, with source artifacts/run references, observed outcomes,
model/firmware scope, exact route and lifecycle results. Preserve private details
outside tracked content and release artifacts. Publish uncertainties, failures
and inconclusive outcomes honestly; do not fabricate a passing example.

Before the evidence-backed release/re-review, every intended retained operation
must have reviewed evidence satisfying its material claim, or an explicitly
resolved reviewer/maintainer scope decision. If code affecting an operation changes,
reassess/revalidate its record. Documentation must say whether compatibility is
runtime-enforced or only documented; no new gate is implemented here.

### Operator review checklist (not completed by drafting this document)

- [x] Inspect authorized HA installation/configuration metadata and existing observations.
- [x] Select circuit 1 permanent-mode/target routes as batch 1 from available HA evidence.
- [x] Define material lifecycle evidence and explicit restart-claim boundaries.
- [x] Record operator-confirmed Smart-HV 35, circuits 1/2 underfloor with FR35 units, and one DHW cylinder.
- [x] Record permission for brief circuit 1 mode/setpoint changes with restoration; distinguish it from lifecycle approval.
- [x] Resolve tag/revision disagreement: exported files match `4518037`; operator confirms restart after update/no later edits.
- [x] Recheck firmware and parameter/profile/circuit applicability through direct SDK reads before brief tests; repeat for future runs.
- [ ] Establish FR35 measurement validity/influence and complete context required for full lifecycle runs.
- [ ] Confirm safe batch 1 conditions and approve its actual transitions.
- [ ] Fill and approve exact run transitions, bounds, observations and stop criteria.
- [ ] Approve lifecycle sessions and identify remaining coverage dependencies.
- [ ] Confirm who records controller/physical observations and reviews private output.
- [x] Record two short HA smoke tests with verified restoration and missing physical corroboration; do not mark full claims validated.
- [x] Adopt the operator's subsequent per-test approval and plant-readback requirement.
- [x] Implement that requirement as the mandatory shared procedure/private run
  sheet and recorder version 2 proposal, sourced-readback and linked-closure gates
  for every operation and route. Keep historical manual records distinct.
- [x] Record separately approved mode test with reported FR35/cloud display readback, one-off restoration and independently verified originals.
- [x] Complete authorized read-only REHEARSAL-1: 16 valid samples, required attributes,
  no read gaps, normal 120-second stop and no actions; preserve private recorder output.
- [ ] Resolve source-freshness provenance before acceptance: report timestamps did
  not advance in the rehearsal; successful reads alone do not establish fresh samples.
- [x] Investigate serialized timestamp limitation with FRESHNESS-1: four GETs and
  one read-only template confirmed newer live properties than cached REST fields.
  Preserve original recordings; do not equate old REST timestamps with failed polling.
- [x] Record later explicitly approved select-route mode change, exact FR35 report
  with nothing else observed, guarded early restoration and final SDK runtime return.
  The recorder failed on non-UTC proposal deadlines; retain the failed record and
  separate manual evidence, not a completed recorder write run. See
  [the run and limitation](brief-write-observations.md#later-select-route-observation-with-recorder-failure).
- [x] Complete a separately approved corrected recorded mode run with fresh baseline,
  FR35 mode report, verified guarded restoration and timer removal. Recorder ended
  normally with 60 valid samples and no read gaps; the earlier UTC error did not recur.
  Keep missing structured observation/material criteria and full-claim inconclusive status.
- [x] Complete separately approved recorded number-route comfort target 20.0 → 20.5 °C
  with exact cloud portal report, guarded early restoration to 20.0 °C, verified
  unchanged mode/reduced target and timer removal. Recorder ended normally at
  operator stop with 60 valid samples, no read gaps and storage observed; missing
  physical/lifecycle/source-time criteria keep the full claim inconclusive. See
  [the numeric run](brief-write-observations.md#recorded-comfort-target-number-test).
- [x] Record explicitly approved storage-only circuit 1 active underfloor slope
  0.9 → 1.0 → 0.9 test with exact cloud report, unchanged inactive radiator peer,
  mode/targets and verified guarded restoration. Recorder ended normally with
  66 valid samples and no read gaps; storage observed, full curve-use/physical/
  lifecycle acceptance inconclusive. See
  [the curve smoke test](brief-write-observations.md#recorded-storage-only-underfloor-curve-test).
- [x] Complete separately approved daily-program full-replacement storage/display
  test: first-window start moved one minute later, full expected document supplied,
  exact cloud report retained privately, guarded full original restoration verified,
  inactive weekly peer/mode/targets unchanged and timer removed. Recorder ended
  normally with 72 valid samples and no read gaps; storage observed, full automatic
  boundary/physical/lifecycle claim inconclusive. See
  [the program run](brief-write-observations.md#recorded-daily-program-storagedisplay-test).
- [x] Complete separately approved cylinder 1 DHW target 60 → 61 → 60 °C HA
  number-route test with exact cloud report, verified guarded restoration,
  unchanged applicability/inactive peer/mode/room targets and timer removal.
  Recorder ended normally with 66 valid samples and no read gaps; storage
  observed, full charging/physical/lifecycle acceptance inconclusive. See
  [the DHW run](brief-write-observations.md#recorded-dhw-target-number-test).
- [x] Complete separately approved circuit 1 reduced-target 18.0 → 18.5 → 18.0 °C
  HA number-route test with exact cloud report, verified guarded restoration,
  unchanged comfort/mode/profile/slope/DHW context and timer removal. Recorder
  ended normally with 66 valid samples and no read gaps; storage observed, full
  reduced-phase use/physical/lifecycle acceptance inconclusive. See
  [the reduced-target run](brief-write-observations.md#recorded-reduced-target-number-test).

Phase 1's inventory, physical setup, artifact reconciliation, batch selection and
lifecycle specification are recorded. Independent thermal/context evidence,
source-freshness evidence and extended lifecycle approvals remain open. The live
recorder rehearsal is complete as a bounded read-only exercise, not write validation.
The earlier authorized HA inventory remains separate. No hardware
action is authorized until its own prerequisites and approvals exist.
