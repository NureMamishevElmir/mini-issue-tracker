"""Базовий класифікатор за правилами (baseline) для рекомендації FR-08."""
import re
from dataclasses import dataclass

from app.triage.cards import count_matches

CATEGORY_ORDER = ("account", "backend", "frontend", "other")

CATEGORY_KEYWORDS = {
    "account": ["вход", "вхід", "ввій", "увій", "парол", "сесі", "обліков", "авториз", "дозвол",
                "прав доступ", "розмежуванн", "чужі приватні", "скидання"],
    "backend": ["api", "сервер", "баз", "sql", "збереженн", "запис", "експорт", "csv", "500"],
    "frontend": ["кнопк", "іконк", "верстк", "рамк", "макет", "інтерфейс", "екран", "форм",
                 "клавіш", "колір", "мобіл", "телефон", "відображенн"],
    "other": ["інструкці", "документац", "faq", "побажанн", "хотіл", "просимо", "нову можливість"],
}
# Ознаки запиту на документацію чи нову можливість мають більшу вагу за згадку компонента.
OTHER_WEIGHT = 2

HIGH_DATA_LOSS = ["втрат", "зникають"]
HIGH_ACCESS = ["чужі приватні", "порушення розмежування"]
ALL_USERS = ["всіх користувач", "усіх користувач", "всі користувач", "усі користувач", "всім користувач"]
NO_WORKAROUND = ["обхідного шляху немає", "без обхідного шляху", "альтернативи немає"]
LOW_MARKERS = [
    "відрізняється від макета", "зміщ", "помилка в назві", "зайвий крайній пробіл", "не порушен",
    "збоїв немає", "несправностей немає", "блокування немає", "хотілося б", "просимо додати",
]

MAX_SUMMARY = 160


@dataclass(frozen=True)
class RuleResult:
    category: str
    priority: str
    summary: str


def _has_any(text: str, markers: list[str]) -> bool:
    return any(marker in text for marker in markers)


def classify_category(text: str) -> str:
    best_category, best_score = "other", 0
    for category in CATEGORY_ORDER:
        score = count_matches(text, CATEGORY_KEYWORDS[category])
        if category == "other":
            score *= OTHER_WEIGHT
        if score > best_score:
            best_category, best_score = category, score
    return best_category


def classify_priority(text: str) -> str:
    if _has_any(text, HIGH_DATA_LOSS) or _has_any(text, HIGH_ACCESS):
        return "high"
    if _has_any(text, ALL_USERS) and _has_any(text, NO_WORKAROUND):
        return "high"
    if _has_any(text, LOW_MARKERS):
        return "low"
    return "medium"


def make_summary(description: str) -> str:
    """Короткий витяг з опису: перші речення до 160 символів."""
    text = re.sub(r"\s+", " ", description).strip()
    if len(text) <= MAX_SUMMARY:
        return text or "Опис відсутній."
    sentences = re.split(r"(?<=[.!?;])\s+", text)
    summary = ""
    for sentence in sentences:
        candidate = f"{summary} {sentence}".strip()
        if len(candidate) > MAX_SUMMARY:
            break
        summary = candidate
    return summary or text[: MAX_SUMMARY - 1].rstrip() + "…"


class RuleBasedClassifier:
    """Визначає категорію й пріоритет лише за назвою та описом заявки."""

    def classify(self, title: str, description: str) -> RuleResult:
        text = f"{title} {description}".lower()
        return RuleResult(
            category=classify_category(text),
            priority=classify_priority(text),
            summary=make_summary(description),
        )
