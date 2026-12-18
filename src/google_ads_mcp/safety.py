"""Human-in-the-loop safety policy for every mutating tool.

Pending actions are kept in memory for fast same-process confirmation. When the
configured audit backend supports the durable pending-store interface (the built-
in ``AuditLog`` does), original MCP arguments are encrypted in SQLite and the
same action can be confirmed safely after a process restart. Older/custom audit
backends continue to work in memory without becoming a breaking change.
"""

from __future__ import annotations

import logging
import os
import time
import uuid
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from .audit import AuditLog
from .errors import GoogleAdsMcpError
from .helpers import normalize_customer_id
from .invocation import current_invocation, replay_action_id, replay_tool
from .merchant_scope import MerchantScope, is_merchant_tool

logger = logging.getLogger(__name__)
desktop_gate: Callable[..., bool] | None = None
SUPERVISED_EDITION = 1


class RiskLevel(str, Enum):
    STANDARD = "standard"
    SPEND = "spend"
    DESTRUCTIVE = "destructive"
    SENSITIVE = "sensitive"


_SENSITIVE_TOOLS = {
    "upload_conversion_data_manager",
    "upload_customer_match_members",
    "upload_customer_match_members_data_manager",
    "upload_user_data_small_batch",
    "create_data_manager_customer_match_list",
    "update_data_manager_customer_match_list",
    "upload_enhanced_conversion",
    "upload_offline_conversion",
    "retract_conversion",
    "restate_conversion_value",
    "assign_user_list_customer_type",
    "create_conversion_custom_variable",
    "update_conversion_custom_variable",
    "update_customer_skad_network_conversion_value_schema",
    "start_identity_verification",
    "update_customer_operational_settings",
    "append_local_services_lead_conversation",
    "provide_local_services_lead_feedback",
    "accept_manager_link",
    "invite_manager_link",
    "create_customer_client",
    "invite_account_user",
    "update_user_access_role",
    "submit_batch_job",
    "create_billing_setup",
    "apply_google_ads_incentive",
    "create_product_link",
    "accept_product_link_invitation",
    "request_youtube_video_link",
    "accept_youtube_video_link",
    "create_third_party_app_analytics_link",
    "regenerate_third_party_app_analytics_shareable_id",
    "create_legacy_third_party_app_account_link",
    "set_recommendation_subscription",
    "upload_youtube_video",
    "update_youtube_video_upload",
    "enable_pmax_brand_guidelines",
}

_DESTRUCTIVE_TOOLS = {
    "end_experiment",
    "delete_data_manager_customer_match_list",
    "remove_customer_match_members_data_manager",
    "remove_all_customer_match_members_data_manager",
    "decline_manager_link",
    "unlink_manager",
    "cancel_manager_link_invitation",
    "move_manager_link",
    "revoke_user_access_invitation",
    "cancel_pending_billing_setup",
    "end_account_budget",
    "remove_future_account_budget",
    "cancel_pending_account_budget_proposal",
    "reject_product_link_invitation",
    "revoke_product_link_invitation",
    "reject_youtube_video_link",
    "revoke_youtube_video_link_request",
}

# Operations in this set can materially change live delivery, bidding inputs or
# conversion optimization. They therefore require the separate SPEND opt-in when
# global auto-approve is enabled. Resource-only preparation and ads/resources
# explicitly created PAUSED may remain STANDARD; attaching creative to live
# delivery or editing an existing live creative does not.
_SPEND_TOOLS = {
    "create_campaign_budget",
    "update_campaign_budget",
    "set_manual_cpc",
    "set_maximize_clicks",
    "set_maximize_conversions",
    "set_maximize_conversion_value",
    "set_target_cpa",
    "set_target_roas",
    "set_target_impression_share",
    "attach_shared_bidding_strategy",
    "set_device_bid_modifier",
    "set_campaign_call_bid_modifier",
    "create_ad_group_device_bid_modifier",
    "update_ad_group_bid_modifier",
    "add_ad_schedule",
    "add_location_targeting",
    "set_language_targeting",
    "add_placement_exclusion",
    "add_keywords",
    "update_keyword_match_type",
    "add_negative_keywords",
    "bulk_add_negative_keywords_multi_scope",
    "add_shared_negative_keywords",
    "attach_shared_negative_keyword_list_to_campaign",
    "attach_audience_to_ad_group",
    "add_in_market_or_affinity_audience",
    "add_topic_targeting",
    "create_conversion_action",
    "set_conversion_action_counting",
    "create_seasonality_adjustment",
    "create_data_exclusion",
    "create_account_budget",
    "update_account_budget",
    "apply_recommendation",
    "create_smart_campaign",
    "update_smart_campaign_setting",
    "schedule_experiment",
    "promote_experiment",
    "graduate_experiment",
    "promote_campaign_draft",
    "create_experiment_arms",
    "update_experiment_arm",
    "add_customer_negative_criterion",
    "add_asset_group_signal",
    "replace_asset_group_listing_filter_tree",
    "attach_asset_to_customer",
    "set_customer_asset_status",
    "attach_asset_to_ad_group",
    "set_ad_group_asset_status",
    "attach_asset_to_asset_set",
    "attach_asset_set_to_customer",
    "attach_asset_set_to_campaign",
    "attach_asset_set_to_ad_group",
    "create_sitelink_asset",
    "create_call_asset",
    "create_message_asset",
    "create_image_asset",
    "create_promotion_asset",
    "create_callout_asset",
    "create_structured_snippet_asset",
    "create_call_ad",
    "update_responsive_search_ad",
    "update_custom_audience",
    "update_custom_interest",
    "update_audience_metadata",
    "set_customer_conversion_goal_biddable",
    "set_campaign_conversion_goal_biddable",
    "create_custom_conversion_goal",
    "update_custom_conversion_goal",
    "set_conversion_goal_campaign_config",
    "set_lifecycle_goal",
    "attach_lifecycle_goal_to_campaign",
    "create_conversion_value_rule",
    "update_conversion_value_rule",
    "create_conversion_value_rule_set",
    "update_conversion_value_rule_set_rules",
}

_SPEND_PAYLOAD_KEYS = {
    "daily_amount",
    "new_daily_amount",
    "daily_budget",
    "cpc_bid",
    "new_cpc_bid",
    "bid_modifier",
    "target_cpc",
    "target_cpa",
    "target_roas",
    "max_cpc_bid_ceiling",
    "spending_limit",
}

_PENDING_STORE_METHODS = {
    "save_pending",
    "get_pending",
    "pending",
    "set_pending_attempts",
    "delete_pending",
    "prune_pending_before",
}


@dataclass
class PendingAction:
    action_id: str
    tool_name: str
    customer_id: str
    description: str
    payload: dict[str, Any]
    execute: Callable[[], Any]
    risk_level: RiskLevel = RiskLevel.STANDARD
    created_at: float = field(default_factory=time.time)
    attempts: int = 0
    review_args: dict[str, Any] | None = None


class SafetyLayer:
    def __init__(
        self,
        *,
        auto_approve: bool,
        ttl_minutes: int,
        audit_log: AuditLog,
        auto_approve_spend: bool | None = None,
        auto_approve_destructive: bool | None = None,
        auto_approve_sensitive: bool | None = None,
        allowed_customer_ids: Iterable[str] | None = None,
        require_customer_allowlist: bool = False,
        allowed_merchant_ids: Iterable[str] | None = None,
        require_merchant_allowlist: bool = False,
    ):
        self._auto_approve = auto_approve
        self._auto_approve_spend = (
            auto_approve if auto_approve_spend is None else auto_approve_spend
        )
        self._auto_approve_destructive = (
            auto_approve
            if auto_approve_destructive is None
            else auto_approve_destructive
        )
        self._auto_approve_sensitive = (
            auto_approve if auto_approve_sensitive is None else auto_approve_sensitive
        )
        self._ttl_seconds = ttl_minutes * 60
        self._audit = audit_log
        self._pending: dict[str, PendingAction] = {}
        self._durable_store = all(
            callable(getattr(audit_log, name, None)) for name in _PENDING_STORE_METHODS
        )
        self._allowed_customer_ids = frozenset(
            normalize_customer_id(customer_id)
            for customer_id in (allowed_customer_ids or ())
            if str(customer_id).strip()
        )
        self._require_customer_allowlist = require_customer_allowlist
        if self._require_customer_allowlist and not self._allowed_customer_ids:
            raise GoogleAdsMcpError(
                "GOOGLE_ADS_MCP_REQUIRE_CUSTOMER_ALLOWLIST is enabled but no "
                "GOOGLE_ADS_MCP_ALLOWED_CUSTOMER_IDS were configured."
            )
        self._merchant_scope = MerchantScope.build(
            allowed_ids=allowed_merchant_ids,
            require_allowlist=require_merchant_allowlist,
            ads_scope_configured=bool(
                self._require_customer_allowlist or self._allowed_customer_ids
            ),
        )
        self._evict_expired()

    def propose(
        self,
        *,
        tool_name: str,
        customer_id: str,
        description: str,
        payload: dict[str, Any],
        execute: Callable[[], Any],
    ) -> dict[str, Any]:
        self._evict_expired()
        normalized_customer_id = self._assert_target_allowed(tool_name, customer_id)
        risk_level = classify_risk(tool_name, payload)

        invocation = current_invocation()
        review_args = invocation[1] if invocation else None
        replay_id = replay_action_id()
        if replay_id:
            if not self._durable_store:
                raise GoogleAdsMcpError(
                    "This audit backend does not support durable pending-action replay."
                )
            stored = self._audit.get_pending(replay_id)
            if stored is None:
                raise GoogleAdsMcpError(
                    f"Pending action '{replay_id}' disappeared before replay."
                )
            if stored["tool_name"] != tool_name:
                raise GoogleAdsMcpError(
                    f"Replay mismatch: persisted action expects tool "
                    f"{stored['tool_name']!r}, but replay reached {tool_name!r}."
                )
            if normalize_customer_id(stored["customer_id"]) != normalized_customer_id:
                raise GoogleAdsMcpError(
                    "Replay customer mismatch; execution was blocked before Google Ads."
                )
            result = self._run(
                replay_id,
                tool_name,
                normalized_customer_id,
                description,
                payload,
                execute,
                review_args,
            )
            self._audit.delete_pending(replay_id)
            return {
                "status": "executed",
                "replayed_after_restart": True,
                "risk_level": risk_level.value,
                "action_id": replay_id,
                "description": description,
                "result": result,
            }

        action_id = uuid.uuid4().hex[:12]
        if tool_name != "upload_conversion_data_manager" and self._may_auto_approve(risk_level):
            result = self._run(
                action_id,
                tool_name,
                normalized_customer_id,
                description,
                payload,
                execute,
                review_args,
            )
            return {
                "status": "executed",
                "auto_approved": True,
                "risk_level": risk_level.value,
                "action_id": action_id,
                "description": description,
                "result": result,
            }

        action = PendingAction(
            action_id=action_id,
            tool_name=tool_name,
            customer_id=normalized_customer_id,
            description=description,
            payload=payload,
            execute=execute,
            review_args=review_args,
            risk_level=risk_level,
        )
        self._pending[action_id] = action

        invocation_arguments = None
        invocation = current_invocation()
        if invocation is not None:
            invoked_tool, arguments = invocation
            if invoked_tool == tool_name:
                invocation_arguments = arguments
            else:
                logger.warning(
                    "Pending tool invocation mismatch: current=%s proposed=%s",
                    invoked_tool,
                    tool_name,
                )

        durable = self._durable_store and invocation_arguments is not None
        if self._durable_store:
            self._audit.save_pending(
                action_id=action.action_id,
                tool_name=action.tool_name,
                customer_id=action.customer_id,
                description=action.description,
                payload=action.payload,
                invocation_arguments=invocation_arguments,
                risk_level=action.risk_level.value,
                created_at=action.created_at,
                attempts=action.attempts,
            )

        return {
            "status": "pending_confirmation",
            "pending_action_id": action_id,
            "risk_level": risk_level.value,
            "durable": durable,
            "confirmation_reason": _confirmation_reason(
                risk_level, self._auto_approve
            ),
            "description": description,
            "expires_in_minutes": self._ttl_seconds // 60,
            "next_step": (
                f"Nothing has been changed yet. Call confirm_pending_action("
                f"action_id='{action_id}') to execute this, or "
                f"cancel_pending_action(action_id='{action_id}') to discard it."
            ),
        }

    def confirm(self, action_id: str) -> dict[str, Any]:
        self._evict_expired()
        action = self._pending.get(action_id)
        if action is not None:
            self._assert_target_allowed(action.tool_name, action.customer_id)
            action.attempts += 1
            if self._durable_store:
                self._audit.set_pending_attempts(action_id, action.attempts)
            result = self._run(
                action.action_id,
                action.tool_name,
                action.customer_id,
                action.description,
                action.payload,
                action.execute,
                action.review_args,
            )
            self._pending.pop(action_id, None)
            if self._durable_store:
                self._audit.delete_pending(action_id)
            return {
                "status": "executed",
                "risk_level": action.risk_level.value,
                "action_id": action.action_id,
                "description": action.description,
                "result": result,
            }

        if not self._durable_store:
            raise GoogleAdsMcpError(
                f"No pending action with id '{action_id}' (this audit backend stores "
                "pending actions in memory only)."
            )
        stored = self._audit.get_pending(action_id)
        if stored is None:
            raise GoogleAdsMcpError(
                f"No pending action with id '{action_id}' (it may have expired, "
                "already been confirmed, or been cancelled)."
            )
        self._assert_target_allowed(stored["tool_name"], stored["customer_id"])
        if stored.get("invocation_error"):
            raise GoogleAdsMcpError(str(stored["invocation_error"]))
        arguments = stored.get("invocation_arguments")
        if arguments is None:
            raise GoogleAdsMcpError(
                "This pending action was created outside a tracked MCP tool call and "
                "cannot be reconstructed after restart. Re-propose it once with the "
                "current server; no Google Ads change has been executed."
            )
        attempts = int(stored.get("attempts", 0)) + 1
        self._audit.set_pending_attempts(action_id, attempts)
        try:
            response = replay_tool(stored["tool_name"], arguments, action_id)
        except LookupError as ex:
            raise GoogleAdsMcpError(str(ex)) from ex
        if isinstance(response, dict):
            response.setdefault("replayed_after_restart", True)
            response.setdefault("action_id", action_id)
        return response

    def cancel(self, action_id: str) -> dict[str, Any]:
        self._evict_expired()
        action = self._pending.pop(action_id, None)
        stored = self._audit.get_pending(action_id) if self._durable_store else None
        if action is None and stored is None:
            raise GoogleAdsMcpError(f"No pending action with id '{action_id}'.")
        if self._durable_store:
            self._audit.delete_pending(action_id)
        if action is not None:
            return {
                "status": "cancelled",
                "risk_level": action.risk_level.value,
                "action_id": action.action_id,
                "description": action.description,
            }
        return {
            "status": "cancelled",
            "risk_level": stored["risk_level"],
            "action_id": stored["action_id"],
            "description": stored["description"],
            "recovered_after_restart": True,
        }

    def list_pending(self) -> list[dict[str, Any]]:
        self._evict_expired()
        now = time.time()
        if self._durable_store:
            return [
                {
                    "pending_action_id": stored["action_id"],
                    "tool_name": stored["tool_name"],
                    "customer_id": stored["customer_id"],
                    "risk_level": stored["risk_level"],
                    "description": stored["description"],
                    "age_seconds": round(now - stored["created_at"]),
                    "attempts": stored["attempts"],
                    "durable": stored.get("invocation_arguments") is not None
                    and not stored.get("invocation_error"),
                    "loaded_in_memory": stored["action_id"] in self._pending,
                }
                for stored in self._audit.pending()
            ]
        return [
            {
                "pending_action_id": action.action_id,
                "tool_name": action.tool_name,
                "customer_id": action.customer_id,
                "risk_level": action.risk_level.value,
                "description": action.description,
                "age_seconds": round(now - action.created_at),
                "attempts": action.attempts,
                "durable": False,
                "loaded_in_memory": True,
            }
            for action in self._pending.values()
        ]

    def _assert_target_allowed(self, tool_name: str, target_id: str) -> str:
        """Check a write target against the scope that owns its ID space.

        Merchant Center tools target Merchant account IDs, which are enforced
        against the Merchant allowlist and never against the Google Ads one.
        """
        if is_merchant_tool(tool_name):
            return self._merchant_scope.assert_allowed(target_id)
        return self._assert_customer_allowed(target_id)

    def _assert_customer_allowed(self, customer_id: str) -> str:
        normalized = normalize_customer_id(customer_id)
        if self._require_customer_allowlist and not self._allowed_customer_ids:
            raise GoogleAdsMcpError("Customer allowlist is required but empty.")
        if self._allowed_customer_ids and normalized not in self._allowed_customer_ids:
            raise GoogleAdsMcpError(
                f"Customer {normalized} is outside GOOGLE_ADS_MCP_ALLOWED_CUSTOMER_IDS. "
                "The operation was blocked before any Google Ads mutation."
            )
        return normalized

    def _may_auto_approve(self, risk_level: RiskLevel) -> bool:
        if not self._auto_approve:
            return False
        if risk_level is RiskLevel.STANDARD:
            return True
        if risk_level is RiskLevel.SPEND:
            return self._auto_approve_spend
        if risk_level is RiskLevel.DESTRUCTIVE:
            return self._auto_approve_destructive
        if risk_level is RiskLevel.SENSITIVE:
            return self._auto_approve_sensitive
        return False

    def _run(
        self,
        action_id: str,
        tool_name: str,
        customer_id: str,
        description: str,
        payload: dict[str, Any],
        execute: Callable[[], Any],
        review_args: dict[str, Any] | None = None,
    ) -> Any:
        try:
            if os.getenv("GOOGLE_ADS_MCP_DESKTOP_APPROVAL") == "1":
                if desktop_gate is None:
                    raise GoogleAdsMcpError("Missing local approval handler")
                details = {"description": description, "change": payload}
                if review_args:
                    details["arguments"] = {
                        k: v for k, v in review_args.items()
                        if k not in payload or v != payload[k]
                    }
                if desktop_gate("Google Ads", tool_name, customer_id, details, action_id) is not True:
                    raise PermissionError("Local approval required")
            result = execute()
            safe_result = _safe_result(result)
            self._audit.record(
                action_id=action_id,
                tool_name=tool_name,
                customer_id=customer_id,
                description=description,
                payload=payload,
                result=safe_result,
                status="success",
            )
            return safe_result
        except Exception as ex:
            self._audit.record(
                action_id=action_id,
                tool_name=tool_name,
                customer_id=customer_id,
                description=description,
                payload=payload,
                result=str(ex),
                status="error",
            )
            raise

    def _evict_expired(self) -> None:
        cutoff = time.time() - self._ttl_seconds
        expired_memory = [
            action_id
            for action_id, action in self._pending.items()
            if action.created_at < cutoff
        ]
        for action_id in expired_memory:
            self._pending.pop(action_id, None)
        if self._durable_store:
            self._audit.prune_pending_before(cutoff)


def classify_risk(tool_name: str, payload: dict[str, Any]) -> RiskLevel:
    """Conservative central risk classification for mutating MCP tools."""
    normalized_tool = tool_name.strip().lower()
    status = str(payload.get("status", "")).upper()

    if normalized_tool in {
        "set_third_party_app_analytics_link_status",
        "set_account_link_status",
    }:
        if status in {"REMOVED", "REVOKED", "REJECTED"}:
            return RiskLevel.DESTRUCTIVE
        return RiskLevel.SENSITIVE

    if normalized_tool == "resolve_multi_party_auth_review":
        if status in {"REJECTED", "REVOKED"}:
            return RiskLevel.DESTRUCTIVE
        return RiskLevel.SENSITIVE

    if normalized_tool in _SENSITIVE_TOOLS:
        return RiskLevel.SENSITIVE
    if normalized_tool.startswith("remove_") or normalized_tool in _DESTRUCTIVE_TOOLS:
        return RiskLevel.DESTRUCTIVE
    if status == "REMOVED":
        return RiskLevel.DESTRUCTIVE

    if status == "ENABLED" or normalized_tool in _SPEND_TOOLS:
        return RiskLevel.SPEND
    for key in _SPEND_PAYLOAD_KEYS:
        if key in payload and payload.get(key) is not None:
            return RiskLevel.SPEND

    return RiskLevel.STANDARD


def _confirmation_reason(risk_level: RiskLevel, global_auto_approve: bool) -> str:
    if not global_auto_approve:
        return "Global auto-approve is disabled."
    if risk_level is RiskLevel.SPEND:
        return "Spend-changing action requires separate auto-approve opt-in."
    if risk_level is RiskLevel.DESTRUCTIVE:
        return "Destructive action requires separate auto-approve opt-in."
    if risk_level is RiskLevel.SENSITIVE:
        return "Sensitive-data/account-access action requires separate auto-approve opt-in."
    return "Confirmation required by policy."


def _safe_result(result: Any) -> Any:
    """Best-effort conversion of Google Ads mutate responses into JSON data."""
    if result is None:
        return None
    if isinstance(result, (str, int, float, bool, list, dict)):
        return result

    try:
        results = getattr(result, "results", None)
        if results is not None:
            return {
                "resource_names": [
                    resource_name
                    for item in results
                    if (resource_name := getattr(item, "resource_name", None))
                ]
            }

        single_result = getattr(result, "result", None)
        if single_result is not None:
            resource_name = getattr(single_result, "resource_name", None)
            safe_single: dict[str, Any] = {}
            if resource_name:
                safe_single["resource_name"] = resource_name
            if hasattr(single_result, "multi_party_auth_review"):
                # Multi-party approval: "executed" only means Google accepted the
                # request. With a review attached nothing has taken effect yet
                # (and, from the week of 2026-12-07, an invitation resource may
                # not exist until a second administrator approves).
                review = getattr(single_result, "multi_party_auth_review", None)
                if review:
                    safe_single["multi_party_auth_review"] = str(review)
                    safe_single["approval_state"] = "PENDING_GOOGLE_AUTHORIZATION"
                else:
                    safe_single["approval_state"] = "COMPLETED"
            return safe_single or str(single_result)

        responses = getattr(result, "mutate_operation_responses", None)
        if responses is not None:
            resource_names: list[str] = []
            operation_results: list[dict[str, Any]] = []
            for response in responses:
                response_pb = getattr(response, "_pb", None)
                field_name = (
                    response_pb.WhichOneof("response") if response_pb is not None else None
                )
                if not field_name and response_pb is not None:
                    for oneof_name in ("operation", "result"):
                        try:
                            field_name = response_pb.WhichOneof(oneof_name)
                        except ValueError:
                            continue
                        if field_name:
                            break
                if not field_name:
                    operation_results.append({"type": "unknown"})
                    continue
                nested = getattr(response, field_name, None)
                resource_name = getattr(nested, "resource_name", None)
                item = {"type": field_name}
                if resource_name:
                    item["resource_name"] = resource_name
                    resource_names.append(resource_name)
                operation_results.append(item)
            return {
                "resource_names": resource_names,
                "operations": operation_results,
            }
    except Exception:
        logger.debug("Could not convert result to JSON-safe form", exc_info=True)

    return str(result)
