"""Daily signal check. Missing data is a review signal, never a diagnosis."""

import argparse
import json
import re

from .ga4 import GA4ReadOnly
from .gtm import GoogleTagManagerReadOnly


def check(live, report, tags, events):
    if (
        report.metadata.data_loss_from_other_row
        or report.metadata.subject_to_thresholding
        or report.row_count > len(report.rows)
    ):
        raise RuntimeError("Incomplete or thresholded GA4 report")
    active = {str(t["tagId"]) for t in live.get("tag", []) if not t.get("paused")}
    counts = {row.dimension_values[0].value: int(row.metric_values[0].value) for row in report.rows}
    return {
        "live_version": live["containerVersionId"],
        "missing_or_paused": sorted(set(tags) - active),
        "page_views": counts.get("page_view", 0),
        "missing_events": sorted({e for e in events if not counts.get(e)}),
    }


def main():
    from google.analytics.data_v1beta.types import DateRange, Dimension, Metric, RunReportRequest

    parser = argparse.ArgumentParser()
    for key in ("account", "container", "property"):
        parser.add_argument(key)
    parser.add_argument("--tag", action="append", required=True)
    parser.add_argument("--event", action="append", required=True)
    args = parser.parse_args()
    if not all(re.fullmatch("[0-9]+", x) for x in [args.account, args.container, args.property, *args.tag]):
        parser.error("Use numeric IDs")
    try:
        live = GoogleTagManagerReadOnly.from_env().get_live_version(args.account, args.container)
        request = RunReportRequest(
            property="properties/" + args.property,
            date_ranges=[DateRange(start_date="3daysAgo", end_date="yesterday")],
            dimensions=[Dimension(name="eventName")],
            metrics=[Metric(name="eventCount")],
        )
        report = GA4ReadOnly.from_env()._client.run_report(request, timeout=60)
        data = check(live, report, args.tag, args.event)
    except Exception as exc:
        print(json.dumps({"status": "unknown", "error": type(exc).__name__}))
        return 2
    print(json.dumps(data))
    return int(bool(data["missing_or_paused"] or data["missing_events"] or not data["page_views"]))


if __name__ == "__main__":
    raise SystemExit(main())
