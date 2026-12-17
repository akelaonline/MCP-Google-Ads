import json
from datetime import date
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from conftest import FakeAuditLog, FakeMcp
from google.ads.googleads.v26.services.types.google_ads_service import GoogleAdsRow

from google_ads_mcp.client import _row_to_dict
from google_ads_mcp.errors import GoogleAdsMcpError
from google_ads_mcp.history import history_query, months_before
from google_ads_mcp.safety import SafetyLayer
from google_ads_mcp.tools import data_manager, reporting
from google_ads_mcp.write_tools import WRITE_TOOLS

TOOL = "upload_conversion_data_manager"
ARGS = {
    "customer_id": "1234567890",
    "conversion_action_id": "77",
    "transaction_id": "demo-1",
    "conversion_date_time": "2025-02-02T02:31:00-03:00",
    "conversion_value": 4.23,
    "currency_code": "EUR",
    "ad_user_data_consent": "CONSENT_GRANTED",
    "ad_personalization_consent": "CONSENT_DENIED",
    "gclid": "fake-click",
}


@pytest.fixture
def event(monkeypatch):
    client = Mock(spec=["assert_customer_allowed", "search"])
    client.assert_customer_allowed.return_value = ARGS["customer_id"]
    client.search.return_value = [
        _row_to_dict(
            GoogleAdsRow(
                conversion_action={"type_": "UPLOAD_CLICKS", "status": "ENABLED"}
            )
        )
    ]
    safety = SafetyLayer(
        auto_approve=True,
        auto_approve_sensitive=True,
        ttl_minutes=3,
        audit_log=FakeAuditLog(),
    )
    ctx = SimpleNamespace(
        client=client,
        settings=SimpleNamespace(login_customer_id="1111111111"),
        safety=safety,
    )
    dm = Mock()
    dm.request.return_value = {
        "requestId": "demo",
        "fieldWarnings": [{"private": "redacted"}],
    }
    monkeypatch.setattr(data_manager, "DataManagerClient", lambda _: dm)
    mcp = FakeMcp()
    data_manager.register(mcp, ctx)
    return mcp.registered[TOOL], ctx, dm


def test_preview_and_confirmation(event):
    tool, ctx, dm = event
    proposal = tool(**ARGS, email_sha256="B" * 64)
    assert TOOL in WRITE_TOOLS and proposal["risk_level"] == "sensitive"
    assert "fake-click" not in json.dumps(proposal)
    assert "B" * 64 not in json.dumps(proposal)
    dm.request.assert_not_called()
    result = ctx.safety.confirm(proposal["pending_action_id"])["result"]
    assert result["validate_only"] and result["field_warning_count"] == 1
    assert "redacted" not in json.dumps(result)
    assert dm.request.call_args.args == ("POST", "events:ingest")
    body = dm.request.call_args.kwargs["body"]
    assert body["validateOnly"] and body["encoding"] == "HEX"
    assert body["events"][0]["eventTimestamp"] == "2025-02-02T05:31:00Z"
    assert body["events"][0]["userData"]["userIdentifiers"] == [
        {"emailAddress": "b" * 64}
    ]
    assert body["destinations"][0]["loginAccount"]["accountId"] == "1111111111"
    assert (
        body["destinations"][0]["operatingAccount"]["accountId"] == ARGS["customer_id"]
    )


@pytest.mark.parametrize(
    "change",
    [
        {"gbraid": "fake"},
        {"gclid": None},
        {"currency_code": "usd"},
        {"ad_user_data_consent": "CONSENT_DENIED"},
        {"conversion_value": float("nan")},
        {"conversion_date_time": "2025-01-01"},
        {"phone_sha256": "not-hashed"},
        {"transaction_id": ""},
    ],
)
def test_invalid(event, change):
    tool, _, dm = event
    with pytest.raises(ValueError):
        tool(**(ARGS | change))
    dm.request.assert_not_called()


def test_access_and_action(event):
    tool, ctx, dm = event
    ctx.client.assert_customer_allowed.side_effect = PermissionError
    with pytest.raises(PermissionError):
        tool(**ARGS)
    ctx.client.assert_customer_allowed.side_effect = None
    ctx.client.search.return_value = [{"conversion_action": {"type_": 7, "status": 3}}]
    proposal = tool(**ARGS)
    with pytest.raises((ValueError, GoogleAdsMcpError)):
        ctx.safety.confirm(proposal["pending_action_id"])
    dm.request.assert_not_called()


def test_live_contract_mock(event):
    tool, ctx, dm = event
    proposal = tool(
        **(ARGS | {"gclid": None, "phone_sha256": "f" * 64, "validate_only": False})
    )
    result = ctx.safety.confirm(proposal["pending_action_id"])
    assert result["result"]["processing_status"] == "submitted"
    assert dm.request.call_args.kwargs["body"]["validateOnly"] is False


TODAY = date(2026, 12, 17)


def test_boundary_and_leap():
    assert months_before(date(2024, 3, 31), 1) == date(2024, 2, 29)
    assert history_query("2023-11-17", "2023-11-19", "auto", TODAY)[0] == "day"
    resolution, q = history_query("2022-01-01", "2024-02-29", "auto", TODAY)
    assert resolution == "month" and "segments.date" not in q
    assert "segments.month BETWEEN '2022-01-01' AND '2024-02-01'" in q


@pytest.mark.parametrize(
    ("start", "end", "grain"),
    [
        ("2023-11-16", "2023-11-30", "auto"),
        ("2010-01-01", "2010-12-31", "auto"),
        ("2020-01-01", "2020-12-31", "day"),
        ("2025-05-01", "2025-05-22", "month"),
        ("2026-12-18", "2026-12-20", "day"),
    ],
)
def test_bad_history(start, end, grain):
    with pytest.raises(ValueError):
        history_query(start, end, grain, TODAY)


def test_history_tool():
    mcp = FakeMcp()
    client = Mock(spec=["assert_customer_allowed", "search"])
    client.search.side_effect = [[{"customer": {"time_zone": "UTC"}}], []]
    reporting.register(mcp, SimpleNamespace(client=client))
    result = mcp.registered["get_campaign_history"](
        "1234567890", "2024-01-01", "2024-01-31", "month"
    )
    assert result["resolution"] == "month" and result["row_count"] == 0
