"""One local read-only run. Schedule externally; never propose or mutate."""

import argparse
import json
import re
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from .config import load_settings
from .context import build_context

QUERY = """SELECT customer.currency_code, campaign.id, campaign.status,
metrics.cost_micros, metrics.conversions FROM campaign
WHERE segments.date DURING YESTERDAY"""


def validate(plan):
    if not isinstance(plan, dict) or not plan:
        raise ValueError("Specify at least one account")
    for cid, rule in plan.items():
        if not re.fullmatch(r"[0-9]{10}", cid) or not isinstance(rule, dict):
            raise ValueError("Invalid account or rule")
        if set(rule) != {"currency", "daily_limit", "zero_conversion_floor"}:
            raise ValueError("Expected currency, daily_limit and zero_conversion_floor")
        if not re.fullmatch("[A-Z]{3}", str(rule["currency"])):
            raise ValueError("Expected ISO currency code")
        for key in ("daily_limit", "zero_conversion_floor"):
            value = Decimal(str(rule[key]))
            if not value.is_finite() or value <= 0:
                raise ValueError("Thresholds must be positive finite amounts")


def analyze(rows, rule):
    spend = Decimal(0)
    alerts = []
    for row in rows:
        if row["customer"]["currency_code"] != rule["currency"]:
            raise ValueError("Currency mismatch")
        metrics = row["metrics"]
        cost = Decimal(str(metrics["cost_micros"])) / 1_000_000
        spend += cost
        if cost >= Decimal(str(rule["zero_conversion_floor"])) and not Decimal(
            str(metrics["conversions"])
        ):
            alerts.append(
                {
                    "campaign": str(row["campaign"]["id"]),
                    "cost": str(cost),
                    "review": "check_attribution_delay_tracking_and_search_terms",
                }
            )
    if spend > Decimal(str(rule["daily_limit"])):
        alerts.append({"review": "above_account_threshold_review_shared_budgets"})
    return {
        "spend": str(spend),
        "currency": rule["currency"],
        "campaigns": len(rows),
        "alerts": alerts,
        "status": "ok" if rows else "no_data",
    }


def audit(ctx, plan):
    validate(plan)
    cfg = ctx.settings
    if (
        not cfg.read_only
        or not cfg.require_customer_allowlist
        or not set(plan) <= cfg.allowed_customer_ids
    ):
        raise PermissionError("Strict read-only profile and in-scope accounts required")
    result = {}
    for cid, rule in plan.items():
        try:
            result[cid] = analyze(ctx.client.search(cid, QUERY), rule)
        except Exception as exc:  # noqa: BLE001 - isolate provider failures per account
            result[cid] = {"status": "error", "type": type(exc).__name__}
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("plan", type=Path)
    plan = json.loads(parser.parse_args().plan.read_text(encoding="utf-8"))
    validate(plan)
    settings = load_settings()
    if not settings.read_only or not settings.require_customer_allowlist:
        parser.error("Require strict read-only settings")
    result = audit(build_context(), plan)
    print(
        json.dumps(
            {
                "run_utc": datetime.now(UTC).isoformat(),
                "window": "YESTERDAY per account",
                "accounts": result,
            }
        )
    )
    if any(item["status"] != "ok" for item in result.values()):
        return 2
    return int(any(item["alerts"] for item in result.values()))


if __name__ == "__main__":
    raise SystemExit(main())
