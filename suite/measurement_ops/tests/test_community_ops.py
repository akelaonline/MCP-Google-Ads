from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from mkt_measurement_ops.edits import edit, revise
from mkt_measurement_ops.gtm import GoogleTagManagerWriter
from mkt_measurement_ops.gtm_builders import build_link_click_trigger, tpl
from mkt_measurement_ops.jobs import JobStore
from mkt_measurement_ops.monitor import check
from mkt_measurement_ops.pacing import wait_slot
from mkt_measurement_ops.release import operator
from mkt_measurement_ops.workflow import JobState as S


def test_pacing_shared(tmp_path):
    now = [100]

    def sleep(duration):
        now[0] += duration

    for _ in range(26):
        wait_slot(tmp_path / "pace", lambda: now[0], sleep)
    assert now[0] > 200


def test_edit_guard():
    client = Mock()
    api = client._service.accounts().containers().workspaces().tags()
    tag = {
        "type": "gaawe",
        "fingerprint": "a",
        "path": "accounts/1/containers/2/workspaces/3/tags/4",
        "parameter": [tpl("eventName", "old")],
    }
    api.get().execute.return_value = tag
    args = (client, ("1", "2", "3"), "event", "4", "new")
    assert edit(*args, "", False)["before"] == "old"
    with pytest.raises(ValueError):
        edit(*args, "b", True)
    api.update.assert_not_called()
    assert edit(*args, "a", True)["applied"]
    assert api.update.call_args.kwargs["body"]["parameter"][0]["value"] == "new"
    assert tag["parameter"][0]["value"] == "old"
    client._ensure_writes.assert_called()


def test_link_preserves_other_conditions():
    link = build_link_click_trigger(name="test", url_value="https://example.org/a", operator="equals")
    link["filter"].append(
        {"type": "equals", "parameter": [tpl("arg0", "{{Page Hostname}}"), tpl("arg1", "example.org")]}
    )
    old, new = revise(link, "link", "https://example.org/b")
    assert old.endswith("/a")
    assert new["filter"][1] == link["filter"][1]
    with pytest.raises(ValueError):
        revise(link, "link", "javascript:alert(1)")


def test_reject_unknown_or_dynamic_value():
    const = {"type": "c", "parameter": [tpl("value", "{{dynamic}}")]}
    with pytest.raises(ValueError):
        revise(const, "constant", "G-TEST")
    with pytest.raises(ValueError):
        revise(const, "html", "test")


def test_monitor_threshold():
    report = SimpleNamespace(
        row_count=0, rows=[], metadata=SimpleNamespace(data_loss_from_other_row=False, subject_to_thresholding=False)
    )
    live = {"containerVersionId": "9", "tag": [{"tagId": "1", "paused": True}, {"tagId": "2"}]}
    result = check(live, report, ["1", "2"], ["demo"])
    assert result["missing_or_paused"] == ["1"]
    assert result["missing_events"] == ["demo"]
    report.metadata.subject_to_thresholding = True
    with pytest.raises(RuntimeError):
        check(live, report, ["1"], ["demo"])


@pytest.mark.parametrize(
    "response",
    [
        {"compilerError": True, "containerVersion": {"containerVersionId": "2"}},
        {},
        {"containerVersion": {"containerVersionId": "5"}},
    ],
)
def test_bad_publish_response(response):
    service = Mock()
    endpoint = service.accounts().containers().versions().publish
    endpoint().execute.return_value = response
    writer = GoogleTagManagerWriter(service, preview_enabled=True, writes_enabled=True, publish_enabled=True)
    with pytest.raises(RuntimeError):
        writer.publish_version("4", "5", "2", fingerprint="fp", confirm=True)
    assert endpoint.call_args.kwargs["fingerprint"] == "fp"


def test_operator_flow(tmp_path, monkeypatch):
    from mkt_measurement_ops import server

    store = JobStore(tmp_path / "db")
    job = store.create("demo")
    common = {
        "account_id": "1",
        "container_id": "2",
        "workspace_id": "3",
        "previous": {"id": "4", "fingerprint": "old"},
    }
    job.evidence = [
        dict(common, kind="gtm_workspace"),
        {"kind": "preview_verification", "passed": True},
        dict(common, kind="gtm_version", version_id="5", fingerprint="new"),
    ]
    job.state = S.PREVIEW_VERIFIED
    store.save(job)
    writer = Mock()
    before = {"containerVersionId": "4", "fingerprint": "old"}
    after = {"containerVersionId": "5", "fingerprint": "new"}
    writer.get_live_version.return_value = before
    monkeypatch.setattr(server, "_jobs", lambda: store)
    monkeypatch.setattr(server, "_gtm", lambda: writer)
    monkeypatch.setattr(server, "_gtm_writer", lambda: writer)
    publish = getattr(server.publish_measurement_job, "fn", server.publish_measurement_job)
    approve = getattr(server.approve_measurement_job, "fn", server.approve_measurement_job)
    assert approve(job.id, True)["status"] == "operator_required"
    with pytest.raises(PermissionError):
        operator(store, writer, job.id, "approve", lambda _: "ok")
    with pytest.raises(ValueError):
        publish(job.id, True)
    operator(store, writer, job.id, "approve", lambda _: "approve 1/2 4->5")
    writer.get_live_version.return_value = after
    with pytest.raises(ValueError):
        publish(job.id, True)
    writer.publish_version.assert_not_called()
    writer.get_live_version.side_effect = [before, after, after, after, before]
    publish(job.id, True)
    assert store.get(job.id).state == S.PUBLISHED
    operator(store, writer, job.id, "rollback", lambda _: "rollback 1/2 5->4")
    assert store.get(job.id).state == S.ROLLED_BACK
    assert writer.publish_version.call_count == 2
    with pytest.raises(ValueError):
        operator(store, writer, job.id, "rollback")


def test_readonly_token_cannot_be_used_for_writes(monkeypatch):
    for field in ("CLIENT_ID", "CLIENT_SECRET", "REFRESH_TOKEN"):
        monkeypatch.setenv("GTM_GOOGLE_" + field, "readonly")
        monkeypatch.delenv("GTM_WRITER_" + field, raising=False)
    monkeypatch.setenv("GTM_ENABLE_WRITES", "true")
    with pytest.raises(RuntimeError, match="GTM_WRITER_REFRESH_TOKEN"):
        GoogleTagManagerWriter.from_env()


def test_full_offline_demo(monkeypatch):
    import socket

    from mkt_measurement_ops.demo import run

    def forbid(*args, **kwargs):
        raise AssertionError("Network access during demo")

    monkeypatch.setattr(socket.socket, "connect", forbid)
    monkeypatch.setattr(socket, "getaddrinfo", forbid)
    report = run()
    assert report["simulation"] and report["restored"] == "4"
    assert report["monitor"]["live_version"] == "5"
    assert report["monitor"]["missing_events"] == []
    assert report["monitor"]["missing_or_paused"] == []
