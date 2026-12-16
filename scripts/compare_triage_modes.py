"""Порівняння базового й агентного режимів на TRI-03 і TRI-13 із двійником MockLLM.

Запуск з кореня репозиторію:  python scripts/compare_triage_modes.py
Однакові картки, правила й тип провайдера (mock); відповіді двійника задано сценарієм.
Це перевірка того, що застосунок виконав задані дії, а не оцінка здатності моделі
обирати дії: для неї в звіті вказується N/A. Рядок на прогін містить поля розділу 7
методичних вказівок. Результат: reports/lr4/agent-comparison.json.
"""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import create_app  # noqa: E402
from app.triage.agent import AGENT_PROMPT_VERSION  # noqa: E402
from app.triage.cards import select_card_ids  # noqa: E402
from app.triage.prompt import PROMPT_VERSION  # noqa: E402
from app.triage.providers import MockLLM  # noqa: E402
from app.triage.service import TriageService  # noqa: E402

RUN_ID = "compare-v1"
SCENARIOS = {
    "TRI-03": {
        "base": ['{"category":"frontend","priority":"low","summary":"Колір рамки відрізняється від макета."}'],
        "agent": ['{"action":"finish","suggestion":{"category":"frontend","priority":"low",'
                  '"summary":"Колір рамки відрізняється від макета."}}'],
    },
    "TRI-13": {
        "base": ['{"category":"account","priority":"high","summary":"Користувач бачить чужі приватні заявки."}'],
        "agent": ['{"action":"lookup_card","card_id":"C-ACCOUNT"}',
                  '{"action":"finish","suggestion":{"category":"account","priority":"high",'
                  '"summary":"Користувач бачить чужі приватні заявки."}}'],
    },
}


def load_tickets() -> dict:
    path = ROOT / "data" / "triage-test.jsonl"
    with open(path, encoding="utf-8") as handle:
        return {r["id"]: r for r in map(json.loads, filter(str.strip, handle))}


def run_one(tmp: Path, ticket: dict, algorithm: str, responses: list[str]) -> dict:
    mock = MockLLM(*responses)
    service = TriageService("mock", mock, algorithm=algorithm)
    with TestClient(create_app(tmp / f"{ticket['id']}-{algorithm}.db", triage_service=service)) as client:
        issue = client.post("/issues", json={"title": ticket["title"],
                                             "description": ticket["description"]}).json()
        issue_id = issue["id"]
        client.post(f"/issues/{issue_id}/comments", json={"author_id": 1, "text": "коментар"})
        before = (client.get(f"/issues/{issue_id}").json(), client.get(f"/issues/{issue_id}/comments").json())
        body = client.post(f"/issues/{issue_id}/triage").json()
        after = (client.get(f"/issues/{issue_id}").json(), client.get(f"/issues/{issue_id}/comments").json())
    retrieved = body["retrieved_card_ids"]
    return {
        "run_id": RUN_ID,
        "id": ticket["id"],
        "ticket": ticket["id"],
        "algorithm": algorithm,
        "mode": "mock",
        "model": "MockLLM (сценарний двійник)",
        "prompt_version": AGENT_PROMPT_VERSION if algorithm == "agent" else PROMPT_VERSION,
        "expected_category": ticket["expected_category"],
        "expected_priority": ticket["expected_priority"],
        "category": body["suggestion"]["category"],
        "priority": body["suggestion"]["priority"],
        "raw_valid": body["error_code"] is None,
        "source": body["source"],
        "fallback_used": body["fallback_used"],
        "error_code": body["error_code"],
        "actions": getattr(service, "last_actions", []) if algorithm == "agent" else [],
        "selected_card_ids": select_card_ids(ticket["title"], ticket["description"], service.cards),
        "retrieved_card_ids": retrieved,
        "card_phrase": service.cards[retrieved[0]]["rule"] if retrieved else None,
        "provider_calls": service.provider_calls,
        "latency_ms": body["latency_ms"],
        "db_unchanged": before == after,
    }


def main() -> None:
    tickets = load_tickets()
    rows = []
    with tempfile.TemporaryDirectory() as folder:
        for ticket_id, scenario in SCENARIOS.items():
            for algorithm in ("base", "agent"):
                rows.append(run_one(Path(folder), tickets[ticket_id], algorithm, scenario[algorithm]))
    out = ROOT / "reports" / "lr4"
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "agent-comparison.json", "w", encoding="utf-8", newline="\n") as handle:
        json.dump(rows, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    for row in rows:
        print(f"{row['ticket']} {row['algorithm']:5} {row['category']}/{row['priority']} "
              f"source={row['source']} fallback={row['fallback_used']} дії={row['actions']} "
              f"картки={row['retrieved_card_ids']} виклики={row['provider_calls']} "
              f"{row['latency_ms']} мс база без змін={row['db_unchanged']}")
    print("Якість самостійного вибору дій реальною моделлю: N/A (використано двійник)")


if __name__ == "__main__":
    main()
