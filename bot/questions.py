"""Вопросы анкеты. Чтобы добавить/убрать/поменять вопрос — правь только этот список."""
from collections.abc import Callable
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Question:
    key: str
    label: str  # как поле подписано в заявке
    text: str  # что бот спрашивает у пользователя
    options: list[str] = field(default_factory=list)  # кнопки; если заданы — ответ только из них
    validate: Callable[[str], str | None] | None = None  # вернёт текст ошибки или None
    max_len: int = 500


def _age(value: str) -> str | None:
    if not value.isdigit():
        return "Напиши возраст просто числом, например: 17"
    if not 10 <= int(value) <= 99:
        return "Укажи реальный возраст 🙂"
    return None


QUESTIONS: list[Question] = [
    Question("name", "Имя", "Как к тебе обращаться?", max_len=64),
    Question("age", "Возраст", "Сколько тебе лет?", validate=_age),
    Question("nickname", "Игровой ник", "Твой игровой ник на SukaRise?", max_len=64),
    Question("device", "Устройство", "С какого устройства будешь тестировать?", options=["💻 ПК", "📱 Android", "🍏 iOS"]),
    Question(
        "experience",
        "Опыт тестирования",
        "Был ли у тебя опыт тестирования игр/проектов? Если да — коротко где и что делал.",
    ),
    Question("time", "Время в день", "Сколько времени в день готов уделять тестам?", options=["До 1 часа", "1–3 часа", "3+ часа"]),
    Question("why", "Почему хочет", "Почему хочешь стать тестером SukaRise?", max_len=1000),
]
