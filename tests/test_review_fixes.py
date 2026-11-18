"""Local review regressions. Consent records are synthetic test doubles only."""

import time

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from youtube_mcp.models import Constraints
from youtube_mcp.providers import FakeProvider
from youtube_mcp.responses import domain_response, error_code
from youtube_mcp.service import Service
from youtube_mcp.store import Store


@pytest.mark.parametrize("field,value", [("account", "another-account"), ("provider_mode", "live")])
def test_explicit_consent_scope_cannot_cross_owner_or_mode(service, field, value):
    proposal = proposal_with_test_consent(service)
    service.store.put("approval", proposal["id"], {"hash": proposal["hash"], field: value})
    with pytest.raises(ValueError) as error:
        service.create_playlist(proposal["id"])
    assert error_code(error.value) == "ACCOUNT_MISMATCH"
    assert "create" not in service.provider.calls
    assert service.store.db.execute("SELECT count(*) FROM state WHERE kind='operation'").fetchone()[0] == 0
