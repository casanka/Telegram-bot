import logging

from aiogram import Bot, Router
from aiogram.enums import ChatMemberStatus
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from ..config import Config
from ..db import ACCEPTED, REJECTED, Database
from ..keyboards import Review
from ..render import render_application, topic_name

log = logging.getLogger(__name__)

router = Router(name="admin")

USER_NOTIFY = {
    ACCEPTED: "🎉 Твоя заявка #{id} в тестеры SukaRise <b>принята</b>!\nДобро пожаловать в команду!",
    REJECTED: "К сожалению, твоя заявка #{id} в тестеры SukaRise <b>отклонена</b>. Спасибо за интерес к проекту!",
}


@router.message(Command("chatid"))
async def cmd_chatid(message: Message) -> None:
    """Помогает узнать GROUP_ID и TOPIC_ID: напиши /chatid в нужной группе/теме."""
    text = f"ID этого чата: <code>{message.chat.id}</code>"
    if message.message_thread_id and message.is_topic_message:
        text += f"\nID этой темы: <code>{message.message_thread_id}</code>"
    await message.reply(text)


@router.callback_query(Review.filter())
async def on_review(call: CallbackQuery, callback_data: Review, bot: Bot, db: Database, config: Config) -> None:
    if config.group_id is None or call.message is None or call.message.chat.id != config.group_id:
        await call.answer()
        return

    member = await bot.get_chat_member(config.group_id, call.from_user.id)
    if member.status not in (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.CREATOR):
        await call.answer("Рассматривать заявки могут только админы группы.", show_alert=True)
        return

    status = ACCEPTED if callback_data.action == "accept" else REJECTED
    reviewer = f"@{call.from_user.username}" if call.from_user.username else call.from_user.full_name
    if not db.set_status(callback_data.app_id, status, reviewer):
        await call.answer("Эту заявку уже рассмотрели.", show_alert=True)
        return

    app = db.get(callback_data.app_id)
    await call.message.edit_text(render_application(app), reply_markup=None)

    notified = True
    try:
        text = USER_NOTIFY[status].format(id=app.id)
        markup = None
        if status == ACCEPTED and config.invite_link:
            text += f"\n\nВступай в группу тестеров: {config.invite_link}"
            markup = InlineKeyboardMarkup(
                inline_keyboard=[[InlineKeyboardButton(text="👥 Вступить в группу тестеров", url=config.invite_link)]]
            )
        await bot.send_message(app.user_id, text, reply_markup=markup)
    except TelegramAPIError:
        notified = False
        log.warning("Не удалось уведомить пользователя %s о заявке #%s", app.user_id, app.id)

    # Если под каждую заявку своя тема — помечаем её статусом в названии
    if config.topic_id is None and app.topic_id:
        try:
            await bot.edit_forum_topic(config.group_id, app.topic_id, name=topic_name(app))
        except TelegramAPIError:
            log.warning("Не удалось переименовать тему заявки #%s", app.id)

    await call.answer(
        "Готово, пользователь уведомлён." if notified else "Готово, но написать пользователю не вышло (бот заблокирован?).",
        show_alert=not notified,
    )
