"""AC-08-07 (FR-08, агентний режим): правильно оформлена, але змістовно хибна порада."""
import json

from app.triage.providers import MockLLM
from app.triage.service import TriageService
from tests.triage_support import FRONTEND_LOW, TRI03, call_triage

# TRI-03 — колір рамки справної кнопки; двійник відповідає account/high, що змістовно хибно.
WRONG_SUGGESTION = {**FRONTEND_LOW, "category": "account", "priority": "high"}


def test_ac_08_07_agent_passes_wrong_but_valid_suggestion_unchanged(db_path):
    finish = json.dumps({"action": "finish", "suggestion": WRONG_SUGGESTION}, ensure_ascii=False)
    mock = MockLLM(finish)
    service = TriageService("mock", mock, algorithm="agent")

    # call_triage також перевіряє, що заявка й коментарі після виклику ті самі, що й до нього.
    response, _ = call_triage(db_path, service, TRI03)

    body = response.json()
    assert response.status_code == 200
    assert body["suggestion"] == WRONG_SUGGESTION
    assert body["suggestion"]["category"] == "account"
    assert body["suggestion"]["priority"] == "high"
    assert body["source"] == "mock"
    assert body["fallback_used"] is False
    assert body["error_code"] is None
    assert body["needs_review"] is True
    assert body["retrieved_card_ids"] == []
    assert service.provider_calls == 1
    assert len(mock.prompts) == 1
    assert service.last_actions == ["finish"]
