"""Run the project with native Mosquitto, dashboard and simulator on loopback."""

import argparse
import os
import socket
import subprocess
import sys
import time
from contextlib import contextmanager

from .native_broker import configure, executable
from .prepare_lab import LOCAL, ROOT, generate_pki, operator_password


def wait_for_broker(broker, broker_log, offset=0):
    limit = time.monotonic() + 8
    while time.monotonic() < limit:
        if broker.poll() is not None:
            raise RuntimeError(f"Mosquitto s’est arrêté (code {broker.returncode})")
        if broker_log.exists():
            with broker_log.open("rb") as output:
                output.seek(offset)
                for line in output:
                    if b"mosquitto version " in line and line.rstrip().endswith(b" running"):
                        return
        time.sleep(0.1)
    raise TimeoutError("Mosquitto n’écoute pas sur le port attendu")


def stop(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=4)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


@contextmanager
def run_lab(mode):
    binary = executable()
    port = 8883 if mode == "hardened" else 1883
    certs = LOCAL / "dev-pki"
    if mode == "hardened" and not certs.exists():
        generate_pki(certs)
    password_path = LOCAL / "operator-password"
    operator_password(password_path)
    runtime = LOCAL / "native" / mode
    configure(runtime, mode, port, certs)
    env = os.environ | {
        "MQTT_MODE": mode, "MQTT_HOST": "localhost", "MQTT_PORT": str(port),
        "MQTT_CERT_DIR": str(certs), "DEVICE_SOURCE": "simulator", "HTTP_BIND": "127.0.0.1",
        "HTTP_PORT": "8000", "DATA_DIR": str(LOCAL / "data"),
        "WEB_PASSWORD_FILE": str(password_path), "BROKER_LOG": str(runtime / "broker.log"),
    }
    for listening_port in (1883, 8883, 8000):
        with socket.socket() as reserved:
            if os.name != "nt":
                reserved.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            reserved.bind(("127.0.0.1", listening_port))
    processes = []
    console_log = runtime / "console.log"
    broker_log = runtime / "broker.log"
    offset = broker_log.stat().st_size if broker_log.exists() else 0
    with console_log.open("wb") as output:
        try:
            broker = subprocess.Popen([binary, "-c", "mosquitto.conf"], cwd=runtime,
                                      stdout=output, stderr=subprocess.STDOUT)
            processes.append(broker)
            wait_for_broker(broker, broker_log, offset)
            for module in ("dashboard.server", "dashboard.simulator"):
                processes.append(subprocess.Popen([sys.executable, "-m", module], cwd=ROOT, env=env))
            yield processes
        finally:
            for process in reversed(processes):
                stop(process)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("vulnerable", "hardened"))
    args = parser.parse_args()
    try:
        with run_lab(args.mode) as processes:
            print("Ouvrir http://127.0.0.1:8000/ avec operator et .local/operator-password.", flush=True)
            while all(process.poll() is None for process in processes):
                time.sleep(0.25)
            raise RuntimeError(f"Un service s’est arrêté. Consulter .local/native/{args.mode}/console.log")
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
