from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from google.auth.credentials import AnonymousCredentials
from googleapiclient.discovery import build
from googleapiclient.http import HttpRequest
from mkt_measurement_ops import supervised as s


@pytest.fixture
def lab(monkeypatch, tmp_path):
    tools = {}
    gate = Mock(return_value=True)
    client = AnonymousCredentials()
    admin = build("analyticsadmin", "v1beta", credentials=client)
    gtm = build("tagmanager", "v2", credentials=client)

    def service(home, key):
        return admin.properties() if key == "ga4_edit" else gtm.accounts().containers()

    monkeypatch.setattr(s, "_service", service)
    server = SimpleNamespace(
        mcp=SimpleNamespace(tool=lambda: lambda fn: tools.setdefault(fn.__name__, fn)),
        _gtm=lambda: SimpleNamespace(_service=gtm),
        _ga4_admin=lambda: SimpleNamespace(_service=admin),
    )
    calls = []
    state = {"name": "properties/1", "displayName": "Before"}

    def execute(req, **kw):
        if req.method == "GET":
            if "versions:live" in req.uri:
                return {"path": "accounts/1/containers/2/versions/3", "fingerprint": "33"}
            return dict(state)
        assert gate.called and kw == {"num_retries": 0}
        calls.append(req)
        if ":publish" in req.uri:
            return {"containerVersion": state}
        import json

        return dict(state, **json.loads(req.body))

    monkeypatch.setattr(HttpRequest, "execute", execute)
    s.enable(server, tmp_path, list(s.SCOPES), gate)
    return tools, gate, state, calls


@pytest.mark.parametrize(
    "kind,value,res",
    [
        ("property_name", "After", ""),
        ("stream_name", "After", "2"),
        ("counting_method", "ONCE_PER_SESSION", "3"),
        ("create_key_event", "purchase", ""),
    ],
)
def test_ga4(lab, kind, value, res):
    tools, gate, state, calls = lab
    if res == "2":
        state["name"] += "/dataStreams/2"
    if res == "3":
        state.update(name="properties/1/keyEvents/3", countingMethod="ONCE_PER_EVENT")
    if kind == "create_key_event":
        state.update(name="properties/1/keyEvents/4", keyEvents=[])
    fn = tools["ga4_edit"]
    args = ("1", kind, value, res)
    preview = fn(*args)
    assert not preview["applied"] and not gate.called and not calls
    with pytest.raises(ValueError):
        fn(*args, "wrong", True)
    gate.side_effect = PermissionError
    with pytest.raises(PermissionError):
        fn(*args, preview["fingerprint"], True)
    assert not calls
    gate.side_effect = None
    assert fn(*args, preview["fingerprint"], True)["applied"]
    assert len(calls) == 1


def test_concurrent_change(lab):
    tools, gate, state, calls = lab
    fn = tools["ga4_edit"]
    p = fn("1", "property_name", "After")
    gate.side_effect = lambda *a: state.update(displayName="Another edit") or True
    with pytest.raises(ValueError):
        fn("1", "property_name", "After", expected=p["fingerprint"], confirm=True)
    assert not calls


@pytest.mark.parametrize("publish", [False, True])
def test_gtm(lab, publish):
    tools, gate, state, calls = lab
    state.clear()
    state.update(path="accounts/1/containers/2/versions/4", fingerprint="44")
    fn = tools["gtm_publish_version"]
    args = ("1", "2", "4")
    if not publish:
        state.update(
            path="accounts/1/containers/2/workspaces/4/tags/5",
            type="gaawe",
            parameter=[{"key": "eventName", "type": "template", "value": "before"}],
        )
        fn = tools["gtm_edit_workspace"]
        args += ("event", "5", "after")
    p = fn(*args)
    assert not gate.called and not calls
    gate.side_effect = PermissionError
    with pytest.raises(PermissionError):
        fn(*args, p["fingerprint"], True)
    gate.side_effect = None
    state.update(fingerprint="45")
    with pytest.raises(ValueError):
        fn(*args, p["fingerprint"], True)
    assert not calls
    assert fn(*args, fn(*args)["fingerprint"], True)["applied"]
    assert len(calls) == 1 and "fingerprint=45" in calls[0].uri
