"""Only typed edits of existing workspace resources, with optimistic locking."""

import re
from copy import deepcopy


def revise(item, kind, value):
    candidate = deepcopy(item)
    if kind == "event" and item.get("type") == "gaawe" and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,39}", value):
        params = [p for p in candidate["parameter"] if p["key"] == "eventName"]
    elif kind == "constant" and item.get("type") == "c" and re.fullmatch(r"G-[A-Z0-9]+", value):
        params = [p for p in candidate["parameter"] if p["key"] == "value"]
    elif (
        kind == "link"
        and item.get("type") == "linkClick"
        and re.fullmatch(r"https://[A-Za-z0-9.-]+/[A-Za-z0-9_./-]*", value)
    ):
        params = [
            p
            for condition in candidate["filter"]
            if condition["type"] in ("equals", "startsWith")
            and any(x["key"] == "arg0" and x["value"] == "{{Click URL}}" for x in condition["parameter"])
            for p in condition["parameter"]
            if p["key"] == "arg1"
        ]
    else:
        raise ValueError("Unsupported edit or value")
    if len(params) != 1 or params[0].get("type") != "template" or "{{" in params[0]["value"]:
        raise ValueError("Expected one literal template")
    before = params[0]["value"]
    params[0]["value"] = value
    return before, candidate


def edit(writer, scope, kind, entity_id, value, expected, confirm):
    from .gtm import workspace_path

    if not re.fullmatch("[0-9]+", entity_id):
        raise ValueError("Numeric entity ID required")
    resource = {"event": "tags", "link": "triggers", "constant": "variables"}[kind]
    path = workspace_path(*scope) + "/" + resource + "/" + entity_id
    api = getattr(writer._service.accounts().containers().workspaces(), resource)()
    item = api.get(path=path).execute()
    if item.get("path") != path or not item.get("fingerprint"):
        raise ValueError("Invalid workspace response")
    before, body = revise(item, kind, value)
    result = {"path": path, "before": before, "after": value, "fingerprint": item["fingerprint"], "applied": False}
    if confirm is True and before != value:
        writer._ensure_writes()
        if expected != item["fingerprint"]:
            raise ValueError("Preview again before applying this edit")
        api.update(path=path, fingerprint=expected, body=body).execute()
        result["applied"] = True
    return result
