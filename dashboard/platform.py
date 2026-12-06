"""MQTT subscriptions, device freshness and relay request state."""

import logging
import sqlite3
import threading
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt

from .mqtt_link import COMMAND, COMMANDS, RELAY, SENSOR, STATUS, json_object, measurement

LOGGER = logging.getLogger(__name__)
DEVICE_TIMEOUT = 16
REPLY_TIMEOUT = 7


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class Platform:
    def __init__(self, connection, source, history, client_id="dashboard-01"):
        self.connection = connection
        self.source = source
        self.history = history
        self.lock = threading.Lock()
        self.connected = False
        self.subscribed = False
        self.link_detail = "En attente du broker"
        self.last_seen = None
        self.last_live = None
        self.announcement = None
        self.reported = None
        self.request = None
        self.client = connection.client(client_id, "dashboard-client")
        self.client.on_connect = self.on_connect
        self.client.on_connect_fail = self.on_connect_fail
        self.client.on_disconnect = self.on_disconnect
        self.client.on_subscribe = self.on_subscribe
        self.client.on_message = self.on_message

    def start(self):
        self.connection.start(self.client)

    def stop(self):
        self.client.disconnect()
        self.client.loop_stop()

    def on_connect(self, client, userdata, flags, reason, properties):
        with self.lock:
            self.connected = not reason.is_failure
            self.subscribed = False
            self.last_live = None
            self.link_detail = str(reason) if reason.is_failure else "Abonnements en cours"
            if self.connected:
                result, _ = client.subscribe([(SENSOR, 0), (STATUS, 0), (RELAY, 0)])
                if result != mqtt.MQTT_ERR_SUCCESS:
                    self.link_detail = "Échec de l’abonnement MQTT"

    def on_connect_fail(self, client, userdata):
        with self.lock:
            self.link_detail = "Connexion TCP/TLS en attente"

    def on_disconnect(self, client, userdata, flags, reason, properties):
        with self.lock:
            self.connected = self.subscribed = False
            self.last_live = None
            self.link_detail = f"Déconnecté ({reason})"
            if self.request and self.request["status"] == "pending":
                self.request["status"] = "interrupted"

    def on_subscribe(self, client, userdata, mid, reasons, properties):
        with self.lock:
            self.subscribed = len(reasons) == 3 and all(not reason.is_failure for reason in reasons)
            self.link_detail = "Abonnements actifs" if self.subscribed else "Abonnement refusé"

    def on_message(self, client, userdata, message):
        received_time = time.monotonic()
        received_at = utc_now()
        try:
            if message.topic == SENSOR and not message.retain:
                temperature, humidity = measurement(message.payload)
                self.history.add(received_at, temperature, humidity)
                with self.lock:
                    self.last_seen = received_at
                    self.last_live = received_time
            elif message.topic == RELAY:
                state = json_object(message.payload).get("relay")
                if state not in COMMANDS:
                    raise ValueError("État du relais inconnu")
                with self.lock:
                    self.reported = {
                        "state": state, "received_at": received_at, "retained": message.retain,
                    }
                    self.expire_request()
                    if (
                        not message.retain and self.request
                        and self.request["status"] == "pending" and self.request["state"] == state
                        and received_time >= self.request["started"]
                    ):
                        self.request.update(status="observed", observed_at=received_at)
            elif message.topic == STATUS:
                data = json_object(message.payload)
                client_id = data.get("client_id")
                if data.get("state") == "online" and isinstance(client_id, str):
                    with self.lock:
                        self.announcement = {"client_id": client_id[:80], "retained": message.retain}
        except (ValueError, sqlite3.Error) as exc:
            LOGGER.warning("Message ignoré sur %s (%s)", message.topic, type(exc).__name__)

    def is_live(self):
        return self.last_live is not None and time.monotonic() - self.last_live < DEVICE_TIMEOUT

    def expire_request(self):
        if (
            self.request and self.request["status"] == "pending"
            and time.monotonic() >= self.request["deadline"]
        ):
            self.request["status"] = "timeout"

    def command(self, state):
        if state not in COMMANDS:
            return 400, "Commande attendue : ON ou OFF"
        with self.lock:
            self.expire_request()
            if not (self.connected and self.subscribed and self.is_live()):
                return 409, "Commande indisponible sans télémétrie récente et broker connecté"
            if self.request and self.request["status"] == "pending":
                return 409, "Une commande est déjà en attente"
            # QoS 0 and non-retained: a stale control must not be replayed after reconnect.
            started = time.monotonic()
            sent = self.client.publish(COMMAND, state, qos=0, retain=False)
            if sent.rc != mqtt.MQTT_ERR_SUCCESS:
                return 503, "Publication MQTT indisponible"
            self.request = {
                "state": state, "status": "pending", "requested_at": utc_now(),
                "started": started, "deadline": started + REPLY_TIMEOUT,
            }
            return 202, "Commande confiée au client MQTT"

    def snapshot(self):
        with self.lock:
            self.expire_request()
            request = self.request and {
                key: value for key, value in self.request.items() if key not in ("started", "deadline")
            }
            return {
                "mode": self.connection.mode,
                "transport": "MQTT / mTLS" if self.connection.mode == "hardened" else "MQTT / TCP",
                "source": self.source,
                "connected": self.connected,
                "subscribed": self.subscribed,
                "link_detail": self.link_detail,
                "device_recent": self.is_live(),
                "last_seen": self.last_seen,
                "announcement": self.announcement,
                "reported": self.reported,
                "request": request,
            }
