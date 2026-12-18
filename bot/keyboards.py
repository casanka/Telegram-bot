from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup


class Review(CallbackData, prefix="review"):
    app_id: int
    action: str  # "accept" | "reject"


def start_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="📝 Подать заявку", callback_data="apply")]])


def options_kb(options: list[str]) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=o)] for o in options],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def confirm_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Отправить", callback_data="submit")],
            [
                InlineKeyboardButton(text="🔄 Заново", callback_data="apply"),
                InlineKeyboardButton(text="✖️ Отмена", callback_data="cancel"),
            ],
        ]
    )


def review_kb(app_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Принять", callback_data=Review(app_id=app_id, action="accept").pack()),
                InlineKeyboardButton(text="❌ Отклонить", callback_data=Review(app_id=app_id, action="reject").pack()),
            ]
        ]
    )
