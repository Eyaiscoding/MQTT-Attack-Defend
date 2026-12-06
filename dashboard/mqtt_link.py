"""Shared firmware topics and verified MQTT transport."""

import json
import math
import os
import ssl
from dataclasses import dataclass
from pathlib import Path

import paho.mqtt.client as mqtt

ROOT = "iot/projet4"
SENSOR = f"{ROOT}/capteurs/temperature"
STATUS = f"{ROOT}/status"
COMMAND = f"{ROOT}/actionneurs/relais"
RELAY = f"{COMMAND}/state"
COMMANDS = ("ON", "OFF")


@dataclass(frozen=True)
class Connection:
    mode: str
    host: str
    port: int
    cert_dir: Path

    @classmethod
    def from_env(cls):
        mode = os.getenv("MQTT_MODE", "hardened")
        if mode not in {"vulnerable", "hardened"}:
            raise ValueError("MQTT_MODE doit valoir vulnerable ou hardened")
        host = os.getenv("MQTT_HOST", "localhost").strip()
        default_port = "8883" if mode == "hardened" else "1883"
        port = int(os.getenv("MQTT_PORT", default_port))
        if not host or not 1 <= port <= 65535:
            raise ValueError("Adresse ou port MQTT invalide")
        return cls(mode, host, port, Path(os.getenv("MQTT_CERT_DIR", ".local/dev-pki")))

    def client(self, client_id, certificate, protocol=mqtt.MQTTv311):
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id, protocol=protocol)
        client.reconnect_delay_set(min_delay=1, max_delay=10)
        if self.mode == "hardened":
            context = ssl.create_default_context(cafile=str(self.cert_dir / "ca.crt"))
            context.minimum_version = ssl.TLSVersion.TLSv1_2
            context.verify_flags |= ssl.VERIFY_X509_STRICT
            context.load_cert_chain(
                self.cert_dir / f"{certificate}.crt",
                self.cert_dir / f"{certificate}.key",
                password=lambda: "",
            )
            client.tls_set_context(context)
        return client

    def start(self, client):
        client.connect_async(self.host, self.port, keepalive=15)
        client.loop_start()


def json_object(payload):
    if len(payload) > 4096:
        raise ValueError("Payload trop volumineux")
    value = json.loads(payload.decode("utf-8"))
    if not isinstance(value, dict):
        raise ValueError("Objet JSON attendu")
    return value


def measurement(payload):
    data = json_object(payload)
    temp, hum = data.get("temp"), data.get("hum")
    if any(
        type(value) not in (float, int) or abs(value) > 1000 or not math.isfinite(value)
        for value in (temp, hum)
    ):
        raise ValueError("Mesure non numérique ou non finie")
    if not (-40 <= temp <= 85 and 0 <= hum <= 100):
        raise ValueError("Mesure hors plage")
    return float(temp), float(hum)
