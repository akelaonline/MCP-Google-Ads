"""Self-contained rehearsal using the actual GTM v2 SDK with an in-memory transport."""

import json
import os

from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from googleapiclient.discovery import build
from httplib2 import Response

from .gtm import GoogleTagManagerWriter
from .jobs import JobStore
from .monitor import check
from .registry import SiteRegistry
from .release import operator


class DemoTransport:
    def __init__(self):
        self.live = "4"
        self.version = {"4": {"containerVersionId": "4", "fingerprint": "baseline"}}
        self.tag = {
            "tagId": "7",
            "type": "gaawe",
            "path": "accounts/1/containers/2/workspaces/3/tags/7",
            "parameter": [{"key": "eventName", "value": "old_click", "type": "template"}],
            "fingerprint": "initial",
        }
        self.published = []

    def request(self, uri, method="GET", body=None, **kwargs):
        url = urlsplit(uri)
        root = "/tagmanager/v2/accounts/1/containers/2/"
        if not url.path.startswith(root):
            raise AssertionError(url.path)
        route = url.path[len(root) :]
        fp = parse_qs(url.query).get("fingerprint")
        if route == "versions:live" and method == "GET":
            response = self.version[self.live]
        elif route == "workspaces" and method == "POST":
            response = {"workspaceId": "3"}
        elif route == "workspaces/3/tags/7" and method in ("GET", "PUT"):
            if method == "PUT":
                if fp != [self.tag["fingerprint"]]:
                    raise AssertionError("Tag drift")
                self.tag = json.loads(body)
                self.tag["fingerprint"] = "changed"
            response = self.tag
        elif route == "workspaces/3/status" and method == "GET":
            response = {"workspaceChange": [{"tag": self.tag}]}
        elif route == "workspaces/3:quick_preview" and method == "POST":
            response = {"containerVersion": {"tag": [self.tag]}}
        elif route == "workspaces/3:create_version" and method == "POST":
            self.version["5"] = {"containerVersionId": "5", "fingerprint": "edited", "tag": [self.tag]}
            response = {"containerVersion": self.version["5"]}
        elif route in ("versions/4:publish", "versions/5:publish") and method == "POST":
            version = route.split("/")[1].split(":")[0]
            if fp != [self.version[version]["fingerprint"]]:
                raise AssertionError("Version drift")
            self.live = version
            self.published.append(version)
            response = {"containerVersion": self.version[version]}
        else:
            raise AssertionError((method, route))
        return Response({"status": "200"}), json.dumps(response).encode()


def run():
    os.environ.setdefault("FASTMCP_CHECK_FOR_UPDATES", "off")
    from . import server
    from google.analytics.data_v1beta.types import RunReportResponse

    http = DemoTransport()
    service = build("tagmanager", "v2", http=http, static_discovery=True, cache_discovery=False)
    writer = GoogleTagManagerWriter(service, preview_enabled=True, writes_enabled=True, publish_enabled=True)
    opportunities = dict.fromkeys(
        "lead_forms newsletter_forms signup_forms whatsapp_links phone_links email_links download_links".split(), 0
    )
    site = SimpleNamespace(audit=lambda *a, **k: {"tracking": {}, "opportunities": opportunities, "pages_scanned": 1})

    def call(name, *args, **kwargs):
        tool = getattr(server, name)
        return getattr(tool, "fn", tool)(*args, **kwargs)

    with TemporaryDirectory() as root:
        db = Path(root) / "demo.sqlite"
        store = JobStore(db)
        with patch.multiple(
            server,
            registry=SiteRegistry(db_path=db),
            _jobs=lambda: store,
            _gtm=lambda: writer,
            _gtm_writer=lambda: writer,
            _web_auditor=lambda: site,
        ):
            call("register_site", "demo", "example.org", "static", "manual", gtm_account_id="1", gtm_container_id="2")
            job = call("start_measurement_job", "demo")["job"]["id"]
            call("create_job_workspace", job)
            args = (job, "event", "7", "demo_click")
            preview = call("edit_measurement_entity", *args)
            call("edit_measurement_entity", *args, expected_fingerprint=preview["fingerprint"], confirm=True)
            prepared = call("prepare_gtm_job", job)
            if prepared["preview"]["containerVersion"]["tag"][0]["parameter"][0]["value"] != "demo_click":
                raise AssertionError("Wrong preview")
            call("record_preview_verification", job, True, ["synthetic preview"], confirm=True)
            call("create_measurement_version", job, "demo")
            operator(store, writer, job, "approve", lambda _: "approve 1/2 4->5")
            call("publish_measurement_job", job, confirm=True)
            report = RunReportResponse(
                row_count=2,
                rows=[
                    {"dimension_values": [{"value": event}], "metric_values": [{"value": "1"}]}
                    for event in ("page_view", "demo_click")
                ],
            )
            signals = check(writer.get_live_version("1", "2"), report, ["7"], ["demo_click"])
            operator(store, writer, job, "rollback", lambda _: "rollback 1/2 5->4")
            if http.published != ["5", "4"] or store.get(job).state.value != "rolled_back":
                raise AssertionError("Restore failed")
            return {"simulation": True, "monitor": signals, "restored": http.live}


def main():
    print(json.dumps(run(), indent=2))


if __name__ == "__main__":
    main()
