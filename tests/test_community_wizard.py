import importlib.util
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "wizard", Path(__file__).resolve().parents[1] / "scripts/community_wizard.py"
)
w = importlib.util.module_from_spec(spec)
spec.loader.exec_module(w)
CLIENT = {
    "client_id": "test.apps.googleusercontent.com",
    "client_secret": "sample",
    "token_uri": w.TOKEN,
    "auth_uri": w.AUTH,
}
ACCOUNT = "1234567890"


@pytest.mark.parametrize(
    "obj",
    [
        {},
        {"web": CLIENT},
        {"installed": dict(CLIENT, token_uri="invalid")},
        {"installed": dict(CLIENT, auth_uri="invalid")},
    ],
)
def test_client(obj):
    with pytest.raises(w.SetupError):
        w.desktop(json.dumps(obj))


@pytest.fixture
def wizard(tmp_path, monkeypatch):
    def fake(home, task, provider, raw=""):
        if task == "connect":
            w.write(w.grant(home, provider), dict(CLIENT, refresh_token="placeholder"))
            return [ACCOUNT] if provider == "ads" else True
        return 40

    monkeypatch.setattr(w, "create_home", lambda: tmp_path)
    monkeypatch.setattr(w, "install", lambda *_: None)
    monkeypatch.setattr(w, "worker", fake)
    return w.Wizard()


def connect(wizard, services):
    wizard.act({"op": "install", "services": services})
    for service in services:
        wizard.act(
            {
                "op": "connect",
                "provider": service,
                "client": json.dumps({"installed": CLIENT}),
            }
        )


@pytest.mark.parametrize(
    "services", [["gtm"], ["ga4"], ["gtm", "ga4"], ["ads"], ["ads", "gtm", "ga4"]]
)
def test_profile(wizard, services):
    connect(wizard, services)
    result = wizard.act({"op": "finish", "customer": ACCOUNT})
    assert "placeholder" not in json.dumps(result)
    assert "sample" not in json.dumps(result)
    assert json.loads((wizard.home / "mcp.json").read_text()) == result["config"]
    assert len(result["tunnels"]) == len(
        {"ads" if s == "ads" else "measurement" for s in services}
    )
    if "ads" in services:
        env = w.ads_env(wizard.home, wizard.profile)
        assert env["GOOGLE_ADS_MCP_READ_ONLY"] == "true"
        assert env["GOOGLE_ADS_MCP_ALLOWED_CUSTOMER_IDS"] == ACCOUNT
        assert env["GOOGLE_ADS_MCP_ALLOWED_MANAGER_IDS"] == ""
    with pytest.raises(w.SetupError):
        wizard.act({"op": "claude"})


def test_editor(wizard):
    connect(wizard, ["ads"])
    request = {"op": "finish", "mode": "editor", "manager": True, "customer": ACCOUNT}
    with pytest.raises(w.SetupError):
        wizard.act(request)
    with pytest.raises(w.SetupError):
        wizard.act(dict(request, confirm=True, customer="0000000000"))
    wizard.act(dict(request, confirm=True))
    env = w.ads_env(wizard.home, wizard.profile)
    assert env["GOOGLE_ADS_MCP_ALLOWED_MANAGER_IDS"] == ACCOUNT
    assert env["GOOGLE_ADS_MCP_READ_ONLY"] == "false"
    assert [v for k, v in env.items() if "AUTO_APPROVE" in k] == ["false"] * 4


def test_preserve_config(tmp_path):
    target = tmp_path / "client.json"
    target.write_text('{"pref":2,"mcpServers":{"existing":{}}}')
    before = target.read_bytes()
    config = {"mcpServers": {"new": {}}}
    backup = w.add_claude(target, config)
    assert Path(backup["backup"]).read_bytes() == before
    assert json.loads(target.read_text()) == {
        "pref": 2,
        "mcpServers": {"existing": {}, "new": {}},
    }
    after = target.read_bytes()
    with pytest.raises(w.SetupError):
        w.add_claude(target, config)
    assert target.read_bytes() == after


def test_no_inheritance(monkeypatch):
    for key in (
        "GOOGLE_ADS_MCP_AUTO_APPROVE",
        "GTM_ENABLE_WRITES",
        "GA4_GOOGLE_CREDENTIALS_FILE",
    ):
        monkeypatch.setenv(key, "true")
        assert key not in w.environment()


@pytest.mark.parametrize(
    ("obj", "hint"),
    [
        ({"web": CLIENT}, "web"),
        ({"type": "service_account"}, "cuenta de servicio"),
        ({"refresh_token": "private"}, "sesión"),
    ],
)
def test_wrong_file(obj, hint):
    with pytest.raises(w.SetupError, match=hint) as exc:
        w.desktop(json.dumps(obj))
    assert "private" not in str(exc.value)


def test_no_grant_during_import(wizard):
    wizard.act({"op": "install", "services": ["gtm"]})
    assert wizard.act(
        {"op": "inspect", "client": json.dumps({"installed": CLIENT})}
    ) == {"valid": True}
    assert not list(wizard.home.glob("*grant.json"))


def test_retry_only_incomplete(wizard):
    wizard.act({"op": "install", "services": ["gtm"]})
    request = {"op": "retry_identity", "provider": "gtm", "confirm": True}
    path = w.grant(wizard.home, "gtm")
    w.write(path, {"incomplete": True})
    for invalid in [dict(request, confirm=False), dict(request, provider="ads")]:
        with pytest.raises(w.SetupError):
            wizard.act(invalid)
    assert path.exists()
    wizard.act(request)
    assert not path.exists()
    wizard.act(
        {
            "op": "connect",
            "provider": "gtm",
            "client": json.dumps({"installed": CLIENT}),
        }
    )
    with pytest.raises(w.SetupError):
        wizard.act(request)
    assert path.exists()


@pytest.mark.parametrize(
    ("status", "hint"), [(403, "permisos"), (429, "cuota"), (500, "conexión")]
)
def test_connection_errors(status, hint):
    error = RuntimeError("private")
    error.resp = type("Response", (), {"status": status})()
    message = w.connection_error(error, "gtm")
    assert hint in message and "private" not in message


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        (b"No space left", "espacio"),
        (b"CERTIFICATE_VERIFY_FAILED", "certificado"),
        (b"network error", "conexión"),
        (b"no matching distribution", "compatible"),
    ],
)
def test_install_errors(tmp_path, monkeypatch, message, expected):
    def fail(*args, **kwargs):
        return w.subprocess.CompletedProcess([], 1, stderr=message + b" private")

    monkeypatch.setattr(w.subprocess, "run", fail)
    with pytest.raises(w.SetupError, match=expected) as exc:
        w.pip_step(tmp_path, "python", ["check"], "Ads")
    assert "private" not in str(exc.value)


def test_install_retry(tmp_path, monkeypatch):
    stages = []
    calls = []

    def fake(*args, **kwargs):
        calls.append(args[0])
        return w.subprocess.CompletedProcess([], 0)

    monkeypatch.setattr(w.subprocess, "run", fake)
    w.install(tmp_path, "ads", stages.append)
    w.install(tmp_path, "ads", stages.append)
    assert len(calls) == len(stages) == 3
    assert all("Google Ads" in label for label in stages)


@pytest.fixture
def pending(tmp_path, monkeypatch):
    if w.os.name != "posix":
        pytest.skip("POSIX local profiles")
    monkeypatch.setenv("HOME", str(tmp_path))
    home = w.create_home()
    for kind in ("ads", "measurement"):
        exe = w.python_for(home, kind)
        exe.parent.mkdir(parents=True)
        exe.touch(mode=0o700)
        w.write(home / (kind + ".ready"), True)
    return home


def test_resume_without_install(pending, monkeypatch):
    monkeypatch.setattr(w, "install", lambda *_: pytest.fail("unexpected install"))
    a, b = w.Wizard(), w.Wizard()
    for wizard in (a, b):
        assert wizard.act({"op": "pending"})["name"] == pending.name
    request = {"op": "resume", "name": pending.name}
    a.act(request)
    try:
        assert a.ready and a.home == pending and not a.connected
        with pytest.raises(w.SetupError):
            b.act(request)
    finally:
        a.handle.close()


@pytest.mark.parametrize(
    "name",
    [
        "ads-grant.json",
        "profile.json",
        "key.json",
        "mcp.json",
        "launch.py",
        "measurement.ready",
    ],
)
def test_resume_guard(pending, name):
    wizard = w.Wizard()
    wizard.act({"op": "pending"})
    (pending / name).write_text("unexpected")
    assert w.pending_profile() is None
    with pytest.raises(w.SetupError):
        wizard.act({"op": "resume", "name": pending.name})
