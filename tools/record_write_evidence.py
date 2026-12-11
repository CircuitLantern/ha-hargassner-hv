# SPDX-License-Identifier: Apache-2.0
"""Bounded, read-only HA evidence observer; never executes control actions."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import math
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from time import monotonic
from urllib.parse import urlsplit

import aiohttp

VERSION = "2"
MAX_INPUT = 262144
MAX_RESPONSE = 262144
MAX_SIGNALS = 16
MAX_EVENTS = 10000
ROOT = Path(__file__).resolve().parents[1]
ALIAS = re.compile(r"[a-z][a-z0-9_]{0,39}\Z")
PROCEDURE = re.compile(r"[A-Za-z0-9-]{1,80}\Z")
ENTITY = re.compile(r"(?:sensor|number|select|climate)\.[a-z0-9_]{1,100}\Z")
METADATA = {
    "controller_model", "firmware", "ha_core", "integration_version",
    "sdk_version", "source_commit", "artifact",
}
ATTRIBUTES = {
    "raw_value", "minimum", "maximum", "increment", "mode_id", "program",
    "temperature", "current_temperature", "hvac_mode", "preset_mode",
    "unit_of_measurement",
}
KINDS = {"approval", "action", "controller_ui", "physical", "context",
         "unexpected", "criterion", "stop", "proposal", "operator_readback", "closure"}
SOURCES = {"ha_state", "sdk_read", "controller_ui", "room_unit", "vendor_cloud",
           "plant_observation", "physical_measurement"}
CONTROLLER_SOURCES = {"controller_ui", "room_unit", "vendor_cloud"}
PHYSICAL_SOURCES = {"plant_observation", "physical_measurement"}
SERVICES = {
    "number.set_value": {"value"},
    "select.select_option": {"option"},
    "climate.set_hvac_mode": {"hvac_mode"},
    "climate.set_preset_mode": {"preset_mode"},
    "climate.set_temperature": {"temperature"},
    "climate.turn_on": set(),
    "climate.turn_off": set(),
    "hargassner_hv.set_circuit_program": {
        "circuit", "kind", "program", "expected", "preview_only",
    },
}
CHOICES = {
    "off", "auto", "heat", "automatic", "none", "permanent_comfort",
    "permanent_reduced", "once_comfort", "once_reduced", "1", "2", "A",
    "daily", "weekly",
}


class EvidenceError(Exception):
    """Errors intentionally contain no input values or network details."""


def read_json(path: Path):
    with path.open("rb") as stream:
        data = stream.read(MAX_INPUT + 1)
    if len(data) > MAX_INPUT:
        raise EvidenceError("Input exceeds size limit")
    try:
        return json.loads(data)
    except (ValueError, RecursionError):
        raise EvidenceError("Invalid JSON input") from None


def timestamp(value):
    if not isinstance(value, str) or len(value) > 40:
        raise EvidenceError("Invalid UTC timestamp")
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise EvidenceError("Invalid UTC timestamp") from None
    if result.tzinfo is None or result.utcoffset().total_seconds() != 0:
        raise EvidenceError("Timestamp must include UTC offset")
    return result


def utc_now():
    return datetime.now(timezone.utc)


def finite(value):
    try:
        return type(value) in (int, float) and math.isfinite(value)
    except OverflowError:
        return False


def safe_text(value, secrets=()):
    """Best-effort private-note scrubbing; public summaries omit free text."""
    if not isinstance(value, str) or len(value) > 2000:
        raise EvidenceError("Invalid text field")
    for secret in sorted((s for s in secrets if s), key=len, reverse=True):
        value = value.replace(secret, "[redacted]")
    patterns = (
        r"https?://[^\s]+", r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}",
        r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
        r"\b(?:[0-9a-fA-F]{2}[:-]){5}[0-9a-fA-F]{2}\b",
        r"\b[0-9a-fA-F]{8}-[0-9a-fA-F-]{27,}\b",
        r"(?:/home/|/Users/)[^\s]+", r"\b(?:sensor|number|select|climate)\.[\w]+",
        r"(?i)\b(?:token|password|cookie|serial|mac|system_id|device_id)\s*[:=]\s*\S+",
    )
    for pattern in patterns:
        value = re.sub(pattern, "[redacted]", value)
    # Keep annotations one-line and printable, without control sequences.
    return " ".join("".join(c for c in value if c.isprintable() or c.isspace()).split())


def scrub_secrets(value, secrets):
    """Remove known credentials/connection identifiers even from typed fields."""
    if isinstance(value, str):
        for secret in sorted((s for s in secrets if s), key=len, reverse=True):
            value = value.replace(secret, "[redacted]")
        return value
    if isinstance(value, dict):
        return {scrub_secrets(k, secrets): scrub_secrets(v, secrets) for k, v in value.items()}
    if isinstance(value, list):
        return [scrub_secrets(v, secrets) for v in value]
    return value


def plan_value(value):
    if not isinstance(value, dict) or set(value) != {"procedure", "metadata", "signals", "criteria"}:
        raise EvidenceError("Invalid plan fields")
    if not isinstance(value["procedure"], str) or not PROCEDURE.fullmatch(value["procedure"]):
        raise EvidenceError("Invalid procedure ID")
    metadata = value["metadata"]
    if not isinstance(metadata, dict) or set(metadata) != METADATA:
        raise EvidenceError("Required artifact and controller metadata missing")
    if any(not isinstance(v, str) or not v or len(v) > 200 for v in metadata.values()):
        raise EvidenceError("Invalid metadata")
    criteria = value["criteria"]
    if (not isinstance(criteria, list) or not 4 <= len(criteria) <= 16
            or any(not isinstance(c, str) or not ALIAS.fullmatch(c) for c in criteria)
            or len(set(criteria)) != len(criteria)
            or not {"storage", "controller_use", "physical_response", "source_freshness"} <= set(criteria)):
        raise EvidenceError("Required evidence criteria missing")
    signals = value["signals"]
    if not isinstance(signals, list) or not 1 <= len(signals) <= MAX_SIGNALS:
        raise EvidenceError("Invalid signal count")
    aliases = set()
    for signal in signals:
        if (not isinstance(signal, dict)
                or set(signal) != {"alias", "entity_id", "kind", "allowed_values", "attributes", "required"}):
            raise EvidenceError("Invalid signal fields")
        alias, entity = signal["alias"], signal["entity_id"]
        if (not isinstance(alias, str) or not ALIAS.fullmatch(alias) or alias in aliases
                or not isinstance(entity, str) or not ENTITY.fullmatch(entity)):
            raise EvidenceError("Invalid signal target")
        aliases.add(alias)
        allowed = signal["allowed_values"]
        if (not isinstance(signal["kind"], str) or signal["kind"] not in {"numeric", "enum"}
                or type(signal["required"]) is not bool
                or not isinstance(allowed, list) or len(allowed) > 32
                or any(not isinstance(v, str) or not re.fullmatch(r"[a-z][a-z0-9_ /-]{0,79}", v)
                       for v in allowed)
                or (signal["kind"] == "enum" and not allowed)
                or (signal["kind"] == "numeric" and allowed)):
            raise EvidenceError("Invalid signal value policy")
        attributes = signal["attributes"]
        if (not isinstance(attributes, list) or any(not isinstance(a, str) or a not in ATTRIBUTES
                                                  for a in attributes)):
            raise EvidenceError("Invalid attribute allowlist")
    if not any(signal["required"] for signal in signals):
        raise EvidenceError("At least one required observation is needed")
    return value


def schedule_document(value, depth=0):
    """Record only known schedule fields; not a protocol serializer/validator."""
    if depth > 6:
        raise EvidenceError("Invalid schedule observation")
    if isinstance(value, dict):
        if not value or set(value) - {"time_ranges", "groups", "weekdays", "start", "end"}:
            raise EvidenceError("Invalid schedule observation")
        return {k: schedule_document(v, depth + 1) for k, v in value.items()}
    if isinstance(value, list) and len(value) <= 7:
        return [schedule_document(v, depth + 1) for v in value]
    if type(value) is int and 1 <= value <= 7:
        return value
    if isinstance(value, str) and re.fullmatch(r"(?:[01]\d|2[0-4]):[0-5]\d(?::00)?", value):
        return value
    raise EvidenceError("Invalid schedule observation")


def argument_value(key, value):
    if key in {"value", "temperature"} and finite(value):
        return value
    if (key in {"option", "hvac_mode", "preset_mode", "circuit", "kind"}
            and isinstance(value, str) and value in CHOICES):
        return value
    if key == "preview_only" and type(value) is bool:
        return value
    if key in {"program", "expected"}:
        return schedule_document(value)
    raise EvidenceError("Invalid action annotation arguments")


def recorded_value(value, secrets=()):
    """A native observed value, not arbitrary controller JSON or an action."""
    if finite(value):
        return value
    if isinstance(value, str) and value and len(value) <= 200:
        return safe_text(value, secrets)
    if isinstance(value, (dict, list)):
        return schedule_document(value)
    raise EvidenceError("Invalid recorded native value")


def action_fields(value, plan):
    service, arguments = value["service"], value["arguments"]
    if (not isinstance(service, str) or service not in SERVICES
            or not isinstance(arguments, dict) or set(arguments) != SERVICES[service]
            or not isinstance(value["target_alias"], str)
            or value["target_alias"] not in {s["alias"] for s in plan["signals"]}):
        raise EvidenceError("Invalid action annotation")
    return {"service": service, "target_alias": value["target_alias"],
            "arguments": {k: argument_value(k, v) for k, v in arguments.items()}}


def annotation(value, plan, secrets=()):
    fields = {"time", "kind", "note", "service", "target_alias", "arguments", "criterion", "result",
              "action_result", "previous_value", "previous_observed_at", "previous_source",
              "readback_deadline", "restore_required", "restore_deadline", "restoration_run",
              "source", "source_time", "observed_value", "restoration_result", "restored_value",
              "verified_at", "verification_source"}
    if not isinstance(value, dict) or set(value) - fields or not {"time", "kind", "note"} <= set(value):
        raise EvidenceError("Invalid annotation fields")
    timestamp(value["time"])
    if not isinstance(value["kind"], str) or value["kind"] not in KINDS:
        raise EvidenceError("Invalid annotation kind")
    result = {"time": value["time"], "kind": value["kind"],
              "note": safe_text(value["note"], secrets)}
    if value["kind"] == "action":
        if set(value) != {"time", "kind", "note", "service", "target_alias", "arguments", "action_result"}:
            raise EvidenceError("Action annotation requires exact arguments")
        if (not isinstance(value["action_result"], str)
                or value["action_result"] not in {"accepted", "refused", "unknown", "unchanged"}):
            raise EvidenceError("Invalid action annotation")
        result.update(**action_fields(value, plan), action_result=value["action_result"])
    elif value["kind"] == "proposal":
        if set(value) != {"time", "kind", "note", "service", "target_alias", "arguments",
                          "previous_value", "previous_observed_at", "previous_source",
                          "readback_deadline", "restore_required", "restore_deadline", "restoration_run"}:
            raise EvidenceError("Proposal requires shown transition and finite bounds")
        when = timestamp(value["time"])
        if (not isinstance(value["previous_source"], str) or value["previous_source"] not in SOURCES
                or timestamp(value["previous_observed_at"]) > when
                or timestamp(value["readback_deadline"]) <= when
                or type(value["restore_required"]) is not bool):
            raise EvidenceError("Invalid proposal observation or bounds")
        if value["restore_required"]:
            if (timestamp(value["restore_deadline"]) < timestamp(value["readback_deadline"])
                    or not isinstance(value["restoration_run"], str)
                    or not PROCEDURE.fullmatch(value["restoration_run"])):
                raise EvidenceError("Invalid restoration arrangement")
        elif value["restore_deadline"] is not None or value["restoration_run"] is not None:
            raise EvidenceError("Unexpected restoration arrangement")
        result.update(**action_fields(value, plan),
                      previous_value=recorded_value(value["previous_value"], secrets))
        for key in ("previous_observed_at", "previous_source", "readback_deadline",
                    "restore_required", "restore_deadline", "restoration_run"):
            result[key] = value[key]
    elif value["kind"] == "operator_readback":
        if set(value) != {"time", "kind", "note", "target_alias", "source", "source_time",
                          "observed_value", "result"}:
            raise EvidenceError("Readback requires source and actual observation")
        if (not isinstance(value["target_alias"], str)
                or value["target_alias"] not in {s["alias"] for s in plan["signals"]}
                or not isinstance(value["source"], str)
                or value["source"] not in CONTROLLER_SOURCES | PHYSICAL_SOURCES
                or not isinstance(value["result"], str)
                or value["result"] not in {"observed", "not_observed", "contradicted"}
                or (value["source_time"] is not None
                    and timestamp(value["source_time"]) > timestamp(value["time"]))):
            raise EvidenceError("Invalid operator readback")
        result.update(target_alias=value["target_alias"], source=value["source"],
                      source_time=value["source_time"], result=value["result"],
                      observed_value=(recorded_value(value["observed_value"], secrets)
                                      if value["observed_value"] is not None else None))
        if value["result"] == "observed" and value["observed_value"] is None:
            raise EvidenceError("Observed readback needs a value")
    elif value["kind"] == "closure":
        if set(value) != {"time", "kind", "note", "restoration_run", "restoration_result",
                          "restored_value", "verified_at", "verification_source"}:
            raise EvidenceError("Closure requires restoration verification")
        if (not isinstance(value["restoration_run"], str)
                or not PROCEDURE.fullmatch(value["restoration_run"])
                or not isinstance(value["restoration_result"], str)
                or value["restoration_result"] not in {"verified", "unknown", "failed"}
                or not isinstance(value["verification_source"], str)
                or value["verification_source"] not in SOURCES
                or timestamp(value["verified_at"]) > timestamp(value["time"])):
            raise EvidenceError("Invalid closure verification")
        result.update(restoration_run=value["restoration_run"],
                      restoration_result=value["restoration_result"],
                      restored_value=(recorded_value(value["restored_value"], secrets)
                                      if value["restored_value"] is not None else None),
                      verified_at=value["verified_at"], verification_source=value["verification_source"])
        if value["restoration_result"] == "verified" and value["restored_value"] is None:
            raise EvidenceError("Verified restoration needs a value")
    elif value["kind"] == "criterion":
        if (set(value) != {"time", "kind", "note", "criterion", "result"}
                or not isinstance(value["criterion"], str) or value["criterion"] not in plan["criteria"]
                or not isinstance(value["result"], str)
                or value["result"] not in {"observed", "contradicted", "not_observed"}):
            raise EvidenceError("Invalid criterion annotation")
        result.update(criterion=value["criterion"], result=value["result"])
    elif set(value) != {"time", "kind", "note"}:
        raise EvidenceError("Unexpected annotation fields")
    return result


class HAReader:
    """Only GET individual entity states; no service, bulk, proxy, or redirect path."""

    def __init__(self, base_url, token, signals):
        if not isinstance(base_url, str) or any(c.isspace() for c in base_url):
            raise EvidenceError("Invalid HA origin")
        parsed = urlsplit(base_url)
        if (parsed.scheme not in {"http", "https"} or not parsed.hostname
                or parsed.username or parsed.password or parsed.query or parsed.fragment
                or parsed.path not in {"", "/"}):
            raise EvidenceError("HA URL must be an explicit HTTP(S) origin")
        try:
            parsed.port
        except ValueError:
            raise EvidenceError("Invalid HA origin port") from None
        if not token or len(token) > 8192 or any(c.isspace() for c in token):
            raise EvidenceError("Invalid HA token")
        self._base = base_url.rstrip("/")
        self._token = token
        self._entities = frozenset(s["entity_id"] for s in signals)

    async def __aenter__(self):
        self._session = aiohttp.ClientSession(
            trust_env=False, cookie_jar=aiohttp.DummyCookieJar(),
        )
        return self

    async def __aexit__(self, *args):
        await self._session.close()

    async def read(self, entity, timeout):
        if entity not in self._entities or not ENTITY.fullmatch(entity):
            raise EvidenceError("Unapproved HA target")
        try:
            async with self._session.get(
                self._base + "/api/states/" + entity,
                headers={"Authorization": "Bearer " + self._token},
                allow_redirects=False, timeout=aiohttp.ClientTimeout(total=timeout),
            ) as response:
                if response.status == 404:
                    return None
                if response.status != 200:
                    raise EvidenceError("HA read failed")
                data = bytearray()
                async for chunk in response.content.iter_chunked(4096):
                    data.extend(chunk)
                    if len(data) > MAX_RESPONSE:
                        raise EvidenceError("HA response exceeds size limit")
                document = json.loads(data)
                if not isinstance(document, dict) or document.get("entity_id") != entity:
                    raise EvidenceError("HA response target mismatch")
                return document
        except (aiohttp.ClientError, TimeoutError, ValueError, RecursionError):
            raise EvidenceError("HA read failed") from None


def observation(document, signal, now, previous_report, stale_seconds):
    result = {"alias": signal["alias"], "status": "missing", "freshness": "unknown"}
    if document is None:
        return result
    if not isinstance(document, dict):
        result["status"] = "invalid"
        return result
    raw = document.get("state")
    if raw in ("unknown", "unavailable", None):
        result["status"] = "unavailable"
    elif signal["kind"] == "numeric":
        try:
            value = float(raw) if isinstance(raw, str) else raw
        except ValueError:
            value = None
        result["status"] = "valid" if finite(value) else "invalid"
        if result["status"] == "valid":
            result["value"] = value
    elif isinstance(raw, str) and raw in signal["allowed_values"]:
        result.update(status="valid", value=raw)
    else:
        result["status"] = "invalid"
    report = document.get("last_reported")
    if report is not None:
        try:
            reported = timestamp(report)
            age = (now - reported).total_seconds()
            if age < -5:
                result["freshness"] = "clock_conflict"
            else:
                result.update(ha_reported_at=reported.isoformat(), ha_report_age_seconds=max(0, age))
                result["freshness"] = (
                    "old_ha_report" if age > stale_seconds else
                    "cached_ha_report" if previous_report == reported.isoformat() else
                    "recent_ha_report"
                )
        except EvidenceError:
            pass
    # last_updated is preserved as HA state metadata, never device sample time.
    for field in ("last_updated", "last_changed"):
        if field in document:
            try:
                result[field] = timestamp(document[field]).isoformat()
            except EvidenceError:
                pass
    attributes = document.get("attributes", {})
    if not isinstance(attributes, dict):
        attributes = {}
    selected = {}
    invalid = []
    for key in signal["attributes"]:
        if key not in attributes:
            continue
        value = attributes[key]
        if finite(value):
            selected[key] = value
        elif value is None:
            selected[key] = None
        elif key == "program":
            try:
                selected[key] = schedule_document(value)
            except EvidenceError:
                invalid.append(key)
        elif isinstance(value, str) and (
            (key in {"hvac_mode", "preset_mode"} and value in CHOICES)
            or (key == "unit_of_measurement" and value in {"°C", "°F", ""})
        ):
            selected[key] = value
        else:
            invalid.append(key)
    result["attributes"] = selected
    result["invalid_attributes"] = invalid
    result["missing_attributes"] = [k for k in signal["attributes"] if k not in attributes]
    return result


class Journal:
    """Exclusive private file with streaming writes, byte budget, and reserved footer."""

    def __init__(self, directory, max_bytes, secrets=()):
        directory = Path(directory)
        if directory.is_symlink() or directory.resolve().is_relative_to(ROOT):
            raise EvidenceError("Output must be outside the repository")
        directory.mkdir(mode=0o700, parents=False, exist_ok=False)
        self.directory = directory
        descriptor = os.open(directory / "record.jsonl", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        self.stream = os.fdopen(descriptor, "w", encoding="utf-8")
        self.max_bytes = max_bytes
        self.bytes = 0
        self.secrets = secrets

    def emit(self, event, final=False):
        line = json.dumps(scrub_secrets(event, self.secrets), ensure_ascii=True, allow_nan=False) + "\n"
        size = len(line.encode())
        if self.bytes + size > self.max_bytes - (0 if final else 2048):
            raise EvidenceError("Record output budget exhausted")
        self.stream.write(line)
        self.stream.flush()
        self.bytes += size

    def summary(self, result, procedure):
        # Deliberately no free-form notes, metadata, state values or identifying targets.
        text = (
            "<!-- SPDX-License-Identifier: Apache-2.0 -->\n\n"
            "# Write evidence summary candidate\n\n"
            "**Requires human evidence and privacy review; not a hardware pass.**\n\n"
            f"Procedure: `{procedure}`\n\n"
            f"Recorder outcome: **{result['outcome']}**\n\n"
            f"End reason: `{result['reason']}`; samples: {result['samples']}; "
            f"read gaps: {result['gaps']}.\n\n"
            "Operator criterion reports (not independently verified):\n\n"
        )
        for criterion, status in result["criteria"].items():
            text += f"- `{criterion}`: {status}\n"
        text += "\nObservation procedure (operator reports, not attestation):\n\n"
        for step, complete in result["protocol"].items():
            text += f"- `{step}`: {'recorded' if complete else 'missing'}\n"
        text += (
            "\nComplete from the reviewed private record before publication:\n\n"
            "- Controller model / reported firmware / installed artifact:\n"
            "- Shown baseline/transition, explicit per-test approval and exact HA route:\n"
            "- Operator readback source/time, restoration run and verified originals:\n"
            "- Storage, controller use and physical observations with times:\n"
            "- Freshness sources, confounders, expiry/persistence outcomes:\n"
            "- Supported scope, compatibility limits and unresolved evidence:\n"
            "\nNo action was executed by this recorder. HA report times are not "
            "device measurement times.\n"
        )
        descriptor = os.open(self.directory / "summary.md", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(scrub_secrets(text, self.secrets))

    def close(self):
        self.stream.close()


class Recorder:
    def __init__(self, plan, reader, journal, annotations, *, duration=600, interval=30,
                 timeout=10, stale_seconds=90, clock=monotonic, wall=utc_now,
                 sleep=asyncio.sleep, secrets=()):
        self.plan = plan_value(plan)
        for value, low, high in ((duration, 1, 86400), (interval, 1, 3600),
                                 (timeout, 0.1, 60), (stale_seconds, 1, 86400)):
            if not finite(value) or not low <= value <= high:
                raise EvidenceError("Invalid recorder timing bounds")
        if math.ceil(duration / interval) * len(plan["signals"]) > MAX_EVENTS:
            raise EvidenceError("Observation count exceeds limit")
        self.reader, self.journal, self.annotations = reader, journal, Path(annotations)
        self.duration, self.interval, self.timeout = duration, interval, timeout
        self.stale_seconds, self.clock, self.wall, self.sleep = stale_seconds, clock, wall, sleep
        self.secrets = secrets
        self.offset = 0
        self.prefix_digest = hashlib.sha256(b"").digest()
        self.partial_annotation = False
        self.last_annotation_time = None
        self.events = 0

    def read_annotations(self, started, now):
        if not self.annotations.exists():
            return []
        with self.annotations.open("rb") as stream:
            stream.seek(0, 2)
            size = stream.tell()
            if size > MAX_INPUT or size < self.offset:
                raise EvidenceError("Annotation file changed or exceeds size limit")
            stream.seek(0)
            content = stream.read(MAX_INPUT + 1)
        if hashlib.sha256(content[:self.offset]).digest() != self.prefix_digest:
            raise EvidenceError("Annotation file is not append-only")
        data = content[self.offset:]
        # An in-progress append is read next time, never treated as a complete event.
        complete = data.rfind(b"\n") + 1
        self.partial_annotation = complete < len(data)
        result = []
        for line in data[:complete].splitlines():
            value = annotation(json.loads(line), self.plan, self.secrets)
            when = timestamp(value["time"])
            if (when < started or when > now
                    or (self.last_annotation_time is not None and when < self.last_annotation_time)):
                raise EvidenceError("Annotation ordering or run time mismatch")
            self.last_annotation_time = when
            self.events += 1
            if self.events > MAX_EVENTS:
                raise EvidenceError("Annotation event limit exceeded")
            result.append(value)
        self.offset += complete
        self.prefix_digest = hashlib.sha256(content[:self.offset]).digest()
        return result

    async def run(self):
        started, started_wall = self.clock(), self.wall()
        criteria = dict.fromkeys(self.plan["criteria"], "not_observed")
        result = {"outcome": "inconclusive", "reason": "duration", "samples": 0,
                  "gaps": 0, "criteria": criteria}
        previous = {}
        approved = acted = physical = controller = False
        proposal = None
        action_time = None
        closure_verified = False
        restoration_reported = False
        action_accepted = False
        start_event = {"event": "start", "version": VERSION,
                           "procedure": self.plan["procedure"], "time": started_wall.isoformat(),
                           "metadata": {k: safe_text(v, self.secrets) for k, v in self.plan["metadata"].items()},
                           "signals": [{k: v for k, v in s.items() if k != "entity_id"}
                                       for s in self.plan["signals"]],
                           "criteria": self.plan["criteria"],
                           "bounds": {"duration": self.duration, "interval": self.interval,
                                      "timeout": self.timeout, "stale_seconds": self.stale_seconds}}
        try:
            self.journal.emit(start_event)
            while self.clock() - started < self.duration:
                cycle = self.clock()
                for signal in self.plan["signals"]:
                    remaining = self.duration - (self.clock() - started)
                    if remaining <= 0:
                        break
                    read_started = self.wall()
                    try:
                        async with asyncio.timeout(min(self.timeout, remaining)):
                            document = await self.reader.read(signal["entity_id"], min(self.timeout, remaining))
                        now = self.wall()
                        value = observation(document, signal, now, previous.get(signal["alias"]), self.stale_seconds)
                    except (EvidenceError, TimeoutError):
                        now = self.wall()
                        value = {"alias": signal["alias"], "status": "read_failed", "freshness": "unknown"}
                    if signal["required"] and (value["status"] != "valid" or value.get("invalid_attributes")
                                               or value.get("missing_attributes")):
                        result["gaps"] += 1
                    if "ha_reported_at" in value:
                        previous[signal["alias"]] = value["ha_reported_at"]
                    self.journal.emit({"event": "observation", "time": now.isoformat(),
                                       "read_started_at": read_started.isoformat(),
                                       "elapsed": self.clock() - started, **value})
                    result["samples"] += 1
                stop = False
                for value in self.read_annotations(started_wall, self.wall()):
                    self.journal.emit({"event": "annotation", "received_at": self.wall().isoformat(),
                                       "elapsed": self.clock() - started, **value})
                    kind = value["kind"]
                    if kind == "proposal":
                        if acted:
                            raise EvidenceError("Proposal follows action")
                        proposal = value
                        approved = False
                    elif kind == "approval":
                        if proposal is None or acted or approved:
                            raise EvidenceError("Approval needs a shown per-test proposal")
                        approved = True
                    elif kind == "action":
                        if (not approved or acted or proposal is None
                                or any(value[key] != proposal[key]
                                       for key in ("service", "target_alias", "arguments"))
                                or timestamp(value["time"]) >= timestamp(proposal["readback_deadline"])):
                            raise EvidenceError("Run needs one separately approved action")
                        acted = True
                        action_time = timestamp(value["time"])
                        action_accepted = value["action_result"] == "accepted"
                        if value["action_result"] in {"unknown", "refused", "unchanged"}:
                            result["reason"] = "action_not_verified"
                            stop = True
                            break
                    elif kind == "operator_readback":
                        if not acted:
                            raise EvidenceError("Operator readback precedes action")
                        if value["result"] == "contradicted":
                            result.update(outcome="failed", reason="unexpected_or_contradicted")
                            stop = True
                            break
                        if (value["result"] == "observed"
                                and not restoration_reported
                                and timestamp(value["time"]) <= timestamp(proposal["readback_deadline"])
                                and (value["source_time"] is None
                                     or timestamp(value["source_time"]) >= action_time)):
                            physical |= value["source"] in PHYSICAL_SOURCES
                            controller |= (value["source"] in CONTROLLER_SOURCES
                                           and value["target_alias"] == proposal["target_alias"])
                    elif kind == "closure":
                        if (not acted or not proposal["restore_required"]
                                or value["restoration_run"] != proposal["restoration_run"]
                                or timestamp(value["verified_at"]) < action_time):
                            raise EvidenceError("Closure does not match approved restoration")
                        restoration_reported = True
                        closure_verified = (
                            value["restoration_result"] == "verified"
                            and value["restored_value"] == proposal["previous_value"]
                            and timestamp(value["verified_at"]) <= timestamp(proposal["restore_deadline"])
                        )
                        if value["restoration_result"] == "failed":
                            result.update(outcome="failed", reason="restoration_failed")
                            stop = True
                            break
                    elif kind == "criterion":
                        if not acted:
                            raise EvidenceError("Criterion precedes action")
                        criteria[value["criterion"]] = value["result"]
                    if kind == "unexpected" or "contradicted" in criteria.values():
                        result.update(outcome="failed", reason="unexpected_or_contradicted")
                        stop = True
                        break
                    if kind == "stop":
                        result["reason"] = "operator_stop"
                        stop = True
                        break
                if stop:
                    break
                await self.sleep(min(max(0, self.interval - (self.clock() - cycle)),
                                     max(0, self.duration - (self.clock() - started))))
        except asyncio.CancelledError:
            result["reason"] = "interrupted"
            raise
        except (EvidenceError, OSError, ValueError, RecursionError):
            result["reason"] = "recorder_error"
        finally:
            closure_complete = proposal is not None and (not proposal["restore_required"] or closure_verified)
            result["protocol"] = {
                "proposal_presented": proposal is not None, "explicit_approval": approved,
                "approved_action": acted and action_accepted,
                "operator_controller_readback": controller, "operator_physical_readback": physical,
                "closure_verified_or_explicitly_not_required": closure_complete,
            }
            if (result["reason"] in {"duration", "operator_stop"} and result["gaps"] == 0
                    and acted and action_accepted and physical and controller
                    and closure_complete
                    and not self.partial_annotation
                    and all(v == "observed" for v in criteria.values())):
                # Never auto-label heating hardware validated based on operator checkboxes.
                result["outcome"] = "ready_for_review"
            self.journal.emit({"event": "end", "time": self.wall().isoformat(),
                               "elapsed": self.clock() - started, **result}, final=True)
            self.journal.summary(result, self.plan["procedure"])
        return result


def parser():
    command = argparse.ArgumentParser(description=__doc__)
    command.add_argument("--plan", type=Path, required=True)
    command.add_argument("--ha-url", required=True, help="Explicit HA HTTP(S) origin")
    command.add_argument("--annotations", type=Path, required=True, help="Append-only private JSONL file")
    command.add_argument("--output-dir", type=Path, required=True, help="New directory outside repository")
    command.add_argument("--allow-ha-read", action="store_true", help="Explicit authorization for HA reads")
    command.add_argument("--duration", type=float, default=600)
    command.add_argument("--interval", type=float, default=30)
    command.add_argument("--timeout", type=float, default=10)
    command.add_argument("--stale-seconds", type=float, default=90)
    command.add_argument("--max-bytes", type=int, default=8388608)
    return command


async def execute(args):
    if not args.allow_ha_read:
        raise EvidenceError("Explicit --allow-ha-read authorization required")
    if not 16384 <= args.max_bytes <= 10485760:
        raise EvidenceError("Invalid output size bound")
    if any(path.resolve().is_relative_to(ROOT) for path in (args.plan, args.annotations)):
        raise EvidenceError("Private inputs must be outside the repository")
    plan = plan_value(read_json(args.plan))
    token = os.environ.get("HV_EVIDENCE_HA_TOKEN", "")
    reader = HAReader(args.ha_url, token, plan["signals"])
    secrets = (token, args.ha_url, urlsplit(args.ha_url).hostname,
               *(s["entity_id"] for s in plan["signals"]))
    # Validate all timing and paths before creating a session or output.
    recorder = Recorder(plan, reader, None, args.annotations, duration=args.duration,
                        interval=args.interval, timeout=args.timeout,
                        stale_seconds=args.stale_seconds, secrets=secrets)
    journal = Journal(args.output_dir, args.max_bytes, secrets=secrets)
    recorder.journal = journal
    try:
        async with reader:
            result = await recorder.run()
        return 0 if result["outcome"] == "ready_for_review" else 2
    finally:
        journal.close()


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        return asyncio.run(execute(args))
    except EvidenceError as error:
        print(f"Evidence recording stopped: {error}. No action was executed.", file=sys.stderr)
        return 2
    except (OSError, ValueError, KeyboardInterrupt):
        print("Evidence recording stopped; inspect private output if created. No action was executed.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
