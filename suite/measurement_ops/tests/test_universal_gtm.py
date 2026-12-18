from unittest.mock import MagicMock

import pytest

from mkt_measurement_ops import server
from mkt_measurement_ops.container_detection import inspect_container
from mkt_measurement_ops.registry import SiteRegistry

SCRIPT = '<script async src="https://www.googletagmanager.com/gtm.js?id=GTM-ABC1"></script>'
INLINE = """<script>j.src='https://www.googletagmanager.com/gtm.js?id='+i; load('GTM-ABC1')</script>"""
FRAME = '<noscript><iframe src="https://www.googletagmanager.com/ns.html?id=GTM-ABC1"></iframe></noscript>'


@pytest.mark.parametrize(
    "html,status",
    [
        (SCRIPT, "script_observed"),
        (SCRIPT.replace("<script ", '<script type="text/plain" '), "not_observed"),
        (INLINE, "inline_only"),
        (INLINE + SCRIPT + FRAME, "script_observed"),
        (FRAME, "fallback_only"),
        (SCRIPT * 2, "possible_duplicate"),
        (INLINE * 2, "possible_duplicate"),
        (SCRIPT + SCRIPT.replace("ABC1", "DEF2"), "multiple_containers"),
        ("<!-- " + SCRIPT + " --> example GTM-ABC1", "not_observed"),
        ("<template>" + SCRIPT + "</template>", "not_observed"),
        (SCRIPT.replace("www.googletagmanager.com", "proxy.example.com"), "not_observed"),
    ],
)
def test_signals(html, status):
    result = inspect_container(html)
    assert result["status"] == status
    assert not result["delivery_verified"]
    if status == "not_observed":
        assert not result["ids"]


def test_generic(monkeypatch):
    monkeypatch.setattr(server, "registry", SiteRegistry())
    server.register_site.fn("example", "example.org")
    assert server.site_deployment_plan.fn("example")["mode"] == "manual"


@pytest.mark.parametrize("snippet", [SCRIPT, INLINE, "", FRAME, SCRIPT * 2, SCRIPT.replace("ABC1", "DEF2")])
def test_snippet(monkeypatch, snippet):
    client = MagicMock()
    monkeypatch.setattr(server, "_gtm", lambda: client)
    containers = client._service.accounts.return_value.containers.return_value
    path = "accounts/1/containers/2"
    meta = dict(path=path, publicId="GTM-ABC1", usageContext=["web"])
    containers.get.return_value.execute.return_value = meta
    containers.snippet.return_value.execute.return_value = {"snippet": snippet, "containerConfig": "omit"}
    if snippet in (SCRIPT, INLINE):
        data = server.gtm_get_web_snippet.fn("1", "2", "GTM-ABC1")
        assert data == dict(public_id="GTM-ABC1", snippet=snippet, installation_performed=False)
    else:
        with pytest.raises(ValueError):
            server.gtm_get_web_snippet.fn("1", "2", "GTM-ABC1")
    containers.snippet.assert_called_once_with(path=path)
    meta["usageContext"] = ["server"]
    with pytest.raises(ValueError):
        server.gtm_get_web_snippet.fn("1", "2", "GTM-ABC1")
    assert containers.snippet.call_count == 1


@pytest.mark.parametrize(
    "html,url", [(FRAME, "https://example.org"), (SCRIPT * 2, "https://example.org"), (SCRIPT, "https://elsewhere.org")]
)
def test_no_auto_link(monkeypatch, html, url):
    monkeypatch.setattr(server, "registry", SiteRegistry())
    server.register_site.fn("example", "example.org")
    audit = MagicMock()
    audit.audit.return_value = {
        "pages": [{"url": url, "gtm_evidence": inspect_container(html)}],
        "tracking": {"gtm_ids": ["GTM-ABC1"]},
    }
    monkeypatch.setattr(server, "_web_auditor", lambda: audit)
    gtm = MagicMock()
    monkeypatch.setattr(server, "_gtm", gtm)
    assert not server.onboard_site_measurement.fn("example")["site"]["google"]["gtm_container_id"]
    gtm.assert_not_called()


@pytest.mark.parametrize("platform,mode", [("astro", "manual"), ("wordpress", "wordpress_mcp")])
def test_specialized(monkeypatch, platform, mode):
    monkeypatch.setattr(server, "registry", SiteRegistry())
    server.register_site.fn(
        "example",
        "example.org",
        platform,
        mode,
        wordpress_endpoint="https://example.org/mcp",
        gtm_public_id="GTM-ABC1234",
    )
    assert "GTM-ABC1234" in str(server.site_deployment_plan.fn("example"))
