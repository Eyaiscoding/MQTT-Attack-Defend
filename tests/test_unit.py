import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from dashboard.access_log import parse_event, recent_events
from dashboard.mqtt_link import Connection, measurement
from dashboard.platform import Platform
from dashboard.storage import History
from tools.prepare_lab import temporary_directory


class UnitTests(unittest.TestCase):
    def test_configuration_defaults_and_validation(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual((Connection.from_env().mode, Connection.from_env().port),
                             ("hardened", 8883))
        with patch.dict(os.environ, {"MQTT_MODE": "vulnerable", "MQTT_PORT": "11883"}, clear=True):
            self.assertEqual((Connection.from_env().mode, Connection.from_env().port),
                             ("vulnerable", 11883))
        for overrides in ({"MQTT_MODE": "auto"}, {"MQTT_HOST": " "}, {"MQTT_PORT": "65536"}):
            with patch.dict(os.environ, overrides, clear=True), self.assertRaises(ValueError):
                Connection.from_env()

    def test_measurement_validation(self):
        self.assertEqual(measurement(b'{"temp":24.2,"hum":58,"uptime":5}'), (24.2, 58.0))
        invalid = (
            b"[]", b"\xff", b"{}", b'{"temp":true,"hum":20}', b'{"temp":"24","hum":20}',
            b'{"temp":NaN,"hum":20}', b'{"temp":1e999,"hum":20}', b'{"temp":20,"hum":101}',
            b'{"temp":200,"hum":20}', b" " * 4097,
        )
        for payload in invalid:
            with self.subTest(payload=payload[:80]), self.assertRaises(ValueError):
                measurement(payload)

    def test_sqlite_persists_ordered_measurements(self):
        with temporary_directory(Path(tempfile.gettempdir()), "mqtt-unit-") as directory:
            file = Path(directory) / "test.sqlite3"
            store = History(file)
            store.add("2026-12-06T17:04:00Z", 23.1, 45.0)
            store.add("2026-12-06T17:04:05Z", 23.2, 45.1)
            reopened = History(file)
            self.assertEqual([row["temperature"] for row in reopened.recent()], [23.1, 23.2])
            self.assertEqual(reopened.recent(1)[0]["humidity"], 45.1)

    def test_log_classification_filter_and_unavailable_file(self):
        accepted = "1796576400: New client connected from 127.0.0.1:53000 as dashboard-01"
        rejected = "1796576401: Denied PUBLISH from dashboard-01 (d0, q1, r0, m1)"
        closed = "1796576402: Client dashboard-01 disconnected."
        self.assertEqual(parse_event(accepted)["category"], "accepted")
        self.assertEqual(parse_event(rejected)["category"], "rejected")
        self.assertEqual(parse_event(closed)["category"], "disconnect")
        self.assertIsNone(parse_event("1796576403: Received PUBLISH from esp"))
        with temporary_directory(Path(tempfile.gettempdir()), "mqtt-unit-") as directory:
            path = Path(directory) / "broker.log"
            self.assertFalse(recent_events(path)["available"])
            path.write_text("\n".join((accepted, rejected, closed)) + "\n", encoding="utf-8")
            self.assertEqual([event["description"] for event in recent_events(path, "rejected")["events"]],
                             [rejected.split(": ", 1)[1]])

    def test_command_validation_and_freshness(self):
        with temporary_directory(Path(tempfile.gettempdir()), "mqtt-unit-") as directory:
            connection = Connection("vulnerable", "localhost", 1883, Path(directory))
            app = Platform(connection, "simulator", History(Path(directory) / "test.sqlite3"))
            self.assertEqual(app.command(["ON"])[0], 400)
            self.assertEqual(app.command("ON")[0], 409)
            self.assertFalse(app.snapshot()["device_recent"])
            self.assertIsNone(app.snapshot()["reported"])
