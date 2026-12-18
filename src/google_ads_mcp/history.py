"""Calendar-safe historical GAQL; never silently expand requested periods."""

from calendar import monthrange
from datetime import date


def months_before(day, count):
    year, month = divmod(day.year * 12 + day.month - 1 - count, 12)
    return date(year, month + 1, min(day.day, monthrange(year, month + 1)[1]))


def history_query(start_date, end_date, granularity, today):
    start = date.fromisoformat(start_date)
    end = date.fromisoformat(end_date)
    if start > end or end > today or start < months_before(today, 132):
        raise ValueError("Expected an ordered range within the last 11 years")
    if granularity not in ("auto", "day", "month"):
        raise ValueError("Choose auto, day or month")
    old = start < months_before(today, 37)
    if old and granularity == "day":
        raise ValueError(
            "Daily data unavailable beyond 37 months. Request whole months."
        )
    monthly = granularity == "month" or (old and granularity == "auto")
    if monthly and (start.day != 1 or end.day != monthrange(end.year, end.month)[1]):
        raise ValueError(
            "For monthly history use whole calendar months. Dates were not changed."
        )
    field = "month" if monthly else "date"
    first, last = (start, end.replace(day=1)) if monthly else (start, end)
    query = f"""SELECT campaign.id, campaign.name, customer.currency_code, segments.{field},
        metrics.clicks, metrics.impressions, metrics.cost_micros, metrics.conversions
        FROM campaign WHERE segments.{field} BETWEEN '{first}' AND '{last}'
        ORDER BY segments.{field}, campaign.id"""
    return ("month" if monthly else "day"), query
