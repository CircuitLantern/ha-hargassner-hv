# SPDX-License-Identifier: Apache-2.0
"""Synthetic HA responses and loopback-only HTTP; no hardware or live HA access."""

import asyncio
import copy
import importlib.util
import json
import os
import socket
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from aiohttp import web

spec = importlib.util.spec_from_file_location(
    "record_write_evidence", Path(__file__).resolve().parents[1] / "tools/record_write_evidence.py",
)
evidence = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evidence)
BASE = datetime(2026, 12, 9, 12, tzinfo=timezone.utc)


def plan():
    return {
        "procedure": "N-4", "metadata": dict.fromkeys(evidence.METADATA, "synthetic"),
        "criteria": ["storage", "controller_use", "physical_response", "source_freshness"],
        "signals": [{"alias": "target", "entity_id": "number.synthetic_target", "kind": "numeric",
                     "allowed_values": [], "attributes": [], "required": True}],
    }


def document(state="21", **extra):
    return {"entity_id": "number.synthetic_target", "state": state,
            "last_reported": BASE.isoformat(), "last_updated": BASE.isoformat(),
            "last_changed": BASE.isoformat(), "attributes": {}, **extra}


def note(kind, **extra):
    return {"time": BASE.isoformat(), "kind": kind, "note": "Synthetic observation", **extra}


def proposal_note():
    return note("proposal", service="number.set_value", target_alias="target", arguments={"value": 21},
                previous_value=20, previous_observed_at=BASE.isoformat(), previous_source="ha_state",
                readback_deadline=(BASE + timedelta(seconds=2)).isoformat(), restore_required=True,
                restore_deadline=(BASE + timedelta(seconds=3)).isoformat(), restoration_run="N-4-restore")


def action_note():
    return note("action", service="number.set_value", target_alias="target",
                arguments={"value": 21}, action_result="accepted")


def readback_note(source):
    return note("operator_readback", target_alias="target", source=source,
                source_time=BASE.isoformat(), observed_value=21, result="observed")


def closure_note():
    return note("closure", restoration_run="N-4-restore", restoration_result="verified",
                restored_value=20, verified_at=BASE.isoformat(), verification_source="sdk_read")


def success_notes():
    return [proposal_note(), note("approval"), action_note(),
            readback_note("controller_ui"), readback_note("physical_measurement"), closure_note(),
            *(note("criterion", criterion=c, result="observed") for c in plan()["criteria"]),
            note("stop")]


class FakeClock:
    def __init__(self):
        self.elapsed = 0

    def clock(self):
        return self.elapsed

    def wall(self):
        return BASE + timedelta(seconds=self.elapsed)

    async def sleep(self, seconds):
        self.elapsed += seconds


class FakeReader:
    def __init__(self, response=None):
        self.response = document() if response is None else response
        self.calls = []

    async def read(self, entity, timeout):
        self.calls.append((entity, timeout))
        if isinstance(self.response, Exception):
            raise self.response
        return self.response


class ValueTests(unittest.TestCase):
    def test_plan_requires_explicit_metadata_criteria_and_targets(self):
        self.assertEqual(evidence.plan_value(plan())["procedure"], "N-4")
        for mutate in (
            lambda p: p.pop("metadata"),
            lambda p: p.update(criteria=["storage"]),
            lambda p: p.update(procedure="secret\n"),
            lambda p: p["signals"][0].update(entity_id="../../services/turn_on"),
            lambda p: p["signals"][0].update(entity_id="switch.boiler"),
            lambda p: p["signals"][0].update(attributes=["serial"]),
            lambda p: p["signals"][0].update(kind=[]),
            lambda p: p["signals"][0].update(allowed_values=["private@example.invalid"]),
            lambda p: p["signals"].append(copy.deepcopy(p["signals"][0])),
        ):
            with self.subTest(mutate=mutate):
                value = plan()
                mutate(value)
                with self.assertRaises(evidence.EvidenceError):
                    evidence.plan_value(value)

    def test_observation_value_and_attribute_allowlist(self):
        signal = plan()["signals"][0]
        signal["attributes"] = ["minimum", "raw_value"]
        value = evidence.observation(document(attributes={"minimum": 0, "raw_value": True,
                                                         "token": "DO-NOT-KEEP"}), signal, BASE, None, 90)
        self.assertEqual(value["value"], 21)
        self.assertEqual(value["attributes"], {"minimum": 0})
        self.assertEqual(value["invalid_attributes"], ["raw_value"])
        self.assertNotIn("DO-NOT-KEEP", json.dumps(value))

    def test_missing_unavailable_invalid_and_nonfinite_values(self):
        signal = plan()["signals"][0]
        self.assertEqual(evidence.observation(None, signal, BASE, None, 90)["status"], "missing")
        for raw, status in [("unavailable", "unavailable"), ("unknown", "unavailable"),
                            (None, "unavailable"), (True, "invalid"), ("nan", "invalid"),
                            ("inf", "invalid"), ("private", "invalid"), ({}, "invalid")]:
            with self.subTest(raw=raw):
                value = evidence.observation(document(raw), signal, BASE, None, 90)
                self.assertEqual(value["status"], status)
                self.assertNotIn("value", value)

    def test_freshness_never_uses_last_updated_as_device_age(self):
        signal = plan()["signals"][0]
        def observe(doc, now=BASE, previous=None):
            return evidence.observation(doc, signal, now, previous, 90)
        self.assertEqual(observe(document())["freshness"], "recent_ha_report")
        self.assertEqual(observe(document(), previous=BASE.isoformat())["freshness"], "cached_ha_report")
        self.assertEqual(observe(document(), BASE + timedelta(seconds=100))["freshness"], "old_ha_report")
        self.assertEqual(observe(document(last_reported=None))["freshness"], "unknown")
        self.assertEqual(observe(document(last_reported="bad"))["freshness"], "unknown")
        self.assertEqual(observe(document(last_reported=(BASE + timedelta(seconds=10)).isoformat()))["freshness"],
                         "clock_conflict")

    def test_enum_and_schedule_recording_reject_arbitrary_payload(self):
        signal = plan()["signals"][0]
        signal.update(kind="enum", allowed_values=["automatic"], attributes=["program"])
        doc = document("automatic", attributes={"program": [{"start": "06:00:00", "end": "08:00:00"}]})
        self.assertEqual(evidence.observation(doc, signal, BASE, None, 90)["value"], "automatic")
        doc["attributes"]["program"] = {"credential": "DO-NOT-KEEP"}
        value = evidence.observation(doc, signal, BASE, None, 90)
        self.assertEqual(value["invalid_attributes"], ["program"])
        self.assertNotIn("DO-NOT-KEEP", json.dumps(value))

    def test_private_redaction_and_annotation_field_restrictions(self):
        text = "TOKEN sensor.private serial=ABCD http://private.invalid 192.0.2.1 a@b.invalid aa:bb:cc:dd:ee:ff"
        value = evidence.annotation(note("physical", note=text), plan(), ("TOKEN",))
        for secret in ("TOKEN", "sensor.private", "ABCD", "private.invalid", "192.0.2.1", "a@b.invalid", "aa:bb"):
            self.assertNotIn(secret, value["note"])
        for extra in ({"device_id": "private"}, {"password": "private"}, {"kind": []}):
            with self.assertRaises(evidence.EvidenceError):
                evidence.annotation({**note("physical"), **extra}, plan())

    def test_action_annotation_is_data_not_executable_and_requires_result(self):
        action = action_note()
        self.assertEqual(evidence.annotation(action, plan())["arguments"], {"value": 21})
        for change in ({"service": "homeassistant.restart"}, {"arguments": {"password": "private"}},
                       {"target_alias": "other"}, {"action_result": []}):
            with self.assertRaises(evidence.EvidenceError):
                evidence.annotation({**action, **change}, plan())
        del action["action_result"]
        with self.assertRaises(evidence.EvidenceError):
            evidence.annotation(action, plan())

    def test_timestamps_require_utc(self):
        for value in ("bad", "2026-12-09T12:00:00", "2026-12-09T12:00:00+01:00", None):
            with self.assertRaises(evidence.EvidenceError):
                evidence.timestamp(value)

    def test_proposal_requires_baseline_bounds_and_restoration_arrangement(self):
        self.assertEqual(evidence.annotation(proposal_note(), plan())["previous_value"], 20)
        for changes in ({"previous_value": True}, {"previous_source": "assumed"},
                        {"previous_observed_at": (BASE + timedelta(seconds=1)).isoformat()},
                        {"readback_deadline": BASE.isoformat()}, {"restore_required": "yes"},
                        {"restoration_run": "../private"}, {"restore_deadline": BASE.isoformat()}):
            with self.subTest(changes=changes), self.assertRaises(evidence.EvidenceError):
                evidence.annotation({**proposal_note(), **changes}, plan())

    def test_operator_readback_sources_values_and_unknown_source_time(self):
        value = readback_note("vendor_cloud")
        value["source_time"] = None
        self.assertIsNone(evidence.annotation(value, plan())["source_time"])
        for changes in ({"source": "ha_state"}, {"source": "sdk_read"},
                        {"source": []}, {"observed_value": None}, {"target_alias": "other"},
                        {"source_time": (BASE + timedelta(seconds=1)).isoformat()}):
            with self.subTest(changes=changes), self.assertRaises(evidence.EvidenceError):
                evidence.annotation({**value, **changes}, plan())
        value.update(result="not_observed", observed_value=None)
        self.assertIsNone(evidence.annotation(value, plan())["observed_value"])

    def test_structured_values_are_private_and_closure_has_real_verification(self):
        value = readback_note("controller_ui")
        value["observed_value"] = "TOKEN serial=PRIVATE"
        recorded = evidence.annotation(value, plan(), ("TOKEN",))
        self.assertNotIn("TOKEN", recorded["observed_value"])
        self.assertNotIn("PRIVATE", recorded["observed_value"])
        for changes in ({"verified_at": (BASE + timedelta(seconds=1)).isoformat()},
                        {"verification_source": "assumed"}, {"restored_value": None}):
            with self.subTest(changes=changes), self.assertRaises(evidence.EvidenceError):
                evidence.annotation({**closure_note(), **changes}, plan())

    def test_output_exclusive_private_and_outside_repo(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            directory = root / "run"
            journal = evidence.Journal(directory, 16384)
            journal.emit({"event": "synthetic"})
            journal.close()
            self.assertEqual(directory.stat().st_mode & 0o777, 0o700)
            self.assertEqual((directory / "record.jsonl").stat().st_mode & 0o777, 0o600)
            with self.assertRaises(FileExistsError):
                evidence.Journal(directory, 16384)
            link = root / "link"
            link.symlink_to(directory)
            with self.assertRaises(evidence.EvidenceError):
                evidence.Journal(link, 16384)
        with self.assertRaises(evidence.EvidenceError):
            evidence.Journal(evidence.ROOT / "var" / "write-evidence", 16384)

    def test_known_secrets_are_scrubbed_even_in_typed_output(self):
        with tempfile.TemporaryDirectory() as temp:
            journal = evidence.Journal(Path(temp) / "run", 16384, secrets=("private-token",))
            journal.emit({"event": "synthetic", "value": "private-token", "nested": ["private-token"]})
            journal.close()
            text = (Path(temp) / "run/record.jsonl").read_text()
            self.assertNotIn("private-token", text)
            self.assertIn("[redacted]", text)


class RecorderTests(unittest.IsolatedAsyncioTestCase):
    async def run_record(self, notes=None, response=None, **options):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            annotations = root / "annotations.jsonl"
            annotations.write_text("".join(json.dumps(v) + "\n" for v in (notes or [])))
            journal = evidence.Journal(root / "run", options.pop("max_bytes", 16384))
            clock = FakeClock()
            reader = FakeReader(response)
            sample_delay = options.pop("sample_delay", 0)
            if sample_delay:
                original_read = reader.read

                async def delayed_read(entity, timeout):
                    clock.elapsed += sample_delay
                    return await original_read(entity, timeout)

                reader.read = delayed_read
            recorder = evidence.Recorder(plan(), reader, journal, annotations,
                                         duration=3, interval=1, clock=clock.clock,
                                         wall=clock.wall, sleep=clock.sleep, **options)
            try:
                # All synthetic recorder tests fail closed on any attempted networking.
                with patch.object(socket.socket, "connect", side_effect=AssertionError("No network allowed")):
                    result = await recorder.run()
            finally:
                journal.close()
            events = [json.loads(line) for line in (root / "run/record.jsonl").read_text().splitlines()]
            return result, events, (root / "run/summary.md").read_text(), reader

    async def test_read_only_rehearsal_is_not_validation(self):
        result, events, summary, reader = await self.run_record()
        self.assertEqual(result["outcome"], "inconclusive")
        self.assertEqual(result["samples"], 3)
        self.assertEqual(len(reader.calls), 3)
        self.assertEqual([v["elapsed"] for v in events if v["event"] == "observation"], [0, 1, 2])
        self.assertIn("not a hardware pass", summary)
        self.assertNotIn("number.synthetic_target", json.dumps(events))

    async def test_complete_operator_report_only_ready_for_review(self):
        result, events, summary, _ = await self.run_record(success_notes())
        self.assertEqual(result["outcome"], "ready_for_review")
        self.assertEqual(result["reason"], "operator_stop")
        self.assertNotIn("validated", summary)
        self.assertNotIn("Synthetic observation", summary)
        self.assertEqual(events[-1]["event"], "end")
        self.assertTrue(all(result["protocol"].values()))

    async def test_scheduler_deadlines_normalized_to_utc_preserve_the_instant(self):
        for offset in (timedelta(hours=1), timedelta(hours=-5, minutes=-30)):
            notes = success_notes()
            for field in ("readback_deadline", "restore_deadline"):
                original = notes[0][field]
                scheduler_time = datetime.fromisoformat(original).astimezone(timezone(offset))
                notes[0][field] = scheduler_time.astimezone(timezone.utc).isoformat()
                self.assertEqual(notes[0][field], original)
            result, _, _, _ = await self.run_record(notes)
            self.assertEqual(result["outcome"], "ready_for_review")

    async def test_raw_scheduler_offset_deadline_fails_before_recording_action(self):
        notes = success_notes()
        notes[0]["restore_deadline"] = datetime.fromisoformat(
            notes[0]["restore_deadline"]
        ).astimezone(timezone(timedelta(hours=1))).isoformat()
        result, events, _, _ = await self.run_record(notes)
        self.assertEqual(result["reason"], "recorder_error")
        self.assertFalse(result["protocol"]["approved_action"])
        self.assertFalse(any(event.get("kind") == "action" for event in events))

    async def test_proposal_required_and_action_must_match_exact_approval(self):
        result, _, _, _ = await self.run_record(success_notes()[1:])
        self.assertEqual(result["reason"], "recorder_error")
        for change in ({"arguments": {"value": 22}}, {"service": "climate.set_temperature",
                                                      "arguments": {"temperature": 21}}):
            notes = success_notes()
            notes[2].update(change)
            result, _, _, _ = await self.run_record(notes)
            self.assertEqual(result["reason"], "recorder_error")
        notes = success_notes()
        notes.insert(2, proposal_note())
        result, _, _, _ = await self.run_record(notes)
        self.assertEqual(result["reason"], "recorder_error")

    async def test_free_text_and_cloud_cannot_substitute_for_physical_readback(self):
        notes = [n for n in success_notes() if n.get("source") != "physical_measurement"]
        notes[3:3] = [note("controller_ui"), note("physical"), readback_note("vendor_cloud")]
        result, _, _, _ = await self.run_record(notes)
        self.assertEqual(result["outcome"], "inconclusive")
        self.assertTrue(result["protocol"]["operator_controller_readback"])
        self.assertFalse(result["protocol"]["operator_physical_readback"])

    async def test_missing_wrong_or_unknown_restoration_never_ready(self):
        result, _, _, _ = await self.run_record([n for n in success_notes() if n["kind"] != "closure"])
        self.assertEqual(result["outcome"], "inconclusive")
        for changes in ({"restored_value": 22}, {"restoration_result": "unknown"}):
            notes = success_notes()
            notes[5].update(changes)
            result, _, _, _ = await self.run_record(notes)
            self.assertEqual(result["outcome"], "inconclusive")
            self.assertFalse(result["protocol"]["closure_verified_or_explicitly_not_required"])
        notes = success_notes()
        notes[5]["restoration_run"] = "different-run"
        result, _, _, _ = await self.run_record(notes)
        self.assertEqual(result["reason"], "recorder_error")

    async def test_explicitly_retained_configuration_not_implicit_restoration_waiver(self):
        notes = [n for n in success_notes() if n["kind"] != "closure"]
        notes[0].update(restore_required=False, restore_deadline=None, restoration_run=None,
                        note="Operator explicitly approved keeping this new final configuration.")
        result, _, _, _ = await self.run_record(notes)
        self.assertEqual(result["outcome"], "ready_for_review")

    async def test_not_observed_readback_and_post_closure_readback_do_not_count(self):
        notes = success_notes()
        notes[3]["result"] = "not_observed"
        result, _, _, _ = await self.run_record(notes)
        self.assertEqual(result["outcome"], "inconclusive")
        notes = success_notes()
        readback = notes.pop(3)
        notes.insert(5, readback)
        result, _, _, _ = await self.run_record(notes)
        self.assertEqual(result["outcome"], "inconclusive")

    async def test_stale_source_readback_and_failed_restoration_or_readback(self):
        notes = success_notes()
        notes[3]["source_time"] = (BASE - timedelta(seconds=1)).isoformat()
        result, _, _, _ = await self.run_record(notes)
        self.assertEqual(result["outcome"], "inconclusive")
        for index, field, value in ((3, "result", "contradicted"), (5, "restoration_result", "failed")):
            notes = success_notes()
            notes[index][field] = value
            result, _, _, _ = await self.run_record(notes)
            self.assertEqual(result["outcome"], "failed")

    async def test_late_action_readback_and_restoration_fail_closed(self):
        late = (BASE + timedelta(seconds=2)).isoformat()
        deadline = (BASE + timedelta(seconds=1)).isoformat()
        notes = success_notes()[:3]
        notes[0]["readback_deadline"] = deadline
        notes[2]["time"] = late
        result, _, _, _ = await self.run_record(notes, sample_delay=2)
        self.assertEqual(result["reason"], "recorder_error")

        notes = success_notes()
        notes[0]["readback_deadline"] = deadline
        for event in notes[3:]:
            event["time"] = late
        result, _, _, _ = await self.run_record(notes, sample_delay=2)
        self.assertEqual(result["outcome"], "inconclusive")
        self.assertFalse(result["protocol"]["operator_controller_readback"])

        notes = success_notes()
        notes[0].update(readback_deadline=deadline, restore_deadline=deadline)
        for event in notes[5:]:
            event["time"] = late
        notes[5]["verified_at"] = late
        result, _, _, _ = await self.run_record(notes, sample_delay=2)
        self.assertEqual(result["outcome"], "inconclusive")
        self.assertFalse(result["protocol"]["closure_verified_or_explicitly_not_required"])

    async def test_uncertain_refused_or_unchanged_action_cannot_pass(self):
        for status in ("unknown", "refused", "unchanged"):
            notes = success_notes()
            notes[2]["action_result"] = status
            result, _, _, _ = await self.run_record(notes)
            self.assertEqual(result["outcome"], "inconclusive")
            self.assertEqual(result["reason"], "action_not_verified")

    async def test_missing_approval_or_second_action_stops(self):
        for notes in ([n for n in success_notes() if n["kind"] != "approval"],
                      success_notes()[:3] + [action_note()]):
            result, _, _, _ = await self.run_record(notes)
            self.assertEqual(result["reason"], "recorder_error")

    async def test_physical_and_controller_observations_are_required(self):
        for source in ("physical_measurement", "controller_ui"):
            result, _, _, _ = await self.run_record([n for n in success_notes() if n.get("source") != source])
            self.assertEqual(result["outcome"], "inconclusive")

    async def test_failed_criterion_or_unexpected_effect_stops(self):
        for extra in (note("unexpected"), note("criterion", criterion="storage", result="contradicted")):
            result, _, _, _ = await self.run_record(success_notes()[:3] + [extra])
            self.assertEqual(result["outcome"], "failed")

    async def test_read_failure_records_gap_without_secret_exception(self):
        result, events, summary, _ = await self.run_record(
            success_notes(), evidence.EvidenceError("TOKEN private.local"),
        )
        self.assertEqual(result["outcome"], "inconclusive")
        self.assertEqual(result["gaps"], 1)
        self.assertNotIn("TOKEN", json.dumps(events) + summary)

    async def test_unavailable_observation_prevents_review_readiness(self):
        result, _, _, _ = await self.run_record(success_notes(), document("unavailable"))
        self.assertEqual(result["outcome"], "inconclusive")

    async def test_annotation_order_and_run_times(self):
        for when in (BASE - timedelta(seconds=1), BASE + timedelta(seconds=1)):
            result, _, _, _ = await self.run_record([note("approval", time=when.isoformat())])
            self.assertEqual(result["reason"], "recorder_error")

    async def test_annotation_partial_append_and_rewrite_detection(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "notes"
            path.write_text(json.dumps(note("approval")))
            recorder = evidence.Recorder(plan(), FakeReader(), None, path)
            self.assertEqual(recorder.read_annotations(BASE, BASE), [])
            self.assertTrue(recorder.partial_annotation)
            with path.open("a") as stream:
                stream.write("\n")
            self.assertEqual(len(recorder.read_annotations(BASE, BASE)), 1)
            self.assertFalse(recorder.partial_annotation)
            path.write_text(json.dumps(note("physical")) + "\n")
            with self.assertRaises(evidence.EvidenceError):
                recorder.read_annotations(BASE, BASE)

    async def test_cancellation_preserves_footer_and_no_control(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            journal = evidence.Journal(root / "run", 16384)
            reader = FakeReader(asyncio.CancelledError())
            # CancelledError is a BaseException, not an ordinary read result.
            async def cancel_read(*args):
                raise asyncio.CancelledError
            reader.read = cancel_read
            recorder = evidence.Recorder(plan(), reader, journal, root / "notes")
            with self.assertRaises(asyncio.CancelledError):
                await recorder.run()
            journal.close()
            end = json.loads((root / "run/record.jsonl").read_text().splitlines()[-1])
            self.assertEqual(end["reason"], "interrupted")

    async def test_output_budget_and_footer(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            journal = evidence.Journal(root / "run", 16384)
            clock = FakeClock()
            recorder = evidence.Recorder(plan(), FakeReader(), journal, root / "notes",
                                         duration=100, interval=1, clock=clock.clock,
                                         wall=clock.wall, sleep=clock.sleep)
            result = await recorder.run()
            journal.close()
            self.assertEqual(result["reason"], "recorder_error")
            self.assertLessEqual((root / "run/record.jsonl").stat().st_size, 16384)
            self.assertEqual(json.loads((root / "run/record.jsonl").read_text().splitlines()[-1])["event"], "end")

    async def test_request_timeout_records_gap_and_is_bounded(self):
        async def hanging_read(*args):
            await asyncio.Future()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            journal = evidence.Journal(root / "run", 16384)
            clock = FakeClock()
            reader = FakeReader()
            reader.read = hanging_read
            recorder = evidence.Recorder(plan(), reader, journal, root / "notes", duration=1,
                                         interval=1, timeout=0.1, clock=clock.clock,
                                         wall=clock.wall, sleep=clock.sleep)
            result = await recorder.run()
            journal.close()
            self.assertEqual(result["gaps"], 1)
            self.assertEqual(result["outcome"], "inconclusive")

    async def test_annotation_size_bound(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "notes"
            path.write_bytes(b"x" * (evidence.MAX_INPUT + 1))
            recorder = evidence.Recorder(plan(), FakeReader(), None, path)
            with self.assertRaises(evidence.EvidenceError):
                recorder.read_annotations(BASE, BASE)

    async def test_invalid_bounds_and_no_implicit_network_authorization(self):
        for options in ({"duration": 0}, {"interval": 0}, {"timeout": float("nan")},
                        {"duration": 86400, "interval": 1}):
            with self.assertRaises(evidence.EvidenceError):
                evidence.Recorder(plan(), FakeReader(), None, Path("unused"), **options)
        args = evidence.parser().parse_args(["--plan", "unused", "--ha-url", "http://example.invalid",
                                            "--annotations", "unused", "--output-dir", "unused"])
        with patch.object(evidence, "HAReader", side_effect=AssertionError("No session")):
            with self.assertRaises(evidence.EvidenceError):
                await evidence.execute(args)


class HTTPTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.requests = []
        self.status = 200
        self.payload = document()
        self.app = web.Application()
        async def handle(request):
            self.requests.append((request.method, request.path))
            if self.status == 302:
                return web.Response(status=302, headers={"Location": "/api/services/forbidden"})
            return web.json_response(self.payload, status=self.status)
        self.app.router.add_route("*", "/{tail:.*}", handle)
        self.runner = web.AppRunner(self.app)
        await self.runner.setup()
        self.site = web.TCPSite(self.runner, "127.0.0.1", 0)
        await self.site.start()
        port = self.site._server.sockets[0].getsockname()[1]
        self.origin = f"http://127.0.0.1:{port}"

    async def asyncTearDown(self):
        await self.runner.cleanup()

    async def test_exact_get_route_and_target_restriction(self):
        async with evidence.HAReader(self.origin, "synthetic-token", plan()["signals"]) as reader:
            self.assertEqual((await reader.read("number.synthetic_target", 1))["state"], "21")
            with self.assertRaises(evidence.EvidenceError):
                await reader.read("climate.unapproved", 1)
            with self.assertRaises(evidence.EvidenceError):
                await reader.read("../services/turn_on", 1)
        self.assertEqual(self.requests, [("GET", "/api/states/number.synthetic_target")])

    async def test_redirect_auth_error_missing_target_and_oversized_response(self):
        async with evidence.HAReader(self.origin, "synthetic-token", plan()["signals"]) as reader:
            for status in (302, 401, 500):
                self.status = status
                with self.assertRaises(evidence.EvidenceError):
                    await reader.read("number.synthetic_target", 1)
            self.status = 404
            self.assertIsNone(await reader.read("number.synthetic_target", 1))
            self.status = 200
            self.payload = {"entity_id": "sensor.other"}
            with self.assertRaises(evidence.EvidenceError):
                await reader.read("number.synthetic_target", 1)
            self.payload = document(state="x" * (evidence.MAX_RESPONSE + 1))
            with self.assertRaises(evidence.EvidenceError):
                await reader.read("number.synthetic_target", 1)
        self.assertTrue(all(method == "GET" and path.startswith("/api/states/")
                            for method, path in self.requests))
        self.assertEqual(len(self.requests), 6)

    async def test_origin_token_and_environment_proxy_restrictions(self):
        for origin in ("http://user:password@example.invalid", "http://example.invalid/api",
                       "http://example.invalid?token=secret", "file:///private", "http://example.invalid:bad"):
            with self.assertRaises(evidence.EvidenceError):
                evidence.HAReader(origin, "synthetic-token", plan()["signals"])
        with self.assertRaises(evidence.EvidenceError):
            evidence.HAReader(self.origin, "", plan()["signals"])
        with patch.dict(os.environ, {"HTTP_PROXY": "http://do-not-connect.invalid"}):
            async with evidence.HAReader(self.origin, "synthetic-token", plan()["signals"]) as reader:
                self.assertFalse(reader._session.trust_env)
                await reader.read("number.synthetic_target", 1)

    async def test_cli_execute_read_only_rehearsal_end_to_end(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "plan.json").write_text(json.dumps(plan()))
            args = evidence.parser().parse_args([
                "--plan", str(root / "plan.json"), "--ha-url", self.origin,
                "--annotations", str(root / "notes.jsonl"), "--output-dir", str(root / "run"),
                "--duration", "1", "--interval", "1", "--allow-ha-read",
            ])
            with patch.dict(os.environ, {"HV_EVIDENCE_HA_TOKEN": "synthetic-token"}):
                self.assertEqual(await evidence.execute(args), 2)
            text = (root / "run/record.jsonl").read_text()
            self.assertNotIn("synthetic-token", text)
            self.assertNotIn(self.origin, text)
            self.assertNotIn("number.synthetic_target", text)
            self.assertEqual(self.requests, [("GET", "/api/states/number.synthetic_target")])


if __name__ == "__main__":
    unittest.main()
