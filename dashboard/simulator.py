"""Deterministic synthetic sensor and relay, using the existing ESP32 contract."""

import json
import logging
import os
import signal
import threading
import time

from .mqtt_link import COMMAND, RELAY, SENSOR, STATUS, Connection

CLIENT_ID = "esp32-simulated"


class SimulatedESP32:
    def __init__(self, connection, interval=5):
        self.connection = connection
        self.interval = interval
        self.relay = "OFF"
        self.started = time.monotonic()
        self.ready = threading.Event()
        self.stopping = threading.Event()
        self.client = connection.client(CLIENT_ID, "esp32-client")
        self.client.on_connect = self.on_connect
        self.client.on_disconnect = self.on_disconnect
        self.client.on_subscribe = self.on_subscribe
        self.client.on_message = self.on_message

    def uptime(self):
        return int(time.monotonic() - self.started)

    def on_connect(self, client, userdata, flags, reason, properties):
        if not reason.is_failure:
            client.subscribe(COMMAND, qos=1)

    def on_disconnect(self, client, userdata, flags, reason, properties):
        self.ready.clear()

    def on_subscribe(self, client, userdata, mid, reasons, properties):
        if len(reasons) == 1 and not reasons[0].is_failure:
            status = {"state": "online", "client_id": CLIENT_ID, "uptime": self.uptime()}
            if self.connection.mode == "hardened":
                status["tls"] = True
            client.publish(STATUS, json.dumps(status), retain=True)
            self.ready.set()

    def on_message(self, client, userdata, message):
        if message.topic != COMMAND or message.retain:
            return
        command = message.payload.strip().upper()
        if command in (b"ON", b"OFF", b"1", b"0"):
            self.relay = "ON" if command in (b"ON", b"1") else "OFF"
            client.publish(RELAY, json.dumps({"relay": self.relay, "timestamp": self.uptime()}),
                           retain=True)
            logging.info("Retour simulé du relais : %s", self.relay)

    def run(self):
        self.connection.start(self.client)
        count = 0
        try:
            while not self.stopping.is_set():
                if not self.ready.wait(timeout=0.2):
                    continue
                data = {"temp": 23.2 + (count % 7) / 10, "hum": 49.5 + (count % 5) / 10,
                        "uptime": self.uptime()}
                self.client.publish(SENSOR, json.dumps(data))
                count += 1
                self.stopping.wait(self.interval)
        finally:
            self.client.disconnect()
            self.client.loop_stop()


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    interval = float(os.getenv("SIM_INTERVAL", "5"))
    if not 0.2 <= interval <= 60:
        raise ValueError("SIM_INTERVAL doit être compris entre 0,2 et 60 secondes")
    simulator = SimulatedESP32(Connection.from_env(), interval)
    logging.info("ESP32 simulé actif : mesures et état synthétiques")
    signal.signal(signal.SIGTERM, lambda signum, frame: simulator.stopping.set())
    signal.signal(signal.SIGINT, lambda signum, frame: simulator.stopping.set())
    simulator.run()


if __name__ == "__main__":
    main()
