"""Community desktop setup. Run from a trusted source checkout with Python 3.11+."""

import asyncio
import base64
import csv
import hashlib
import json
import os
import re
import secrets
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[1]
SCOPES = {"ads": "adwords", "gtm": "tagmanager.readonly", "ga4": "analytics.readonly"}
EDIT_SCOPES = {
    "gtm_edit": ["tagmanager.edit.containers"],
    "gtm_publish": ["tagmanager.publish"],
    "ga4_edit": ["analytics.edit"],
}
TOKEN = "https://oauth2.googleapis.com/token"
AUTH = "https://accounts.google.com/o/oauth2/auth"


class SetupError(Exception):
    """Fixed messages safe to show in the UI."""


def environment():
    exclude = (
        "GOOGLE_",
        "GA4_",
        "GTM_",
        "MEASUREMENT_",
        "PYTHON",
        "OAUTHLIB_",
        "OPENAI_",
        "CONTROL_PLANE_",
        "FASTMCP_",
    )
    return {
        k: v for k, v in os.environ.items() if not k.upper().startswith(exclude)
    } | {"FASTMCP_CHECK_FOR_UPDATES": "off"}


def write(path, data):
    with open(
        path, "x", encoding="utf-8", opener=lambda p, f: os.open(p, f, 0o600)
    ) as out:
        json.dump(data, out, indent=2)


def create_home():
    home = Path(tempfile.mkdtemp(prefix="google-mcp-", dir=Path.home()))
    if os.name == "nt":
        system = Path(os.environ["SystemRoot"]) / "System32"
        identity = subprocess.check_output(
            [system / "whoami.exe", "/user", "/fo", "csv", "/nh"]
        )
        sid = next(csv.reader([identity.decode("ascii", errors="replace")]))[-1]
        if not re.fullmatch(r"S-[0-9-]+", sid):
            raise SetupError("No se pudo identificar al usuario de Windows.")
        subprocess.run(
            [
                system / "icacls.exe",
                home,
                "/inheritance:r",
                "/grant:r",
                f"*{sid}:(OI)(CI)F",
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
    shutil.copyfile(HERE, home / "launch.py")
    return home


def python_for(home, kind):
    return home / kind / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def desktop(raw):
    try:
        doc = json.loads(raw)
        if isinstance(doc, dict):
            if doc.get("type") == "service_account":
                raise SetupError(
                    "Elegiste una cuenta de servicio. En Clientes creá una aplicación de escritorio y descargá su JSON."
                )
            if "web" in doc:
                raise SetupError(
                    "El cliente es de tipo web. Creá otro de tipo Aplicación de escritorio."
                )
            if "refresh_token" in doc or doc.get("type") == "authorized_user":
                raise SetupError(
                    "Ese archivo guarda una sesión. Seleccioná el JSON original de Clientes de Google Cloud."
                )
        obj = doc["installed"]
        cid, secret = obj["client_id"], obj["client_secret"]
        if not all(isinstance(v, str) and v.strip() for v in (cid, secret)):
            raise ValueError
        if not cid.endswith(".apps.googleusercontent.com") or obj["token_uri"] != TOKEN:
            raise ValueError
        if obj["auth_uri"] not in (
            AUTH,
            "https://accounts.google.com/o/oauth2/v2/auth",
        ):
            raise ValueError
    except (KeyError, ValueError, TypeError):
        raise SetupError(
            "Elegí el JSON de un cliente OAuth de escritorio de Google Cloud."
        ) from None
    return {"client_id": cid, "client_secret": secret, "token_uri": TOKEN}


def grant(home, provider):
    return home / f"{provider}-grant.json"


def authorize(home, provider, raw):
    from google_auth_oauthlib.flow import InstalledAppFlow

    client = desktop(raw)
    cfg = {"installed": dict(client, auth_uri=AUTH, redirect_uris=["http://localhost"])}
    suffixes = EDIT_SCOPES.get(provider) or [SCOPES[provider]]
    scopes = ["https://www.googleapis.com/auth/" + name for name in suffixes]
    flow = InstalledAppFlow.from_client_config(
        cfg, scopes=scopes, autogenerate_code_verifier=True
    )
    creds = flow.run_local_server(
        host="127.0.0.1",
        port=0,
        prompt="consent",
        access_type="offline",
        authorization_prompt_message=None,
        timeout_seconds=300,
        success_message="Volvé al asistente para comprobar la conexión. Podés cerrar esta pestaña.",
    )
    if not creds.refresh_token or set(
        getattr(creds, "granted_scopes", None) or creds.scopes or []
    ) != set(scopes):
        raise SetupError(
            "Google no devolvió la autorización esperada. Revisá los permisos."
        )
    write(
        grant(home, provider),
        dict(client, refresh_token=creds.refresh_token, scopes=scopes),
    )


def check_access(home, provider):
    if provider == "ads":
        from google.ads.googleads.client import GoogleAdsClient

        from google_ads_mcp.client import GOOGLE_ADS_API_VERSION

        data = json.loads(grant(home, provider).read_text())
        cfg = {k: data[k] for k in ("refresh_token", "client_id", "client_secret")}
        client = GoogleAdsClient.load_from_dict(
            dict(cfg, use_proto_plus=True), version=GOOGLE_ADS_API_VERSION
        )
        result = client.get_service("CustomerService").list_accessible_customers(
            timeout=30
        )
        ids = sorted(
            {
                r.split("/")[-1]
                for r in result.resource_names
                if re.fullmatch(r"customers/[0-9]{10}", r)
            }
        )
        if not ids:
            raise SetupError(
                "Ads no devolvió cuentas directas. Revisá el usuario y el nivel del proyecto."
            )
        return ids
    from googleapiclient.discovery import build
    from mkt_measurement_ops.credentials import load_readonly_credentials

    api, version = (
        ("tagmanager", "v2") if provider == "gtm" else ("analyticsadmin", "v1beta")
    )
    client = build(
        api,
        version,
        credentials=load_readonly_credentials(provider),
        cache_discovery=False,
    )
    resource = client.accounts() if provider == "gtm" else client.accountSummaries()
    result = resource.list().execute()
    if not result.get("account" if provider == "gtm" else "accountSummaries"):
        raise SetupError("No hay recursos visibles para este servicio y usuario.")
    return True


def isolate(home):
    env = environment()
    env.update(
        HOME=str(home),
        USERPROFILE=str(home),
        MEASUREMENT_OPS_DB=str(home / "measurement.db"),
    )
    for service in ("gtm", "ga4"):
        env[service.upper() + "_GOOGLE_CREDENTIALS_FILE"] = str(grant(home, service))
    os.environ.clear()
    os.environ.update(env)
    os.chdir(home)


def ads_env(home, profile):
    customer = profile["customer"]
    if not re.fullmatch("[0-9]{10}", customer):
        raise ValueError("Invalid account")
    manager = profile["manager"] is True
    data = json.loads(grant(home, "ads").read_text())
    values = {
        k.upper(): data[k] for k in ("refresh_token", "client_id", "client_secret")
    }
    values.update(
        LOGIN_CUSTOMER_ID=customer if manager else "",
        MCP_ALLOWED_CUSTOMER_IDS="" if manager else customer,
        MCP_ALLOWED_MANAGER_IDS=customer if manager else "",
        MCP_REQUIRE_CUSTOMER_ALLOWLIST="true",
        MCP_TRANSPORT="stdio",
        MCP_ALLOW_INSECURE_HTTP="false",
        MCP_READ_ONLY="false" if profile["editor"] is True else "true",
        MCP_AUDIT_DB=str(home / "audit.db"),
        MCP_ENV_FILE=str(home / "no-env"),
        MCP_PENDING_ENCRYPTION_KEY=json.loads((home / "key.json").read_text()),
    )
    for suffix in ("", "_SPEND", "_SENSITIVE", "_DESTRUCTIVE"):
        values["MCP_AUTO_APPROVE" + suffix] = "false"
    return {"GOOGLE_ADS_" + k: v for k, v in values.items()}


# Kept in launch.py so the desktop decision is independent of either MCP client.
def desktop_decision(message):
    """Only an affirmative OS dialog can approve. Never accept input over stdio."""
    options = {"timeout": 75, "capture_output": True}
    if sys.platform == "darwin":
        script = """on run argv
set choice to display dialog (item 1 of argv) with title "Google MCP · Revisá el cambio" buttons {"Rechazar", "Aprobar este cambio"} default button 1 cancel button 1 giving up after 70
if gave up of choice then return "no"
if button returned of choice is "Aprobar este cambio" then return "yes"
return "no"
end run"""
        result = subprocess.run(
            ["/usr/bin/osascript", "-e", script, message],
            stdin=subprocess.DEVNULL,
            check=False,
            **options,
        )
        return result.returncode == 0 and result.stdout.strip() == b"yes"
    if os.name == "nt":
        shell = (
            Path(os.environ["SystemRoot"])
            / "System32/WindowsPowerShell/v1.0/powershell.exe"
        )
        script = """$s = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String([Console]::ReadLine()))
$r = (New-Object -ComObject WScript.Shell).Popup($s,70,'Google MCP',292)
if ($r -eq 6) { Write-Output 'yes' }"""
        result = subprocess.run(
            [str(shell), "-NoProfile", "-NonInteractive", "-Command", script],
            input=base64.b64encode(message.encode()) + b"\n",
            check=False,
            **options,
        )
        return result.returncode == 0 and result.stdout.strip() == b"yes"
    result = subprocess.run(
        [
            "/usr/bin/zenity",
            "--question",
            "--no-markup",
            "--default-cancel",
            "--timeout=70",
            "--title=Google MCP",
            "--ok-label=Aprobar este cambio",
            "--cancel-label=Rechazar",
            "--text",
            message,
        ],
        stdin=subprocess.DEVNULL,
        check=False,
        **options,
    )
    return result.returncode == 0


def local_approval(service, operation, target, details, action_id=None):
    """One local decision per action. Store a digest, never the payload."""
    import sqlite3
    from contextlib import closing

    record = json.dumps(
        [service, operation, target, details],
        sort_keys=True,
        ensure_ascii=True,
        allow_nan=False,
        default=str,
    )
    digest = hashlib.sha256(record.encode()).hexdigest()
    key = action_id or secrets.token_hex(16)
    message = (
        "¿Aplicar este cambio en Google?\n"
        + service
        + " · "
        + operation
        + "\n"
        + target
        + "\n"
        + json.dumps(details, ensure_ascii=True, sort_keys=True, default=str)
        + "\nID "
        + key
    )
    if len(message) > 900:
        raise PermissionError(
            "Cambio demasiado extenso para revisar. Dividilo en acciones más pequeñas."
        )
    started = time.monotonic()
    with closing(sqlite3.connect(HERE.parent / "decisions.sqlite")) as db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS decisions (id TEXT PRIMARY KEY, digest TEXT, service TEXT, decided INTEGER, accepted INTEGER)"
        )
        if db.execute(
            "SELECT 1 FROM decisions WHERE id=? AND accepted=1", (key,)
        ).fetchone():
            raise PermissionError(
                "Acción ya autorizada. Revisá el resultado antes de proponer otra."
            )
        try:
            approved = (
                desktop_decision(message) is True and time.monotonic() - started < 75
            )
        except (OSError, subprocess.SubprocessError):
            approved = False
        with db:
            cursor = db.execute(
                "INSERT OR IGNORE INTO decisions VALUES(?,?,?,?,?)",
                (
                    key if approved else secrets.token_hex(16),
                    digest,
                    service,
                    int(time.time()),
                    int(approved),
                ),
            )
        if not approved or cursor.rowcount != 1:
            raise PermissionError("Sin aprobación local. No se ejecutó este cambio.")
    return True


def launch(home, kind):
    sys.argv = sys.argv[:1]
    profile = json.loads((home / "profile.json").read_text())
    if kind not in profile["servers"]:
        raise ValueError("Unknown profile")
    if kind == "ads":
        os.environ.update(ads_env(home, profile))
        if profile["editor"] is True:
            from google_ads_mcp import safety

            if getattr(safety, "SUPERVISED_EDITION", None) != 1:
                raise SetupError("Actualizá Ads antes de habilitar la edición.")
            os.environ["GOOGLE_ADS_MCP_DESKTOP_APPROVAL"] = "1"
            safety.desktop_gate = local_approval
        from google_ads_mcp.server import main
    else:
        from mkt_measurement_ops import server

        if profile.get("editors"):
            from mkt_measurement_ops.supervised import enable

            enable(server, home, profile["editors"], local_approval)
        main = server.main
    main()


async def probe(kind):
    from fastmcp import Client
    from fastmcp.client.transports import StdioTransport

    transport = StdioTransport(
        command=sys.executable, args=["-I", str(HERE), "serve", kind]
    )
    async with Client(transport) as client:
        tools = await client.list_tools()
    expected = "get_account_summary" if kind == "ads" else "gtm_get_web_snippet"
    if expected not in {t.name for t in tools}:
        raise RuntimeError
    if kind == "measurement":
        names = {t.name for t in tools}
        editors = json.loads((HERE.parent / "profile.json").read_text()).get(
            "editors", []
        )
        for flag, tool in (
            ("gtm_edit", "gtm_edit_workspace"),
            ("gtm_publish", "gtm_publish_version"),
            ("ga4_edit", "ga4_edit"),
        ):
            if (flag in editors) != (tool in names):
                raise RuntimeError("Editor mismatch")
    return len(tools)


def connection_error(error, provider):
    status = getattr(getattr(error, "resp", None), "status", None)
    if status == 429:
        return (
            "Se alcanzó la cuota de consultas. Esperá unos minutos y volvé a intentar."
        )
    if status == 403:
        return "Acceso denegado. Revisá que la API esté habilitada en el proyecto del JSON y que tu cuenta tenga permisos."
    if type(error).__name__ in {
        "AccessDeniedError",
        "InvalidGrantError",
        "RefreshError",
    }:
        return "Google no autorizó el acceso. Revisá tu usuario de prueba y los permisos. Volvé a conectar."
    if provider == "ads":
        return "No se pudo conectar Ads. Revisá la API, el nivel de acceso del proyecto y tu usuario de Google Ads."
    return "No se pudo conectar. Revisá las API de este servicio, tu usuario de Google y la conexión."


def child(task, provider):
    home = HERE.parent
    os.umask(0o077)
    isolate(home)
    if task == "serve":
        launch(home, provider)
        return
    try:
        if task in ("connect", "edit"):
            raw = sys.stdin.buffer.read().decode("utf-8")
            path = grant(home, provider)
            if path.exists():
                saved = json.loads(path.read_text())
                if any(saved.get(k) != v for k, v in desktop(raw).items()):
                    raise SetupError(
                        "El archivo cambió. Abrí otro asistente para usar un cliente distinto."
                    )
            else:
                authorize(home, provider, raw)
            print(json.dumps(True if task == "edit" else check_access(home, provider)))
        elif task == "demo":
            from mkt_measurement_ops.demo import run

            if run()["restored"] != "4":
                raise RuntimeError
            print("true")
        elif task == "verify":
            print(json.dumps(asyncio.run(probe(provider))))
    except SetupError as error:
        print(json.dumps({"error": str(error)}))
    except Exception as error:  # noqa: BLE001 - keep provider details out of the browser
        print(
            json.dumps(
                {
                    "error": connection_error(error, provider)
                    if task == "connect"
                    else f"Falló {provider} ({type(error).__name__}). Revisá permisos, API y conexión."
                }
            )
        )


def pip_step(home, exe, args, label):
    try:
        result = subprocess.run(
            [
                exe,
                "-I",
                "-m",
                "pip",
                "--disable-pip-version-check",
                "--no-input",
                "--retries",
                "2",
                "--timeout",
                "25",
                *args,
            ],
            check=False,
            env=environment(),
            cwd=home,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            timeout=600,
        )
    except subprocess.TimeoutExpired:
        raise SetupError(
            f"{label} tardó más de 10 minutos. Revisá la conexión y pulsá Reintentar."
        ) from None
    if result.returncode:
        reason = result.stderr.lower()
        if b"no space left" in reason:
            detail = "Falta espacio en disco. Liberá espacio y reintentá."
        elif b"certificate_verify_failed" in reason:
            detail = "No se pudo verificar el certificado de descarga. Revisá los certificados de Python y la red."
        elif any(
            x in reason
            for x in (b"timed out", b"connection", b"network", b"proxyerror")
        ):
            detail = "Falló la conexión de descarga. Comprobá Internet y reintentá."
        elif b"no matching distribution" in reason:
            detail = "No se encontró una versión compatible. Revisá la versión de Python y el repositorio de paquetes."
        else:
            detail = "Revisá Python, los permisos de la carpeta y el espacio libre."
        raise SetupError(f"{label}. {detail}")


def install(home, kind, report=None):
    exe = python_for(home, kind)
    if (home / (kind + ".ready")).is_file():
        return
    source, extras = (
        (ROOT, "auth")
        if kind == "ads"
        else (ROOT / "suite" / "measurement_ops", "oauth,web")
    )
    name = "Google Ads" if kind == "ads" else "Medición (GTM / GA4)"
    if report:
        report(f"{name} · Creando el entorno local")
    try:
        subprocess.run(
            [sys.executable, "-I", "-m", "venv", home / kind],
            env=environment(),
            cwd=home,
            check=True,
            timeout=120,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except (subprocess.TimeoutExpired, subprocess.CalledProcessError):
        raise SetupError(
            f"{name} · No se pudo crear el entorno. Revisá que Python incluya venv y pip."
        ) from None
    for step, args in (
        (
            "Descargando e instalando paquetes",
            ["install", "--no-compile", f"{source}[{extras}]"],
        ),
        ("Verificando dependencias", ["check"]),
    ):
        label = f"{name} · {step}"
        if report:
            report(label)
        pip_step(home, exe, args, label)
    write(home / (kind + ".ready"), True)


def worker(home, task, provider, raw=""):
    kind = "ads" if provider == "ads" else "measurement"
    result = subprocess.run(
        [python_for(home, kind), "-I", home / "launch.py", task, provider],
        input=raw.encode(),
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        env=environment(),
        cwd=home,
        timeout=360,
        check=True,
    )
    data = json.loads(result.stdout.splitlines()[-1])
    if isinstance(data, dict):
        raise SetupError(data["error"])
    return data


def commands(home, profile):
    return {
        "mcpServers": {
            (
                "community-ads-supervised"
                if kind == "ads" and profile["editor"]
                else "community-measurement-editor"
                if kind == "measurement" and profile.get("editors")
                else "community-" + kind
            ): {
                "command": str(python_for(home, kind)),
                "args": ["-I", str(home / "launch.py"), "serve", kind],
            }
            for kind in profile["servers"]
        }
    }


def claude_path():
    if sys.platform == "darwin":
        return (
            Path.home()
            / "Library/Application Support/Claude/claude_desktop_config.json"
        )
    if os.name == "nt" and os.environ.get("APPDATA"):
        return Path(os.environ["APPDATA"]) / "Claude/claude_desktop_config.json"
    return None


def add_claude(target, config):
    if (
        not target
        or not target.parent.is_dir()
        or target.is_symlink()
        or target.parent.is_symlink()
    ):
        raise SetupError("Abrí Claude Desktop una vez o usá la configuración manual.")
    original = target.read_bytes() if target.exists() else None
    try:
        doc = json.loads(original) if original is not None else {}
        servers = doc.setdefault("mcpServers", {})
        if not isinstance(servers, dict):
            raise TypeError
    except (ValueError, TypeError, AttributeError):
        raise SetupError(
            "La configuración de Claude necesita revisión. No se modificó."
        ) from None
    if set(servers).intersection(config["mcpServers"]):
        raise SetupError(
            "Ya existe una conexión con ese nombre. Se conservó la configuración anterior."
        )
    servers.update(config["mcpServers"])
    suffix = secrets.token_hex(6)
    backup = target.with_name(target.name + "." + suffix + ".bak")
    temp = target.with_name(target.name + "." + suffix + ".tmp")
    try:
        write(temp, doc)
        if original is not None:
            with open(backup, "xb", opener=lambda p, f: os.open(p, f, 0o600)) as out:
                out.write(original)
            if target.read_bytes() != original:
                raise SetupError("Claude cambió su configuración. Volvé a intentar.")
        elif target.exists():
            raise SetupError("Claude cambió su configuración. Volvé a intentar.")
        os.replace(temp, target)
    finally:
        temp.unlink(missing_ok=True)
    return {"backup": str(backup) if original is not None else None}


def pending_profile():
    """Find the most recent private, unconfigured pair of local environments."""
    if os.name != "posix":
        return None
    accepted = {hashlib.sha256(HERE.read_bytes()).hexdigest()}
    matches = []
    for home in Path.home().glob("google-mcp-*"):
        try:
            if not re.fullmatch(r"google-mcp-[a-z0-9_]{8}", home.name):
                continue
            info = home.lstat()
            if (
                home.is_symlink()
                or not home.is_dir()
                or info.st_uid != os.getuid()
                or info.st_mode & 0o077
            ):
                continue
            launcher = home / "launch.py"
            allowed = {
                "launch.py",
                "ads",
                "measurement",
                "ads.ready",
                "measurement.ready",
                "__pycache__",
                "measurement.db",
                "measurement.db-shm",
                "measurement.db-wal",
                ".DS_Store",
            }
            if any(
                item.name not in allowed or item.is_symlink() for item in home.iterdir()
            ):
                continue
            if (
                not launcher.is_file()
                or launcher.stat().st_size > 100000
                or hashlib.sha256(launcher.read_bytes()).hexdigest() not in accepted
            ):
                continue
            if all(
                (home / f"{kind}.ready").is_file()
                and (home / f"{kind}.ready").read_bytes() == b"true"
                and python_for(home, kind).is_file()
                and os.access(python_for(home, kind), os.X_OK)
                for kind in ("ads", "measurement")
            ):
                matches.append(((home / "measurement.ready").stat().st_mtime_ns, home))
        except OSError:
            continue
    return max(matches)[1] if matches else None


def claim_profile(home):
    if os.name != "posix":
        return None
    import fcntl

    handle = (home / "launch.py").open("rb")
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        handle.close()
        raise SetupError(
            "Ya hay otro asistente usando este perfil. Cerralo antes de continuar."
        ) from None
    return handle


def locations():
    base = Path.home()
    for parent, names in (
        (".google_ads_mcp_lab", ["venv"]),
        ("MCP-Google-Ads", ["venv", ".venv"]),
        (".google-community-mcp-rc019", ["ads", "measurement"]),
        (".google-community-mcp", ["ads", "measurement"]),
        ("Projects/MCP-Google-Ads-Measurement/suite/measurement_ops", [".venv-mops"]),
    ):
        for name in names:
            yield (
                base / parent / name,
                "measurement" if name in ("measurement", ".venv-mops") else "ads",
            )
    for parent in base.glob("google-mcp-????????"):
        if (
            re.fullmatch(r"google-mcp-[a-z0-9_]{8}", parent.name)
            and (parent / "profile.json").is_file()
        ):
            for kind in ("ads", "measurement"):
                yield parent / kind, kind


def client_locations():
    config = claude_path()
    if not config or not config.is_file() or config.is_symlink():
        return
    try:
        if config.stat().st_size > 2**20:
            return
        servers = json.loads(config.read_text(encoding="utf-8")).get("mcpServers", {})
        for name, item in servers.items():
            if not isinstance(item, dict) or name not in (
                "google-ads",
                "google-ads-editor",
                "community-ads",
                "community-ads-editor",
                "community-ads-supervised",
                "community-measurement",
                "community-measurement-editor",
            ):
                continue
            exe = Path(item.get("command", ""))
            path = exe.parent.parent
            if (
                not exe.is_absolute()
                or not path.is_relative_to(Path.home())
                or ".." in path.parts
            ):
                continue
            if path.name not in (
                "venv",
                ".venv",
                "ads",
                "measurement",
                ".venv-mops",
            ) or exe != python_for(path.parent, path.name):
                continue
            yield (
                path,
                "measurement" if name.startswith("community-measurement") else "ads",
            )
    except (AttributeError, OSError, ValueError, TypeError):
        return


def trusted_dir(path):
    if not path.is_dir() or path.resolve() != path.absolute():
        return False
    if os.name == "posix":
        s = path.stat()
        return s.st_uid == os.getuid() and not s.st_mode & 0o022
    return True


def installed_version(path, kind):
    if (
        not trusted_dir(path)
        or not (path / "pyvenv.cfg").is_file()
        or not python_for(path.parent, path.name).is_file()
    ):
        return None
    package = "google_ads_mcp" if kind == "ads" else "mkt_measurement_ops"
    pattern = "Lib/site-packages/" if os.name == "nt" else "lib/python*/site-packages/"
    matches = list(path.glob(pattern + package + "-*.dist-info"))
    if len(matches) == 1 and trusted_dir(matches[0]):
        version = matches[0].name[len(package) + 1 : -10]
        if re.fullmatch(r"[a-zA-Z0-9.+_-]{1,48}", version):
            return version
    return None


def inventory():
    for path, kind in dict.fromkeys((*locations(), *client_locations())):
        try:
            if (
                not trusted_dir(path.parent)
                or path == Path(sys.prefix)
                or path in ROOT.parents
            ):
                continue
            history = path.parent / (".backup-" + path.name)
            if history.is_symlink() or (history.exists() and not trusted_dir(history)):
                continue
            if path.is_symlink() or (path.exists() and not trusted_dir(path)):
                continue
            backup = installed_version(history / "original", kind)
            version = installed_version(path, kind)
            interrupted = bool(backup and (history / "incomplete").exists())
            if not backup and not version:
                continue
            fingerprint = (
                str(path),
                kind,
                version,
                backup,
                interrupted,
                path.stat().st_ino if path.exists() else None,
                history.stat().st_ino if history.exists() else None,
            )
            yield fingerprint
        except (OSError, RuntimeError):
            continue


def maintenance_options(wizard):
    wizard.targets = {secrets.token_hex(12): entry for entry in inventory()}
    return [
        {
            "id": key,
            "name": str(Path(path).relative_to(Path.home())),
            "kind": kind,
            "version": version,
            "backup": backup,
            "interrupted": interrupted,
        }
        for key, (
            path,
            kind,
            version,
            backup,
            interrupted,
            *_,
        ) in wizard.targets.items()
    ]


def validate_package(path, kind):
    import tomllib

    source = ROOT if kind == "ads" else ROOT / "suite/measurement_ops"
    version = tomllib.loads((source / "pyproject.toml").read_text(encoding="utf8"))[
        "project"
    ]["version"]
    if installed_version(path, kind) != version:
        raise SetupError("La versión instalada no coincide con la descarga.")
    package = "google_ads_mcp" if kind == "ads" else "mkt_measurement_ops"
    code = f"""import sys, pathlib
from {package} import server
if not callable(server.main) or not pathlib.Path(server.__file__).resolve().is_relative_to(pathlib.Path(sys.prefix).resolve()):
    raise RuntimeError()
"""
    with tempfile.TemporaryDirectory() as empty:
        subprocess.run(
            [python_for(path.parent, path.name), "-I", "-c", code],
            check=True,
            env=environment()
            | {"HOME": empty, "USERPROFILE": empty, "READ_ONLY": "true"},
            cwd=empty,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=90,
        )


def restore_environment(path, history):
    original = history / "original"
    if path.exists():
        path.rename(history / ("replaced-" + secrets.token_hex(6)))
    original.rename(path)
    history.rename(
        history.with_name(history.name + "-archived-" + secrets.token_hex(6))
    )


def maintain(wizard, request):
    target = wizard.targets.get(request.get("id"))
    if not target or request.get("confirm") is not True:
        raise SetupError("Elegí una instalación y confirmá el cierre de los clientes.")
    location, kind, version, backup, interrupted, *_ = target
    path = Path(location)
    history = path.parent / (".backup-" + path.name)
    lockpath = path.parent / (".maintenance-" + path.name)
    if lockpath.is_symlink():
        raise SetupError("No se pudo verificar la carpeta.")
    with lockpath.open("a+b") as lock:
        try:
            if os.name == "posix":
                import fcntl

                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            else:
                import msvcrt

                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise SetupError("Ya hay una actualización en curso.") from None
        if target not in inventory():
            raise SetupError("La instalación cambió. Volvé a abrir el asistente.")
        if request["op"] == "restore":
            if not backup:
                raise SetupError("No hay un respaldo disponible.")
            restore_environment(path, history)
            return "Restauramos el entorno anterior. Volvé a abrir tu cliente MCP."
        if not version or interrupted:
            raise SetupError(
                "La actualización se interrumpió. Restaurá el respaldo primero."
            )
        import tomllib

        source = ROOT if kind == "ads" else ROOT / "suite/measurement_ops"
        requested = tomllib.loads(
            (source / "pyproject.toml").read_text(encoding="utf8")
        )["project"]["version"]
        if not re.fullmatch(r"\d+\.\d+\.\d+", version) or tuple(
            map(int, version.split("."))
        ) > tuple(map(int, requested.split("."))):
            raise SetupError(
                "La versión instalada es posterior o no es comparable. Revisá la descarga."
            )
        wizard.report("Guardando el entorno anterior")
        if history.exists():
            history.rename(
                history.with_name(history.name + "-archived-" + secrets.token_hex(6))
            )
        history.mkdir(mode=0o700)
        (history / "incomplete").touch()
        original = history / "original"
        try:
            shutil.copytree(path, history / "candidate", symlinks=True)
        except OSError:
            shutil.rmtree(history, ignore_errors=True)
            raise SetupError(
                "No se pudo preparar la copia. Revisá el espacio libre y los permisos."
            ) from None
        path.rename(original)
        try:
            (history / "candidate").rename(path)
            source, extras = (
                (ROOT, "auth")
                if kind == "ads"
                else (ROOT / "suite/measurement_ops", "oauth,web")
            )
            exe = python_for(path.parent, path.name)
            for args, label in (
                (
                    ["install", "--no-compile", f"{source}[{extras}]"],
                    "Actualizando paquetes",
                ),
                (["check"], "Comprobando dependencias"),
            ):
                wizard.report(label)
                pip_step(history, exe, args, label)
            wizard.report("Verificando la versión y el inicio del módulo")
            validate_package(path, kind)
            (history / "incomplete").unlink()
        except Exception as exc:  # noqa: BLE001 - restore on any package or verification error
            restore_environment(path, history)
            detail = (
                str(exc)
                if isinstance(exc, SetupError)
                else "Falló la copia o la verificación."
            )
            raise SetupError(
                detail + " Restauramos el entorno anterior. Volvé a abrir el asistente."
            ) from None
    return (
        "Paquete verificado. Volvé a abrir tu cliente y probá una consulta de lectura."
    )


class Wizard:
    def __init__(self):
        self.targets = {}
        self.home = None
        self.connected = {}
        self.editors = set()
        self.profile = None
        self.verified = False
        self.selected = None
        self.lock = threading.Lock()
        self.ready = False
        self.handle = None
        self.candidate = None
        self.progress = ("Preparando la instalación", time.monotonic())

    def report(self, message):
        self.progress = (message, time.monotonic())
        print(message, flush=True)

    def status(self):
        message, started = self.progress
        return {"stage": message, "seconds": int(time.monotonic() - started)}

    def kinds(self):
        return (["ads"] if "ads" in self.selected else []) + (
            ["measurement"] if set(self.selected) - {"ads"} else []
        )

    def act(self, request):
        op = request["op"]
        if op == "pending" and self.home is None:
            self.candidate = pending_profile()
            return {
                "name": self.candidate.name if self.candidate else None,
                "options": maintenance_options(self),
            }
        if op in ("update", "restore") and self.home is None:
            message = maintain(self, request)
            return {"message": message, "options": maintenance_options(self)}
        if op == "resume" and self.home is None:
            if (
                not self.candidate
                or pending_profile() != self.candidate
                or request.get("name") != self.candidate.name
            ):
                raise SetupError(
                    "El perfil ya no está disponible. Cerrá y volvé a abrir el asistente."
                )
            self.handle = claim_profile(self.candidate)
            self.home = self.candidate
            self.selected = ["ads", "gtm", "ga4"]
            self.ready = True
            self.report("Entornos recuperados. Continuá con Google en el navegador.")
            return {"home": str(self.home)}
        if op == "install":
            selected = request["services"]
            if (
                not isinstance(selected, list)
                or not selected
                or any(s not in SCOPES for s in selected)
            ):
                raise SetupError("Elegí al menos un servicio.")
            if self.selected and selected != self.selected:
                raise SetupError("Abrí otro asistente para cambiar la selección.")
            self.selected = selected
            self.report("Preparando tu perfil privado")
            if self.home is None:
                self.home = create_home()
                if (self.home / "launch.py").exists():
                    self.handle = claim_profile(self.home)
            for kind in self.kinds():
                install(self.home, kind, self.report)
            self.report("Instalación lista. Continuá en el navegador.")
            self.ready = True
            return {"home": str(self.home)}
        if not self.ready:
            raise SetupError("Instalá primero los servicios.")
        if op == "inspect":
            desktop(request["client"])
            return {"valid": True}
        if op == "retry_identity":
            provider = request["provider"]
            if (
                provider not in self.selected
                or self.profile
                or provider in self.connected
                or request.get("confirm") is not True
            ):
                raise SetupError(
                    "Solo podés reiniciar una autorización incompleta de esta instalación."
                )
            grant(self.home, provider).unlink(missing_ok=True)
            return {}
        if op == "connect":
            provider = request["provider"]
            if provider not in self.selected or self.profile:
                raise SetupError("Servicio fuera del perfil.")
            raw = request["client"]
            desktop(raw)
            if provider not in self.connected:
                self.connected[provider] = worker(self.home, "connect", provider, raw)
            return {"accounts": self.connected.get("ads", [])}
        if op == "enable_edit":
            provider = request.get("provider")
            if (
                provider not in EDIT_SCOPES
                or self.profile
                or request.get("confirm") is not True
                or provider.split("_")[0] not in self.connected
                or (provider == "gtm_publish" and "gtm_edit" not in self.editors)
            ):
                raise SetupError(
                    "Primero conectá el servicio y elegí qué querés editar."
                )
            if provider not in self.editors:
                if worker(self.home, "edit", provider, request["client"]) is not True:
                    raise SetupError("Google no autorizó la edición.")
                self.editors.add(provider)
            return {}
        if op == "finish":
            editors = request.get("editors", [])
            if (
                not isinstance(editors, list)
                or any(x not in self.editors for x in editors)
                or len(editors) != len(set(editors))
                or ("gtm_publish" in editors and "gtm_edit" not in editors)
            ):
                raise SetupError("Falta autorización de edición.")

            if set(self.connected) != set(self.selected):
                raise SetupError("Completá las conexiones.")
            customer = request.get("customer", "")
            editor = request.get("mode") == "editor"
            manager = request.get("manager") is True
            if "ads" in self.selected:
                if customer not in self.connected["ads"]:
                    raise SetupError("Seleccioná una cuenta de la lista.")
                if editor and request.get("confirm") is not True:
                    raise SetupError("Confirmá que querés un perfil editor.")
            else:
                customer, editor, manager = "", False, False
            profile = {
                "customer": customer,
                "manager": manager,
                "editor": editor,
                "editors": editors,
                "servers": self.kinds(),
            }
            if self.profile is not None and profile != self.profile:
                raise SetupError(
                    "Perfil ya guardado. Abrí otro asistente para cambiarlo."
                )
            if not self.profile:
                if "ads" in self.selected:
                    write(
                        self.home / "key.json",
                        base64.urlsafe_b64encode(secrets.token_bytes(32)).decode(),
                    )
                write(self.home / "profile.json", profile)
                self.profile = profile
                write(self.home / "mcp.json", commands(self.home, profile))
            counts = {s: worker(self.home, "verify", s) for s in self.kinds()}
            self.verified = True
            config = commands(self.home, self.profile)
            join = subprocess.list2cmdline if os.name == "nt" else shlex.join
            tunnels = [
                join([entry["command"], *entry["args"]])
                for entry in config["mcpServers"].values()
            ]
            return {
                "config": config,
                "counts": counts,
                "home": str(self.home),
                "tunnels": tunnels,
                "claude": claude_path() is not None,
            }
        if op == "claude" and self.verified and request.get("confirm") is True:
            return add_claude(claude_path(), commands(self.home, self.profile))
        raise SetupError("Acción desconocida.")


def serve():
    os.umask(0o077)
    wizard = Wizard()
    token = secrets.token_urlsafe(32)
    page = HERE.with_suffix(".html").read_bytes()
    finished = threading.Event()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send_data(self, status, data=b"", mime="application/json"):
            self.send_response(status)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; script-src 'unsafe-inline'; "
                "style-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; "
                "frame-ancestors 'none'; form-action 'none'",
            )
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.headers.get("Host") != host or self.path != "/":
                return self.send_data(404)
            self.send_data(200, page, "text/html")

        def do_POST(self):
            if (
                self.headers.get("Host") != host
                or self.path not in ("/action", "/progress")
                or self.headers.get("Origin") != origin
                or self.headers.get("Content-Type") != "application/json"
                or not secrets.compare_digest(
                    self.headers.get("X-Setup", "").encode(), token.encode()
                )
            ):
                return self.send_data(403)
            if self.path == "/progress":
                return self.send_data(200, json.dumps(wizard.status()).encode())
            if not wizard.lock.acquire(False):
                return self.send_data(409)
            data = None
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 65536:
                    return self.send_data(413)
                self.connection.settimeout(10)
                data = json.loads(self.rfile.read(size))
                if data["op"] == "close":
                    result = {}
                else:
                    result = wizard.act(data)
            except SetupError as exc:
                result = {"error": str(exc)}
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
                result = {
                    "error": "Proceso incompleto. Revisá conexión, espacio libre, Python y permisos."
                }
            except Exception as exc:  # noqa: BLE001 - keep provider details out of the browser
                result = {
                    "error": "No se pudo completar el paso ("
                    + type(exc).__name__
                    + ")."
                }
            finally:
                wizard.lock.release()
            self.send_data(200, json.dumps(result).encode())
            if isinstance(data, dict) and data.get("op") == "close":
                finished.set()

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as http:
        host = "127.0.0.1:" + str(http.server_port)
        origin = "http://" + host
        url = origin + "/#" + token
        http.timeout = 1
        if not webbrowser.open(url):
            print(
                "Abrí esta dirección privada en tu navegador local. No la compartas.",
                url,
                flush=True,
            )
        deadline = time.monotonic() + 3600
        while not finished.is_set() and (
            time.monotonic() < deadline or wizard.lock.locked()
        ):
            try:
                http.handle_request()
            except KeyboardInterrupt:
                print("Asistente cerrado. Se conservaron los archivos locales.")
                break
        if wizard.handle:
            wizard.handle.close()


if __name__ == "__main__":
    if HERE.name == "launch.py" and len(sys.argv) == 3:
        child(*sys.argv[1:])
    else:
        serve()
