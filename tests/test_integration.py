"""Defensive regression tests against disposable, loopback-only Mosquitto processes."""

import base64
import http.client
import json
import os
import queue
import socket
import ssl
import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path

import paho.mqtt.client as mqtt

from dashboard.access_log import recent_events
from dashboard.mqtt_link import COMMAND, RELAY, SENSOR, Connection
from dashboard.platform import Platform
from dashboard.server import DashboardServer
from dashboard.simulator import SimulatedESP32
from dashboard.storage import History
from tools.native_broker import configure, executable
from tools.prepare_lab import generate_pki, temporary_directory
from tools.run_lab import stop, wait_for_broker

TEST_PASSWORD = "unit-test-operator-credential"


def until(predicate, timeout=7):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if result := predicate():
            return result
        time.sleep(0.05)
    raise AssertionError("Observation attendue absente après le délai")


@unittest.skipUnless(os.getenv("MQTT_INTEGRATION") == "1", "définir MQTT_INTEGRATION=1")
class IntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = temporary_directory(Path(tempfile.gettempdir()), "mqtt-integration-")
        cls.root = cls.enterClassContext(cls.temp)
        cls.binary = executable()
        cls.certs = cls.root / "trusted"
        cls.foreign = cls.root / "foreign"
        generate_pki(cls.certs)
        generate_pki(cls.foreign)

    def broker(self, mode):
        runtime = self.root / mode
        with socket.socket() as reserved:
            reserved.bind(("127.0.0.1", 0))
            port = reserved.getsockname()[1]
        configure(runtime, mode, port, self.certs)
        output_path = runtime / "console.log"
        output = output_path.open("wb")
        self.addCleanup(output.close)
        process = subprocess.Popen([self.binary, "-c", "mosquitto.conf"], cwd=runtime,
                                   stdout=output, stderr=subprocess.STDOUT)
        self.addCleanup(stop, process)
        try:
            wait_for_broker(process, runtime / "broker.log")
        except (RuntimeError, TimeoutError) as exc:
            self.fail(f"{exc}\n{output_path.read_text(encoding='utf-8', errors='replace')}")
        return Connection(mode, "localhost", port, self.certs), runtime

    def dashboard(self, connection, runtime):
        log = runtime / "broker.log"
        app = Platform(connection, "simulator", History(runtime / "history.sqlite3"))
        app.start()
        self.addCleanup(app.stop)
        try:
            until(lambda: app.snapshot()["subscribed"])
        except AssertionError as exc:
            self.fail(f"{exc}\n{app.snapshot()}\n{log.read_text(encoding='utf-8', errors='replace')[-3000:]}")
        server = DashboardServer(("127.0.0.1", 0), app, log, TEST_PASSWORD)
        server_thread = threading.Thread(target=server.serve_forever, daemon=True)
        server_thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return app, server, log

    def request(self, server, path, method="GET", payload=None, authorized=True, control=False):
        headers = {}
        if authorized:
            encoded = base64.b64encode(f"operator:{TEST_PASSWORD}".encode("ascii")).decode("ascii")
            headers["Authorization"] = f"Basic {encoded}"
        if payload is not None:
            headers["Content-Type"] = "application/json"
        if control:
            headers["X-MQTT-Control"] = "1"
            headers["Origin"] = f"http://127.0.0.1:{server.server_port}"
        client = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=3)
        try:
            client.request(method, path, json.dumps(payload) if payload is not None else None, headers)
            response = client.getresponse()
            return response.status, response.read()
        finally:
            client.close()

    def exercise_platform(self, connection, runtime, server, app, log):
        self.assertEqual(self.request(server, "/", authorized=False)[0], 401)
        html = self.request(server, "/")[1].decode("utf-8")
        self.assertIn("Chaîne MQTT", html)
        self.assertEqual(self.request(server, "/.local/operator-password")[0], 404)
        self.assertEqual(self.request(server, "/api/relay", "POST", {"state": "ON"})[0], 403)
        self.assertEqual(self.request(server, "/api/relay", "POST", {"state": "ON"}, control=True)[0], 409)
        simulator = SimulatedESP32(connection, interval=0.2)
        thread = threading.Thread(target=simulator.run, daemon=True)
        thread.start()
        self.addCleanup(thread.join, 5)
        self.addCleanup(simulator.stopping.set)
        rows = until(lambda: app.history.recent())
        self.assertEqual(rows[0]["temperature"], 23.2)
        self.assertEqual(self.request(server, "/api/relay", "POST", {"state": "ON"}, control=True)[0], 202)
        until(lambda: (app.snapshot()["request"] or {}).get("status") == "observed")
        self.assertEqual(self.request(server, "/api/relay", "POST", {"state": "OFF"}, control=True)[0], 202)
        until(lambda: (app.snapshot()["request"] or {}).get("status") == "observed")
        state = json.loads(self.request(server, "/api/state")[1])
        self.assertEqual(state["mode"], connection.mode)
        self.assertEqual(state["reported"]["state"], "OFF")
        self.assertTrue(History(runtime / "history.sqlite3").recent())
        accepted = until(lambda: recent_events(log, "accepted")["events"])
        self.assertTrue(any("dashboard-01" in event["description"] for event in accepted))
        simulator.stopping.set()
        thread.join(timeout=5)
        self.assertFalse(thread.is_alive())
        disconnected = until(lambda: recent_events(log, "disconnect")["events"])
        print(f" [{connection.mode}] {accepted[0]['description']}; {disconnected[0]['description']}",
              flush=True)

    def test_baseline_legitimate_flow(self):
        connection, runtime = self.broker("vulnerable")
        app, server, log = self.dashboard(connection, runtime)
        self.exercise_platform(connection, runtime, server, app, log)

    def tls_context(self, client_certs=None):
        context = ssl.create_default_context(cafile=str(self.certs / "ca.crt"))
        context.minimum_version = context.maximum_version = ssl.TLSVersion.TLSv1_2
        if client_certs:
            context.load_cert_chain(client_certs / "dashboard-client.crt",
                                    client_certs / "dashboard-client.key")
        return context

    def test_hardened_identity_acl_and_legitimate_flow(self):
        connection, runtime = self.broker("hardened")
        app, server, log = self.dashboard(connection, runtime)
        address = ("127.0.0.1", connection.port)
        with socket.create_connection(address, timeout=3) as raw:
            with self.tls_context(self.certs).wrap_socket(raw, server_hostname="localhost") as secured:
                self.assertEqual(secured.version(), "TLSv1.2")
                self.assertIsNotNone(secured.cipher())
        for client_certs in (None, self.foreign):
            with socket.create_connection(address, timeout=3) as raw, self.assertRaises(ssl.SSLError):
                self.tls_context(client_certs).wrap_socket(raw, server_hostname="localhost")
        with socket.create_connection(address, timeout=3) as raw:
            with self.assertRaises(ssl.SSLCertVerificationError):
                self.tls_context(self.certs).wrap_socket(raw, server_hostname="invalid.projet4.local")

        # The dashboard role must never be able to add a fabricated measurement to its own history.
        fixture = connection.client("dashboard-acl-regression", "dashboard-client", mqtt.MQTTv5)
        ready = threading.Event()
        subscribed = threading.Event()
        acknowledgments = queue.Queue()
        delivered = queue.Queue()
        fixture.on_connect = lambda c, u, f, reason, p: ready.set() if not reason.is_failure else None
        fixture.on_publish = lambda c, u, mid, reason, p: acknowledgments.put(reason)
        fixture.on_subscribe = lambda c, u, mid, reasons, p: subscribed.set()
        fixture.on_message = lambda c, u, message: delivered.put(message.topic)
        connection.start(fixture)
        try:
            self.assertTrue(ready.wait(6))
            fixture.subscribe(f"{COMMAND.rsplit('/', 1)[0]}/#")
            self.assertTrue(subscribed.wait(5))
            posted = fixture.publish(SENSOR, '{"temp":42,"hum":21}', qos=1)
            self.assertEqual(posted.rc, mqtt.MQTT_ERR_SUCCESS)
            self.assertEqual(str(acknowledgments.get(timeout=5)), "Not authorized")
            refused = until(lambda: [
                row["description"] for row in recent_events(log, "rejected")["events"]
                if "Denied PUBLISH from dashboard-acl-regression" in row["description"]
            ])
            self.exercise_platform(connection, runtime, server, app, log)
            topics = [delivered.get(timeout=5), delivered.get(timeout=5)]
            while not delivered.empty():
                topics.append(delivered.get_nowait())
            self.assertIn(RELAY, topics)
            self.assertNotIn(COMMAND, topics)
        finally:
            fixture.disconnect()
            fixture.loop_stop()
        self.assertNotIn(42, [row["temperature"] for row in app.history.recent()])
        denied = json.loads(self.request(server, "/api/log?category=rejected")[1])["events"]
        certificate_errors = [
            event["description"] for event in denied if "certificate" in event["description"].lower()
        ]
        self.assertTrue(certificate_errors)
        for description in certificate_errors:
            print(f" [hardened] {description}", flush=True)
        for description in refused:
            print(f" [hardened] {description}", flush=True)
