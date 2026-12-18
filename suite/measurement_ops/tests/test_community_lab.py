import importlib.util
from pathlib import Path
from unittest.mock import MagicMock

import pytest

spec = importlib.util.spec_from_file_location("lab", Path(__file__).resolve().parents[1] / "scripts/community_lab.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
DATA = dict(account="1", container="2", property="3", stream="4", public_id="GTM-ABC", measurement_id="G-XYZ")


def test_private_repeat(tmp_path):
    path = lab.setup(tmp_path / "qa")
    assert path.stat().st_mode & 0o077 == 0
    path.write_text("existing")
    assert lab.setup(path.parent).read_text() == "existing"
    path.chmod(0o644)
    with pytest.raises(PermissionError):
        lab.setup(path.parent)


@pytest.mark.parametrize("value", ["", "1/containers", 1, "0", " 3"])
def test_invalid_before_google(monkeypatch, value):
    factory = MagicMock()
    monkeypatch.setattr(lab.GoogleTagManagerReadOnly, "from_env", factory)
    with pytest.raises(ValueError):
        lab.verify(dict(DATA, stream=value))
    factory.assert_not_called()


@pytest.mark.parametrize("bad", ["gtm", "ga4", "stream", None])
def test_single_target(monkeypatch, bad):
    gtm, ga = MagicMock(), MagicMock()
    monkeypatch.setattr(lab.GoogleTagManagerReadOnly, "from_env", gtm)
    monkeypatch.setattr(lab.GA4AdminReadOnly, "from_env", ga)
    get = gtm.return_value._service.accounts.return_value.containers.return_value.get
    props = ga.return_value._service.properties.return_value
    path = "accounts/1/containers/2"
    get.return_value.execute.return_value = dict(
        path=path, publicId="GTM-ABC", name="other" if bad == "gtm" else lab.NAME
    )
    props.get.return_value.execute.return_value = dict(
        name="properties/3", displayName="other" if bad == "ga4" else lab.NAME
    )
    stream = props.dataStreams.return_value.get
    stream.return_value.execute.return_value = dict(
        name="properties/3/dataStreams/4", webStreamData=dict(measurementId="G-OTHER" if bad == "stream" else "G-XYZ")
    )
    if bad:
        with pytest.raises(ValueError):
            lab.verify(DATA)
    else:
        lab.verify(DATA)
    get.assert_called_once_with(path=path)
    if bad == "gtm":
        ga.assert_not_called()
    elif bad == "ga4":
        stream.assert_not_called()
    else:
        stream.assert_called_once_with(name="properties/3/dataStreams/4")


def test_sdk_exact_reads(monkeypatch):
    import json
    from urllib.parse import urlsplit

    from googleapiclient.discovery import build
    from httplib2 import Response

    calls = []
    path = "accounts/1/containers/2"
    responses = {
        "/tagmanager/v2/" + path: dict(path=path, publicId="GTM-ABC", name=lab.NAME),
        "/v1beta/properties/3": dict(name="properties/3", displayName=lab.NAME),
        "/v1beta/properties/3/dataStreams/4": dict(
            name="properties/3/dataStreams/4", webStreamData=dict(measurementId="G-XYZ")
        ),
    }

    class Transport:
        def request(self, uri, method, **kwargs):
            route = urlsplit(uri).path
            assert method == "GET"
            calls.append(route)
            return Response({"status": "200"}), json.dumps(responses[route]).encode()

    for cls, api, version in [
        (lab.GoogleTagManagerReadOnly, "tagmanager", "v2"),
        (lab.GA4AdminReadOnly, "analyticsadmin", "v1beta"),
    ]:
        client = cls(build(api, version, http=Transport(), static_discovery=True, cache_discovery=False))
        monkeypatch.setattr(cls, "from_env", lambda value=client: value)
    lab.verify(DATA)
    assert calls == list(responses)


def test_qa_private_before_consent(tmp_path, monkeypatch):
    import os
    import sys

    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(sys, "argv", ["community_lab.py", "--authorize", "gtm"])
    root = tmp_path / ".google-mcp-community-qa"
    lab.setup(root)
    client = root / "desktop.json"
    client.touch(mode=0o600)
    run = MagicMock()
    run.return_value.returncode = 0
    monkeypatch.setattr(lab.subprocess, "run", run)
    previous = os.umask(0o022)
    try:
        assert lab.main() == 0
    finally:
        os.umask(previous)
    parent = root / ".mkt-measurement-ops"
    assert parent.stat().st_mode & 0o777 == 0o700
    assert (parent / "oauth").stat().st_mode & 0o777 == 0o700
    assert run.call_args.kwargs["env"]["HOME"] == str(root)
    parent.chmod(0o755)
    with pytest.raises(PermissionError):
        lab.main()
    run.assert_called_once()
