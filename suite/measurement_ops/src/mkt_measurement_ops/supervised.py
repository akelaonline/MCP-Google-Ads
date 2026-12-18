"""Small, typed Community editors. Never expose the underlying writer to other tools."""

import hashlib
import json
import re
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from .credentials import GOOGLE_TOKEN_URI, _read_private_token_data
from .gtm import EDIT_CONTAINERS_SCOPE, PUBLISH_SCOPE, workspace_path, version_path
from .edits import revise
from .pacing import request_builder

SCOPES = {
    "gtm_edit": EDIT_CONTAINERS_SCOPE,
    "gtm_publish": PUBLISH_SCOPE,
    "ga4_edit": "https://www.googleapis.com/auth/analytics.edit",
}


def _service(home, key):
    data = _read_private_token_data(home / (key + "-grant.json"))
    if data.get("scopes") != [SCOPES[key]] or data.get("token_uri") != GOOGLE_TOKEN_URI:
        raise PermissionError("Unexpected editor authorization")
    creds = Credentials.from_authorized_user_info(data, scopes=[SCOPES[key]])
    if key == "ga4_edit":
        return build("analyticsadmin", "v1beta", credentials=creds, cache_discovery=False).properties()
    return (
        build("tagmanager", "v2", credentials=creds, cache_discovery=False, requestBuilder=request_builder)
        .accounts()
        .containers()
    )


def ids(*values):
    if any(not re.fullmatch("[0-9]{1,24}", v) for v in values):
        raise ValueError("Expected numeric Google IDs")


def proposal(path, kind, before, after, state, expected, confirm, approve, service):
    data = {"operation": kind, "path": path, "before": before, "after": after}
    fingerprint = hashlib.sha256(json.dumps([data, state], sort_keys=True).encode()).hexdigest()
    result = dict(data, applied=False, fingerprint=fingerprint)
    if confirm is True and before != after:
        if expected != fingerprint:
            raise ValueError("Preview again. Target, change or current state differs.")
        if approve(service, kind, path, {"before": before, "after": after}) is not True:
            raise PermissionError("Local approval required")
        return result, True
    return result, False


def enable(server, home, editors, approve):
    if (
        not callable(approve)
        or set(editors) - SCOPES.keys()
        or ("gtm_publish" in editors and "gtm_edit" not in editors)
    ):
        raise PermissionError("Invalid editor profile")
    server.community_editors = tuple(editors)
    for key in editors:
        _service(home, key)  # validate the local grants before advertising tools

    if "gtm_edit" in editors:

        @server.mcp.tool()
        def gtm_edit_workspace(
            account_id: str,
            container_id: str,
            workspace_id: str,
            kind: str,
            entity_id: str,
            value: str,
            expected: str = "",
            confirm: bool = False,
        ) -> dict:
            """Preview an event name (event), GA4 ID (constant) or link URL (link). Pass the returned fingerprint as expected with confirm=true for local review. Draft only."""
            ids(account_id, container_id, workspace_id, entity_id)
            resource = {"event": "tags", "constant": "variables", "link": "triggers"}[kind]
            path = workspace_path(account_id, container_id, workspace_id) + "/" + resource + "/" + entity_id
            reader = server._gtm()._service.accounts().containers()
            item = getattr(reader.workspaces(), resource)().get(path=path).execute()
            if item.get("path") != path or not item.get("fingerprint"):
                raise ValueError("Invalid workspace response")
            before, body = revise(item, kind, value)
            result, apply = proposal(
                path,
                kind,
                before,
                value,
                item["fingerprint"],
                expected,
                confirm,
                approve,
                "Google Tag Manager · borrador",
            )
            if apply:
                api = getattr(_service(home, "gtm_edit").workspaces(), resource)()
                response = api.update(path=path, fingerprint=item["fingerprint"], body=body).execute(num_retries=0)
                result["applied"] = response.get("path") == path and revise(response, kind, value)[0] == value
            return result

    if "gtm_publish" in editors:

        @server.mcp.tool()
        def gtm_publish_version(
            account_id: str, container_id: str, version_id: str, expected: str = "", confirm: bool = False
        ) -> dict:
            """Preview publishing an existing GTM version to production. Review its contents first. Pass fingerprint as expected and confirm=true for separate local approval."""
            ids(account_id, container_id, version_id)
            path = version_path(account_id, container_id, version_id)
            reader = server._gtm()._service.accounts().containers().versions()

            def snapshot():
                target = reader.get(path=path).execute()
                live = reader.live(parent=path.split("/versions/")[0]).execute()
                if (
                    target.get("path") != path
                    or not target.get("fingerprint")
                    or not live.get("fingerprint")
                    or not live.get("path")
                ):
                    raise ValueError("Cannot verify version")
                return target, live

            target, live = snapshot()

            def summary(v):
                return {k: v.get(k) for k in ("path", "name", "fingerprint")}

            result, apply = proposal(
                path,
                "PUBLICAR EN PRODUCCIÓN",
                summary(live),
                summary(target),
                None,
                expected,
                confirm,
                approve,
                "Google Tag Manager",
            )
            if apply:
                if snapshot() != (target, live):
                    raise ValueError("Version changed. Preview again.")
                response = (
                    _service(home, "gtm_publish")
                    .versions()
                    .publish(path=path, fingerprint=target["fingerprint"])
                    .execute(num_retries=0)
                )
                result["applied"] = (
                    not response.get("compilerError") and response.get("containerVersion", {}).get("path") == path
                )
            return result

    if "ga4_edit" in editors:

        @server.mcp.tool()
        def ga4_edit(
            property_id: str, kind: str, value: str, resource_id: str = "", expected: str = "", confirm: bool = False
        ) -> dict:
            """Preview property_name, stream_name, create_key_event (once per event) or counting_method (ONCE_PER_EVENT/ONCE_PER_SESSION). resource_id for stream or counting only. Pass fingerprint as expected and confirm=true for local approval."""
            ids(property_id)
            parent = "properties/" + property_id
            if kind in ("stream_name", "counting_method"):
                ids(resource_id)
            elif resource_id or kind not in ("property_name", "create_key_event"):
                raise ValueError("Invalid GA4 target")
            field = "displayName"
            suffix = ""
            if kind == "create_key_event":
                if not re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,39}", value):
                    raise ValueError("Invalid event name")
                field = "eventName"
                suffix = "/keyEvents"
            elif kind == "counting_method":
                if value not in ("ONCE_PER_EVENT", "ONCE_PER_SESSION"):
                    raise ValueError("Invalid counting method")
                field = "countingMethod"
                suffix = "/keyEvents/" + resource_id
            else:
                if not value.isprintable() or not 1 <= len(value.strip()) <= 100 or value.strip() != value:
                    raise ValueError("Invalid display name")
                if kind == "stream_name":
                    suffix = "/dataStreams/" + resource_id
            path = parent + suffix

            def resource(api):
                if field != "displayName":
                    return api.keyEvents()
                return api.dataStreams() if suffix else api

            def current():
                api = resource(server._ga4_admin()._service.properties())
                if field == "eventName":
                    token = None
                    while True:
                        page = api.list(parent=parent, pageToken=token).execute()
                        if any(e.get("eventName") == value for e in page.get("keyEvents", [])):
                            raise ValueError("Key event already exists")
                        token = page.get("nextPageToken")
                        if not token:
                            return {}
                item = api.get(name=path).execute()
                if item.get("name") != path or field not in item:
                    raise ValueError("Cannot verify GA4 target")
                return item

            item = current()
            body = {field: value}
            if field == "eventName":
                body["countingMethod"] = "ONCE_PER_EVENT"
            result, apply = proposal(
                path,
                kind,
                item.get(field),
                body if not item else value,
                item,
                expected,
                confirm,
                approve,
                "Google Analytics 4",
            )
            if apply:
                if current() != item:
                    raise ValueError("GA4 changed. Preview again.")
                api = resource(_service(home, "ga4_edit"))
                req = (
                    api.create(parent=parent, body=body)
                    if not item
                    else api.patch(name=path, updateMask=field, body=body)
                )
                response = req.execute(num_retries=0)
                result["applied"] = all(response.get(k) == v for k, v in body.items()) and (
                    response.get("name", "").startswith(path + "/") if not item else response.get("name") == path
                )
            return result
