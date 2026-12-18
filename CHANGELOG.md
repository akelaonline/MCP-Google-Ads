# Changelog

Google Ads MCP follows Semantic Versioning. Detailed release notes for production releases live in `docs/RELEASE_X.Y.Z.md`.

## Unreleased

### 0.20.0 preview
- New Community profiles can opt into local approval for Ads, GTM workspace changes and GA4 Admin edits. Publishing an existing GTM version requires a separate grant and confirmation. See [supported changes](docs/EDITORS.md).
- Existing profiles retain their launchers and permissions. Do not use an older editor for supervised operations.

### Added
- Guided community installer, offline GTM rehearsal, local scheduled alert runner, calendar-aware campaign history and confirmation-only Data Manager web conversions (validation by default).
- Optional isolated Measurement Ops provider with guarded workspace edits, local version approvals and rollback. Local Ads and measurement monitors support opt-in scheduling. See [setup](docs/MEASUREMENT_STATUS.md).
- Step-by-step ChatGPT Secure MCP Tunnel and Claude Desktop guides, private per-process profiles, editing/confirmation workflow, current integration evidence, and separate GTM/GA4 readiness status.
- Optional POSIX `scripts/run_profile.py` launcher: validates mode/scope/approval policy and isolates the extra stdio processes Claude starts for Chat and Cowork/Code. Three offline regressions cover concurrent storage, local policy rejection, and private file permissions. No change to Ads API tools or the safety layer.
- Allowlist derived from an MCC: `GOOGLE_ADS_MCP_ALLOWED_MANAGER_IDS` (+ `GOOGLE_ADS_MCP_EXCLUDED_CUSTOMER_IDS`) discovers ENABLED client accounts via read-only `customer_client` at startup and freezes them into the existing fail-closed allowlist. Discovery errors never widen the scope. See `docs/MCC_SCOPE_DISCOVERY.md`. The lab preflight accepts this mode.

### Fixed
- READ_ONLY now rejects write tools before the tool body runs: no Google Ads client is built and no OAuth token refresh is attempted (the client constructor refreshes the token, so the previous late `propose` gate still reached Google OAuth). The write-tool set is generated from the sources (`scripts/gen_write_tools.py` -> `write_tools.py`) and checked for drift by `tests/test_read_only_early_reject.py`. `SafetyLayer`/`ReadOnlySafetyProxy` stay as defense in depth.

## 0.18.1 — 2026-11-16 (candidate, offline-validated)

### Fixed
- `validate_only` is carried in the real request message; unsupported services are refused before any RPC (was silently dropped, turning dry runs into writes).
- Merchant API Products/DataSources on `v1` (IDs, fields, MCQL `language_code`).
- Separate fail-closed Merchant scope (`GOOGLE_ADS_MCP_ALLOWED_MERCHANT_IDS`, `GOOGLE_ADS_MCP_REQUIRE_MERCHANT_ALLOWLIST`) across reads, writes, discovery, replay and Ads tools that name a Merchant account.
- `create_smart_campaign` and Search `set_language_targeting` stop offering what Google retired.

### Added
- Hermetic offline validation (`scripts/validation_isolation.py`, `tests/conftest.py`, `validate_local.py`) with decoy-based regressions; stricter `scripts/lab_preflight.py` (explicit `--env-file`, runtime boolean semantics, strict allowlist, path containment, private permissions).
- December 2026 compat: PMax `image_extraction` option and explicit proposal text; multi-party approval `approval_state`.
- `constraints-certified.txt`, `make install-certified`, `scripts/stdio_lifecycle_test.py`, `scripts/lab_preflight.py`, docs for Merchant onboarding, update/rollback and the validation lab.

### Changed
- FastMCP update check off by default; `RELEASE_0.18.0.md` v26.1 claim corrected (v26.1/v26.2 ship inside `v26`).
- No tool added or removed (463).

## 0.18.0 — 2026-11-04

### Changed
- **Google Ads API v26** — `google-ads>=34.0.0,<36.0.0` (validated on 35.0.0); `GOOGLE_ADS_API_VERSION = "v26"`.
- **Tokenless auth** — `GOOGLE_ADS_DEVELOPER_TOKEN` now optional (Google sunset 2026-09-09); omitted from the client config when unset, forwarded verbatim when a legacy install provides it.
- YouTube upload migrated to `ResumableUploadSession` (v26 signature) with a version-aware fallback for <=v25; file fingerprint (size/mtime/inode) re-verified between proposal and confirmation.
- `update_youtube_video_upload` rejects immutable `video_title`/`video_description` at proposal time; only `video_privacy` is updatable.
- Ruff pinned to `==0.17.3`; stale doc targets corrected.

### Added
- `check_local_services_eligibility` — read-only v26 Local Services eligibility RPC (463rd tool).
- `docs/TOKENLESS_AUTH_VALIDATION.md` authorized read-only live-validation runbook; `docs/RELEASE_0.18.0.md`.
- Tests: v26 platform-services contracts, YouTube propose->confirm upload lifecycle, tokenless/legacy auth matrix. Suite: 382/382.

## 0.17.2 — 2026-09-03

### Fixed
- **`mutate_atomic()` still crashed after 0.17.1**, this time with `GoogleAdsServiceClient.mutate() got an unexpected keyword argument 'validate_only'` — found immediately in live re-testing of `create_call_asset` right after the 0.17.1 fix landed. 0.17.1 fixed `partial_failure` but left `validate_only` hard-coded into the `kwargs` dict unconditionally, missing the exact same `inspect.signature()` guard. Fixed by applying the guard to `validate_only` too, matching the pattern used for `partial_failure` (and matching `mutate()`'s already-correct handling of both parameters).

### Validation
- Found live: re-tested `create_call_asset` against a real client campaign immediately after deploying 0.17.1, confirming `partial_failure` was fixed and catching `validate_only` failing next in the same call.
- Not run through `pytest`/`scripts/validate_local.py` in this pass (same environment constraint as 0.17.1 — no Python 3.11+ interpreter available where the fix was authored). **Run `python scripts/validate_local.py` before merging**, and re-test `create_call_asset` (or any `mutate_atomic`-backed tool) against a real account to confirm both kwargs are now handled correctly end to end.

## 0.17.1 — 2026-09-03

### Fixed
- **`mutate_atomic()` crashed every atomic create+attach call with `GoogleAdsServiceClient.mutate() got an unexpected keyword argument 'partial_failure'`** — found live in production while running `create_call_asset` for a client campaign. `mutate_atomic()` (used by `create_call_asset`, `create_sitelink_asset`, `create_message_asset`, and every other tool that creates an asset and links it to a campaign in one atomic `GoogleAdsService.Mutate` call) always passed `partial_failure=False` as a keyword argument to `service.mutate(...)`, without checking whether the installed `google-ads` client library's `GoogleAdsService.mutate` method actually accepts that kwarg. The sibling method `GoogleAdsClientWrapper.mutate()` (the non-atomic, resource-specific mutate path) already guarded this correctly with `inspect.signature(method).parameters` before conditionally adding `partial_failure`/`validate_only` to the call — `mutate_atomic()` was simply missing that same guard. Fixed by applying the identical `inspect.signature()` check to `mutate_atomic()`.
- No behavior change for callers: `partial_failure` is still sent as `False` whenever the installed library's `GoogleAdsService.mutate` accepts it; it is only omitted when the signature doesn't have that parameter, exactly matching how `mutate()` already behaved.

### Validation
- Root-caused directly against the installed `google-ads>=31.2.0,<32.0.0` client by comparing the working `mutate()` code path against the broken `mutate_atomic()` code path line by line — the fix mirrors `mutate()`'s existing, already-tested defensive pattern rather than introducing a new one.
- Not run through `pytest`/`scripts/validate_local.py` in this pass (no Python 3.11+ interpreter available in the environment where the fix was authored) — **run `python scripts/validate_local.py` (or at minimum `pytest tests/ -k "mutate or asset"`) before merging**, per this project's normal release process.

## 0.17.0 — 2026-09-02

### Added
- **Google Merchant Center support (beta)**, via the Merchant API (`merchantapi.googleapis.com`) — the replacement for Content API for Shopping, which Google sunset 2026-08-18. New `merchant_client.py` REST client (mirrors the existing Data Manager client pattern: reuses the Google Ads OAuth client, no SDK dependency) and a new `tools/merchant_center.py` module:
  - Account status/diagnostics: `get_merchant_center_configuration`, `list_merchant_center_accounts`, `get_merchant_center_account`, `list_merchant_center_sub_accounts`, `list_merchant_center_account_issues`.
  - Product catalog: `list_merchant_center_products`, `get_merchant_center_product`, `list_merchant_center_product_issues` (pre-built MCQL diagnostic for disapproved/ineligible products), `get_merchant_center_product_performance`, `search_merchant_center_reports` (raw MCQL, like `run_gaql_query`).
  - Product writes (propose/confirm, same safety model as every other write tool): `insert_merchant_center_product`, `remove_merchant_center_product` (destructive risk via the existing `remove_` convention).
  - Data sources (feeds): `list_merchant_center_datasources`, `get_merchant_center_datasource`, `fetch_merchant_center_datasource` (propose/confirm).
  - New env vars: `GOOGLE_MERCHANT_CENTER_REFRESH_TOKEN` (optional, falls back to `GOOGLE_ADS_REFRESH_TOKEN`), `GOOGLE_MERCHANT_CENTER_ID` (optional default account).
  - `python -m google_ads_mcp.auth --generate-refresh-token --include-merchant-center` requests the `content` OAuth scope alongside Google Ads.
  - Merchant Center account IDs are reused as `customer_id` for the shared pending-action/audit/allowlist machinery (they are numeric like Google Ads customer IDs).
- `tests/test_merchant_center_tools.py` — unit tests covering configuration, request shaping, MCQL query building/validation, and the propose/confirm/read-only safety gating for every write tool.

### Validation
- `python scripts/validate_local.py` green end-to-end: isolated smoke (56 tool modules, zero duplicate-tool warnings), Ruff clean, pytest **362/362 passed** (16 new Merchant Center tests).

## 0.16.8 — 2026-08-21

### Fixed
- **Silent duplicate-tool registration (registry review finding)**: `_candidate_should_register()` used to skip *any* module whose name was not the canonical owner, without checking whether the losing module was the legacy source that motivated the canonical entry. A new implementation competing for an already-canonicalized name was dropped without a trace. Now only modules **explicitly declared as superseded legacy** in `_LEGACY_TOOL_MODULES` are skipped silently; any other module defining the same public tool name raises `RuntimeError` at server construction.
- **Conversion Value Rules owner correction**: the typed, condition-based `create_conversion_value_rule` (`geo_target_ids`/`audience_condition`/`device_type`) in `conversions.py` is now the canonical public tool — previously the generic protobuf-JSON variant in `remaining_core_services.py` won silently, making the typed implementation unreachable via MCP. The power-user variant remains available as **`create_conversion_value_rule_from_json`** (full v25 payload + `validate_only`). `list_conversion_value_rules` keeps `remaining_core_services.py` as owner (richer read: `owner_customer` + condition objects).

### Added
- `tests/test_tool_registry_sweep.py` — builds the real assembled server (all tool modules, like `smoke_test.py`) and asserts: every canonical tool is owned by its declared module; no tool name is defined by an undeclared module anywhere in the tree; an undeclared duplicate raises `RuntimeError`; a declared legacy is skipped silently.

### Validation
- `python scripts/validate_local.py` green end-to-end: isolated smoke (55 tool modules, zero duplicate-tool warnings), Ruff clean, pytest **346/346 passed** (5 new registry tests).

See `docs/RELEASE_0.16.8.md`.

## 0.16.7 — 2026-08-21

### Added
- `set_campaign_excluded_asset_field_types` — control which account-level extensions a campaign inherits (v25 `excluded_parent_asset_field_types`; empty list re-enables inheritance).
- `update_campaign_dates` — change a campaign's `start_date`/`end_date` (mapped to v25 `start_date_time`/`end_date_time`).
- `get_change_history` filters — optional `resource_type`, `operation` (ADD/SET/REMOVE) and `user_email` (with injection-safe validation).
- `set_target_cpa` and `set_target_roas` now accept optional `cpc_bid_ceiling` / `cpc_bid_floor` (with floor ≤ ceiling validation), matching the v25 `TargetCpa`/`TargetRoas` fields.

### Validation
- `python scripts/validate_local.py` green end-to-end: isolated smoke (55 tool modules, zero duplicate-tool warnings), Ruff clean, pytest **341/341 passed** (11 new v25 contract tests).

See `docs/RELEASE_0.16.7.md`.

## 0.16.6 — 2026-08-21

### Added
- **Extended asset creators** (new `assets_extended` module): `create_lead_form_asset` (headline, description, business name, call-to-action, fields with single-choice answers, webhook delivery, desired intent), `create_price_asset` (PriceExtensionType, qualifier, offerings with Money prices in a currency), `create_location_asset` (Google Place ID, account-level — v25 has no LOCATION AssetFieldType so there is no campaign link), `create_mobile_app_asset` (app id, store, link text) and `create_app_deep_link_asset` (account-level, no APP_DEEP_LINK AssetFieldType).
- **Positive placement targeting**: `add_placement_target` (WEBSITE / YOUTUBE_CHANNEL / YOUTUBE_VIDEO / MOBILE_APPLICATION with optional bid modifier) — complements `add_placement_exclusion`.
- **Frequency caps**: `set_campaign_frequency_caps` (level AD_GROUP_AD/AD_GROUP/CAMPAIGN, event IMPRESSION/VIDEO_VIEW, time unit DAY/WEEK/MONTH, time length, cap; empty list clears).
- **Audience exclusions**: `exclude_audience_from_ad_group` (modern Audience + legacy UserList/CustomAudience/CustomInterest) and `exclude_audience_from_campaign` (legacy kinds only; v25 CampaignCriterion has no modern audience field).
- **Conversion custom variables on uploads**: `upload_offline_conversion`, `upload_enhanced_conversion` and `upload_call_conversion` accept `custom_variables` (`[{"name": ..., "value": ...}]`).

### Fixed
- **Latent production bug**: `create_image_asset` linked campaigns with AssetFieldType `"IMAGE"`, which does not exist in v25 — the real value is `MARKETING_IMAGE`. The fake enum had masked this; `tests/conftest.py`'s `AssetFieldTypeEnum` now mirrors real v25 values (SITELINK=13, CALL=16, PRICE=24, LEAD_FORM=9, MOBILE_APP=14, ...).
- Contract tests assert the real `WebhookDelivery.advertiser_webhook_url` field and the `Money` shape of `PriceOffering.price`.

### Validation
- `python scripts/validate_local.py` green end-to-end: isolated smoke (**55 tool modules**, zero duplicate-tool warnings), Ruff clean, pytest **330/330 passed** (25 new tests, including v25 contract tests for all new tools).

See `docs/RELEASE_0.16.6.md`.

## 0.16.5 — 2026-08-21

### Added
- **GDPR consent on conversion uploads**: `upload_offline_conversion` and `upload_enhanced_conversion` now accept `consent` (`GRANTED`/`DENIED`), written to both `ad_user_data` and `ad_personalization` of the v25 `Consent` message — required for EEA conversions.
- **Search impression share diagnostics**: `get_impression_share_report` returns `search_impression_share`, `search_absolute_top_impression_share`, `search_top_impression_share`, `search_exact_match_impression_share`, `search_budget_lost_impression_share` (top/absolute-top breakdowns) and `search_rank_lost_impression_share` (top/absolute-top breakdowns) per campaign — the lost-IS budget/rank metrics operators use daily.
- **Standard Shopping listing groups** (new `shopping_listing_groups` module): `add_shopping_listing_group` (SUBDIVISION root / UNIT leaves with dimensions PRODUCT_BRAND, PRODUCT_ITEM_ID, PRODUCT_GROUPING, PRODUCT_LABELS, PRODUCT_TYPE, PRODUCT_CATEGORY, PRODUCT_CONDITION, PRODUCT_CHANNEL, PRODUCT_CHANNEL_EXCLUSIVITY; parent links for tree structure; bid modifiers), `update_shopping_listing_group`, `remove_shopping_listing_group`, `list_shopping_listing_groups`.
- **Ad rotation**: `set_campaign_ad_rotation` (`OPTIMIZE`, `CONVERSION_OPTIMIZE`, `ROTATE`, `ROTATE_INDEFINITELY`) via `campaign.ad_serving_optimization_status`.

### Fixed
- `tests/conftest.py` gained the missing `UserIdentifierSourceEnum` fake (no test previously exercised `upload_enhanced_conversion`'s identifier path) and real v25 values for `ProductConditionEnum` (`NEW=3`, not 2).

### Validation
- `python scripts/validate_local.py` green end-to-end: isolated smoke (54 tool modules, zero duplicate-tool warnings), Ruff clean, pytest **305/305 passed** (22 new tests, including v25 contract tests for the consent message, listing-group case values, and the ad-rotation update mask).

See `docs/RELEASE_0.16.5.md`.

## 0.16.4 — 2026-08-21

### Added
- **Ad schedule update/remove**: `update_ad_schedule` and `remove_ad_schedule` complement the existing `add_ad_schedule` (daypart criteria can now be edited or deleted, not only created).
- **Tracking URL / URL options**: new `url_options` module with `set_campaign_tracking_url`, `set_ad_group_tracking_url` and `set_account_tracking_url` (v25 `tracking_url_template`, `final_url_suffix`, `url_custom_parameters`), plus matching read tools `get_campaign_tracking_url`, `get_ad_group_tracking_url` and `get_account_tracking_url`.
- **Call conversion uploads**: `upload_call_conversion` via `ConversionUploadService.upload_call_conversions` (UPLOAD_CALLS actions), with caller-id masking in payloads/descriptions, E.164 validation, optional consent (v25 `Consent` message with `ad_user_data`/`ad_personalization` flags) and partial-failure surfacing.
- **App campaigns**: new `app_campaigns` module with `create_app_campaign` (ACi/ACe) using v25 `MULTI_CHANNEL` channel + `APP_CAMPAIGN`/`APP_CAMPAIGN_FOR_ENGAGEMENT` sub-type, `app_campaign_setting` (app store, bidding strategy goal type) and goal-validated bidding (target CPA / target ROAS / Maximize Conversions / Maximize Conversion Value). `create_ad_group` with `ad_group_type='AUTO'` now handles app campaigns (no ad-group type, like Demand Gen).
- **Dynamic Search Ads**: new `dynamic_search_ads` module with `create_dsa_campaign` (SEARCH channel + `dynamic_search_ads_setting`, no longer relying on the removed SEARCH_DYNAMIC_ADS channel sub-type), `create_dsa_ad_group` (`AdGroupType.SEARCH_DYNAMIC_ADS`), `add_webpage_target` (URL/CATEGORY/PAGE_TITLE/PAGE_CONTENT/CUSTOM_LABEL conditions with EQUALS/CONTAINS) and `list_webpage_targets`.

### Fixed
- `create_shopping_campaign` no longer writes `advertising_channel_sub_type = STANDARD_SHOPPING`: v25 removed that enum value (verified against the v25 proto and field reference). Standard Shopping is identified by SHOPPING channel + `shopping_setting`; this was a latent production bug that only a live-account call would have surfaced.
- The fake `AdvertisingChannelSubTypeEnum` and `MinuteOfHourEnum` in `tests/conftest.py` now mirror real v25 values (APP_CAMPAIGN=12, APP_CAMPAIGN_FOR_ENGAGEMENT=13, `MinuteOfHour.ZERO=2`).

### Known boundary
- Standard ad previews (`AdService.generate_preview`) do not exist in v25 — the RPC was removed from the API (verified against the v25 service stubs: only `mutate_ads` remains). PMax shareable previews (`generate_pmax_shareable_previews`) and YouTube previews remain the supported preview surfaces. This is documented, not emulated.

### Validation
- `python scripts/validate_local.py` green end-to-end: isolated smoke (53 tool modules, zero duplicate-tool warnings), Ruff clean, pytest **277/277 passed** (45 new tests, including v25 contract tests that build real protobuf messages and update masks).
- Live Google Ads API credentials and a real account were still not exercised; live-account E2E remains a separate step.

See `docs/RELEASE_0.16.4.md`.

## 0.16.3 — 2026-08-21

### Fixed
- The final 3 pytest failures from the 0.16.2 clean local run are resolved: `tests/conftest.py`'s `FakeEnums` now defines `ConsentStatusEnum` (`UNSPECIFIED`/`UNKNOWN`/`GRANTED`/`DENIED`, matching the real v25 `ConsentStatusEnum.ConsentStatus` contract) so Customer Match consent tests exercise the real `audiences.py` code path instead of failing on a missing mock attribute.
- Updated `test_upload_customer_match_members_requires_at_least_one_field` to match the current, more specific production error message ("No non-empty email or phone identifiers were supplied.") instead of the stale generic "at least one" wording.
- Updated `test_upload_customer_match_members_hashes_pii_and_runs_job`'s fake `OfflineUserDataJobService` to accept `enable_match_rate_range_preview`, a real v25 `CreateOfflineUserDataJobRequest` field the production tool now passes.
- Updated `test_asset_generation_v25_contracts_are_registered_and_customer_scoped` to expect `{"generated_text": []}` / `{"generated_images": []}` instead of `{}` — `proto.Message.to_dict(..., preserving_proto_field_name=True)` (the same call convention used everywhere else in this codebase) includes empty repeated fields by default; the test's expectation, not the production code, was wrong.
- `asset_generation_optional._generate()` now raises `TypeError` (not `ValueError`) when `request` is not a dict, matching the `TypeError`-for-wrong-type / `ValueError`-for-invalid-value convention already used by `batch_jobs.py`, `bulk.py`, and `keywords.py`.

### Hardening
- Replaced two blanket `except Exception` handlers with the specific exceptions each call site can actually raise: `AuditLog` pending-action decryption now catches `(InvalidToken, json.JSONDecodeError, UnicodeDecodeError)` instead of swallowing every exception silently as decrypt failure; `client.py`'s protobuf field-walker (used by the recursive MCC/customer-isolation guard) now catches `(ValueError, TypeError)` from `ListFields()` instead of masking unrelated bugs as "no scoped resources found."
- Reformatted the `allow_cross_customer_references or service_name == "..." and _all_operations_are_creates(...)` condition in `client.py`'s mutation-isolation gate into an explicitly named, parenthesized boolean (`is_scoped_manager_link_create`) after a Ruff auto-fix collapsed the original `if/elif` into a single line relying on unstated `and`/`or` precedence. Verified boolean-equivalent to the prior `if/elif` before and after reformatting; this is a readability fix in Google Ads MCP's most security-sensitive gate, not a behavior change.
- Fixed two `datetime.strptime()` calls (`billing.py`, `experiments.py`) that Ruff flagged as producing naive datetimes (`DTZ007`): both are format-only validation of customer-local calendar dates/timestamps with no real timezone semantics, so they're annotated `# noqa: DTZ007` with an explanation rather than forced into an incorrect UTC-aware value.
- Simplified `data_manager.py`'s RFC 3339 parsing to rely on `datetime.fromisoformat()`'s native `Z`-suffix support (Python 3.11+) instead of a manual `"Z" -> "+00:00"` string replace.
- Minor Ruff cleanups with no behavior change: sorted imports, `Callable` import moved to `collections.abc`, redundant `getattr()` call and dict-membership-then-index pattern simplified, nested `if` statements combined, unused `noqa: N802` directives removed, `scripts/validate_local.py` marked executable.

### Validation
- `python scripts/validate_local.py` is green end-to-end against this commit: isolated smoke (currency helpers, recursive MCC/Struct isolation, 50 tool modules import, `build_server()` succeeds with zero duplicate-registration warnings, canonical tool owners verified), Ruff (`ruff check src tests scripts` — 0 errors), and pytest (232/232 passed).
- This is the first version in the 0.16.x line where all four of the user's stated release gates (231/231 — now 232/232 after the consent-enum fix added one path — Ruff, smoke, zero duplicate-tool warnings) are simultaneously green in a real local run.
- Live Google Ads API credentials and a real account were still not exercised in this validation; only offline/mocked tests and the isolated smoke test ran. Live-account E2E remains a separate step before this replaces a running production MCP.

See `docs/RELEASE_0.16.3.md`.

## 0.16.2 — 2026-08-20

### Fixed
- Synchronized shared and real-protobuf test clients with the hardened production client contract by adding `assert_customer_allowed()` and `assert_resource_name_customer()` behavior instead of weakening production isolation to satisfy stale mocks.
- Corrected recommendation test fixtures that mixed customer `1234567890` with `customers/123/...` resource names.
- Removed runtime ambiguity from five duplicate public MCP tool names. PMax signal/listing tools now have `pmax_signals_listing.py` as their explicit canonical runtime owner; ConversionValueRule create/list tools now have `remaining_core_services.py` as their explicit canonical runtime owner.
- Unexpected future duplicate public tool registrations now fail server construction instead of relying on FastMCP overwrite order.
- Reset the replay/ownership registry for each new FastMCP server instance so repeated `build_server()` calls in one Python process do not create false duplicate errors.

### Validation
- The isolated smoke test now verifies canonical public tool ownership after server construction in addition to imports, currency helpers, recursive MCC isolation and temp/read-only server construction.
- Added regression coverage locking the canonical owners for the five known legacy duplicate definitions.
- 0.16.2 is the re-test target after a real clean local 0.16.1 run successfully collected 231 tests but reported 13 stale-fixture failures plus duplicate-registration warnings.
- This changelog does **not** claim the full suite is green yet. Run `python scripts/validate_local.py` against the exact 0.16.2 checkout before replacing a running MCP.

See `docs/RELEASE_0.16.2.md`.

## 0.16.1 — 2026-08-20

### Fixed
- Restored the missing `from_micros()` helper in `client.py`. `reporting.py` imported this helper unconditionally, so 0.16.0 could fail while importing `google_ads_mcp.tools` and therefore fail during `build_server()` startup.
- Fixed recursive MCC/customer isolation for protobuf `map`/`Struct` values. The v0.16.0 walker treated protobuf maps as ordinary repeated fields and iterated map keys rather than nested values, which could miss customer-scoped resource names inside map-backed messages.
- Added explicit protobuf-list regression coverage so nested cross-customer resource references remain blocked.

### Validation
- `tests/test_client_helpers.py` already exercises the `micros()` / `from_micros()` round trip and now has its missing implementation restored.
- `tests/test_recursive_customer_isolation.py` covers same-customer nested creates, cross-customer protobuf-map values, protobuf-list values, and root customer resource references.
- 0.16.1 exists specifically because 0.16.0 was observed in a real local dependency environment to fail test collection/startup. Do not treat the 0.16.0 package/version as the deployment target.
- A subsequent clean local run successfully started the server and collected 231 tests, then exposed stale test doubles and duplicate public tool registration warnings. Those are addressed by 0.16.2.

See `docs/RELEASE_0.16.1.md`.

## 0.16.0 — 2026-08-20

### Added
- Audited Google Ads API v25 service coverage contract in `docs/V25_SERVICE_COVERAGE.md`, with zero stable-public services left without deliberate MCP treatment.
- Durable pending confirmations across process restart using encrypted invocation arguments in SQLite.
- Explicit deployment key support through `GOOGLE_ADS_MCP_PENDING_ENCRYPTION_KEY`.
- Central reporting-only/emergency-freeze mode through `GOOGLE_ADS_MCP_READ_ONLY=true`; reads/audit inspection remain available while new proposals and pending confirmations are blocked.
- Full manager/client link lifecycle with narrow, allowlist-aware cross-account linking support.
- ExperimentArm lifecycle and atomic two-arm `traffic_split` updates preserving Google's total=100 invariant.
- Compatibility alias `update_experiment_traffic_split` for the preferred `update_experiment_arm_traffic_splits` tool.
- Expanded Performance Max signal/listing support, including RETAIL Product Tags and WEBPAGE root filters.
- ProductLink / ProductLinkInvitation completion and stricter referenced-customer isolation.
- AssetGenerationService wrappers for Google closed-beta/allowlisted text and image generation.
- Static write-gate regression guard that detects public MCP tools reaching write-looking RPCs before `SafetyLayer.propose()`.
- Additional v25 specialist/platform surfaces documented in the coverage matrix.
- SKAdNetwork schema visibility plus an explicit capability tool describing the deliberately non-writable public-contract boundary.

### Fixed
- Recursive customer isolation now inspects nested customer-scoped references in CREATE, UPDATE and REMOVE operations.
- MCC hierarchy/link reads now honor the deployment allowlist at row level for `customer_client`, `customer_client_link`, and `customer_manager_link`, including raw GAQL; unfilterable hierarchy queries fail closed.
- Legitimate `CustomerClientLinkService` CREATE no longer gets incorrectly blocked by the recursive guard when both accounts are in scope.
- `CustomerManagerLinkService` now resolves to the real v25 singular `mutate_customer_manager_link` RPC while retaining the repeated `operations[]` request field.
- Durable replay now stores/replays the **public MCP tool name** separately from internal safety aliases, fixing restart confirmation for shared risk helpers.
- ProductLinkInvitation no longer permits an indirectly referenced Google Ads customer to bypass the deployment allowlist.
- Performance Max listing-filter validation now supports `retail_filter_bundle`, explicit “everything else” nodes and multiple WEBPAGE roots where v25 permits them.
- v25 compatibility cleanup for Reach Planner, Creator Insights, unified goal services and current generated enums/contracts.
- Audience metadata updates now enforce Google's CUSTOMER/ASSET_GROUP naming rules, including safe promotion requirements.
- Removed two generic SKAdNetwork schema writers that attempted to write fields documented as output-only in the public v25 resource contract; regression guards prevent their return.
- Delivery-changing tools that could previously fall through as `standard` are now conservatively classified as `spend`, including keyword creation/match changes/negatives, location/language/placement targeting, audience/topic attachment, conversion-biddability changes, live asset create+attach helpers, Call Ad compatibility attachment, and edits to existing RSAs.
- Pending `confirm`/`cancel` MCP operations are serialized within one server process so simultaneous requests cannot double-confirm the same action or cancel while confirmation is entering execution.

### Safety
- Existing `standard`, `spend`, `destructive` and `sensitive` risk classes remain in force.
- High-risk classes remain confirmation-gated unless separately opted into auto-approve.
- `GOOGLE_ADS_MCP_READ_ONLY=true` is a central fail-closed kill switch and also blocks confirmation of pending actions created before read-only was enabled.
- The delivery-risk classification is effect-based: resources/ads explicitly prepared `PAUSED` may remain `standard`, while helpers that create **and attach** creative to live delivery are `spend`.
- The new delivery-risk classifications only change unattended behavior for deployments that explicitly enabled global standard auto-approve; `GOOGLE_ADS_MCP_AUTO_APPROVE=false` behavior is unchanged.
- Pending invocation arguments required for restart replay are encrypted at rest.
- Missing/corrupt pending encryption state fails closed: no Google Ads mutation is attempted.
- MCC/account-link exceptions are deliberately per-call and remain constrained by the deployment allowlist.
- One server process should own one pending-action database. Do not share one `audit.db` between multiple simultaneously running MCP processes unless an external single-writer/claim mechanism is added.
- Reach Plan, Incentives and other Google-controlled surfaces are documented as access-controlled rather than being mistaken for universally available capabilities.

### Documentation
- Rebuilt `docs/TOOLS.md` as a living v0.16 operator index instead of a monolithic historical manual.
- Updated README, SETUP, SAFETY, FAQ, EXAMPLES and `.env.example` for v0.16 deployment behavior.
- Corrected `docs/V25_SERVICE_COVERAGE.md` and release notes to distinguish integrated, access-controlled, specialized and non-public services.
- GitHub Actions workflow remains removed; validation is intentionally local/manual for this repository.

### Validation note
- Source and contracts were reviewed against Google Ads API v25 and regression tests were added for customer isolation, all MCC link-read surfaces, durable alias replay, read-only blocking, confirm/cancel serialization, direct-write safety gating, atomic experiment splitting, Asset Generation registration/contracts, delivery-risk classification, CustomerManagerLink method resolution, Audience scope naming, and the SKAdNetwork no-fake-writer boundary.
- The final completion environment did not have a runnable Google Ads Python/FastMCP/Ruff dependency stack or live Google Ads credentials and outbound package installation was unavailable. Per repository policy GitHub Actions was not used, so the full local `pytest`/Ruff/smoke suite and live-account E2E remain deployment validation steps rather than claims of this completion run.

See `docs/RELEASE_0.16.0.md`.

## 0.15.0 — 2026-08-18

### Added
- Controlled Batch Jobs using reviewed manifests rather than arbitrary raw protobuf mutations.
- Smart Bidding seasonality adjustments and conversion-data exclusions.
- Search keyword recommendation generation.
- Row-level asynchronous Batch Job result inspection.

### Safety
- Batch submission classified sensitive.
- Smart Bidding event creation classified spend-risk; removals destructive.
- Batch partial-success semantics made explicit.

See `docs/RELEASE_0.15.0.md`.

## 0.14.0 — 2026-08-18

### Added
- Customer labels and campaign/ad-group label relationships.
- Shared negative keyword lists.
- Account users, roles and invitations.
- Billing/invoice reads.
- Conversion retractions/restatements.

See `docs/RELEASE_0.14.0.md`.

## 0.13.0 — 2026-08-18

### Added
- Deployment customer allowlists and strict allowlist mode.
- Central `standard` / `spend` / `destructive` / `sensitive` risk classification.
- Separate high-risk auto-approve controls.

See `docs/RELEASE_0.13.0.md`.

## 0.12.1 — 2026-08-18

### Fixed
- Legacy VIDEO mutation path fails safe instead of attempting unsupported writes.
- Added supported Demand Gen video workflow.

See `docs/RELEASE_0.12.1.md`.

## 0.12.0 — 2026-08-18

### Changed
- Moved core server contracts to Google Ads API v25.
- Hardened campaigns, ads, assets, PMax, conversions, targeting, atomic writes, SSRF protection and confirmation retry behavior.

See `docs/RELEASE_0.12.0.md`.

## 0.11.0 and earlier

Earlier incremental coverage releases remain available in repository history. They built the foundations now consolidated by the v0.12-v0.16 production series.
