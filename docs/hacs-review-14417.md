<!-- SPDX-License-Identifier: Apache-2.0 -->

# HACS submission #14417: write-validation status and plan

## Goal

**Document what the tested boiler actually does with mode, target, heating-curve
and program writes**, including the tested model/firmware and remaining limits.
This document reports completed observations and the work planned before a new
release and review request. It is not a claim that validation is complete.

## Reviewer request

- Submission: [hacs/default #14417](https://github.com/hacs/default/pull/14417).
- Reviewer: **frenck**, **CHANGES_REQUESTED**, 2026-11-26.
- [Review permalink](https://github.com/hacs/default/pull/14417#pullrequestreview-6070693392).
  Text retrieved 2026-12-08; current GitHub status has not been rechecked here.

The review below is verbatim, except for the omitted promotional signature:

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

**Our response:** distinguish a setting being stored/displayed from the controller
actually selecting it for regulation. Collect class-specific behavior observations,
including natural return/schedule events where relevant, and disclose untested
effects and persistence. Equivalent Home Assistant commands will also be checked
in automated software tests; those tests are not evidence of physical behavior.

## Focused validation plan

We will build on the six completed changed-setting tests rather than repeat them
solely to demonstrate another software entry point. Each completed test changed
one setting through Home Assistant, obtained an operator display report, then
restored and verified the original setting. The remaining checks address controller
use and timing; each new write and its restoration require operator approval.

**Terms and tested installation:** Home Assistant (**HA**) runs the integration;
its bundled client library (**SDK**) communicates with the boiler. The boiler is
a **Smart-HV 35**, reporting firmware **`smart_hv_3.4.0`**. Heating circuits **1 and
2** supply underfloor heating and have **FR35 room control units**. There is one
**domestic hot-water (DHW) cylinder**. Circuit/cylinder **A** denotes additional
equipment supported by the integration but not confirmed present here.

**Evidence distinctions:** a room-unit or manufacturer cloud display confirms what
that display shows. Controller-reported runtime mode, selected temperature target,
calculated flow temperature and charging status indicate controller behavior.
Neither source is an independent measurement of delivered heat. Actual plant
observations, when available, are recorded separately.

### Status tracker — 2026-12-11

**Completed:** six recorded changed-setting tests, with original settings verified
after restoration. **Remaining:** eight behavior checks below; six have supporting
storage/display evidence and two one-time-mode checks have not started. None yet
establishes its full planned behavior. Earlier smoke tests and one failed recording
attempt are disclosed separately in the linked evidence, not counted as extra coverage.

| Work item | Status / evidence already collected | What remains |
|---|---|---|
| Setup and installed files | **Done:** installation above; HA 2026.12.1; component files match source commit `4518037` | Recheck relevant facts at new runs; assess changes in the final release |
| Evidence recording | **Done:** read-only trial and six normally completed recordings | Establish source/sample timing for new observations; disclose unavailable or cached data |
| Permanent circuit modes | **Partial:** circuit 1 permanent comfort → permanent reduced; FR35 report; original restored | Runtime/selected target and override retention when the schedule changes phase; off/automatic only if safe and useful |
| One-time comfort mode | **Not started** | Selection, controller-owned return to scheduled operation, timing and stored-target retention |
| One-time reduced mode | **Not started** | Separate selection/return and target-retention observation; do not infer from one-time comfort |
| Comfort room target | **Partial:** 20.0 → 20.5 °C; cloud report; original restored | Target actually selected/used during suitable comfort operation |
| Reduced room target | **Partial:** 18.0 → 18.5 °C; cloud report; original restored | Target actually selected/used during a reduced phase, not permanent comfort |
| DHW target | **Partial:** 60 → 61 °C; cloud report; original restored | Selected DHW target/request and charging status during natural charging |
| Underfloor heating curve | **Partial:** dimensionless slope 0.9 → 1.0; cloud report; original restored | Attributable calculated/requested flow-temperature response during normal demand, accounting for limiting settings and room feedback |
| Daily heating program | **Partial:** complete program replacement with start one minute later; cloud window report; complete original restored | Controller clock/program agreement and automatic target/runtime transition at natural entry/exit boundaries |
| Circuit 2 mapping | **Pending supporting task** | Read active setup and audit distinct mappings; one representative write only if useful and separately approved—not a full repeat campaign |
| Boiler-restart persistence | **Not tested** | Observe a safely available, separately approved normal controller restart; otherwise disclose and seek reviewer clarification. HA restart is not equivalent |
| Thresholds / unavailable variants | **Pending clarification** | Account for outdoor-temperature shutdown thresholds, weekly programs, radiator profiles and circuit/cylinder A; explicitly identify untested behavior |
| Automated software coverage | **Existing suites; final audit pending** | Check HA command-to-parameter mappings, program encoding, expected-original checks and rejection without writes against the final release |
| Evidence report / release / re-review | **Pending** | Complete observations or resolve material gaps with reviewer; align claims and check the release |

Completed runs and their limitations: [brief write observations](brief-write-observations.md).
Installed-file provenance: [installation verification](installation-verification.md).

### How we will execute the remaining work

Tests exercise the **Home Assistant action used to change a setting**, for
example `number.set_value` for a target/slope, `select.select_option` or a climate
action for a mode, and `hargassner_hv.set_circuit_program` for a complete program.
The tested write path is **HA action → installed Hargassner integration → bundled
SDK → boiler**. A supervised test script calls HA's REST service API, invoking the
same actions available in HA's user interface. Direct SDK writes bypass the integration and
are not substitutes. Cloud/FR35 observations corroborate the result; they are not
the write path. A separate read-only recording tool captures the timeline; it
never controls the boiler.

**Sequence for each changed-setting test:**

1. Read the current HA/controller state and limits; show the exact change,
   observation window, unchanged settings and restoration safeguards to the operator.
2. Obtain explicit approval, recheck the baseline and schedule a one-off fallback
   restoration before writing. The fallback restores only if state still matches
   the test and no intervening change is evident. Abort if relevant state changed
   or recording is not ready.
3. Record proposal/approval, invoke **one HA action**, and record its result and
   fresh HA readback; use write-disabled SDK reads only as corroboration.
4. Ask for the operator's actual FR35/cloud/controller report and collect the
   planned controller-use evidence within the approved window. Unknown times
   and absent physical observations remain unknown.
5. Restore captured originals early or at the approved deadline, only after
   checking that no other client/operator changed relevant settings; verify
   restoration, remove the timer and
   record findings/limitations. A further action needs a new approval.

- Prefer **read-only later-use observations** of existing settings; write again
   only when it answers a missing behavior question. Use the installed HA integration,
  not SDK writes as a substitute.
- Arrange short controller-use windows where useful, typically proposing
  **5–10 minutes** subject to actual polling cadence and separate approval.
  Schedule expiry/program observations near natural events with finite deadlines
  and guarded recovery. Do not alter the clock, force demand or bypass protections.
- Use displayed/runtime mode, selected target, regulation, calculated flow and
  charging indications. Record readily available plant observations or flow/
  cylinder trends as supporting evidence, with their actual sources.
   Underfloor room-temperature changes have long thermal delays, so short tests
   focus on controller selection, flow requests and available operational indications,
   not a claim that the room heated. Absent demand or unclear causality is reported
   as inconclusive, not a pass.
- Follow [show → approve → act → readback → restore/verify](observation-procedure.md)
  with a private [run sheet](write-run-sheet.md). Record exact operator reports;
  unknown observation/refresh times stay unknown. No blind retries, intervening
  changes overwritten, or indefinite altered states.
- The [recording tool](evidence-recorder.md) can label a session `inconclusive`
  when physical observations or source timestamps are missing. Report those limits
  alongside specific findings; a normal recording is not a hardware-validation pass.

### Resolve limits without manufacturing coverage

Include shutdown thresholds in the numeric-class report: document semantics and
software coverage, and observe their use only in suitable natural conditions.
This installation does not establish weekly-program, radiator-profile or circuit/
cylinder-A live behavior. Do not change global scheduling/profile or activate
equipment to fill those rows. Offline shared-code/mapping evidence is not a live pass.

We will ask whether the proposed **installed-scope observations and disclosed limits**
adequately address the review, particularly thresholds, unavailable variants and
boiler-restart persistence. These gaps are not resolved by software tests or warnings.
The goal remains evidence-backed write support; any necessary release-scope change
will be an explicit maintainer decision, not an unsupported claim of verification.

## Suggested public evidence record

Produce **four class rows**: modes, numeric targets, curves and programs; give room
targets, DHW and shutdown thresholds explicit numeric subrows. Each records:

| Report field | What to include |
|---|---|
| Tested scope | Model/firmware/artifact, circuit/profile, operation and observation date |
| Actual findings | Storage/display, controller selection/use, any operational corroboration and source |
| Lifecycle / limits | Expiry, later use, restart outcome or **not tested**; unavailable variants and confounders |
| Evidence / closure | Sanitized record links, verified original restoration and timer disposition |

Attach a short automated-test summary and explicit remaining limitations.
Keep credentials, identifiers, raw captures and
household schedules private. Claim only the tested scope, not universal firmware
compatibility or guaranteed heat delivery.

## Evidence and test tooling

Completed tooling is documented in [the recorder guide](evidence-recorder.md).
Detailed test recipes and the supported-setting inventory remain in
[write validation](write-validation.md). These supporting documents are not
additional completed live observations.

## Submission readiness

1. Obtain substantive class-specific findings or explicit reviewer resolution of
   material gaps. Storage confirmations alone are not the whole response.
2. Align README/options/release claims with actual evidence and limitations; run
   final offline tests, artifact/provenance and privacy checks.
3. Publish the reviewed new release and reply with its link,
   the four-class report and honest scope/limits; re-request review.

Completing this plan does not guarantee acceptance. This is a status report and
proposed plan, not evidence that the remaining tests or release have occurred.
