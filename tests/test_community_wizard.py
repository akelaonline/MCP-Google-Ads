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
