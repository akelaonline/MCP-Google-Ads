"""Data Manager v1 single-event contract for web-originated offline conversions."""

import math
import re
from datetime import UTC, datetime

from .errors import GoogleAdsMcpError


def event_body(
    destination,
    *,
    transaction_id,
    timestamp,
    currency,
    amount,
    gclid,
    gbraid,
    wbraid,
    email_sha256,
    phone_sha256,
    user_consent,
    ads_consent,
    validate_only,
):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", transaction_id):
        raise ValueError("Use an opaque, stable 1-64 character transaction ID")
    if (
        not re.fullmatch(r"[A-Z]{3}", currency)
        or not math.isfinite(amount)
        or amount < 0
    ):
        raise ValueError("Use an ISO currency code and finite nonnegative value")
    moment = datetime.fromisoformat(timestamp)
    if moment.tzinfo is None or moment > datetime.now(UTC):
        raise ValueError("Provide a past conversion timestamp including timezone")
    if user_consent != "CONSENT_GRANTED" or ads_consent not in {
        "CONSENT_GRANTED",
        "CONSENT_DENIED",
    }:
        raise ValueError(
            "Explicit ad user data permission and personalization choice required"
        )
    event = {
        "transactionId": transaction_id,
        "eventTimestamp": moment.astimezone(UTC).isoformat().replace("+00:00", "Z"),
        "currency": currency,
        "conversionValue": amount,
        "eventSource": "WEB",
    }
    ids = {
        key: value
        for key, value in (("gclid", gclid), ("gbraid", gbraid), ("wbraid", wbraid))
        if value is not None
    }
    if len(ids) > 1 or any(
        not re.fullmatch(r"[a-zA-Z0-9._~-]+", x) for x in ids.values()
    ):
        raise ValueError("Provide at most one valid click identifier")
    if ids:
        event["adIdentifiers"] = ids
    identifiers = []
    for kind, digest in (("emailAddress", email_sha256), ("phoneNumber", phone_sha256)):
        if digest is not None:
            if not re.fullmatch(r"[a-fA-F0-9]{64}", digest):
                raise ValueError("Only locally normalized SHA-256 hex digests accepted")
            identifiers.append({kind: digest.lower()})
    if identifiers:
        event["userData"] = {"userIdentifiers": identifiers}
    elif not ids:
        raise ValueError("A click identifier or hashed lead identifier is required")
    return {
        "destinations": [destination],
        "events": [event],
        "validateOnly": validate_only,
        "encoding": "HEX",
        "consent": {"adUserData": user_consent, "adPersonalization": ads_consent},
    }


def submit(dm, body):
    try:
        result = dm.request("POST", "events:ingest", body=body)
    except (GoogleAdsMcpError, ValueError):
        raise GoogleAdsMcpError(
            "Data Manager ingestion failed or uncertain. Reconcile before retrying."
        ) from None
    request_id = result.get("requestId")
    if not request_id and not body["validateOnly"]:
        raise GoogleAdsMcpError(
            "Missing Data Manager request ID. Reconcile before retrying."
        )
    return {
        "request_id": request_id,
        "field_warning_count": len(result.get("fieldWarnings") or []),
        "validate_only": body["validateOnly"],
        "processing_status": "validation_only" if body["validateOnly"] else "submitted",
    }
