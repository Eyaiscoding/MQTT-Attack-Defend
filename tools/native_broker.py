"""Prepare the same Mosquitto configuration for a native loopback instance."""

import os
import shutil
from pathlib import Path

from .prepare_lab import PRIVATE_DIR_MODE

ROOT = Path(__file__).resolve().parents[1]


def executable():
    configured = os.getenv("MOSQUITTO_EXE")
    if configured:
        target = Path(configured).resolve()
        if target.is_file():
            return str(target)
        raise RuntimeError("MOSQUITTO_EXE ne désigne pas un fichier")
    binary = shutil.which("mosquitto")
    if not binary:
        raise RuntimeError("Mosquitto absent du PATH. Définir MOSQUITTO_EXE.")
    return binary


def configure(directory, mode, port, cert_dir):
    directory.mkdir(parents=True, exist_ok=True, mode=PRIVATE_DIR_MODE)
    if mode not in {"vulnerable", "hardened"}:
        raise ValueError("Mode Mosquitto inconnu")
    source = ROOT / f"broker-{mode}"
    config = (source / "mosquitto.conf").read_text(encoding="utf-8")
    config = config.replace("listener 8883" if mode == "hardened" else "listener 1883",
                            f"listener {port} 127.0.0.1")
    config = config.replace(f"/mosquitto/log/{mode}.log", "broker.log")
    if mode == "hardened":
        config = config.replace("/mosquitto/config/tls/", "tls/")
        config = config.replace("/mosquitto/config/acl.conf", "acl.conf")
        (directory / "tls").mkdir(exist_ok=True, mode=PRIVATE_DIR_MODE)
        for name in ("ca.crt", "server.crt", "server.key"):
            target = directory / "tls" / name
            if target.exists():
                target.chmod(0o600)
            shutil.copyfile(cert_dir / name, target)
            target.chmod(0o600 if name.endswith(".key") else 0o644)
        shutil.copyfile(source / "acl.conf", directory / "acl.conf")
    (directory / "mosquitto.conf").write_text(config, encoding="utf-8")
