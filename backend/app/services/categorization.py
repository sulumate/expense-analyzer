from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal

from app.models import CategoryRule


@dataclass(frozen=True)
class CategoryDefinition:
    name: str
    color: str
    icon: str
    keywords: tuple[str, ...]


CATEGORIES = (
    CategoryDefinition(
        "Groceries",
        "#3f9b7f",
        "shopping-basket",
        ("magnum", "small", "carefood", "рынок", "продукт"),
    ),
    CategoryDefinition(
        "Transport",
        "#5b8def",
        "car",
        ("такси", "taxi", "yandex go", "indrive", "onay", "автобус", "metro"),
    ),
    CategoryDefinition(
        "Dining",
        "#f59f62",
        "utensils",
        (
            "coffee",
            "кофе",
            "starbucks",
            "kfc",
            "кафе",
            "restaurant",
            "обед",
            "canteen",
            "wolt",
            "glovo",
        ),
    ),
    CategoryDefinition(
        "Shopping",
        "#a780e9",
        "shopping-bag",
        ("zara", "wildberries", "kaspi магазин", "одежд", "technodom", "sulpak"),
    ),
    CategoryDefinition("Housing", "#6e7d90", "house", ("аренда", "rent", "ипотека", "mortgage")),
    CategoryDefinition(
        "Utilities",
        "#41a7b3",
        "lightbulb",
        ("коммунал", "electric", "internet", "телефон", "beeline", "activ", "tele2"),
    ),
    CategoryDefinition(
        "Health",
        "#e36f76",
        "heart-pulse",
        ("аптека", "pharmacy", "clinic", "врач", "doctor", "med"),
    ),
    CategoryDefinition(
        "Entertainment",
        "#e17ca7",
        "popcorn",
        ("kino", "кино", "cinema", "ticketon", "game", "театр"),
    ),
    CategoryDefinition(
        "Subscriptions",
        "#7c86dc",
        "repeat-2",
        ("netflix", "spotify", "youtube", "подписка", "icloud", "yandex plus"),
    ),
    CategoryDefinition(
        "Education",
        "#d6a53b",
        "graduation-cap",
        ("course", "курс", "university", "университет", "book", "книга", "udemy"),
    ),
    CategoryDefinition(
        "Travel",
        "#28a7a1",
        "plane",
        ("air astana", "flyarystan", "hotel", "отель", "booking", "поезд"),
    ),
    CategoryDefinition(
        "Income",
        "#2f9e65",
        "wallet-cards",
        ("salary", "зарплата", "stipend", "стипендия", "refund", "возврат"),
    ),
    CategoryDefinition("Other", "#929aaa", "shapes", ()),
)


def normalize_text(value: str) -> str:
    return " ".join(value.casefold().replace("\u0451", "\u0435").split())


def categorize(
    merchant: str,
    description: str = "",
    custom_rules: Iterable[CategoryRule] = (),
) -> tuple[str, Decimal]:
    haystack = normalize_text(f"{merchant} {description}")

    for rule in sorted(custom_rules, key=lambda item: item.priority):
        if normalize_text(rule.keyword) in haystack:
            return rule.category, Decimal("0.990")

    for category in CATEGORIES:
        if any(keyword in haystack for keyword in category.keywords):
            return category.name, Decimal("0.920")

    return "Other", Decimal("0.350")


def category_catalog() -> list[dict[str, str]]:
    return [
        {"name": category.name, "color": category.color, "icon": category.icon}
        for category in CATEGORIES
    ]
