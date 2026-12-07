"""Versioned MCP envelopes. Never serialize arbitrary exception or provider payloads."""

import json
import logging
import time
import uuid
from functools import wraps

from mcp.server.mcpserver.exceptions import ToolError

from .contracts import SCHEMA_VERSION
from .errors import DomainError
from .providers import ProviderError

log = logging.getLogger("youtube_mcp.audit")


def error_code(error):
    if isinstance(error, (DomainError, ProviderError)):
        return error.code
    message = str(error).lower()
    for words, code in [
        (("policy", "live commits"), "POLICY_GATED"),
        (("quota", "budget"), "QUOTA_EXCEEDED"),
        (("expired",), "PROPOSAL_EXPIRED"),
        (("approval",), "APPROVAL_REQUIRED"),
        (("another account", "provider mode"), "ACCOUNT_MISMATCH"),
        (("unavailable", "unknown record"), "NOT_FOUND_OR_INACCESSIBLE"),
        (("candidates", "minimum fill"), "CONSTRAINT_UNSATISFIED"),
        (("changed",), "STALE_PROPOSAL"),
    ]:
        if any(word in message for word in words):
            return code
    return "TIMEOUT" if isinstance(error, TimeoutError) else "INVALID_INPUT"


RECOVERY = {
    "POLICY_GATED": "Use synthetic fixtures until provider permission and release review are recorded.",
    "AUTH_REQUIRED": "Reauthorize in the trusted local terminal; never send credentials in chat.",
    "INSUFFICIENT_SCOPE": "Run youtube-approve auth --write in the trusted terminal for the same profile.",
    "QUOTA_EXCEEDED": "Reduce the workflow or wait for Pacific midnight; inspect the local quota resource.",
    "RATE_LIMITED": "Stop this workflow and try later. No automatic retries were made.",
    "CHANNEL_REQUIRED": "The authorized account needs a YouTube channel before playlist creation.",
    "APPROVAL_REQUIRED": "Have the account owner review and approve the exact preview in a separate trusted terminal.",
    "PROPOSAL_EXPIRED": "Generate a fresh preview and obtain fresh human approval.",
    "STALE_PROPOSAL": "The proposal, consent hash or approved metadata changed. Generate a fresh preview and obtain fresh human approval.",
    "CONSTRAINT_UNSATISFIED": "Revise the topic or explicit constraints; no constraints were relaxed.",
    "ACCOUNT_MISMATCH": "Select the owning account and provider profile.",
    "NOT_FOUND_OR_INACCESSIBLE": "Check the identifier, account access and local record expiry.",
}


def domain_response(service):
    def decorate(function):
        @wraps(function)
        def wrapped(*args, **kwargs):
            request_id, started = str(uuid.uuid4()), time.monotonic()
            usage = {}
            token = service.usage.set(usage)
            envelope = {
                "schema_version": SCHEMA_VERSION,
                "request_id": request_id,
                "status": "ok",
                "data": None,
                "warnings": [],
                "provenance": {"provider_mode": "live" if service.provider.live else "synthetic"},
                "quota": {
                    "attempted_cost": usage,
                    "local_estimate": True,
                    "cost_version": service.cost_version,
                },
            }
            try:
                envelope["data"] = function(*args, **kwargs)
                envelope["provenance"]["coverage"] = service.provider.coverage.get() or {}
                if function.__name__ in {
                    "find_similar_videos",
                    "find_similar_channels",
                    "recommend_videos",
                    "analyze_library",
                    "propose_playlist",
                }:
                    envelope["warnings"].append(
                        "Bounded metadata sample; no watch history, like timestamps or transcript access."
                    )
                if envelope["data"] == []:
                    envelope["warnings"].append(
                        "No eligible evidence. Supply a topic/seed or another accessible source."
                    )
                if (
                    isinstance(envelope["data"], dict)
                    and envelope["data"].get("status") == "needs_reconciliation"
                ):
                    envelope.update(
                        status="partial",
                        warnings=["Inspect the account manually; no automatic replay or rollback."],
                    )
                return envelope
            except Exception as error:  # noqa: BLE001 - sanitize/report boundary failures
                code = error_code(error)
                if not isinstance(error, (ValueError, TimeoutError, ProviderError)):
                    code = "INTERNAL_ERROR"
                envelope.update(
                    status="error",
                    error={
                        "code": code,
                        "message": RECOVERY.get(
                            code,
                            "Check documented arguments and local setup. Provider internals are withheld.",
                        ),
                    },
                )
                raise ToolError(json.dumps(envelope)) from None
            finally:
                service.usage.reset(token)
                # No titles, descriptions, arguments, account IDs or tokens in diagnostics.
                log.info(
                    json.dumps(
                        {
                            "request_id": request_id,
                            "operation": function.__name__,
                            "duration_ms": round((time.monotonic() - started) * 1000, 3),
                            "quota": usage,
                            "outcome": envelope["status"],
                        }
                    )
                )

        return wrapped

    return decorate
