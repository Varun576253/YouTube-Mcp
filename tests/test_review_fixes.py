"""Local review regressions. Consent records are synthetic test doubles only."""

import time

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from youtube_mcp.models import Constraints
from youtube_mcp.providers import FakeProvider
from youtube_mcp.responses import domain_response, error_code
from youtube_mcp.service import Service
from youtube_mcp.store import Store


@pytest.mark.parametrize(
    "mutation,expected",
    [
        ("expired", "PROPOSAL_EXPIRED"),
        ("title", "STALE_PROPOSAL"),
        ("consent_hash", "STALE_PROPOSAL"),
        ("account", "ACCOUNT_MISMATCH"),
        ("mode", "ACCOUNT_MISMATCH"),
        ("consumed", "APPROVAL_REQUIRED"),
    ],
)
def test_atomic_claim_rechecks_with_precise_codes(service, mutation, expected):
    proposal = proposal_with_test_consent(service)
    operation = {"id": "atomic-test", "account": service.provider.account, "provider_mode": "synthetic"}
    if mutation == "expired":
        proposal["expires"] = time.time() - 1
        proposal["hash"] = service.digest(proposal)
        service.store.put("approval", proposal["id"], {"hash": proposal["hash"]})
    elif mutation == "title":
        proposal["title"] = "Concurrent change after validation"
    elif mutation == "consent_hash":
        service.store.put("approval", proposal["id"], {"hash": "changed"})
    elif mutation == "account":
        operation["account"] = "other-account"
    elif mutation == "mode":
        operation["provider_mode"] = "live"
    elif mutation == "consumed":
        service.store.put("approval", proposal["id"], {"hash": proposal["hash"], "consumed_at": time.time()})
    service.store.put("proposal", proposal["id"], proposal)
    with pytest.raises(ValueError) as error:
        service.store.claim_operation(proposal["id"], operation, proposal["hash"])
    assert service.store.db.execute("SELECT count(*) FROM state WHERE kind='operation'").fetchone()[0] == 0
    assert error_code(error.value) == expected


@pytest.mark.parametrize("field,value", [("account", "another-account"), ("provider_mode", "live")])
def test_explicit_consent_scope_cannot_cross_owner_or_mode(service, field, value):
    proposal = proposal_with_test_consent(service)
    service.store.put("approval", proposal["id"], {"hash": proposal["hash"], field: value})
    with pytest.raises(ValueError) as error:
        service.create_playlist(proposal["id"])
    assert error_code(error.value) == "ACCOUNT_MISMATCH"
    assert "create" not in service.provider.calls
    assert service.store.db.execute("SELECT count(*) FROM state WHERE kind='operation'").fetchone()[0] == 0
