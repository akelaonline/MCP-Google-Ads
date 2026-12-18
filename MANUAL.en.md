[← Google Ads MCP](README.en.md) · [Español](MANUAL.md)

# Manual Google Ads installation

Use this path to work from a Git checkout. For the desktop wizard, Tag Manager or Analytics, see [the setup guide](docs/START.md).

You need Git, Python 3.11+, an Ads account and a Google Cloud project with the Google Ads API enabled. Check [project access](https://developers.google.com/google-ads/api/docs/api-policy/access-levels) for production accounts. Follow [OAuth setup](docs/SETUP.md) for the desktop client and refresh token. Keep credentials private.

## Step 1 — Install

On macOS and Linux

```bash
git clone https://github.com/akelaonline/MCP-Google-Ads.git
cd MCP-Google-Ads
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

Windows PowerShell

```powershell
git clone https://github.com/akelaonline/MCP-Google-Ads.git
cd MCP-Google-Ads
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

## Step 2 — Create your `.env`

Only create `.env` if it does not exist yet.

- macOS / Linux · `cp -n .env.example .env`
- PowerShell · `if (!(Test-Path .env)) { Copy-Item .env.example .env }`

Configure at least:

```dotenv
GOOGLE_ADS_MCP_READ_ONLY=true
GOOGLE_ADS_CLIENT_ID=
GOOGLE_ADS_CLIENT_SECRET=
GOOGLE_ADS_REFRESH_TOKEN=
GOOGLE_ADS_LOGIN_CUSTOMER_ID=
```

`GOOGLE_ADS_DEVELOPER_TOKEN` is optional and may stay empty (see [`docs/SETUP.md`](docs/SETUP.md)).

For production with several accounts, use an explicit allowlist:

```dotenv
GOOGLE_ADS_MCP_ALLOWED_CUSTOMER_IDS=123-456-7890,987-654-3210
GOOGLE_ADS_MCP_REQUIRE_CUSTOMER_ALLOWLIST=true
```

> **Never commit `.env` to GitHub.**

## Step 3 — Verify locally

```bash
python scripts/validate_local.py
```

Look for `LOCAL VALIDATION GREEN`. This checks the local software. Verify Google access in step 5.

## Step 4 — Connect Claude Desktop / Claude Code

Use the **absolute path to the virtualenv Python**, not a generic `python`:

```json
{
  "mcpServers": {
    "google-ads": {
      "command": "/absolute/path/MCP-Google-Ads/.venv/bin/python",
      "args": ["-m", "google_ads_mcp.server"],
      "env": {
        "GOOGLE_ADS_MCP_ENV_FILE": "/absolute/path/MCP-Google-Ads/.env"
      }
    }
  }
}
```

Restart the MCP client after changing configuration.

Client guide: [`docs/CLIENTS.md`](docs/CLIENTS.md).

## Step 5 — First test: read-only

Start conservatively:

```dotenv
GOOGLE_ADS_MCP_READ_ONLY=true
```

Then ask:

```text
List my accessible Google Ads customer IDs.
```

Then:

```text
Show campaign performance for the last 7 days.
```

If that works, connection, OAuth and Google Ads access are working without allowing mutations.

## Step 6 — First safe write

When you want to test writes:

```dotenv
GOOGLE_ADS_MCP_READ_ONLY=false
GOOGLE_ADS_MCP_AUTO_APPROVE=false
GOOGLE_ADS_MCP_AUTO_APPROVE_SPEND=false
GOOGLE_ADS_MCP_AUTO_APPROVE_DESTRUCTIVE=false
GOOGLE_ADS_MCP_AUTO_APPROVE_SENSITIVE=false
```

Ask for a reversible change:

```text
Propose renaming this test campaign.
Do not confirm the change.
```

Expect:

```text
status: pending_confirmation
pending_action_id: ...
```

Then choose:

```text
Confirm <pending_action_id>
```

or:

```text
Cancel <pending_action_id>
```

---

## Safety by default

### Read-only kill switch

```dotenv
GOOGLE_ADS_MCP_READ_ONLY=true
```

Reporting, GAQL and audit inspection remain available, while writes and confirmations are blocked.

### MCC / customer isolation

One MCC credential can reach many accounts. The server validates customer IDs and resource references before contacting Google.

It also filters hierarchy surfaces:

- `customer_client`
- `customer_client_link`
- `customer_manager_link`

And inspects cross-customer references even inside protobuf maps, `Struct`, lists and nested messages.

### Risk classes

| Class | Examples | Recommended behavior |
|---|---|---|
| `standard` | preparation/admin without immediate delivery impact | human confirmation |
| `spend` | budget, bidding, keywords, targeting, live assets | mandatory human confirmation |
| `destructive` | remove/unlink | mandatory human confirmation |
| `sensitive` | access, billing, Customer Match, links | mandatory human confirmation |

### Durable pending actions

Pending proposals live in SQLite and replay arguments are encrypted with Fernet.

```dotenv
GOOGLE_ADS_MCP_PENDING_ENCRYPTION_KEY=<fernet-key>
```

If the key is missing or corrupt, the system **fails closed** and does not execute the mutation.

More detail: [`docs/SAFETY.md`](docs/SAFETY.md).

---

## Capabilities

| Domain | Coverage |
|---|---|
| **Accounts & MCC** | discovery, hierarchy, manager/client links, users, roles, invitations |
| **Reporting** | campaigns, ad groups, ads, keywords, search terms, devices, geo, assets, audiences, shopping, impression share, change history, GAQL |
| **Campaigns** | Search, Standard Shopping, Performance Max, Demand Gen, App Campaigns, Dynamic Search Ads, Smart Campaigns |
| **Budgets & bidding** | budgets, Manual CPC, Max Clicks/Conversions/Value, Target CPA/ROAS/Impression Share, portfolio bidding |
| **Ads & assets** | RSA, Responsive Display, Demand Gen, images, video, calls, sitelinks, callouts, snippets, promotions, WhatsApp, lead forms, price, location, app/deep link |
| **Keywords & targeting** | lifecycle, bids, match types, negatives, location/language/device/audience/topic, placements, schedules, tracking URLs |
| **Audiences** | remarketing, UserList, Customer Match, Audience, CustomAudience, CustomInterest |
| **Conversions & goals** | actions, offline/call/enhanced uploads, GDPR consent, adjustments, value rules, unified goals |
| **Performance Max** | campaign + asset groups + assets + signals + listing filters + previews |
| **Experiments** | lifecycle, arms, schedule, promote, graduate, end, traffic splits |
| **Batch / Smart Bidding** | Batch Jobs, seasonality adjustments, data exclusions |
| **Billing & links** | billing setup, invoices, account budgets, ProductLink, DataLink, YouTube/app analytics |
| **Planning / specialist** | Keyword Planner, Reach Planner, Local Services, Identity, Incentives, SKAd visibility, YouTube upload |
| **Access-controlled** | Audience Insights, Benchmarks, Creator Insights, Asset Generation closed beta |
| **Merchant Center** *(beta)* | account status & diagnostics, product catalog + issues, product create/remove, feeds/datasources, MCQL reporting |

Historical API v25 reference in [`docs/V25_SERVICE_COVERAGE.md`](docs/V25_SERVICE_COVERAGE.md).

---

## Merchant Center (beta)

Besides Google Ads, the MCP can talk directly to the **Merchant API** (the
replacement for Content API for Shopping, which Google shut down in August
2026): account status, diagnostics for disapproved/ineligible products,
product create/remove, data source (feed) management, and MCQL reporting -
all through the same propose/confirm safety model as every other write.

- Reuses the same Google Ads OAuth client: generate the refresh token with
  `python -m google_ads_mcp.auth --generate-refresh-token --include-merchant-center`
  (or set `GOOGLE_MERCHANT_CENTER_REFRESH_TOKEN` separately if Merchant
  Center lives on a different Google account).
- Optional: `GOOGLE_MERCHANT_CENTER_ID` as the default account.
- Typical tools: `list_merchant_center_product_issues` (disapproved/
  ineligible products and why), `get_merchant_center_product_performance`,
  `list_merchant_center_datasources`, `insert_merchant_center_product`,
  `remove_merchant_center_product`.

---

## Built for agencies and consultants

This project was built for workflows where **marketing, data, and operations need to happen together**.

- Review an MCC without jumping between interfaces.
- Move from report to optimization in the same conversation.
- Prepare complete campaigns and keep everything PAUSED for review.
- Apply negatives from Search Terms without copy/paste.
- Research with Keyword Planner from Claude.
- Operate Conversions, Customer Match, PMax and Experiments.
- Keep a trace of what AI proposed and what a human approved.

It does not replace specialist judgment. **It gives specialists more leverage.**

---

## Updating an existing installation

Keep your `.env`, audit database and encryption key. On Windows use the activation command from step 1.

```bash
cd MCP-Google-Ads
git fetch origin
git pull --ff-only origin main
source .venv/bin/activate
python -m pip install -e ".[dev]"
python scripts/validate_local.py
```

Full procedure: [`docs/UPDATE_LOCAL.md`](docs/UPDATE_LOCAL.md).

---

## Quick troubleshooting

| Problem | Check first |
|---|---|
| `ModuleNotFoundError: google_ads_mcp` | Claude is using another Python; point to absolute `.venv/bin/python` |
| No accounts appear | OAuth / API enabled + access level on the Cloud project / Login Customer ID |
| `USER_PERMISSION_DENIED` | OAuth identity permissions and correct MCC |
| A write does not execute | it is probably `pending_confirmation` — expected behavior |
| Every write is blocked | check `GOOGLE_ADS_MCP_READ_ONLY=true` |
| Customer blocked | check allowlist; do not widen it without validating the intended account |
| Pending action disappears after restart | persist `audit.db` and the same Fernet key |

Full guide: [`docs/SETUP.md#troubleshooting`](docs/SETUP.md#troubleshooting).

---

## Documentation

| Document | Purpose |
|---|---|
| [`docs/SETUP.md`](docs/SETUP.md) | installation, credentials, OAuth, troubleshooting |
| [`docs/CLIENTS.md`](docs/CLIENTS.md) | Claude Desktop, Claude Code and other MCP clients |
| [`docs/TOOLS.md`](docs/TOOLS.md) | operational tool index |
| [`docs/SAFETY.md`](docs/SAFETY.md) | confirmations, risks, isolation and audit |
| [`docs/EXAMPLES.md`](docs/EXAMPLES.md) | conversations and ready-to-use queries |
| [`docs/V25_SERVICE_COVERAGE.md`](docs/V25_SERVICE_COVERAGE.md) | service-by-service API v25 coverage |
| [`docs/VALIDATION_CHECKLIST.md`](docs/VALIDATION_CHECKLIST.md) | validation before production |
| [`docs/RELEASE_0.18.1.md`](docs/RELEASE_0.18.1.md) | corrective candidate (offline) |
| [`docs/RELEASE_0.17.1.md`](docs/RELEASE_0.17.1.md) | previous release (first half of the mutate_atomic fix) |
| [`docs/RELEASE_0.17.0.md`](docs/RELEASE_0.17.0.md) | previous release (Merchant Center) |
| [`CHANGELOG.md`](CHANGELOG.md) | complete history |
| [`docs/FAQ.md`](docs/FAQ.md) | frequently asked questions |
