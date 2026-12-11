<!-- SPDX-License-Identifier: Apache-2.0 -->

# Private single-action run sheet template

Copy outside the repository and fill every applicable field. This blank template
is **not executable or approved**. Use the [shared procedure](observation-procedure.md)
for every action; a batch is not one approval. Do not put private identifiers or
full home schedules in published summaries.

## Identity and claim

- Run ID / procedure ID / parent and lifecycle-session references:
- Write class / exact HA route / parameter / circuit and physical mapping:
- Actual model, reported firmware and observation source/time:
- HA Core, installed source commit/payload, export/loaded-code provenance:
- Read-only rehearsal reference, sources/attributes available and gaps:
- Claim tested / material criteria / expected discriminating result:
- Existing profile/program/peer, room-unit influence, limits, demand and confounders:

## Card to show the operator before approval

| Field | Fill from current reads / explicit decisions |
|---|---|
| Current native value and unit | |
| Baseline observation source/time and source report/sample time | |
| Current stored/runtime mode and other relevant settings | |
| Exact previous → requested value/mode/full program | |
| Current native bounds/grid and operator's operational bounds | |
| Exact HA service and complete arguments | |
| Predicted storage, controller use and physical consequence | |
| What to read and where; distinguish configured/measured values | |
| UTC start/latest action time/readback deadline | |
| Cadence and source freshness limits / uncertainty | |
| Total altered-state budget; restoration due and absolute deadline | |
| Captured originals; exact restoration route/run reference | |
| Timed restoration explicitly approved? reserve for execution latency | |
| Local observer/recovery readiness; concurrent-client check | |
| Stop conditions and response to uncertain action or restoration | |
| Explicitly approved final configuration if not restoring (otherwise restore) | |

For P, include complete current/expected and proposed normalized program privately.
For lifecycle claims, name actual unchanged-program boundaries and separately
approved sessions; no guessed dates or hidden mode/profile changes.

## Approval and action ledger

- Shown card text/reference and time:
- Operator's actual approval/refusal text and time:
- Immediately pre-action recheck and source/time; any changed condition:
- Revised card/new approval if needed (otherwise abort):
- Action request time / result time / exact arguments / result:
- HA stored readback and source/report time:
- Read-only SDK/runtime corroboration and source/request time, if approved:

## Operator observations (one row per actual report)

| Actual observation time or unknown | Ingested time | Source | Source refresh/sample time or unknown | Exact observed configured value/mode or physical fact | Unit/uncertainty/context | Observed / not observed / contradicted |
|---|---|---|---|---|---|---|
| | | | | | | |

Keep cloud, FR35, controller and physical reports separate. Record unsupported
display capabilities and missed/stale readings. Do not fill a row from inference.

## Closure and outcome

- Restoration approval and separate run reference:
- Pre-restoration state/guard check; intervening changes:
- Planned due time / actual request and result / actual lateness if any:
- Restored value(s), stored/runtime mode and unchanged context:
- Verification source/time; local recovery if uncertain:
- Timer removed or safe alternative disposition; unresolved condition:
- Each material criterion and evidence reference; missing/contradicted criteria:
- Storage / controller use / display / physical / lifecycle outcomes separately:
- Full-claim classification and scope/limitations:
- Private artifact references / evidence reviewer / privacy reviewer:

## Public summary (only after review)

- Model / firmware / installed artifact:
- Exact route/transition and tested setup:
- What was actually observed, by which sources and when:
- Original-state restoration and verification:
- Physical/lifecycle/freshness limitations; supported and untested scope:
- Private run reference (not private paths or identifiers):
