import importlib.util
import json
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest


def runner():
    path = Path(__file__).resolve().parents[1] / "scripts/community_daily.py"
    spec = importlib.util.spec_from_file_location("daily", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def daily(tmp_path, monkeypatch):
    import os

    tmp_path.chmod(0o700)
    alias = {
        "account": "1",
        "container": "2",
        "property": "3",
        "tags": ["4"],
        "events": ["demo_click"],
    }
    for name, value in (
        ("ads.env", ""),
        ("plan.json", "{}"),
        ("sites.json", json.dumps({"demo": alias})),
    ):
        dest = tmp_path / name
        dest.write_text(value)
        dest.chmod(0o600)
    m = runner()
    monkeypatch.setattr(sys, "argv", ["runner", "--prefix", str(tmp_path), "--notify"])
    monkeypatch.setattr(m, "notify", Mock(return_value=True))
    previous = os.umask(0o077)
    try:
        yield m
    finally:
        os.umask(previous)


def test_partial_failure(daily, tmp_path, monkeypatch):
    monkeypatch.setenv("GTM_WRITER_REFRESH_TOKEN", "decoy")
    execute = Mock(
        side_effect=[
            Mock(returncode=1, stdout=b'{"accounts":{}}'),
            Mock(returncode=1, stdout=b"broken"),
        ]
    )
    monkeypatch.setattr(daily.subprocess, "run", execute)
    assert daily.main() == 2
    daily.notify.assert_called_once_with(2)
    assert "GTM_WRITER_REFRESH_TOKEN" not in execute.call_args.kwargs["env"]
    report = tmp_path / "daily.json"
    assert report.stat().st_mode & 0o077 == 0
    assert json.loads(report.read_text())["reports"]["ads"]["code"] == 1
    assert "broken" not in report.read_text()


def test_private_required(daily, tmp_path):
    (tmp_path / "ads.env").chmod(0o644)
    assert daily.main() == 2
    daily.notify.assert_called_once_with(2)
    assert not (tmp_path / "daily.json").exists()


def test_check_is_local(daily, monkeypatch):
    monkeypatch.setattr(sys, "argv", [*sys.argv, "--check"])
    monkeypatch.setattr(daily, "run_one", Mock(side_effect=AssertionError))
    assert daily.main() == 0
    daily.notify.assert_not_called()


@pytest.mark.parametrize("code", [0, 1, 2])
def test_notification(daily, monkeypatch, code):
    monkeypatch.setattr(daily, "run_one", lambda *_: {"code": code})
    assert daily.main() == code
    assert daily.notify.call_count == int(code != 0)
