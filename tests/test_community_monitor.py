from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from google_ads_mcp.monitor import analyze, audit, validate

CID = "1234567890"
RULE = {"currency": "USD", "daily_limit": "20", "zero_conversion_floor": "5"}
ROW = {
    "customer": {"currency_code": "USD"},
    "campaign": {"id": "42"},
    "metrics": {"cost_micros": "10000001", "conversions": 0},
}


def test_alerts():
    data = analyze(
        [ROW, dict(ROW, metrics={"cost_micros": 10000000, "conversions": 0.5})], RULE
    )
    assert data["spend"] == "20.000001"
    assert len(data["alerts"]) == 2
    assert analyze([], RULE)["status"] == "no_data"
    with pytest.raises(ValueError):
        analyze([ROW], dict(RULE, currency="EUR"))


@pytest.mark.parametrize("bad", [0, -1, "NaN", "Infinity"])
def test_bad_config(bad):
    with pytest.raises(ValueError):
        validate({CID: dict(RULE, daily_limit=bad)})


def test_scope_first_and_partial_error():
    client = Mock()
    settings = SimpleNamespace(
        read_only=True, require_customer_allowlist=True, allowed_customer_ids={CID}
    )
    ctx = SimpleNamespace(client=client, settings=settings)
    plan = {CID: RULE, "2222222222": RULE}
    with pytest.raises(PermissionError):
        audit(ctx, plan)
    client.search.assert_not_called()
    settings.allowed_customer_ids = set(plan)
    client.search.side_effect = [RuntimeError("private"), [ROW]]
    result = audit(ctx, plan)
    assert result[CID] == {"status": "error", "type": "RuntimeError"}
    assert result["2222222222"]["status"] == "ok"
    settings.read_only = False
    with pytest.raises(PermissionError):
        audit(ctx, plan)
