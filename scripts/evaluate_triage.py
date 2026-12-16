"""Оцінювання класифікатора за правилами й добору карток на файлі JSONL.

Запуск з кореня репозиторію:
    python scripts/evaluate_triage.py data/triage-dev.jsonl --tag dev
    python scripts/evaluate_triage.py data/triage-test.jsonl --tag test-v1
Кожну заявку створено в окремій тимчасовій БД і передано маршруту POST /issues/{id}/triage
у режимі provider=disabled, як у робочому застосунку. Класифікатор бачить лише title і
description; еталонні мітки використовує тільки цей скрипт.
Результат: reports/lr4/rules-<tag>-results.jsonl (рядок на заявку) і rules-<tag>-summary.json.
"""
import argparse
import json
import statistics
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import create_app  # noqa: E402
from app.triage.cards import load_cards, select_card_ids  # noqa: E402
from app.triage.service import TriageService  # noqa: E402

SUMMARY_IDS = ("TRI-03", "TRI-07", "TRI-13", "TRI-18", "TRI-19")


def share(count: int, total: int) -> str:
    return f"{count}/{total} = {count / total:.1%}" if total else "N/A"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("path")
    parser.add_argument("--tag", required=True)
    args = parser.parse_args()

    cards = load_cards()
    with open(args.path, encoding="utf-8") as handle:
        records = [json.loads(line) for line in handle if line.strip()]

    service = TriageService(mode="disabled")
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        client = TestClient(create_app(db_path=Path(tmp) / "eval.db", triage_service=service))
        for record in records:
            created = client.post("/issues", json={"title": record["title"],
                                                   "description": record["description"]})
            created.raise_for_status()
            calls_before = service.provider_calls
            body = client.post(f"/issues/{created.json()['id']}/triage").json()
            result = body["suggestion"]
            selected = select_card_ids(record["title"], record["description"], cards)
            expected_card = next(c["id"] for c in cards.values()
                                 if c["category"] == record["expected_category"])
            rows.append({
                "run_id": args.tag,
                "id": record["id"],
                "mode": "disabled",
                "algorithm": "base",
                "model": "N/A (правила, провайдер вимкнено)",
                "prompt_version": "N/A (запит до моделі не надсилався)",
                "source": body["source"],
                "expected_category": record["expected_category"],
                "expected_priority": record["expected_priority"],
                "category": result["category"],
                "priority": result["priority"],
                "category_ok": result["category"] == record["expected_category"],
                "priority_ok": result["priority"] == record["expected_priority"],
                "raw_valid": "N/A",
                "fallback_used": body["fallback_used"],
                "error_code": body["error_code"],
                "provider_calls": service.provider_calls - calls_before,
                "latency_ms": body["latency_ms"],
                "selected_card_ids": selected,
                "retrieved_card_ids": body["retrieved_card_ids"],
                "hit_at_2": expected_card in selected,
                "summary": result["summary"],
            })

    total = len(rows)
    counts = {
        "category_correct": sum(1 for r in rows if r["category_ok"]),
        "priority_correct": sum(1 for r in rows if r["priority_ok"]),
        "both_correct": sum(1 for r in rows if r["category_ok"] and r["priority_ok"]),
        "hit_at_2": sum(1 for r in rows if r["hit_at_2"]),
    }
    fallbacks = sum(1 for r in rows if r["fallback_used"])
    latencies = [r["latency_ms"] for r in rows]
    summary = {
        "run_id": args.tag,
        "file": Path(args.path).as_posix(),
        "mode": "disabled",
        "total": total,
        **counts,
        "category_accuracy": share(counts["category_correct"], total),
        "priority_accuracy": share(counts["priority_correct"], total),
        "both_accuracy": share(counts["both_correct"], total),
        "hit_at_2_share": share(counts["hit_at_2"], total),
        "provider_calls": sum(r["provider_calls"] for r in rows),
        "schema_valid_share": "N/A (0 спроб виклику провайдера)",
        "fallback_count": fallbacks,
        "fallback_share": share(fallbacks, total),
        "latency_ms": {"median": statistics.median(latencies) if latencies else None,
                       "max": max(latencies) if latencies else None,
                       "n": len(latencies)},
    }
    out_dir = ROOT / "reports" / "lr4"
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / f"rules-{args.tag}-results.jsonl", "w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    with open(out_dir / f"rules-{args.tag}-summary.json", "w", encoding="utf-8", newline="\n") as handle:
        json.dump(summary, handle, ensure_ascii=False, indent=2)
        handle.write("\n")

    print(f"Файл: {summary['file']}, заявок: {total}, режим: disabled")
    for key, label in (("category_accuracy", "Категорія"), ("priority_accuracy", "Пріоритет"),
                       ("both_accuracy", "Обидві мітки"), ("hit_at_2_share", "Hit@2"),
                       ("fallback_share", "Частка fallback")):
        print(f"{label}: {summary[key]}")
    print(f"Викликів провайдера: {summary['provider_calls']}; частка відповідей за схемою: "
          f"{summary['schema_valid_share']}")
    lat = summary["latency_ms"]
    print(f"latency_ms: медіана {lat['median']}, максимум {lat['max']}, вимірів {lat['n']}")
    for row in rows:
        if not (row["category_ok"] and row["priority_ok"]):
            print(f"  Розбіжність {row['id']}: еталон {row['expected_category']}/{row['expected_priority']}, "
                  f"отримано {row['category']}/{row['priority']}")
        if not row["hit_at_2"]:
            print(f"  Пошук не знайшов картку еталону для {row['id']}: {row['selected_card_ids']}")
    for row in rows:
        if row["id"] in SUMMARY_IDS:
            print(f"  summary {row['id']} ({row['source']}): {row['summary']}")


if __name__ == "__main__":
    main()
