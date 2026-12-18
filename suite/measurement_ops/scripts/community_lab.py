"""Private, opt-in community QA. Default run is offline."""

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

from mkt_measurement_ops import demo
from mkt_measurement_ops.ga4_admin import GA4AdminReadOnly
from mkt_measurement_ops.gtm import GoogleTagManagerReadOnly

NAME = "MCP Community QA"
FIELDS = dict.fromkeys(("account", "container", "property", "stream", "public_id", "measurement_id"), "")


def private(path):
    if path.is_symlink() or path.stat().st_uid != os.getuid() or path.stat().st_mode & 0o077:
        raise PermissionError("Use private files and folders")
    return path


def setup(root):
    root.mkdir(mode=0o700, exist_ok=True)
    target = private(root) / "target.json"
    if not target.exists():
        with open(target, "x", opener=lambda p, f: os.open(p, f, 0o600)) as out:
            json.dump(FIELDS, out, indent=2)
    return private(target)


def validate(data):
    if not isinstance(data, dict) or data.keys() != FIELDS.keys():
        raise ValueError
    for key, value in data.items():
        prefix = {"public_id": "GTM-", "measurement_id": "G-"}.get(key)
        pattern = prefix + "[A-Z0-9]+" if prefix else "[1-9][0-9]*"
        if not isinstance(value, str) or not re.fullmatch(pattern, value):
            raise ValueError


def verify(data):
    validate(data)
    path = f"accounts/{data['account']}/containers/{data['container']}"
    containers = GoogleTagManagerReadOnly.from_env()._service.accounts().containers()
    container = containers.get(path=path).execute()
    if (container.get("path"), container.get("publicId"), container.get("name")) != (path, data["public_id"], NAME):
        raise ValueError("GTM mismatch")
    props = GA4AdminReadOnly.from_env()._service.properties()
    name = "properties/" + data["property"]
    prop = props.get(name=name).execute()
    if prop.get("name") != name or prop.get("displayName") != NAME:
        raise ValueError("GA4 mismatch")
    stream = name + "/dataStreams/" + data["stream"]
    result = props.dataStreams().get(name=stream).execute()
    if result.get("name") != stream or result.get("webStreamData", {}).get("measurementId") != data["measurement_id"]:
        raise ValueError("Stream mismatch")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check-google", action="store_true")
    mode.add_argument("--authorize", choices=("gtm", "ga4"))
    mode.add_argument("--notify", action="store_true")
    args = parser.parse_args()
    root = Path.home() / ".google-mcp-community-qa"
    target = setup(root)
    env = {
        k: v for k, v in os.environ.items() if not k.startswith(("GOOGLE_", "GTM_", "GA4_", "MEASUREMENT_", "PYTHON"))
    }
    env["HOME"] = str(root)
    if args.authorize:
        client = private(root / "desktop.json")
        # mkdir(parents=True) applies the explicit mode only to the leaf.
        parent = root / ".mkt-measurement-ops"
        for folder in (parent, parent / "oauth"):
            folder.mkdir(mode=0o700, exist_ok=True)
            private(folder)
        helper = Path(__file__).with_name("authorize_readonly.py")
        return subprocess.run(
            [sys.executable, str(helper), "--provider", args.authorize, "--client-secrets", str(client)],
            env=env,
            check=False,
        ).returncode
    if args.check_google:
        data = json.loads(target.read_text())
        validate(data)
        oauth = private(private(root / ".mkt-measurement-ops") / "oauth")
        for provider in ("gtm", "ga4"):
            private(oauth / f"{provider}-readonly.json")
        with patch.dict(os.environ, env, clear=True):
            verify(data)
        print("QA OK. Identidad de contenedor, propiedad y flujo confirmada. Sin prueba de eventos.")
        return 0
    with patch.dict(os.environ, env, clear=True):
        result = demo.run()
    print("Demo offline OK. Versión restaurada", result["restored"])
    print("Configuración privada", target)
    if args.notify:
        sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
        from community_daily import notify

        if not notify(1):
            print("No se pudo solicitar la notificación de prueba.")
            return 2
        print("Aviso de prueba solicitado. Comprobá si aparece «Community MCP» en pantalla.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print("QA incompleto.", type(exc).__name__, "Revisá archivos privados, permisos e IDs.")
        sys.exit(2)
