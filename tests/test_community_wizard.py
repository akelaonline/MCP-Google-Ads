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


@pytest.fixture
def previous(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    folder = tmp_path / ".google_ads_mcp_lab"
    venv = folder / "venv"
    exe = w.python_for(folder, "venv")
    exe.parent.mkdir(parents=True)
    exe.touch()
    (venv / "pyvenv.cfg").touch()
    lib = "Lib" if w.os.name == "nt" else "lib/python3.12"
    (venv / lib / "site-packages/google_ads_mcp-0.17.0.dist-info").mkdir(parents=True)
    (venv / "sample").write_text("old")
    for item in ("lab.env", "audit.db", "pending.key", "profile.json"):
        (folder / item).write_text("unchanged")

    def pip(home, exe, args, label):
        if args[0] == "install":
            (exe.parent.parent / "sample").write_text("new")

    monkeypatch.setattr(w, "pip_step", pip)
    monkeypatch.setattr(w, "validate_package", lambda *args: None)
    return venv


def operation(a, op="update"):
    options = a.act({"op": "pending"})["options"]
    assert len(options) == 1
    return {"id": options[0]["id"], "confirm": True, "op": op}


def test_update_restore(previous):
    a = w.Wizard()
    request = operation(a)
    assert a.act(request)["options"][0]["backup"] == "0.17.0"
    assert (previous / "sample").read_text() == "new"
    with pytest.raises(w.SetupError):
        a.act(request)
    a.act(operation(a, "restore"))
    assert (previous / "sample").read_text() == "old"
    for name in ("lab.env", "audit.db", "pending.key", "profile.json"):
        assert (previous.parent / name).read_text() == "unchanged"


def test_update_requires_selection_and_stop(previous):
    a = w.Wizard()
    request = operation(a)
    for item in ({"confirm": False}, {"id": "../other"}, {"op": "restore"}):
        with pytest.raises(w.SetupError):
            a.act(request | item)
    assert (previous / "sample").read_text() == "old"


def test_recover_interruption(previous):
    a = w.Wizard()
    h = previous.parent / ".backup-venv"
    h.mkdir()
    (h / "incomplete").touch()
    previous.rename(h / "original")
    with pytest.raises(w.SetupError):
        a.act(operation(a))
    a.act(operation(a, "restore"))
    assert (previous / "sample").read_text() == "old"


@pytest.mark.parametrize("step", ["validate_package", "pip_step"])
def test_rollback_on_failure(previous, monkeypatch, step):
    a = w.Wizard()

    def error(*args):
        raise RuntimeError("sensitive")

    monkeypatch.setattr(w, step, error)
    with pytest.raises(w.SetupError, match="Restauramos") as err:
        a.act(operation(a))
    assert "sensitive" not in str(err.value)
    assert (previous / "sample").read_text() == "old"


@pytest.mark.skipif(w.os.name != "posix", reason="POSIX")
def test_reject_replaced_environment(previous):
    a = w.Wizard()
    request = operation(a)
    other = previous.with_name("moved")
    previous.rename(other)
    previous.symlink_to(other)
    with pytest.raises(w.SetupError):
        a.act(request)
    assert not list(w.inventory())


def test_existing_claude_path(previous, monkeypatch, tmp_path):
    project = tmp_path / "custom"
    previous.parent.rename(project)
    config = tmp_path / "claude.json"
    config.write_text(
        json.dumps(
            {
                "mcpServers": {
                    "google-ads": {
                        "command": str(w.python_for(project, "venv")),
                        "env": {"PRIVATE": "omit-this"},
                    }
                }
            }
        )
    )
    monkeypatch.setattr(w, "claude_path", lambda: config)
    a = w.Wizard()
    before = config.read_bytes()
    answer = a.act(operation(a))
    assert config.read_bytes() == before
    assert "omit-this" not in str(answer)
    assert answer["options"][0]["name"] == str(Path("custom/venv"))


def test_no_downgrade(previous):
    metadata = next(previous.rglob("*.dist-info"))
    metadata.rename(metadata.with_name("google_ads_mcp-999.0.0.dist-info"))
    a = w.Wizard()
    with pytest.raises(w.SetupError, match="posterior"):
        a.act(operation(a))
    assert not (previous.parent / ".backup-venv").exists()


def test_desktop_gate(tmp_path, monkeypatch):
    monkeypatch.setattr(w, "HERE", tmp_path / "launch.py")
    calls = []
    monkeypatch.setattr(w, "desktop_decision", lambda msg: calls.append(msg))
    args = ("Ads", "budget", "123", {"after": 5}, "id")
    with pytest.raises(PermissionError):
        w.local_approval(*args)
    assert "after" in calls[0]
    monkeypatch.setattr(w, "desktop_decision", lambda msg: True)
    w.local_approval(*args)
    with pytest.raises(PermissionError):
        w.local_approval(*args)
    with pytest.raises(PermissionError):
        w.local_approval("GTM", "edit", "123", {"after": "x" * 1000})


def test_edit_requires_separate_grants(wizard, monkeypatch):
    connect(wizard, ["gtm", "ga4"])
    monkeypatch.setattr(w, "worker", lambda *args: True)
    with pytest.raises(w.SetupError):
        wizard.act({"op": "finish", "editors": ["ga4_edit"]})

    def enable(provider):
        wizard.act(
            {
                "op": "enable_edit",
                "provider": provider,
                "confirm": True,
                "client": "fake",
            }
        )

    with pytest.raises(w.SetupError):
        enable("gtm_publish")
    for service in w.EDIT_SCOPES:
        enable(service)
    result = wizard.act({"op": "finish", "editors": list(w.EDIT_SCOPES)})
    assert set(result["config"]["mcpServers"]) == {"community-measurement-editor"}


def test_dialog_times_out(tmp_path, monkeypatch):
    monkeypatch.setattr(w, "HERE", tmp_path / "launch.py")

    def timeout(msg):
        raise w.subprocess.TimeoutExpired("dialog", 75)

    monkeypatch.setattr(w, "desktop_decision", timeout)
    with pytest.raises(PermissionError):
        w.local_approval("Ads", "budget", "123", {"after": 5})
