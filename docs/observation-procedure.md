<!-- SPDX-License-Identifier: Apache-2.0 -->

# Shared supervised write-observation procedure

**Show current state → approve this exact test → execute one change → obtain
the operator's actual readback → restore and verify.**

This is mandatory for all future validation actions: every circuit, mode,
numeric target/threshold, curve, program, HA route, prerequisite and restoration.
It governs supervised evidence collection, not ordinary integration usage or a
new production permission mechanism. It authorizes no live access, write,
deployment, restart or unattended job. The maintainer's
[claim criteria](write-validation.md) remain applicable; this process does not
turn a short observation into complete hardware validation.

## 0. Prepare and rehearse read-only

Create a private copy of the [run sheet](write-run-sheet.md) for one named route.
Identify actual model/firmware, installed source/payload and provenance, physical
circuit/profile, enabled controls and relevant demand/context. Reference verified
facts with dates; recheck changed or stale facts rather than guessing.

Run a separately authorized, bounded [recorder rehearsal](evidence-recorder.md)
against explicit entities before changed-value testing. Confirm availability,
actual attribute names, report ages, cadence, private output and gap handling.
Do not execute a service, refresh the integration, enable diagnostics or change
polling to improve a rehearsal. A rehearsal with no action is **inconclusive as
write evidence**, even when the recorder works correctly.

Suggested read-only rehearsal: 120 seconds, 30-second intervals, no more than
four explicitly approved signals (at most 16 planned state GETs). Set request
and stale bounds for the actual sources. Parameters normally poll every 300
seconds; this rehearsal may not see a new parameter sample. Report that limitation
instead of fabricating freshness. Use a longer separately approved rehearsal if
the actual procedure requires it. Preserve the private start/end record, gaps,
timestamps and output paths; record tooling success separately from hardware status.

On the installed HA Core, REST `last_reported` can be serialized from an older
cache even while the live property advances. See the
[confirmed timestamp limitation](evidence-recorder.md#cached-rest-timestamp-investigation).
For acceptance observations, arrange a bounded separately authorized live-property
timestamp companion and appropriate controller corroboration. Apply source-specific
cadence limits (parameters and channels differ), not a blanket threshold. Never
substitute request time for sample time or reinterpret old recorder samples using
a later companion. No forced refresh, polling change or deployment is authorized.

HA origin/token must be explicitly supplied and protected for the repository
recorder. Connected MCP access is not that token and does not establish a recorder
rehearsal. If unavailable, keep the rehearsal gate open; a separately approved
manual smoke test must be labelled as such, not presented as full acceptance.

## 1. Show the actual current state and proposed test

Before asking for approval, show the operator a concise test card containing:

- Run/procedure ID, exact HA route and circuit/parameter.
- Current native setting **and its observation source/time**; mode, other target,
  active profile/program and relevant unchanged context.
- Exact proposed old → new transition, current limits/grid and expected result.
- What the operator should read, where, and which physical observation would
  distinguish the intended effect. Do not assume an FR35 displays every target.
- Absolute observation/restoration deadlines, total altered-state budget, stop
  conditions and the captured originals to restore.
- Restoration route and recovery arrangement, including local availability if
  remote access fails. A timed restoration needs its own explicit approval.

For programs show the **complete current/expected and proposed replacement**
privately, not just edited slots. Never expose identifiers, tokens or private
home schedules in public evidence. If a required input is missing, the card is
non-executable. A previous screenshot or historical setting is not a new baseline.

## 2. Obtain explicit approval for this test

Wait for affirmative approval of the shown route, value, scope, bounds and
restoration arrangement. Record the operator's actual decision and decision time.
Read permission, batch selection, prior smoke-test permission and successful
earlier writes are **not approval of the next test**. A proposed value, an
unanswered question or silence is not approval.

Immediately before acting, recheck the original state and relevant context. If
the value, mode, profile, program or deadline changed, stop, show a revised card
and obtain new approval. Do not silently adapt, perform a prerequisite or bypass
an integration refusal using the SDK. Record a `proposal`, then `approval`, then
an exactly matching `action` in the recorder; a new proposal invalidates earlier
approval. The recorder records approval claims, not proof of their authenticity.

## 3. Execute exactly one approved action

Use the installed integration through HA UI/MCP, with exact arguments. Record
request/result times and accepted/refused/unknown/unchanged result separately
from state readback. Keep SDK corroboration read-only. Do not automatically retry
a refused, uncertain or timed-out write, and do not interpret a matching later
value as proof that the uncertain request succeeded.

Each prerequisite, restoration and next route is a separate action/run. The
original test's approval can explicitly authorize its named restoration; it does
not authorize a new experiment. Preserve the reference between those records.

## 4. Ask for and register the actual operator readback

Ask **after the action**, naming the configured value/mode to read and distinguishing
it from measured temperature or a calculated target. Record exactly what the
operator reports, with source, actual observation time if known, ingestion time,
source refresh/sample time if available, units, uncertainty and unexpected effects.
Missing observation/refresh times stay unknown; never substitute reply/ingestion
time as a device sample time. If exact event time is unknown in a retrospective
report, retain it in the manual ledger with that limitation rather than inventing
a recorder timestamp. Source-provided time is optional but must not be in the future.

| Source | What it can corroborate | What it cannot establish alone |
|---|---|---|
| HA state / SDK read | Stored settings, reported runtime/regulation/calculated values | Independent controller display or physical response |
| Controller UI / FR35 display | What that local display actually showed | Every target, delivered heat, independent temperature measurement |
| Manufacturer cloud portal | Configured value/mode shown by the portal | Timely controller sample when refresh unknown, FR35 readback, physical effect |
| Plant observation / physical measurement | The specifically observed pump/flow/temperature/charging behavior under recorded conditions | General safety or unrelated lifecycle/firmware behavior |

Two displays backed by the same controller are not two independent physical
measurements. Our FR35 mode observation and cloud-only comfort-target observation
must retain their different scopes. "Did not pay attention", stale, unavailable,
ambiguous and absent-demand readings are **not observed**, not a pass. Contradictions
or unexpected behavior stop further experimentation and require investigation.

Use structured `operator_readback` events, not bare `controller_ui`/`physical`
notes, for recorder readiness. Record appropriate controller **and** physical
corroboration and all material criteria. A cloud report alone must remain partial.
Observations after restoration cannot validate the edited-state result.

## 5. Restore and independently verify closure

Do not leave an altered plant indefinitely while waiting for the operator's
reply. Agree deadlines and local recovery before the action. Schedule only a
specifically approved, one-off guarded restoration; reserve execution/readback
time **inside** the total budget. Remote timers are not hard real-time guarantees.
Record planned due time, actual result and verification time, including lateness.

Re-read state before restoration. Restore the captured original only when the
current state still matches the test and no intervening relevant change is evident.
Do not overwrite another client's change or blindly retry an uncertain restoration.
If already restored, verify without sending a duplicate write. If remote recovery
is uncertain, involve the local operator and record the unresolved condition.

Verify restored native values, stored/runtime mode and unchanged related settings
through fresh appropriate readbacks; separately record any final display/plant
observations. Record a `closure` referencing the restoration run. A restoration
request or timer deletion is not verified closure. Remove a one-off timer only
after verification or an explicit safe recovery decision; leave no recurring job.

Keeping a changed final configuration instead of restoring is permitted only if
that exact outcome was explicitly approved **before** the test. Record
`restore_required:false` and the reason in the shown proposal; do not use it as
an after-the-fact waiver. Existing requests to restore originals remain binding.

## 6. Classify and publish honestly

Use [the class's material acceptance criteria](write-validation.md#procedure-families-claims-and-discriminating-observations),
not just completion of this workflow. Distinguish storage, controller use,
controller-display report, physical consequence, lifecycle and restoration.
The recorder produces at most **ready_for_review**, never automatic hardware
validation. Missing physical/lifecycle/freshness evidence remains inconclusive.

Retain private records, run references and gaps. Publish a sanitized per-class
summary with model/firmware/artifact, exact operation, observations and limitations.
Do not retroactively reconstruct approvals/timestamps or relabel historical manual
records as recorder output. A new test requires a new card and new approval.

## Applying the procedure to every write family

| Family / route | Additional information to show before approval | Operator readback / consequence to record |
|---|---|---|
| M / changed R, select or climate | Stored/runtime mode, existing phase/targets, exact destination and protection caveats | Local/portal mode; regulation and appropriate plant response; natural return/boundary if claimed |
| N / T room targets, number or climate | Intended comfort/reduced parameter, current mode, both targets, native grid and room feedback | Configured target on a display that supports it, correct target use, flow/room response under suitable demand |
| N DHW | Actual cylinder, current target, charging/program context and limits | Selected cylinder target/charging indication, measured cylinder and appropriate charging observations |
| N thresholds | Exact threshold and setback phase, controller-used outdoor input, comparison context | Correct regulation/shutdown reason plus relevant observed circuit behavior |
| C curves | Active profile and inactive peer, slope, unchanged limits/targets, prediction and clipping context | Displayed slope, calculated flow response and appropriate measured flow/plant behavior |
| P programs | Full current/expected and proposed program, D9 kind, clock/weekday, unchanged peer/mode, natural deadlines | Full display/readback, real automatic entry/exit, target use and heating response |
| Q previews / no-change R | Exact preview/no-change request and unchanged baseline; no changed-write claim | Actual preview/refusal/no-change response; unchanged settings, with offline no-POST evidence separately |
| Prerequisite / restoration | Captured original and exact separate action, relation to parent run, guards and bounds | Result plus verified final state; never treat it as an unrecorded second action |

No family inherits success from another. Preview/no-change records remain
supporting evidence and do not need artificial writes or physical effects to
make the changed-write recorder readiness gate pass.
