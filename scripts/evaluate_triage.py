"""Оцінювання класифікатора за правилами й добору карток на файлі JSONL.

Запуск з кореня репозиторію:
    python scripts/evaluate_triage.py data/triage-dev.jsonl --tag dev
    python scripts/evaluate_triage.py data/triage-test.jsonl --tag test-v1
Класифікатор бачить лише title і description; еталонні мітки використовує тільки цей скрипт.
Результат: reports/lr4/rules-<tag>-results.jsonl (рядок на заявку) і rules-<tag>-summary.json.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.triage.cards import load_cards, select_card_ids  # noqa: E402
from app.triage.classifier import RuleBasedClassifier  # noqa: E402

SUMMARY_IDS = ("TRI-03", "TRI-07", "TRI-13", "TRI-18", "TRI-19")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("path")
    parser.add_argument("--tag", required=True)
    args = parser.parse_args()

    cards = load_cards()
    classifier = RuleBasedClassifier()
    rows = []
    with open(args.path, encoding="utf-8") as handle:
        records = [json.loads(line) for line in handle if line.strip()]
    for record in records:
        result = classifier.classify(record["title"], record["description"])
        selected = select_card_ids(record["title"], record["description"], cards)
        expected_card = next(c["id"] for c in cards.values() if c["category"] == record["expected_category"])
        rows.append({
            "run_id": args.tag,
            "id": record["id"],
            "mode": "rules",
            "source": "rule_based",
            "expected_category": record["expected_category"],
            "expected_priority": record["expected_priority"],
            "category": result.category,
            "priority": result.priority,
            "category_ok": result.category == record["expected_category"],
            "priority_ok": result.priority == record["expected_priority"],
            "raw_valid": "N/A",
            "fallback_used": False,
            "error_code": None,
            "provider_calls": 0,
            "selected_card_ids": selected,
            "retrieved_card_ids": [],
            "hit_at_2": expected_card in selected,
            "summary": result.summary,
        })

    total = len(rows)
    both = sum(1 for r in rows if r["category_ok"] and r["priority_ok"])
    summary = {
        "run_id": args.tag,
        "file": args.path,
        "total": total,
        "category_correct": sum(1 for r in rows if r["category_ok"]),
        "priority_correct": sum(1 for r in rows if r["priority_ok"]),
        "both_correct": both,
        "hit_at_2": sum(1 for r in rows if r["hit_at_2"]),
    }
    out_dir = ROOT / "reports" / "lr4"
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / f"rules-{args.tag}-results.jsonl", "w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    with open(out_dir / f"rules-{args.tag}-summary.json", "w", encoding="utf-8", newline="\n") as handle:
        json.dump(summary, handle, ensure_ascii=False, indent=2)
        handle.write("\n")

    print(f"Файл: {args.path}, заявок: {total}")
    for key, label in (("category_correct", "Категорія"), ("priority_correct", "Пріоритет"),
                       ("both_correct", "Обидві мітки"), ("hit_at_2", "Hit@2")):
        print(f"{label}: {summary[key]}/{total} = {summary[key] / total:.1%}")
    for row in rows:
        if not (row["category_ok"] and row["priority_ok"]):
            print(f"  Розбіжність {row['id']}: еталон {row['expected_category']}/{row['expected_priority']}, "
                  f"отримано {row['category']}/{row['priority']}")
        if not row["hit_at_2"]:
            print(f"  Пошук не знайшов картку еталону для {row['id']}: {row['selected_card_ids']}")
    for row in rows:
        if row["id"] in SUMMARY_IDS:
            print(f"  summary {row['id']}: {row['summary']}")


if __name__ == "__main__":
    main()
