<!-- SPDX-License-Identifier: Apache-2.0 -->

# Live validation rules

For supervised validation or evidence collection involving the boiler, follow
[`docs/observation-procedure.md`](docs/observation-procedure.md) and create one
private [`docs/write-run-sheet.md`](docs/write-run-sheet.md) copy per action.
These rules apply to every write class, circuit and HA route, including
prerequisites, previews, no-change checks and restoration. They do not change
ordinary integration behavior or grant live access.

- Show actual current state, source/time, exact proposed change and finite bounds.
- Obtain explicit approval for that test before acting. Prior tests, batch plans
  and read-only permission are not approval for the next action.
- Recheck current state; any material change requires a revised card and approval.
- Execute one approved action through the installed HA integration. Do not bypass
  a refusal with the SDK or automatically retry an uncertain write.
- Ask for and record the operator's actual readback and source. Cloud/FR35/controller
  displays are not independent physical measurements. Missing times/readings stay
  unknown; do not manufacture observations or substitute ingestion time.
- Restore captured originals only through the approved guarded arrangement and
  verify them. A timed one-off restoration needs explicit approval and execution
  reserve within the budget; never leave the plant altered indefinitely waiting
  for a reply, or overwrite an intervening change. Record linked closure and timer
  disposition. Retaining a changed final state needs explicit advance approval.
- Keep plans, credentials and raw evidence outside tracked/release content.
  Never request a token in chat. Historical manual evidence is not recorder output.
- Run offline tests with live access disabled. A recorder rehearsal is separately
  authorized, bounded and read-only, not hardware validation. Complete material
  class/lifecycle evidence before asserting a feature is validated.

The recorder only observes; it never executes or schedules controls. Its best
outcome is `ready_for_review`, not automatic hardware validation.
