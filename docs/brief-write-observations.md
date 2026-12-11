<!-- SPDX-License-Identifier: Apache-2.0 -->

# Brief HA write observations — 2026-12-11

**Supporting immediate-behavior evidence, not completed claim validation.**
The [validation specification](write-validation.md) still requires material
lifecycle and independent observations. These are manual HA-MCP action records
plus bounded direct read-only SDK corroboration, **not** repository-recorder
output or a completed recorder rehearsal.

## Scope and permission

Operator-identified **Smart-HV 35**, two underfloor circuits with FR35 units and
one DHW cylinder. Firmware **`smart_hv_3.4.0`** read directly before/after; HA Core
**2026.12.1** from the preceding inventory. Installed-component export matches
**`451803766f633db1bac511d096d357289767de8a`** exactly; the operator confirms
restart after update/no later edits. See [artifact resolution](installation-verification.md#resolution--2026-12-11).
This revision declares integration 0.4.0 / SDK distribution 0.1.0 but differs
from the unchanged release-tag payload.

The operator authorized the initial two-sub-run smoke-test plan, at most 120
seconds away from originals per sub-run, and restoration, with local recovery
readiness. These initial actions preceded the later stricter per-test readback
process; do not retrofit them into that newer protocol.
Preflight stored/runtime circuit 1 mode agreed: permanent comfort (3), comfort
**20.0 °C**, reduced **18.0 °C**. Current target metadata: 0–30 °C, step 0.5 °C.
No schedule, profile, threshold, DHW, circuit 2/A or restart action was performed.

Private manual source reference: **`hv-brief-tests-20261211T184241Z`**. The ledger
is retained outside the repo, not signed attestation. Times below are actual UTC
event times. HA action success is distinguished from observations.

## Mode smoke test — `M-1-2-H`

| Event | UTC time | Observed result |
|---|---|---|
| Preflight / HA climate request | 18:42:57.293 | Permanent comfort → permanent reduced; `climate.set_preset_mode` reported success |
| Immediate HA read | 18:43:01.161 | Stored/preset reduced; runtime channel still cached comfort |
| Direct SDK read | 18:43:09.879 | Stored mode **2**, runtime `Hk1Status` **2**, regulation `Hk1Zustand` **2**; targets unchanged; calculated flow target **0 °C** |
| Restoration request | 18:43:18.145 | Separately authorized climate request to original permanent comfort; success |
| HA restoration read | 18:43:21.746 | Original permanent comfort and targets |
| SDK restoration verification | 18:43:34.754 | Stored/runtime **3**, regulation **1**, comfort/reduced **20.0/18.0 °C** |

Conservative pre-action-to-HA-restoration interval: **under 25 seconds**.
The SDK observed reduced selection/regulation, not merely storage. Zero calculated
flow target is a controller signal, **not measured-flow/pump-stop or safety proof**.
Measured flow stayed approximately 30.1 °C in the short readback. HA's runtime
channel did not refresh before restoration; it cannot establish a fresh HA
runtime transition. No natural boundary or restart was observed.

## Comfort target smoke test — `N-4`

| Event | UTC time | Observed result |
|---|---|---|
| Preflight / HA number request | 18:43:44.083 | `number.set_value`: **20.0 → 20.5 °C**, grid checked; success |
| Immediate HA read | 18:43:47.751 | Number, setting readback, climate target **20.5 °C**; reduced **18.0 °C**, mode permanent comfort |
| Direct SDK read | 18:43:55.952 | Parameter `4` **20.5 °C**, `5` **18.0 °C**, stored/runtime **3**, regulation **1**; calculated flow target **33 °C** |
| Restoration request | 18:44:03.331 | Separately authorized `number.set_value`: **20.5 → 20.0 °C**; success |
| HA restoration read | 18:44:07.010 | Number, setting readback, climate target **20.0 °C**; reduced **18.0 °C**, original mode/preset |
| Final SDK verification | 18:44:24.162 | Original targets **20.0/18.0 °C**, stored/runtime **3**, regulation **1**, calculated flow target **30 °C** |

Conservative pre-action-to-HA-restoration interval: **under 23 seconds**.
Calculated flow target was 30 °C at the earlier comfort baseline, 33 °C with the
edit and 30 °C after restoration: consistent with controller use, not an isolated
causal experiment or independent physical measurement. Measured flow stayed
approximately 30.1 °C during the edited-target read. No room-temperature, later
scheduled use or restart-persistence outcome was established. This number-route
test does **not** validate climate editing.

## Missing corroboration and next-test protocol

The operator reported **no controller/plant observation** (“I didn't pay
attention”). Availability for recovery is not observation. Independent UI/FR35/
physical corroboration is **not observed**; full retained-claim status remains
**inconclusive** for both procedures. No unexpected effect was reported; absence
of a report is not a safety claim.

For every subsequent test:

The implemented [shared procedure](observation-procedure.md) and
[private run sheet](write-run-sheet.md) now apply across every class and route.

1. Show the current live value/mode and proposed exact change.
2. Wait for explicit approval **for that test** before changing anything.
3. Allow the operator to read the actual plant; register exactly their report,
   including no observation or unexpected behavior.
4. Restore the captured original under the approved finite bound and verify it.
   Do not leave an altered plant indefinitely waiting for a reply. Agree bounded
   readback/local recovery or explicitly approved timed restoration before acting.

No further test is authorized by this record alone. Longer natural-boundary,
thermal-response and persistence sessions remain separately approved work.

## Subsequent per-test-approved mode observation

After the initial smoke tests, the operator explicitly approved a new circuit 1
permanent-comfort → permanent-reduced test with a one-off 120-second restoration,
and chose the manufacturer cloud portal for readback. The operator then reported:
**“Both FR35 room unit and cloud portal show reduced mode.”** This adds local
room-unit and cloud **controller-display corroboration**, not measured thermal
response. Exact observation/portal refresh timestamps were not supplied, so do
not claim independently timed cloud freshness or physical heat delivery.

| Event | UTC time | Result |
|---|---|---|
| Per-test preflight / request | 18:51:54.779 | Original mode 3, targets 20.0/18.0 °C; HA climate request to mode 2 reported success |
| HA stored readback | 18:51:58.439 | Permanent reduced; runtime channel still cached mode 3 |
| Direct SDK readback | 18:52:10.245 | Stored/runtime mode 2, regulation 2, targets unchanged |
| Operator display report | Exact time not supplied | Both FR35 and cloud portal displayed reduced mode |
| Scheduled restoration due | 18:53:54.796 | One-off guarded request to original mode 3, not a recurring automation |
| Timed restoration result | 18:53:58.697 | Action success; HA stored mode permanent comfort, targets original; HA runtime still cached mode 2 |
| Independent final SDK check | 18:54:22.912 | Stored/runtime mode 3, regulation 1, targets 20.0/18.0 °C |

The planned timer was 120 seconds; execution/readback completed a few seconds
after its due time. Actual controller mutation instants are not available, so
do not assert a hard independently measured 120-second altered-state maximum.
Future finite tests should reserve time for remote restoration latency. The
one-off timer was removed after original stored-state verification; no duplicate
manual restoration or recurring job was left. Final SDK checks verified originals.

The mode operation now has controller-display corroboration in this separate
run, but remains **inconclusive for the full retained claim**: natural override
retention boundaries, longer operational response and lifecycle observations are
still missing. The initial target smoke test still has no operator target display
readback; it requires its own explicitly approved observed test.

## Subsequent per-test-approved comfort-target observation

The operator separately approved `number.set_value` for **20.0 → 20.5 °C**,
keeping permanent comfort and reduced target **18.0 °C** unchanged, with a
guarded one-off restoration starting after 110 seconds to reserve execution
time within the two-minute budget. The operator reported **20.5 °C on the cloud
portal**, specifying that the FR35 cannot display this configured target.
Count this as cloud controller-value corroboration only, not FR35 target evidence
or an independent physical measurement. Exact portal-refresh/observation times
were not supplied.

| Event | UTC time | Result |
|---|---|---|
| Per-test preflight / request | 18:55:24.703 | Originals verified; HA number request to 20.5 °C succeeded |
| HA readback | 18:55:28.372 | Number, setting and climate target 20.5 °C; mode 3 and reduced 18.0 °C unchanged |
| SDK readback | 18:55:41.799 | Target 20.5 °C, mode 3, regulation 1; calculated flow target 33 °C |
| Operator portal report | Exact time not supplied | Configured comfort target 20.5 °C; FR35 target readback unavailable |
| Restoration after readback | 18:56:40.483 | Separately authorized HA request to original 20.0 °C succeeded |
| HA restoration read | 18:56:44.141 | Number, setting and climate target 20.0 °C; mode/reduced target unchanged |
| Final SDK verification | 18:57:01.727 | Targets 20.0/18.0 °C, stored/runtime mode 3, regulation 1, calculated flow target 30 °C |

Restoration completed early once the operator had read the target, with a
conservative pre-action-to-HA-restoration interval **under 80 seconds**. The
one-off target timer was removed after verified restoration, before its due
time; no recurring or pending test/restoration job remains from these tests.

This separate run adds cloud display corroboration to number-route storage and
controller-use observations. It does not validate the climate-edit route, thermal
response, later scheduled target use, restart retention or other parameters.
Full retained-claim status remains **inconclusive**. Every additional test needs
its own displayed starting state, exact approval and recorded operator readback.

## Procedure audit of these historical manual records

| Record | Approval scope | Operator report | Closure | Remaining limitation |
|---|---|---|---|---|
| Initial mode/target smoke sub-runs | Initial two-sub-run plan, not the later stronger per-test workflow | Operator did not observe plant/displays | Originals verified | No independent operator observations; do not manufacture new approval/readback events |
| Subsequent mode test | Shown state and explicit approval for this mode change/timed restoration | FR35 and cloud displayed reduced | Timed restoration succeeded; originals verified | Exact operator/source times unknown; restoration latency reported; no discriminating thermal/lifecycle evidence |
| Subsequent target test | Shown state and explicit approval for this target change/timed restoration | Cloud configured target 20.5 °C; FR35 target unavailable | Early restoration succeeded; originals verified | Exact operator/source times unknown; cloud is not physical evidence; no thermal/lifecycle result |

These remain manual records, **not version 2 recorder output**. The stricter
schema cannot recover absent timestamps or missing physical observations. Reuse
the findings only for their stated scopes; new tests need new approved cards.

## Later select-route observation with recorder failure

On 2026-12-11 the operator explicitly approved the shown circuit 1 HA
`select.select_option` transition **permanent_comfort → permanent_reduced**,
unchanged targets **20.0/18.0 °C**, early restoration after readback and a guarded
one-off fallback due at 90 seconds within an intended 120-second budget. Local
observer/recovery availability was affirmed. Baseline HA reads and write-disabled
SDK mode reads confirmed originals before the single action.

| Event | UTC time | Actual result |
|---|---|---|
| HA select request / result | 19:30:27.869 / 19:30:31.874 | HTTP 200; select permanent_reduced; separate SDK stored mode 2; targets unchanged |
| Operator report received | 19:31:29.980 | **“FR35 shows reduced mode. Nothing else observed.”** |
| Early guarded restoration request / result | 19:31:39.722 / 19:31:43.243 | HTTP 200; original permanent_comfort; targets unchanged |
| Restoration verification | 19:31:49.651 | HA select permanent_comfort, SDK stored mode 3, targets 20.0/18.0 °C |
| Fallback timer due | 19:31:45.726 | Early restoration held a cross-process lock against duplicate timer/manual actions; timer subsequently removed after verification |
| Final direct runtime verification | 19:32:34.594 | Write-disabled SDK runtime mode 3, regulation 1 |

The operator's exact observation/sample timestamps are unknown; reception time
is not a device sample time. The report corroborates the FR35 mode display only.
**No other physical observation was reported.** No cloud report, thermal result,
natural boundary, persistence or full-class validation is inferred.

The repository recorder stopped at **19:30:27.950 UTC** with `recorder_error`
after five valid samples, before recording the action annotations. The private
driver supplied proposal deadlines using the scheduler's `+01:00` timestamp;
the recorder requires UTC (`+00:00`/`Z`). The resulting record remains
**inconclusive**, with missing protocol/criteria. The independently stored action,
operator report and restoration records are supporting manual evidence, **not a
completed recorder write run**. Preserve all raw records without rewriting them.

The private driver was corrected offline to normalize scheduler deadlines to UTC,
validate annotations before appending them, and refuse an action if the recorder
has already ended. This correction was not replayed on hardware and does not
retroactively repair the failed run. Any next test needs new explicit approval.

Original stored state was verified about 82 seconds after the first request;
actual mutation instants remain unknown. HA runtime channels were still reporting
reduced at the immediate restoration read; the later direct SDK runtime check
confirmed return. Do not present cached HA runtime as simultaneous fresh evidence.

## Corrected recorded select-route test

The operator separately approved a new run after a fresh baseline showed
permanent comfort, SDK stored mode 3 and targets 20.0/18.0 °C. The approved
select-route change and early/90-second guarded restoration were unchanged;
this was not an automatic replay. A new private record was created, leaving
the failed prior run intact. Scheduler deadlines were converted to UTC and
annotations validated before the single HA action.

| Event | UTC time on 2026-12-11 | Actual result |
|---|---|---|
| HA select request / result | 19:36:17.663 / 19:36:21.262 | HTTP 200; select permanent_reduced; SDK stored mode 2; targets unchanged |
| Post-action SDK verification | 19:36:27.700 | Stored mode 2 |
| Operator report received | 19:37:32.846 | **“FR35 shows reduced mode.”** |
| Guarded early restoration request / result | 19:37:34.867 / 19:37:38.569 | HTTP 200; original permanent_comfort |
| Restoration verified | 19:37:44.984 | HA select permanent_comfort, SDK stored mode 3, targets 20.0/18.0 °C |
| Final direct runtime check | 19:38:08.701 | SDK runtime mode 3, regulation 1 |
| Recorder end | 19:38:17.654 | Normal duration stop after 120.01 seconds; 60 valid samples, zero read/attribute gaps; inconclusive |

Proposal, approval and action were captured by the recorder without the earlier
UTC annotation error. The exact FR35 report was retained in a private operator
record and referenced through a recorder `context` annotation: actual observation
and source-sample times were unspecified, so no structured observation timestamp
was fabricated. No physical report was supplied; do not reinterpret that absence
as a specific observation that nothing changed. Stored-mode evidence and linked
verified closure were recorded separately from missing material criteria.
The recorder captured proposal, approval, action, operator-report context and
verified closure. Its footer confirms those action/closure gates, but no structured
controller/physical readback or material criterion passes. Later criterion/stop
entries were not ingested before the duration end and must not be presented as
footer evidence. The normal stop resolves the earlier recorder-error issue, not
the outstanding physical/lifecycle/freshness validation requirements.

The fallback was due at 19:37:35.943 UTC. Early restoration began just before
that time; a cross-process lock prevented a duplicate timer action. The timer
was removed after verified restoration. Original stored state was verified
about 87 seconds after the first request; actual mutation instants are unknown.
Final runtime corroboration occurred later and must retain its actual time.

The controller-display report supports this route's mode selection, not heat
delivery, natural scheduling or persistence. Full-claim evidence remains
**inconclusive**. No subsequent write is authorized by completion of this test.

## Recorded comfort-target number test

After fresh HA and SDK reads confirmed comfort target 20.0 °C, reduced target
18.0 °C and permanent comfort (stored mode 3), the operator explicitly approved
a new HA `number.set_value` test **20.0 → 20.5 °C** with unchanged mode/reduced
target, cloud configured-target readback, early restoration and a guarded
90-second fallback within the intended 120-second budget. This was a separately
approved number-route test, not an unapproved extension of the mode run.

| Event | UTC time on 2026-12-11 | Actual result |
|---|---|---|
| HA number request / result | 19:41:54.152 / 19:41:57.688 | HTTP 200 |
| Post-action verification | 19:42:04.018 | HA number and SDK comfort target 20.5 °C; stored mode 3, reduced target unchanged |
| Operator report received | 19:42:53.695 | **“It's now at 20.5 °C in the cloud portal”** |
| Early guarded restoration request / result | 19:42:55.709 / 19:42:59.279 | HTTP 200 |
| Restoration verified | 19:43:05.668 | HA number and SDK comfort target 20.0 °C; permanent comfort, stored mode 3, reduced 18.0 °C |
| Recorder end | 19:43:24.239 | Normal operator stop after 90.10 seconds; 60 valid samples, zero read/attribute gaps; inconclusive |

The fallback was due at 19:43:10.176 UTC and was removed after early restoration
verification. Captured original target was verified about 72 seconds after the
first request; actual mutation instants remain unknown. No SDK writes occurred.

The exact portal report was retained privately and referenced with a recorder
`context` annotation. Actual observation/portal-refresh timestamps were not
supplied; receipt time is not a source sample time, so no structured observation
time was fabricated. FR35 cannot display this configured target; no FR35 target
report or independent physical observation was supplied. Cloud value readback
corroborates the displayed setting, not delivered heat or independence from
controller telemetry. Stored-target evidence and verified linked closure remain
separate from missing controller-use, physical, freshness and lifecycle criteria.

The recorder captured UTC proposal, approval and action without the previous
annotation error; storage evidence was annotated after direct SDK corroboration.
The recorder captured the operator-report context and verified closure, then ended
at the requested operator stop. Its footer marks storage observed and approved
action/closure recorded; structured controller/physical readback and other material
criteria remain missing. Full-claim classification remains
**inconclusive**; no thermal response, later scheduled use, persistence, other
parameter or climate-edit route validation is claimed. No next write is authorized.

## Recorded storage-only underfloor-curve test

The operator selected a brief **storage-only** circuit 1 curve test despite absent
useful demand evidence, then explicitly approved the shown **0.9 → 1.0 → 0.9**
HA number route and guarded 90-second fallback within the intended 120-second
budget. Preflight found `A2a` active at 0.9 (native increment 0.1), inactive radiator
peer `A2` at 1.6, permanent comfort (mode 3), targets 20.0/18.0 °C, reported room
21.1 °C, average outdoor 9 °C and calculated flow target 0 °C. These are controller
telemetry, not independent physical measurements. No profile/permission changes
were performed to manufacture applicability or demand.

| Event | UTC time on 2026-12-11 | Actual result |
|---|---|---|
| HA number slope request / result | 19:50:12.609 / 19:50:16.479 | HTTP 200 |
| Post-action verification | 19:50:17.557 | HA and SDK slope 1.0; underfloor active; radiator inactive at 1.6; mode 3, targets unchanged |
| Operator report received | 19:51:15.852 | **“Slope value 1.0 confirmed, read from the cloud portal”** |
| Guarded early restoration request / result | 19:51:17.816 / 19:51:21.207 | HTTP 200 |
| Restoration verified | 19:51:27.661 | HA and SDK slope 0.9; active underfloor, inactive radiator peer 1.6, mode 3, targets 20.0/18.0 °C |
| Recorder end | 19:51:52.708 | Normal operator stop after 100.12 seconds; 66 valid samples, zero read/attribute gaps; inconclusive |

The fallback was due at 19:51:26.083 UTC. Early restoration began before its due
time; the shared lock prevented a duplicate timer action. Verification completed
about 1.58 seconds after the fallback's due time and about 75 seconds after the
first request, within the intended 120-second budget. Actual controller mutation
instants remain unknown; do not assert a hard real-time maximum. The timer was
removed after verified originals. No SDK write occurred.

The exact cloud slope report was retained privately and referenced through a
recorder `context` annotation. Actual observation/portal-refresh times were not
supplied and were not fabricated. The portal report corroborates the stored/displayed
slope, **not active curve calculation or delivered heat**. Storage evidence and
linked verified closure were recorded separately; an operator stop was requested.
The recorder captured proposal, approval, action, observed storage criterion,
operator-report context and verified closure, then ended at operator stop without
recorder error. Missing structured controller/physical observations and remaining
criteria are preserved in its footer, not overridden by the storage-only objective.
The intended storage smoke test has corroboration, but full C-family acceptance
remains **inconclusive** pending useful demand, discriminating controller calculation,
physical response and lifecycle evidence. No other slope/profile/circuit is validated.

## Recorded daily-program storage/display test

After inspecting the complete original program privately, the operator explicitly
approved a circuit 1 daily-program replacement that moved the first window's start
**one minute later**, retained its end and unused second slot, and restored the full
captured original. Mode, targets and inactive weekly peer were to remain unchanged.
The operator approved program-display readback and a guarded 90-second fallback
within the intended 120-second budget. Exact household windows and the full
expected/requested documents remain in private artifacts, not this public summary.

Preflight caught an invalid recorder signal kind before any write: the HA program
sensor is an active/inactive enum with its program in attributes. The private plan
was corrected and validated offline, then the full baseline was freshly rechecked.
No service request or hardware replay resulted from that preflight error.

| Event | UTC time on 2026-12-11 | Actual result |
|---|---|---|
| HA program request / result | 19:56:55.659 / 19:56:59.193 | `set_circuit_program`, circuit 1, daily, complete expected original, `preview_only:false`; HTTP 200, outcome verified, read-back matches |
| Post-action verification | 19:57:05.567 | Complete requested daily program matched SDK/HA; weekly inactive and unchanged; stored mode 3, targets 20.0/18.0 °C |
| Fallback due | 19:58:10.695 | Approved one-off guarded restoration |
| Restoration request / result | 19:58:12.334 / 19:58:15.994 | Complete original restored using complete modified program as expected; HTTP 200, outcome verified, read-back matches |
| Operator report received | 19:58:13.148 | Cloud portal reported the requested window, including changed start and retained end; exact words retained privately |
| Restoration verified | 19:58:22.389 | Complete original daily program and unused slot matched HA/SDK; inactive weekly peer unchanged; stored mode 3, targets 20.0/18.0 °C |
| Recorder end | 19:58:45.757 | Normal operator stop after 110.12 seconds; 72 valid samples, zero read/attribute gaps; inconclusive |

The fallback started before the attempted early restoration; the shared lock
blocked a duplicate write. The timer was removed after independent verification.
Verification completed about 11.69 seconds after the due time and about 87 seconds
after the first request. Actual mutation instants remain unknown; no hard real-time
maximum is asserted. No SDK writes occurred.

The operator report was received during restoration. Actual observation and portal
refresh times were not supplied, so do not assign it a precise edited-state sample
time or treat receipt as a fresh read. The operator did not report the unused slot
or independent physical behavior; complete SDK/HA verification remains separate
from the display report. Private exact wording was referenced through recorder
context without publishing the household schedule or fabricating structured timing.

This is **program storage/display corroboration**, not automatic operation: permanent
comfort was preserved, and no natural schedule entry/exit, controller-clock behavior,
thermal response or persistence was tested. Storage criterion and linked closure
were recorded; full P-family acceptance remains **inconclusive**. Other circuits,
weekly kind and HA preview routes are not validated by this operation.
The recorder captured proposal, approval, action, observed storage criterion,
operator-report context, linked verified closure and stop. Missing structured
controller/physical observations and remaining criteria are preserved in its footer.

## Recorded DHW-target number test

The operator separately approved cylinder 1's HA number target **60 → 61 °C**,
display readback and early/90-second guarded restoration within the intended
120-second budget. Fresh baseline confirmed parameter `2` active at 60 °C,
native step 1 °C, inactive cylinder-A peer `HP2` at 60 °C, permanent comfort
(stored mode 3) and room targets 20.0/18.0 °C. Reported cylinder temperature
was 43 °C; this controller telemetry alone did not establish charging behavior.
No hygiene/protection settings were changed.

| Event | UTC time on 2026-12-11 | Actual result |
|---|---|---|
| HA number request / result | 20:01:48.940 / 20:01:52.471 | HTTP 200 |
| Post-action verification | 20:01:58.811 | HA and SDK target 61 °C; cylinder 1 active, inactive cylinder-A target 60 °C, mode/room targets unchanged |
| Operator report received | 20:02:59.052 | **“It's 61 °C now in the cloud portal”** |
| Early restoration request / result | 20:03:00.930 / 20:03:04.458 | HTTP 200 |
| Restoration verified | 20:03:10.832 | HA and SDK target 60 °C; cylinder applicability, peer, mode and room targets unchanged |
| Recorder end | 20:03:29.024 | Normal operator stop after 100.10 seconds; 66 valid samples, zero read/attribute gaps; inconclusive |

Restoration began before the fallback due at 20:03:02.841 UTC. The shared lock
prevented duplicate restoration; the timer was removed after verification.
Originals were verified about 82 seconds after the first request and about
8 seconds after the fallback due time. Actual mutation instants remain unknown;
no hard real-time maximum is asserted. No SDK writes occurred.

The exact cloud report was retained privately and referenced through recorder
context. Actual observation/portal-refresh times, charging indication and physical
response were not supplied; no structured timing or charging result was inferred.
The recorder captured proposal, approval, action, observed storage criterion,
operator-report context, verified closure and stop without recorder error.

This supports **DHW target storage/display**, not cylinder charging, delivered heat,
hygiene behavior or later persistence. The footer retains missing controller-use,
physical and source-freshness criteria; full DHW acceptance remains **inconclusive**.
The inactive cylinder-A route is not validated. No next write is authorized.

## Recorded reduced-target number test

The operator separately approved circuit 1's HA number reduced-target change
**18.0 → 18.5 °C**, cloud configured-target readback and early/90-second guarded
restoration within the intended 120-second budget. Fresh HA/SDK baseline confirmed
18.0 °C, native step 0.5 °C, comfort 20.0 °C, permanent comfort (mode 3), active
underfloor slope 0.9 and DHW target 60 °C. No mode prerequisite was performed.

| Event | UTC time on 2026-12-11 | Actual result |
|---|---|---|
| HA number request / result | 20:06:26.957 / 20:06:30.490 | HTTP 200 |
| Post-action verification | 20:06:32.056 | HA and SDK reduced target 18.5 °C; comfort/mode/profile/slope/DHW unchanged |
| Operator report received | 20:07:33.694 | **“it's now 18.5 °C in the cloud portal”** |
| Early restoration request / result | 20:07:35.610 / 20:07:39.099 | HTTP 200 |
| Restoration verified | 20:07:45.533 | HA and SDK reduced target 18.0 °C; comfort 20.0 °C, mode 3, active slope 0.9 and DHW 60 °C unchanged |
| Recorder end | 20:08:07.058 | Normal operator stop after 100.12 seconds; 66 valid samples, zero read/attribute gaps; inconclusive |

The fallback was due at 20:07:46.900 UTC. Original state was verified before that
due time and about 79 seconds after the first request; actual mutation instants
remain unknown. The shared restoration lock guarded against duplicate writes,
and the timer was removed after verified originals. No SDK writes occurred.

The exact portal report was retained privately and referenced through recorder
context. Actual observation/refresh times and physical observations were not
supplied; no structured timing was fabricated. Storage evidence and linked
verified closure were recorded, and an operator stop requested after restoration.
The recorder captured proposal, approval, action, observed storage criterion,
operator-report context, verified closure and stop without recorder error. Its
footer retains missing structured controller/physical readbacks and material criteria.
This corroborates **reduced-target storage/display**, not reduced-phase target use:
permanent comfort remained selected. Physical response, later use and persistence
remain untested; full target-family acceptance is **inconclusive**. No next write
is authorized by this test.
