"""Картки категорій і простий добір до двох карток за збігами початків слів."""
import json
import re
from pathlib import Path

CARDS_PATH = Path(__file__).resolve().parents[2] / "data" / "category_cards.json"
CARD_ORDER = ("C-ACCOUNT", "C-BACKEND", "C-FRONTEND", "C-OTHER")
MAX_CARDS = 2


def load_cards(path: Path = CARDS_PATH) -> dict[str, dict]:
    """Повертає словник «id картки -> картка»."""
    with open(path, encoding="utf-8") as handle:
        cards = json.load(handle)
    return {card["id"]: card for card in cards}


def count_matches(text: str, keywords: list[str]) -> int:
    """Скільки різних ключових слів (або їхніх початків) трапилось у тексті."""
    lowered = text.lower()
    return sum(1 for word in keywords if re.search(r"(?<!\w)" + re.escape(word), lowered))


def select_card_ids(title: str, description: str, cards: dict[str, dict] | None = None) -> list[str]:
    """До двох карток із найбільшими додатними балами; за рівних — порядок CARD_ORDER.

    Якщо збігів немає, повертає лише C-OTHER.
    """
    cards = cards if cards is not None else load_cards()
    text = f"{title} {description}"
    scored = []
    for position, card_id in enumerate(CARD_ORDER):
        score = count_matches(text, cards[card_id]["keywords"])
        if score > 0:
            scored.append((-score, position, card_id))
    scored.sort()
    chosen = [card_id for _, _, card_id in scored[:MAX_CARDS]]
    return chosen or ["C-OTHER"]
