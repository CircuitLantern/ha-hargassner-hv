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

DEVELOPER and PLUMBER catalog levels are part of the reviewer's concern about
the scope of exposed controls. They are not permission grants or proof of
safety. Renaming controls, hiding their level, strengthening the warning, or
adding another acknowledgement would not supply the missing evidence.

See the existing [validation boundary](home-assistant.md#testing-and-validation-boundary),
the [SDK reference](library.md), and the [channel guide](channel-guide.md).
Reported operating modes and regulation states are useful supporting telemetry,
but are not themselves proof of pump operation or delivered heat.

## Decision needed: validate, reduce scope, or combine both

### Path A — retain writes backed by recorded validation

Collect and publish a sanitized evidence record per class and per supported
operation. Retain only the scope the records justify. A successful permanent
comfort command does not validate all six mode codes; a room target edit does
not validate a DHW target or a heating curve. Validation may be narrowed by
parameter, operation, circuit profile, or firmware rather than declaring an
entire class universally verified.

### Path B — release a narrower control surface

If adequate evidence cannot be obtained before the next submission, remove or
deny unverified writes in the release. With the currently recorded evidence,
**no class should be marked fully hardware-validated**. A read-only release is
the conservative fallback if no individual write can be substantiated.

Default-off is not the same as unsupported: an unverified write that a user can
enable remains a shipped capability. A cosmetic UI change or hidden option is
therefore insufficient for a scope-reduction release.

The review concerns the integration. Because the SDK is bundled and independently
usable, a robust implementation should audit both HA entry points and the SDK
policy. Do not leave an easy options/service bypass. Whether experimental writes
may remain in the separately usable SDK is not explicitly decided in the review;
ask the reviewer if proposing that distinction rather than assuming it resolves
the objection. Preserve the single-source packaging design.

### Recommended approach

Use a hybrid if safe, authorized observations can establish a small useful
subset: retain that subset, deny the rest, and expand in later evidence-backed
releases. Do not delay a safe read-only release merely to exercise risky settings,
and do not test hardware solely to satisfy a publication deadline.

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

For any untested operation, record **not verified** and either exclude it from
the supported write surface or obtain further evidence. Do not fill gaps with
expected firmware behavior presented as an observation.

## Suggested public evidence record

Maintain a concise, sanitized record for each retained operation:

```text
Write class / parameter / operation:
Controller model:
Controller-reported firmware:
Integration / SDK version or source commit:
Observation date:
Relevant setup: circuit/profile, emitters, room feedback, DHW applicability:
Preconditions: mode, active program, demand, relevant temperatures:
Explicitly authorized action: previous value -> requested value:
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

## Implementation and documentation follow-through

1. **Inventory every write path.** Map options selections, climate modes/presets
   and targets, number entities, schedule services, SDK methods, and `hvctl`
   commands to the policy-approved parameters. Include existing persisted opt-ins
   and the shutdown thresholds, not just the four class labels.
2. **Create an evidence-to-capability matrix.** For each operation, identify its
   record, model/firmware scope, outcome, and retain/deny decision. Leave missing
   evidence explicit. Do not claim automatic firmware enforcement if none exists.
3. **Enforce any reduction.** Reject excluded writes before POST, including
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
version is **0.1.0**. Choose new versions deliberately after the scope decision;
do not assume a particular next version or confuse local source changes with
the contents of the published tag.

## Release and reviewer follow-up checklist

- [ ] Decide which path/subset to ship; identify every unverified write.
- [ ] Obtain explicitly authorized evidence for each retained operation, or deny it.
- [ ] Implement and test any scope reduction, including existing configurations.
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

Creating this document does **not** authorize live boiler requests, configuration
changes, deployment, commits, pushes, release publication, or a GitHub reply.
