<!-- SPDX-License-Identifier: Apache-2.0 -->

# Verify the deployed integration without changing it

This closes the artifact-identification input to [write validation](write-validation.md),
not hardware acceptance. `tools/fingerprint_installation.py` uses only Python's
standard library. It reads files without importing/executing the integration,
opening network connections, installing anything or restarting HA. Output is
JSON on stdout; shell redirection is an explicit operator-controlled output write.

## Current discrepancy

On 2026-12-10 the operator reported GitHub installation at tag `0.4.0`, while
HA's Marketplace update entity reported installed revision `4518037`.

| Candidate | Source commit | Component payload SHA-256 |
|---|---|---|
| `0.4.0` | `68872ec7b32d32845d9ed0a6d4d85b1aab587c61` | `bacacb0e410fa5df12f0b2a911eb44ff4188a3a7799c019e2a34e8176dc91c95` |
| `4518037` | `451803766f633db1bac511d096d357289767de8a` | `b3602829fbee136be4b7cc0eb01971daa182e336ce338c190173f8a8be819e19` |

Both sources declare integration 0.4.0 and SDK distribution 0.1.0; version
strings do not distinguish them. Compared with the tag, `4518037` changes
`sensor.py`, changes `hvclient/__init__.py`, and adds `hvclient/channels.py`.
Existing decoded channel states are consistent with the latter source, but
cannot prove all installed files match. Do not resolve this by automatically
deploying a tag, upgrading, deleting files or restarting.

## Obtain an installed fingerprint

### Resolution — 2026-12-11

The operator supplied a private copy of the installed component. Scanning it
found an **exact match to `4518037`**: no changed, missing or extra payload files,
with payload SHA-256 `b3602829fbee136be4b7cc0eb01971daa182e336ce338c190173f8a8be819e19`.
Against `0.4.0`, two files changed and `hvclient/channels.py` was extra, matching
the expected source difference. The operator additionally confirmed Core
restarted after the last update and no later edits occurred.

The tested artifact is therefore **revision `4518037`, declaring integration
0.4.0 and SDK distribution 0.1.0**, not the unchanged release-tag payload. File
identity comes from an operator-exported copy; loaded-code provenance rests on
the restart/no-edit confirmation. No remote filesystem attestation, deployment
or restart was performed. Original installation date remains unknown.

### Procedure for future checks

Copy **only this standalone script** to an operator-chosen private location
accessible from an HA terminal with Python 3. No SDK installation is needed.
Alternatively supply an accessible private copy of the deployed component and
run the script on that copy in this checkout. MCP currently offers no file-read
interface; it cannot perform this step on the installed filesystem for us.

In the HA terminal, using your chosen script path:

```bash
python3 -B /path/to/fingerprint_installation.py scan /config/custom_components/hargassner_hv
```

Save the JSON privately or supply its output for comparison. The scan emits
relative filenames and SHA-256 hashes, **not file contents, hostnames, HA tokens
or absolute paths**. Unexpected filenames may still identify private additions;
review before sharing. Protect the output and any deployed-file copy outside
the repository. Do not send `.storage`, configuration.yaml, secrets.yaml or an
entire HA backup. Do not edit the integration to make the scan match.

The scanner hashes all regular component files except interpreter caches
(`__pycache__`, `.pyc`, `.pyo`). Extra Python/data/hidden files are differences,
not silently ignored. Symlinks and non-regular or oversized files are refused.
Read from a stable installation with no concurrent updates; this is not an
atomic filesystem snapshot and cannot prove which code is already in memory.

## Compare against committed source

Run in this repository after creating a private output directory. Use new
filenames and shell noclobber to avoid overwriting existing records:

```bash
set -C
.venv/bin/python -B tools/fingerprint_installation.py reference 0.4.0 > /path/to/private/tag-0.4.0.json
.venv/bin/python -B tools/fingerprint_installation.py reference 4518037 > /path/to/private/revision-4518037.json
.venv/bin/python -B tools/fingerprint_installation.py compare /path/to/private/tag-0.4.0.json /path/to/private/installed.json
.venv/bin/python -B tools/fingerprint_installation.py compare /path/to/private/revision-4518037.json /path/to/private/installed.json
```

References use committed Git blobs, not this checkout's uncommitted changes.
The payload hash covers canonical sorted relative-path/hash JSON; it is not a
ZIP checksum. Compare returns status 0 for a match, 1 for a difference (listing
changed/missing/extra paths), or 2 for invalid/inaccessible input. Fingerprint
input checksums are checked, but are not signatures or independent attestation:
retain who ran the scan, when, and whether it was on HA or an exported copy.

If neither candidate matches, investigate a mixed/modified installation before
testing; do not invent an equivalent revision. Some installation methods may omit
documentation/assets. Such omissions are reported and must be explained; a
partial match is not an exact-payload match.

## Close the artifact worksheet

Record the verified source commit, payload hash, scan time/source, installation
method and operator-confirmed edits/date where known. Retain missing history as
unknown rather than guessing. Confirm whether Core was restarted **after the
last component-file update** and whether files changed afterward. A filesystem
match alone does not identify code loaded in the running process. Obtain normal
restart provenance or a separately approved normal restart opportunity; this
procedure does not authorize one. Neither Marketplace's version nor a manifest
string proves the running bundled SDK identity by itself.

Recheck the artifact at the actual evidence-run start. Record only sanitized
technical provenance publicly; installed files and full scan output stay private.
