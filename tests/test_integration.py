"""Defensive regression tests against disposable, loopback-only Mosquitto processes."""

import base64
import http.client
import json
import os
import queue
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from dataclasses import dataclass
from pathlib import Path

import paho.mqtt.client as mqtt

from dashboard.access_log import recent_events
from dashboard.mqtt_link import COMMAND, RELAY, ROOT, SENSOR, STATUS, Connection
from dashboard.platform import DEVICE_TIMEOUT, Platform
from dashboard.server import DashboardServer
from dashboard.simulator import SimulatedESP32
from dashboard.storage import History
from tools.native_broker import configure, executable
from tools.prepare_lab import generate_pki, temporary_directory
from tools.run_lab import stop, wait_for_broker

TEST_PASSWORD = "unit-test-operator-credential"
CONNECT_TIMEOUT = 6


@dataclass(frozen=True)
class RoleProbe:
    client: mqtt.Client
    acknowledgments: queue.Queue
    deliveries: queue.Queue


def until(predicate, timeout=7):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if result := predicate():
            return result
        time.sleep(0.05)
    raise AssertionError("Observation attendue absente après le délai")


def log_lines_since(path, offset):
    with path.open("rb") as stream:
        stream.seek(offset)
        return stream.read().decode("utf-8", errors="replace").splitlines()


def tls_refusal_for_peer(log, offset, peer, reason):
    matching_peer = False
    for line in log_lines_since(log, offset):
        if "New connection from " in line:
            matching_peer = f"New connection from {peer} " in line
        elif matching_peer and reason in line:
            return line
    return None


class TlsRefusalLogTests(unittest.TestCase):
    def test_requires_fresh_refusal_for_the_same_connection(self):
        reason = "certificate verify failed"
        peer = "127.0.0.1:51002"
        peer_line = f"1796588308: New connection from {peer} on port 8883.\n".encode()
        other_line = b"1796588308: New connection from 127.0.0.1:51003 on port 8883.\n"
        refusal = f"1796588308: OpenSSL Error[0]: {reason}".encode()
        with temporary_directory(Path(tempfile.gettempdir()), "mqtt-refusal-") as directory:
            log = directory / "broker.log"
            stale = peer_line + refusal + b"\n"
            log.write_bytes(stale + peer_line + other_line + refusal + b"\n")
            self.assertIsNone(tls_refusal_for_peer(log, len(stale), peer, reason))
            with log.open("ab") as stream:
                stream.write(peer_line + refusal + b"\n")
            self.assertEqual(tls_refusal_for_peer(log, len(stale), peer, reason), refusal.decode())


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
        runtime = self.root / self._testMethodName / mode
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
        return Connection(mode, "localhost", port, self.certs), runtime, process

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

    def request(self, server, path, method="GET", payload=None, authorized=True, control=False, origin=None):
        headers = {}
        if authorized:
            encoded = base64.b64encode(f"operator:{TEST_PASSWORD}".encode("ascii")).decode("ascii")
            headers["Authorization"] = f"Basic {encoded}"
        if payload is not None:
            headers["Content-Type"] = "application/json"
        if control:
            headers["X-MQTT-Control"] = "1"
            headers["Origin"] = origin if origin is not None else f"http://127.0.0.1:{server.server_port}"
        client = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=3)
        try:
            client.request(method, path, json.dumps(payload) if payload is not None else None, headers)
            response = client.getresponse()
            return response.status, response.read()
        finally:
            client.close()

    def relay_request(self, server, state, origin=None):
        status, _ = self.request(server, "/api/relay", "POST", {"state": state}, control=True, origin=origin)
        return status

    def state(self, server):
        status, response = self.request(server, "/api/state")
        self.assertEqual(status, 200)
        return json.loads(response)

    def start_simulator(self, connection, receipts=None):
        simulator = SimulatedESP32(connection, interval=0.2)
        if receipts is not None:
            def record_delivery(client, userdata, message):
                simulator.on_message(client, userdata, message)
                receipts.put(message.payload)
            simulator.client.on_message = record_delivery
        thread = threading.Thread(target=simulator.run, daemon=True)
        thread.start()
        self.addCleanup(self.stop_simulator, simulator, thread)
        return simulator, thread

    def stop_simulator(self, simulator, thread):
        simulator.stopping.set()
        thread.join(timeout=5)
        self.assertFalse(thread.is_alive())

    def assert_relay_observed(self, server, expected):
        def observed():
            state = self.state(server)
            request, reported = state["request"] or {}, state["reported"] or {}
            return (request.get("status") == "observed" and request.get("state") == expected
                    and reported.get("state") == expected)

        until(observed)

    def exercise_platform(self, connection, runtime, server, app, log):
        self.assertEqual(self.request(server, "/", authorized=False)[0], 401)
        html = self.request(server, "/")[1].decode("utf-8")
        self.assertIn("Chaîne MQTT", html)
        self.assertEqual(self.request(server, "/.local/operator-password")[0], 404)
        self.assertEqual(self.request(server, "/api/relay", "POST", {"state": "ON"})[0], 403)
        self.assertEqual(self.relay_request(server, "ON"), 409)
        simulator, thread = self.start_simulator(connection)
        rows = until(lambda: app.history.recent())
        self.assertEqual(rows[0]["temperature"], 23.2)
        self.assertEqual(rows[0]["humidity"], 49.5)
        self.assertEqual(self.relay_request(server, "ON", origin="http://localhost:19000"), 403)
        self.assertIsNone(self.state(server)["request"])
        for state in ("ON", "OFF"):
            self.assertEqual(self.relay_request(server, state), 202)
            self.assert_relay_observed(server, state)
        state = self.state(server)
        self.assertEqual(state["mode"], connection.mode)
        self.assertEqual(state["reported"]["state"], "OFF")
        self.assertTrue(History(runtime / "history.sqlite3").recent())
        accepted = until(lambda: recent_events(log, "accepted")["events"])
        self.assertTrue(any("dashboard-01" in event["description"] for event in accepted))
        self.stop_simulator(simulator, thread)
        disconnected = until(lambda: recent_events(log, "disconnect")["events"])
        print(f" [{connection.mode}] {accepted[0]['description']}; {disconnected[0]['description']}",
              flush=True)
        print(f" [{connection.mode}] Cross-origin control HTTP 403 before legitimate same-origin ON/OFF",
              flush=True)

    def test_baseline_legitimate_flow(self):
        connection, runtime, _ = self.broker("vulnerable")
        config = (runtime / "mosquitto.conf").read_text(encoding="utf-8").splitlines()
        directives = {line.split()[0] for line in map(str.strip, config) if line and not line.startswith("#")}
        self.assertIn("allow_anonymous true", config)
        self.assertTrue(directives.isdisjoint({"acl_file", "plugin", "auth_plugin", "include_dir"}))
        app, server, log = self.dashboard(connection, runtime)
        self.exercise_platform(connection, runtime, server, app, log)
        print(" [vulnerable] Anonymous application traffic verified; baseline topic policy checked in config",
              flush=True)

    def tls_context(self, client_certs=None):
        context = ssl.create_default_context(cafile=str(self.certs / "ca.crt"))
        context.minimum_version = context.maximum_version = ssl.TLSVersion.TLSv1_2
        if client_certs:
            context.load_cert_chain(client_certs / "dashboard-client.crt",
                                    client_certs / "dashboard-client.key")
        return context

    def assert_tls_rejected(self, address, log, certs, broker_reason, client_alerts):
        context = self.tls_context(certs)
        offset = log.stat().st_size
        with socket.create_connection(address, timeout=3) as raw:
            host, port = raw.getsockname()
            peer = f"{host}:{port}"
            try:
                with context.wrap_socket(raw, server_hostname="localhost"):
                    self.fail(f"Unexpected successful TLS handshake for {peer}")
            except ssl.SSLError as exc:
                self.assertIn(exc.reason, client_alerts, str(exc))
                error = f"SSLError({exc.reason})"
            except ConnectionResetError as exc:
                if sys.platform != "win32" or exc.winerror != 10054:
                    raise
                error = "ConnectionResetError(WinError 10054)"
        try:
            refusal = until(lambda: tls_refusal_for_peer(log, offset, peer, broker_reason))
        except AssertionError:
            self.fail(f"{error} from {peer} had no corresponding broker refusal ({broker_reason}). "
                      f"New broker log: {log_lines_since(log, offset)[-10:]}")
        print(f" [hardened TLS] {peer} {error} -> {refusal}", flush=True)

    def test_hardened_identity_and_legitimate_flow(self):
        connection, runtime, _ = self.broker("hardened")
        app, server, log = self.dashboard(connection, runtime)
        address = ("127.0.0.1", connection.port)
        with socket.create_connection(address, timeout=3) as raw:
            with self.tls_context(self.certs).wrap_socket(raw, server_hostname="localhost") as secured:
                self.assertEqual(secured.version(), "TLSv1.2")
                self.assertIsNotNone(secured.cipher())
        self.assert_tls_rejected(address, log, None, "peer did not return a certificate",
                                 {"SSLV3_ALERT_HANDSHAKE_FAILURE", "TLSV13_ALERT_CERTIFICATE_REQUIRED"})
        self.assert_tls_rejected(address, log, self.foreign, "certificate verify failed",
                                 {"TLSV1_ALERT_UNKNOWN_CA", "SSLV3_ALERT_BAD_CERTIFICATE",
                                  "SSLV3_ALERT_CERTIFICATE_UNKNOWN", "SSLV3_ALERT_HANDSHAKE_FAILURE"})
        with socket.create_connection(address, timeout=3) as raw:
            with self.assertRaises(ssl.SSLCertVerificationError):
                self.tls_context(self.certs).wrap_socket(raw, server_hostname="invalid.projet4.local")

        self.exercise_platform(connection, runtime, server, app, log)
        status, response = self.request(server, "/api/log?category=rejected")
        self.assertEqual(status, 200)
        events = json.loads(response)["events"]
        for reason in ("peer did not return a certificate", "certificate verify failed"):
            self.assertTrue(any(reason in event["description"] for event in events))

    def start_role_probe(self, connection, role, client_id):
        client = connection.client(client_id, role, mqtt.MQTTv5)
        connections = queue.Queue()
        subscriptions = queue.Queue()
        acknowledgments = queue.Queue()
        delivered = queue.Queue()
        client.on_connect = lambda c, u, f, reason, p: connections.put(reason)
        client.on_publish = lambda c, u, mid, reason, p: acknowledgments.put((mid, reason))
        client.on_subscribe = lambda c, u, mid, reasons, p: subscriptions.put((mid, reasons))
        client.on_message = lambda c, u, message: delivered.put((message.topic, message.payload))
        connection.start(client)
        self.addCleanup(client.loop_stop)
        self.addCleanup(client.disconnect)
        self.assertFalse(connections.get(timeout=CONNECT_TIMEOUT).is_failure)
        result, mid = client.subscribe(f"{ROOT}/#", qos=1)
        self.assertEqual(result, mqtt.MQTT_ERR_SUCCESS)
        subscribed_mid, reasons = subscriptions.get(timeout=5)
        self.assertEqual(subscribed_mid, mid)
        self.assertEqual(len(reasons), 1)
        self.assertFalse(reasons[0].is_failure)
        return RoleProbe(client, acknowledgments, delivered)

    def publish_with_ack(self, probe, topic, payload):
        posted = probe.client.publish(topic, payload, qos=1, retain=False)
        self.assertEqual(posted.rc, mqtt.MQTT_ERR_SUCCESS)
        mid, reason = probe.acknowledgments.get(timeout=5)
        self.assertEqual(mid, posted.mid)
        return reason

    def assert_publish_denied(self, probe, client_id, topic, payload, log):
        offset = log.stat().st_size
        self.assertEqual(str(self.publish_with_ack(probe, topic, payload)), "Not authorized")
        line = until(lambda: next(
            (entry for entry in log_lines_since(log, offset)
             if f"Denied PUBLISH from {client_id} " in entry and f"'{topic}'" in entry), None
        ))
        print(f" [hardened ACL] PUBACK Not authorized -> {line}", flush=True)

    def assert_deliveries(self, deliveries, expected):
        messages = [deliveries.get(timeout=5) for _ in expected]
        self.assertEqual(messages, expected)
        with self.assertRaises(queue.Empty):
            deliveries.get(timeout=0.3)

    def test_hardened_acl_permissions_and_delivery(self):
        connection, runtime, _ = self.broker("hardened")
        log = runtime / "broker.log"
        device_id, dashboard_id = "esp32-acl-regression", "dashboard-acl-regression"
        device = self.start_role_probe(connection, "esp32-client", device_id)
        dashboard = self.start_role_probe(connection, "dashboard-client", dashboard_id)

        measurements = b'{"temp":23.4,"hum":49.6,"uptime":3}'
        status = b'{"state":"online","client_id":"esp32-acl-regression"}'
        state = b'{"relay":"OFF","timestamp":3}'
        self.assert_publish_denied(dashboard, dashboard_id, SENSOR, b'{"temp":42,"hum":21}', log)
        self.assert_publish_denied(dashboard, dashboard_id, STATUS, b'{"state":"online","client_id":"other"}', log)
        self.assert_publish_denied(dashboard, dashboard_id, RELAY, b'{"relay":"ON","timestamp":4}', log)
        self.assert_publish_denied(device, device_id, COMMAND, b"ON", log)
        for probe, name in ((device, device_id), (dashboard, dashboard_id)):
            self.assert_publish_denied(probe, name, f"{ROOT}/acceptance/unassigned", b"fixture", log)

        allowed = [(SENSOR, measurements), (STATUS, status), (RELAY, state)]
        for topic, payload in allowed:
            self.assertFalse(self.publish_with_ack(device, topic, payload).is_failure)
        self.assertFalse(self.publish_with_ack(dashboard, COMMAND, b"OFF").is_failure)
        self.assert_deliveries(dashboard.deliveries, allowed)
        self.assert_deliveries(device.deliveries, [(COMMAND, b"OFF")])
        print(" [hardened ACL] Four exact topics × two certificate roles: all allowed and denied "
              "read/write outcomes checked; both roles denied on an unassigned topic", flush=True)

    def test_hardened_denied_operations_do_not_change_actuator_or_history(self):
        connection, runtime, _ = self.broker("hardened")
        app, server, log = self.dashboard(connection, runtime)
        receipts = queue.Queue()
        simulator, _ = self.start_simulator(connection, receipts)
        until(lambda: self.state(server)["device_recent"])
        self.assertEqual(self.relay_request(server, "OFF"), 202)
        self.assert_relay_observed(server, "OFF")
        self.assertEqual(receipts.get(timeout=5), b"OFF")

        device_id, dashboard_id = "esp32-relay-regression", "dashboard-history-regression"
        device = self.start_role_probe(connection, "esp32-client", device_id)
        dashboard = self.start_role_probe(connection, "dashboard-client", dashboard_id)
        self.assert_publish_denied(device, device_id, COMMAND, b"ON", log)
        self.assert_publish_denied(dashboard, dashboard_id, SENSOR, b'{"temp":42,"hum":21}', log)
        self.assert_publish_denied(dashboard, dashboard_id, RELAY, b'{"relay":"ON","timestamp":4}', log)
        self.assertEqual(simulator.relay, "OFF")
        self.assertEqual(self.state(server)["reported"]["state"], "OFF")

        self.assertEqual(self.relay_request(server, "OFF"), 202)
        self.assert_relay_observed(server, "OFF")
        self.assert_deliveries(receipts, [b"OFF"])
        self.assertEqual(simulator.relay, "OFF")
        last_seen = self.state(server)["last_seen"]
        until(lambda: self.state(server)["last_seen"] != last_seen)
        self.assertNotIn(42, [row["temperature"] for row in app.history.recent()])
        for state in ("ON", "OFF"):
            self.assertEqual(self.relay_request(server, state), 202)
            self.assert_relay_observed(server, state)
            self.assertEqual(receipts.get(timeout=5), state.encode("ascii"))
        print(" [hardened ACL] Denied ON never reached the simulator; reported and simulated state "
              "stayed OFF; denied sensor value absent; legitimate telemetry and ON/OFF recovered", flush=True)

    def test_dashboard_device_freshness_and_recovery(self):
        connection, runtime, _ = self.broker("hardened")
        _, server, log = self.dashboard(connection, runtime)
        simulator, thread = self.start_simulator(connection)
        until(lambda: self.state(server)["device_recent"])
        self.stop_simulator(simulator, thread)
        until(lambda: any("esp32-simulated" in event["description"]
                          for event in recent_events(log, "disconnect")["events"]))
        self.assertTrue(self.state(server)["device_recent"])
        until(lambda: not self.state(server)["device_recent"], timeout=DEVICE_TIMEOUT + 3)
        stale = self.state(server)
        self.assertTrue(stale["connected"])
        self.assertTrue(stale["subscribed"])
        self.assertIsNotNone(stale["last_seen"])
        self.assertEqual(self.relay_request(server, "ON"), 409)

        self.start_simulator(connection)
        until(lambda: self.state(server)["device_recent"])
        self.assertNotEqual(self.state(server)["last_seen"], stale["last_seen"])
        for state in ("ON", "OFF"):
            self.assertEqual(self.relay_request(server, state), 202)
            self.assert_relay_observed(server, state)
        print(f" [dashboard] {DEVICE_TIMEOUT}s freshness expired with broker connected; "
              "stale control HTTP 409; reconnect restored telemetry and ON/OFF", flush=True)

    def test_dashboard_pending_command_interrupted_by_broker_disconnect(self):
        connection, runtime, broker = self.broker("hardened")
        _, server, _ = self.dashboard(connection, runtime)
        simulator, _ = self.start_simulator(connection)
        until(lambda: self.state(server)["device_recent"])

        unsubscribed = queue.Queue()
        simulator.client.on_unsubscribe = lambda c, u, mid, reasons, p: unsubscribed.put(mid)
        result, mid = simulator.client.unsubscribe(COMMAND)
        self.assertEqual(result, mqtt.MQTT_ERR_SUCCESS)
        self.assertEqual(unsubscribed.get(timeout=5), mid)
        self.assertEqual(self.relay_request(server, "ON"), 202)
        self.assertEqual(self.state(server)["request"]["status"], "pending")
        self.assertEqual(self.relay_request(server, "OFF"), 409)

        stop(broker)
        until(lambda: not self.state(server)["connected"])
        interrupted = self.state(server)
        self.assertFalse(interrupted["device_recent"])
        self.assertEqual(interrupted["request"]["status"], "interrupted")
        self.assertIsNone(interrupted["reported"])
        self.assertEqual(simulator.relay, "OFF")
        print(" [dashboard] Broker shutdown interrupted a pending request and cleared device freshness",
              flush=True)
