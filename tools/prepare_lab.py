"""Prepare a local operator credential and optionally a separate development PKI."""

import argparse
import os
import secrets
import shutil
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / ".local"
RUNTIME_CERTS = (
    "ca.crt", "server.crt", "server.key", "esp32-client.crt", "esp32-client.key",
    "dashboard-client.crt", "dashboard-client.key",
)
PRIVATE_DIR_MODE = 0o777 if os.name == "nt" else 0o700


@contextmanager
def temporary_directory(parent, prefix):
    # Python 3.13 applies new Windows ACLs for mode 0700. Use the parent ACL
    # on Windows so restricted users keep the access granted to that directory.
    if os.name == "nt":
        parent = parent.resolve()
        stage = parent / f"{prefix}{secrets.token_hex(8)}"
        stage.mkdir(mode=PRIVATE_DIR_MODE)
        try:
            yield stage
        finally:
            if stage.resolve().parent == parent:
                shutil.rmtree(stage)
    else:
        with tempfile.TemporaryDirectory(prefix=prefix, dir=parent) as temporary:
            yield Path(temporary)


def run_generator(stage):
    scripts = ROOT / "pki"
    env = os.environ.copy()
    if os.name == "nt":
        git = shutil.which("git")
        if not git:
            raise RuntimeError("Installer Git for Windows pour la génération PKI locale")
        git_dir = Path(git).resolve().parent.parent
        env["PATH"] = f"{git_dir / 'mingw64' / 'bin'}{os.pathsep}{env.get('PATH', '')}"
        env["MSYS2_ARG_CONV_EXCL"] = "*"
        command = [str(git_dir / "bin" / "bash.exe"), "-s"]
    else:
        command = ["bash", "-s"]
    script = (scripts / "generate_certs.sh").read_bytes().replace(b"\r\n", b"\n")
    return subprocess.run(command, input=script, cwd=stage, env=env,
                          capture_output=True, timeout=60)


def generate_pki(destination):
    destination = destination.resolve()
    if destination.exists():
        raise FileExistsError(f"PKI existante préservée : {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True, mode=PRIVATE_DIR_MODE)
    with temporary_directory(destination.parent, "pki-") as stage:
        result = run_generator(stage)
        if result.returncode:
            detail = result.stderr.decode(errors="replace").strip()
            if not detail:
                detail = "\n".join(result.stdout.decode(errors="replace").splitlines()[-5:])
            raise RuntimeError(f"Génération PKI interrompue (code {result.returncode})\n{detail[:1500]}")
        publish = stage / "runtime"
        publish.mkdir(mode=PRIVATE_DIR_MODE)
        for name in RUNTIME_CERTS:
            target = publish / name
            source = stage / "certs" / name
            target.write_bytes(source.read_bytes())
            target.chmod(0o600 if target.suffix == ".key" else 0o644)
        publish.rename(destination)


def operator_password(path):
    path.parent.mkdir(parents=True, exist_ok=True, mode=PRIVATE_DIR_MODE)
    try:
        descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        return
    with os.fdopen(descriptor, "w", encoding="ascii") as stream:
        stream.write(secrets.token_urlsafe(24) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pki", action="store_true", help="générer une PKI locale jetable")
    args = parser.parse_args()
    operator_password(LOCAL / "operator-password")
    print("Compte operator prêt. Mot de passe dans .local/operator-password")
    if args.pki:
        destination = LOCAL / "dev-pki"
        if not destination.exists():
            generate_pki(destination)
            print("PKI de développement créée dans .local/dev-pki")
        elif all((destination / name).is_file() for name in RUNTIME_CERTS):
            print("PKI de développement existante réutilisée")
        else:
            raise RuntimeError("PKI de développement incomplète dans .local/dev-pki")


if __name__ == "__main__":
    main()
