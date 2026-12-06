"""Local HTTP interface. Expose through an authenticated SSH tunnel on a Pi."""

import base64
import hmac
import json
import logging
import os
import re
import signal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .access_log import EVENTS, recent_events
from .mqtt_link import Connection, json_object
from .platform import Platform
from .storage import History

WEB = Path(__file__).with_name("web")
STATIC = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/app.css": ("app.css", "text/css; charset=utf-8"),
}


class DashboardServer(ThreadingHTTPServer):
    def __init__(self, address, platform, broker_log, password):
        super().__init__(address, Handler)
        self.platform = platform
        self.broker_log = broker_log
        self.auth = b"Basic " + base64.b64encode(f"operator:{password}".encode("ascii"))
        self.allowed_hosts = {
            f"localhost:{self.server_port}", f"127.0.0.1:{self.server_port}",
        }

    def get_request(self):
        connection, address = super().get_request()
        connection.settimeout(3)
        return connection, address


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, content, content_type="application/json; charset=utf-8", headers=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; "
                         "style-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'")
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(content)

    def json_reply(self, status, value, headers=None):
        self.reply(status, json.dumps(value, ensure_ascii=False).encode("utf-8"), headers=headers)

    def authorized(self):
        if self.headers.get("Host") not in self.server.allowed_hosts:
            self.json_reply(403, {"message": "Accès réservé à l’adresse locale"})
            return False
        authorization = self.headers.get("Authorization", "").encode("latin-1")
        if not hmac.compare_digest(authorization, self.server.auth):
            self.json_reply(401, {"message": "Authentification opérateur requise"},
                            {"WWW-Authenticate": 'Basic realm="MQTT Projet 4"'})
            return False
        return True

    def do_GET(self):
        if not self.authorized():
            return
        try:
            url = urlsplit(self.path)
        except ValueError:
            self.json_reply(400, {"message": "URL invalide"})
            return
        app = self.server.platform
        if url.path in STATIC:
            name, content_type = STATIC[url.path]
            self.reply(200, (WEB / name).read_bytes(), content_type)
        elif url.path == "/api/state":
            self.json_reply(200, app.snapshot())
        elif url.path == "/api/history":
            self.json_reply(200, app.history.recent())
        elif url.path == "/api/log":
            category = parse_qs(url.query).get("category", ["all"])[0]
            if category not in ("all", *EVENTS):
                self.json_reply(400, {"message": "Catégorie inconnue"})
                return
            self.json_reply(200, recent_events(self.server.broker_log, category))
        else:
            self.json_reply(404, {"message": "Page inconnue"})

    def do_POST(self):
        if not self.authorized():
            return
        if self.path != "/api/relay":
            self.json_reply(404, {"message": "Page inconnue"})
            return
        origin = self.headers.get("Origin")
        if (
            self.headers.get("X-MQTT-Control") != "1"
            or (origin and origin != f"http://{self.headers['Host']}")
        ):
            self.json_reply(403, {"message": "Origine de la commande invalide"})
            return
        if self.headers.get_content_type() != "application/json":
            self.json_reply(415, {"message": "Corps JSON requis"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 1 <= length <= 256:
                raise ValueError
            command = json_object(self.rfile.read(length)).get("state")
        except (ValueError, TimeoutError):
            self.json_reply(400, {"message": "Corps de commande invalide"})
            return
        status, message = self.server.platform.command(command)
        self.json_reply(status, {"message": message})

    def log_message(self, format, *args):
        logging.debug("%s - %s", self.client_address[0], format % args)


def stop_server(signum, frame):
    raise KeyboardInterrupt


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    source = os.getenv("DEVICE_SOURCE", "simulator")
    if source not in {"simulator", "hardware"}:
        raise ValueError("DEVICE_SOURCE doit valoir simulator ou hardware")
    connection = Connection.from_env()
    data_dir = Path(os.getenv("DATA_DIR", ".local/data"))
    log_path = os.getenv("BROKER_LOG")
    password_file = Path(os.getenv("WEB_PASSWORD_FILE", ".local/operator-password"))
    password = password_file.read_text(encoding="ascii").strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{16,128}", password):
        raise ValueError("WEB_PASSWORD_FILE doit contenir un jeton opérateur valide")
    history = History(data_dir / f"{connection.mode}-{source}.sqlite3")
    app = Platform(connection, source, history)
    address = (os.getenv("HTTP_BIND", "127.0.0.1"), int(os.getenv("HTTP_PORT", "8000")))
    signal.signal(signal.SIGTERM, stop_server)
    with DashboardServer(address, app, Path(log_path) if log_path else None, password) as server:
        app.start()
        logging.info("Dashboard : http://127.0.0.1:%s/ (%s)", server.server_port, connection.mode)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            app.stop()


if __name__ == "__main__":
    main()
