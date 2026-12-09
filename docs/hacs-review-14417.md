<!-- SPDX-License-Identifier: Apache-2.0 -->

# HACS submission #14417: review and remediation plan

This document preserves the review and interprets the work needed to address it.
It is a planning record, **not evidence that writes have been hardware-validated,
that remediation has been implemented, or that HACS has accepted the submission**.
The interpretation below is the integration maintainer's analysis, not additional
requirements quoted from the reviewer.

## Source and status

- Repository submission: [hacs/default PR #14417](https://github.com/hacs/default/pull/14417).
- Reviewer: **frenck** (HACS repository member).
- Review submitted: **2026-11-26 at 08:28:26 UTC**.
- Review state: **CHANGES_REQUESTED**.
- [Direct review permalink](https://github.com/hacs/default/pull/14417#pullrequestreview-6070693392).
- Reviewed HACS submission commit: `6f4971b5ff5962a368385cad19d3eef11644b41c`.
  This is the catalog-entry commit, not the integration source commit.
- Review retrieved through the GitHub API on **2026-12-08**. This document records
  that review, rather than promising that its status will remain current.

## Verbatim review

The review text below is unchanged, presented as a Markdown quotation so that
paragraphs wrap and the numbered item and inline code render normally. The
reviewer's promotional HTML signature is omitted.

> Hi @CircuitLantern, thanks for the submission, and for the care that went into the write safeguards. 👋
>
> One thing needs sorting before this can go into the catalog: the write support for a boiler.
>
> 1. The README (lines 93-97) and the options dialog (`strings.json` line 36) both say the writes and their physical effects are not live-validated: target persistence after expiry, reboot persistence and firmware compatibility are open, and only one climate smoke test is mentioned. At the same time the integration writes to the circuit mode parameters the firmware hides at DEVELOPER level (`hvclient/policy.py` lines 123-135, `hvclient/modes.py` lines 40-68), to heating curves at PLUMBER level (`hvclient/curves.py`) and to full comfort programs. Opt-in and read-back verification are good, but they do not tell a user what the boiler actually does with these values. Heating hardware is not the place to ship writes on a "should work" basis.
>
>    Please either document, per write class (circuit mode, numeric targets, heating curves, programs), which controller model and firmware you verified it on and what you observed, or release with only the writes you have verified and add the rest once they are. Reads, sensors and the verified writes can stay as they are.
>
> Once that's addressed, push a new release and re-request review.
>
> ../Frenck

## What the reviewer explicitly asks for

1. Address the gap between released write capabilities and live-device evidence.
2. For each of **circuit modes, numeric targets, heating curves, and programs**,
   document the verified controller model, firmware, and observed behavior;
   **or** release only verified writes and add other writes after verification.
3. Reads, sensors, and verified writes may remain.
4. After remediation, publish a new release and re-request review.

The review does **not** specify a mandatory certification, a fixed number of
controllers, a prescribed test duration, or an exact test script. It also does
not say that all controls must be removed permanently. Those should not be
invented as HACS requirements. Acceptance still belongs to the reviewer; meeting
our own checklist is not an assurance of acceptance.

## Interpretation: why the current evidence is insufficient

The blocker is substantive, not merely wording. Default-deny permissions,
explicit opt-ins, range checks, read-back verification, and careful protocol
handling reduce software risks. They do not establish the heating controller's
physical response, duration of an override, persistence of a stored target, or
behavior across firmware versions.

Evidence needs to be separated into four layers:

| Evidence | What it supports | What it does not establish |
|---|---|---|
| Firmware analysis | Parameter meanings, mappings, controller logic on the analyzed version | Actual behavior of another controller/firmware or installation |
| Automated SDK/HA and loopback tests | Validation, serialization, permissions, error handling, software behavior | Pump operation, heat delivery, real-device expiry or reboot behavior |
| Live reads, previews, and POST read-back | Device connectivity, advertised metadata, stored values or accepted requests | That the intended regulation or physical effect actually happened |
| Recorded live-device observations | Behavior of the tested operation on the identified model/firmware and setup | Untested operations, other firmware, or every installation |

Current documentation describes firmware analysis of **2.7.4**, separate SDK
live reads/previews on firmware reporting **smart_hv_3.4.0**, and an initial user
report that climate entities appeared to work. These are useful but must not be
combined into a claim that all write classes were validated on 3.4.0. The smoke
report does not identify each action, physical response, expiry, or reboot
outcome. The reporting controller model must be established rather than inferred
from the integration name.

There is also a [limited numeric write record from 2026-11-09](parameter-setter.md#live-validation--2026-11-09):
parameter `4` was changed **20.5 → 21.0 → 20.5 °C** through the standalone setter,
with matching POST responses and separate GETs. The unit had previously reported
3.4.0; identity/version was not re-read during that run. No physical response,
independent mode measurement, or reboot persistence was observed. Preserve this
as evidence of immediate storage/read-back for one setting, not validation of
the numeric class or the installed HA action path.

DEVELOPER and PLUMBER catalog levels are part of the reviewer's concern about
the scope of exposed controls. They are not permission grants or proof of
safety. Renaming controls, hiding their level, strengthening the warning, or
adding another acknowledgement would not supply the missing evidence.

See the existing [validation boundary](home-assistant.md#testing-and-validation-boundary),
the [SDK reference](library.md), and the [channel guide](channel-guide.md).
Reported operating modes and regulation states are useful supporting telemetry,
but are not themselves proof of pump operation or delivered heat.

## Decision: retain writes backed by recorded validation

The maintainer has selected **Path A: retain writes and collect recorded
validation**. The development objective is to substantiate the existing write
support across all four classes, not to prepare a read-only release or remove
controls by default. Scope reduction is no longer the selected remediation path.

Collect and publish a sanitized evidence record per class and supported operation.
A successful permanent comfort command does not validate all six mode codes;
a room target edit does not validate a DHW target or a heating curve. Plan
coverage for the existing capabilities, identifying applicable circuits/profiles
and the controller model/firmware scope each record actually supports.

This decision is an objective, not a validation result. With the currently
recorded evidence, **no class should be marked fully hardware-validated**.
Missing or inconclusive evidence remains a release/re-review blocker for the
affected intended capability. Obtain further observations or seek targeted
reviewer clarification; do not silently convert this plan to a narrower or
read-only release. Any necessary scope change requires a separate maintainer
decision, and unverified writes must not be presented as verified.

Default-off is not the same as unsupported: an unverified write that a user can
enable remains a shipped capability. A cosmetic UI change or hidden option is
therefore insufficient for a scope-reduction release.

The review concerns the integration. Because the SDK is bundled and independently
usable, a robust implementation should audit both HA entry points and the SDK
policy. Do not leave an easy options/service bypass. Whether experimental writes
may remain in the separately usable SDK is not explicitly decided in the review;
ask the reviewer if proposing that distinction rather than assuming it resolves
the objection. Preserve the single-source packaging design.

### Selected execution approach

Use supervised HA actions, a repository-owned read-only recorder, and controller
and physical corroboration. Collect evidence incrementally, starting with safe,
observable operations before progressing through the full intended matrix.
The first batch is a sequencing choice, not a decision to exclude other writes.
Do not force unsafe conditions or test hardware solely to satisfy a publication
deadline; defer blocked observations and keep their release gates unresolved.

## Per-class work and suggested observations

The following are **recommended validation details**, not a verbatim HACS test
specification. Exact procedures depend on the installation and must be approved
before live writes. Never force unsafe operating conditions to complete a matrix.

| Class and current scope | Evidence to collect before claiming support | Important boundaries |
|---|---|---|
| Circuit modes: `A1z`, `A11z`, `A61z`; off, automatic, permanent reduced/comfort, once comfort/reduced | Record the exact commands tested, before/after stored setting, controller-displayed mode, runtime mode/regulation state, and observed heating response. For one-time modes, observe the controller-owned return condition and timing. Where relevant and safe, record behavior after a normal restart. | Do not infer all modes/circuits from one successful command. Do not treat circuit off as a boiler shutdown or safety interlock. Do not implement replacement HA expiry logic. |
| Numeric targets: circuit comfort/reduced room targets (`4`, `5`, `7`, `8`, `HP4`, `HP5`) and DHW targets (`2`, `HP2`) | Record native units, old/new values, controller UI and read-back agreement, which target regulation actually uses, and observable response under appropriate demand. Establish whether a target remains stored when a one-time mode expires and after a safely authorized restart. | Stored targets are not temporary setpoints. Room and DHW behavior need separate evidence; lack of demand is not proof of failure or success. |
| Other numeric controls: outdoor shutdown thresholds (`11`, `12`, `13`) | Inventory these separately from temperature targets and record the intended and observed regulation behavior for each retained threshold. | They are exposed numeric writes but not simply room targets. Do not omit them because the review calls the class “numeric targets”; do not force weather/installation conditions or disable protections to test them. |
| Heating curves: radiator/underfloor slopes (`A2`, `A2a`, `A12`, `A12a`, `A62`, `A62a`) | Identify the actual circuit profile, applicable slope, bounds, old/new values, controller UI agreement, and effect on calculated/requested flow temperature and regulation under recorded conditions. Record persistence where applicable. | Radiator and underfloor profiles are not interchangeable. Keep installer limits and unrelated curve/profile settings unchanged; do not bypass cross-setting checks. |
| Comfort programs: mapped daily and weekly heating-circuit schedules | Record controller-local date/time, active program selection, full before/after windows, UI agreement, and transitions into/out of comfort under automatic operation. Verify the variants actually retained, and record persistence where applicable. | Full-window replacement is not a patch. Stored windows alone do not prove that the active program uses them. Do not change global scheduling or clocks implicitly. |

For any untested operation, record **not verified** and plan further evidence.
If validation cannot be completed safely, escalate the unresolved scope to the
maintainer and, where appropriate, the reviewer before release. Do not fill gaps
with expected firmware behavior presented as an observation.

## Suggested public evidence record

Maintain a concise, sanitized record for each retained operation:

```text
Write class / parameter / operation:
Controller model:
Controller-reported firmware:
Integration / SDK version or source commit:
HA Core version / installed artifact:
Observation date:
Procedure / recorder version / private run reference:
Relevant setup: circuit/profile, emitters, room feedback, DHW applicability:
Preconditions: mode, active program, demand, relevant temperatures:
Claim and predefined pass/fail/inconclusive criteria:
HA action / entity or service / arguments / permission:
Explicitly authorized action: previous value -> requested value:
Action result, including any uncertain outcome:
Controller UI and protocol read-back:
Runtime mode/regulation observations:
Physical observations and observation interval:
Expiry/return behavior: observed outcome, not applicable, or not tested:
Stored-target persistence after expiry: outcome or not tested:
Restart persistence: outcome or not tested:
Unexpected effects / uncertainty / conflicting changes:
Supported scope justified by this observation:
Excluded operations and compatibility limits:
```

Distinguish displayed/requested temperatures from measured ones, controller state
from physical heat delivery, and acceptance of a write from its downstream
effect. Record “not tested” honestly; if an unresolved point is material to a
retained feature, narrow support or seek reviewer clarification.

Publish only the model/firmware and non-identifying technical observations needed
to evaluate support. Do not attach credentials, MAC/serial numbers, addresses,
raw installation captures, vendor firmware/manual files, or generated
decompilation. Any screenshots or excerpts need a privacy and rights review.

## Development plan: collect evidence through the installed integration

### Architecture and evidence contract

Use three complementary components:

1. **Supervised actions through HA.** Exercise the installed climate, number,
   select, or program action: **HA → integration → bundled SDK → boiler**.
   The UI and Home Assistant MCP are alternative interfaces to this same path;
   MCP does not make an observation stronger by itself. Confirm the selected
   interface can invoke the required action and return the necessary state before
   relying on it. Each write requires explicit operator approval; do not let an
   agent autonomously cycle through a test matrix.
2. **A repository-owned, read-only recorder.** Capture a bounded, timestamped
   timeline and structured operator observations around those actions. This
   makes evidence reproducible without turning ordinary tests into hardware
   write automation.
3. **Controller and physical corroboration.** Compare the controller UI, runtime
   behavior, and appropriate operator observations or existing independent
   measurements. A successful HA service, changed entity state, and matching
   stored parameter alone repeat the evidence the reviewer found insufficient.

Direct SDK/setter runs remain useful for protocol diagnosis, but are not the sole
acceptance evidence for an HA feature. Separate three outcomes in every record:
**value stored**, **controller selected/used it**, and **operational consequence
observed**. Record the source of each observation; HA state and SDK read-back
derived from the same controller are not independent physical measurements.

All paths and artifacts below are **proposed development deliverables**, not
existing tooling or completed validation. No new live run is authorized here.

### Phase 1 — define claims and approve procedures

- [ ] Add `docs/write-validation.md` containing an operation-level capability
  matrix, procedure definitions, and eventual sanitized evidence summaries.
  Inventory all 26 parameter names, the six mode IDs for each applicable circuit,
  and every HA entry point. Group summaries by the reviewer's four write classes,
  while keeping shutdown thresholds distinct from room/DHW targets.
- [ ] Select a small first validation batch based on the actual installation
  and safe observation opportunities. Circuit 1 permanent comfort/reduced modes
  and their room targets are possible candidates, **not pre-approved writes**.
  Schedule later batches for other circuits, one-time modes, DHW, curves,
  thresholds, and program variants. Mark untested operations pending validation,
  not excluded by default. Identify missing installations/profiles or conditions
  and how their evidence will be obtained without unsafe configuration changes.
- [ ] Give each operation a procedure ID, exact claim, required conditions,
  authorized transition, relevant observations, bounded observation interval,
  and pass/fail/inconclusive criteria defined before execution. Document how
  changing demand, weather, other clients, or missing room feedback could confound
  the result. A lack of demand may make the run inconclusive, not a pass.
- [ ] Verify controller model and reported firmware at the beginning; identify
  HA Core, integration/SDK versions, source commit, and installed artifact.
  Testing a development build must not be described as testing the released tag.
- [ ] Decide which lifecycle observations are material to each claim. One-time
  behavior needs its actual controller-owned return condition and target
  persistence; schedules need relevant boundary crossings. Restart persistence
  is not a universal mandatory test in the review. Observe it where relevant and
  safely authorized, or record the limitation and narrow support/seek clarification.

**Exit criterion:** the operator has reviewed a finite procedure for each
candidate operation; expected semantics are clearly separated from observations.

### Phase 2 — implement and offline-test the recorder

- [ ] Implement `tools/record_write_evidence.py` as a read-only observer, separate
  from ordinary pytest discovery and CI hardware execution. Use the existing
  project conventions; do not add a second setter or duplicate SDK protocol logic.
- [ ] Require explicit HA connection/target configuration and procedure selection;
  provide no default boiler host or automatic discovery. Keep credentials out of
  command-line arguments, logs, and generated records. Bound sampling interval,
  request timeouts, duration, and output size; fail clearly when required inputs
  or observations are unavailable.
- [ ] Collect allowlisted relevant HA states/attributes, stored values available
  through HA, mode/regulation channels, measured/calculated temperatures, and
  controller-local time where needed. Distinguish unavailable, stale, unchanged,
  and freshly observed data; polling the same cached HA state is not a fresh
  device measurement. Use UTC event times plus elapsed time for ordering, and
  record gaps rather than interpolate missing evidence.
- [ ] Prefer existing HA polling instead of opening a competing boiler client.
  If a procedure genuinely needs separate SDK reads, use only documented read
  routes, serialize and rate-limit access, and assess session interference first.
  Do not assume multiple authenticated clients are harmless.
- [ ] Support timestamped manual entries for controller UI and physical
  observations, action approval/execution, unexpected effects, and concurrent
  changes. Store exact action arguments and results without automatically invoking
  writes. Treat an MCP/UI success response as an action result, not a hardware pass.
- [ ] Generate a private allowlisted structured record and a public Markdown
  summary candidate. Keep private output outside tracked/release content; redact
  addresses, entity/device identifiers, credentials, MAC/serial/system IDs, and
  identifying installation details. Require human privacy review before publishing.
- [ ] Add `tests/test_record_write_evidence.py` with synthetic HA responses and
  clocks. Test ordering, stale/unavailable observations, bounded operation,
  interruption, manual annotations, outcome classification, and redaction.
  Assert that the recorder cannot invoke HA control services or boiler writes,
  and that tests contact no real HA instance or boiler.

**Exit criterion:** offline tests establish recorder behavior and privacy
properties; a read-only rehearsal against an explicitly authorized HA instance
shows the required observations are actually available. Rehearsal is not write
validation.

### Phase 3 — perform supervised observations

- [ ] After separate authorization, install the identified candidate artifact,
  enable only the required permission, and record a baseline with enough context
  to interpret the operation. Do not alter unrelated boiler configuration to
  create favorable conditions.
- [ ] Execute one approved transition through the actual HA entity/service, via
  UI or MCP. Record its result and corroborate it using the per-class observations
  above. Preserve the distinction between calculated targets and measured values.
- [ ] Observe applicable expiry or schedule boundaries naturally. Do not accelerate
  tests by changing the controller clock, implement HA replacement expiry logic,
  disable protections, or force unsafe demand. Do not reboot a running boiler
  merely to complete the matrix.
- [ ] Stop on unexpected effects, conflicting changes, or uncertain write outcomes.
  Never automatically retry the write or roll back. Any restoration is a new,
  separately approved action after inspecting current state, not `finally` cleanup.
  Record aborted and inconclusive runs as well as successful ones.
- [ ] Repeat observations when needed to distinguish behavior from coincidence
  or changing demand. There is no reviewer-prescribed run count or duration;
  explain what the observations justify instead of implying universal safety.

**Exit criterion:** each intended operation has a reviewed record with actual
outcomes, model/firmware scope, confounders, and lifecycle limitations. Missing
material observations keep that operation's release gate open: gather further
evidence or seek targeted reviewer clarification. Any proposed exclusion needs
a separate maintainer scope decision.

### Phase 4 — turn evidence into released capabilities

- [ ] Review each record and mark its operation **validated**, **pending**,
  **inconclusive**, or **failed** in the matrix. Include all four classes and
  account for the entire intended write surface. No successful room-target test validates DHW, another circuit,
  every mode code, or another firmware automatically.
- [ ] Resolve pending, inconclusive, and failed outcomes through further safe
  observations, any necessary code fixes and revalidation, or targeted reviewer
  clarification. If evidence requires a scope change, obtain a separate maintainer
  decision and implement/test the resulting restrictions. A parameter-name allowlist
  alone cannot represent a subset of mode IDs; audit options, select choices,
  climate HVAC/preset/turn-on mappings, target editing, program actions, and direct
  SDK/CLI access. A denied operation must remain denied even with old opt-ins.
- [ ] Decide whether model/firmware scope is enforced at runtime or documented
  only. Do not claim a compatibility gate that does not exist; seek clarification
  if unsupported firmware or SDK-only experimental writes remain callable.
- [ ] Preserve the existing offline SDK/HA suites. Add regression coverage for
  capability restrictions and the recorder, including zero parameter POSTs for
  denied operations. Only after manual characterization should selected procedures
  become opt-in live acceptance tests; never run unattended settings cycles in CI.
- [ ] Publish reviewed sanitized evidence, align user documentation, and test
  installation/upgrade of the final artifact with stable entity identities.
  If code affecting a tested operation changes materially, reassess its evidence;
  do not assume observations transfer unchanged to the new artifact.

**Exit criterion:** the artifact's callable write surface matches the evidence
matrix, all intended retained operations meet the evidence contract, and software
validation passes. Existing configurations cannot bypass any separately approved
restrictions. Unresolved material evidence blocks release/re-review; a read-only
or reduced-scope release is not an automatic fallback under the selected plan.

## Implementation and documentation follow-through

1. **Inventory every write path.** Map options selections, climate modes/presets
   and targets, number entities, schedule services, SDK methods, and `hvctl`
   commands to the policy-approved parameters. Include existing persisted opt-ins
   and the shutdown thresholds, not just the four class labels.
2. **Create an evidence-to-capability matrix.** For each operation, identify its
   record, model/firmware scope, outcome, and retain/deny decision. Leave missing
   evidence explicit. Do not claim automatic firmware enforcement if none exists.
3. **Enforce any separately approved scope change.** Retention is the selected
   objective; do not remove controls merely because their validation batch is
   still pending. If a scope change is approved, reject excluded writes before POST, including
   callers with old opt-ins. Remove unsupported selections/actions or make them
   clearly unavailable. Decide and test existing-config migration without changing
   actual boiler settings. Preserve entity identity and read-only diagnostics.
4. **Preserve the existing safety contract.** Keep default-deny, individual
   authorization, metadata/range/cross-setting checks, no SERVICE initiation,
   no implicit global configuration changes, no lost-response replay, and no
   automatic rollback or replacement regulation/expiry algorithms.
5. **Add regression tests.** Cover denied writes through all relevant entry
   points, including old configurations and direct SDK calls if SDK policy is
   narrowed. Prove rejected operations send no POST. Retest retained writes,
   permissions, availability, diagnostics, and independent SDK packaging.
6. **Align user-facing claims.** Update the README, options text in
   `custom_components/hargassner_hv/strings.json` and maintained translations,
   HA/SDK guides, examples, and release notes. Replace blanket ambiguity with
   specific verified scope and explicit remaining limits; do not erase truthful
   historical validation notes. If read-only, say so consistently.
7. **Run offline validation and review artifacts.** Use SDK and HA tests, typing,
   linting, distribution/import checks, HACS/hassfest, and whitespace checks.
   These remain software evidence, not new hardware-validation claims.

The currently released integration version is **0.4.0**, and the standalone SDK
version is **0.1.0**. Choose new versions deliberately once validation and any
necessary implementation changes are resolved;
do not assume a particular next version or confuse local source changes with
the contents of the published tag.

## Release and reviewer follow-up checklist

- [x] Select retention backed by recorded validation as the remediation path.
- [ ] Inventory the full intended write surface and identify every evidence gap.
- [ ] Obtain explicitly authorized evidence for each intended retained operation;
      resolve material gaps before release/re-review.
- [ ] Implement and test fixes found during validation. Obtain a separate scope
      decision for any necessary restriction and cover existing configurations.
- [ ] Publish a sanitized evidence matrix and update all capability/validation text.
- [ ] Review release artifacts for unsupported controls and private/vendor material.
- [ ] After explicit authorization, commit/push the changes and publish a new
      non-prerelease with consistent version metadata and clear release notes.
- [ ] Confirm the new release passes the repository and catalog validations.
- [ ] Reply on PR #14417 with the new release link, evidence link, retained/removed
      scope, and honest remaining compatibility limits.
- [ ] Re-request review as requested, using the available GitHub mechanism.
- [ ] Await the review outcome; do not announce HACS inclusion before acceptance.

A useful response would explain what was changed and link the evidence, rather
than simply stating “tested” or repeating the opt-in safeguards. If retaining a
narrow subset or an SDK-only experimental distinction, explain it explicitly so
the reviewer can evaluate the actual released surface.

### Convincing reviewer-response deliverable

Prepare a short response with real links and observed outcomes, following this
structure rather than posting a generic “tested” statement:

```text
New release: <release link>
Evidence matrix and procedures: <documentation link>

Verified setup: <controller model>, <reported firmware>, <relevant circuit/profile>.
Retained operations: <exact modes/parameters/program variants>.
Observed behavior: <storage, controller use, and operational corroboration>.
Lifecycle observations: <relevant expiry/persistence outcomes and limitations>.
Excluded operations/classes: <what remains denied and why>.
Compatibility scope: <tested scope; runtime gating or documented limits>.
Enforcement and regression coverage: <old opt-ins and all entry points covered>.

The linked release matches this scope. Please review the updated submission.
```

The response is ready only when its claims are backed by the linked records and
the released capability surface. This plan can produce the evidence Frenck requested, but
following it or passing software tests does not itself guarantee acceptance.

Creating this document does **not** authorize live boiler requests, configuration
changes, deployment, commits, pushes, release publication, or a GitHub reply.
