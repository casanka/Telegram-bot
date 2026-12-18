import logging
from html import escape

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove

from ..config import Config
from ..db import Database
from ..keyboards import confirm_kb, options_kb, review_kb, start_kb
from ..questions import QUESTIONS
from ..render import answers_block, render_application, topic_name

log = logging.getLogger(__name__)

router = Router(name="user")
router.message.filter(F.chat.type == "private")
router.callback_query.filter(F.message.chat.type == "private")


class Form(StatesGroup):
    answering = State()
    confirm = State()


WELCOME = (
    "Привет! 👋\n\n"
    "Это бот для подачи заявки в <b>тестеры SukaRise</b>.\n"
    "Ответь на несколько коротких вопросов — заявка уйдёт команде, и с тобой свяжутся в Telegram.\n\n"
    "Отменить заполнение в любой момент: /cancel"
)


async def ask(message: Message, index: int) -> None:
    q = QUESTIONS[index]
    text = f"<b>Вопрос {index + 1}/{len(QUESTIONS)}</b>\n{escape(q.text)}"
    markup = options_kb(q.options) if q.options else ReplyKeyboardRemove()
    await message.answer(text, reply_markup=markup)


async def begin(message: Message, state: FSMContext, db: Database, user_id: int) -> None:
    if db.pending_for_user(user_id):
        await message.answer("У тебя уже есть заявка на рассмотрении ⏳ Дождись ответа, пожалуйста.")
        return
    await state.set_state(Form.answering)
    await state.set_data({"index": 0, "answers": {}})
    await ask(message, 0)


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(WELCOME, reply_markup=start_kb())


@router.message(Command("apply"))
async def cmd_apply(message: Message, state: FSMContext, db: Database) -> None:
    await begin(message, state, db, message.from_user.id)


@router.callback_query(F.data == "apply")
async def cb_apply(call: CallbackQuery, state: FSMContext, db: Database) -> None:
    await call.answer()
    await call.message.edit_reply_markup(reply_markup=None)
    await begin(call.message, state, db, call.from_user.id)


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("Заполнение отменено. Начать заново: /apply", reply_markup=ReplyKeyboardRemove())


@router.callback_query(F.data == "cancel")
async def cb_cancel(call: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await call.answer()
    await call.message.edit_text("Заявка отменена. Начать заново: /apply")


@router.message(Form.answering)
async def on_answer(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    index: int = data["index"]
    q = QUESTIONS[index]

    if not message.text:
        await message.answer("Ответь, пожалуйста, текстом 🙂")
        return
    answer = message.text.strip()
    if q.options and answer not in q.options:
        await message.answer("Выбери вариант кнопкой ниже 👇", reply_markup=options_kb(q.options))
        return
    if len(answer) > q.max_len:
        await message.answer(f"Слишком длинно — уложись в {q.max_len} символов.")
        return
    if q.validate and (error := q.validate(answer)):
        await message.answer(error)
        return

    answers = {**data["answers"], q.key: answer}
    index += 1
    if index < len(QUESTIONS):
        await state.update_data(index=index, answers=answers)
        await ask(message, index)
        return

    await state.set_state(Form.confirm)
    await state.update_data(index=index, answers=answers)
    await message.answer("Готово! ✅", reply_markup=ReplyKeyboardRemove())
    await message.answer(
        f"<b>Проверь заявку:</b>\n\n{answers_block(answers)}\n\nВсё верно?",
        reply_markup=confirm_kb(),
    )


@router.message(Form.confirm)
async def on_confirm_text(message: Message) -> None:
    await message.answer("Нажми «✅ Отправить», «🔄 Заново» или «✖️ Отмена» под заявкой выше.")


@router.callback_query(F.data == "submit", StateFilter(Form.confirm))
async def cb_submit(call: CallbackQuery, state: FSMContext, bot: Bot, db: Database, config: Config) -> None:
    if config.group_id is None:
        await call.answer("Приём заявок ещё не настроен. Попробуй позже.", show_alert=True)
        log.error("GROUP_ID не задан — заявку некуда отправить")
        return
    if db.pending_for_user(call.from_user.id):
        await state.clear()
        await call.answer("У тебя уже есть заявка на рассмотрении.", show_alert=True)
        return

    data = await state.get_data()
    user = call.from_user
    app = db.create(user.id, user.username, user.full_name, data["answers"])

    try:
        thread_id = config.topic_id
        if thread_id is None:
            topic = await bot.create_forum_topic(config.group_id, name=topic_name(app))
            thread_id = topic.message_thread_id
        sent = await bot.send_message(
            config.group_id,
            render_application(app),
            message_thread_id=thread_id,
            reply_markup=review_kb(app.id),
        )
    except TelegramAPIError:
        log.exception("Не удалось отправить заявку #%s в группу", app.id)
        db.delete(app.id)
        await call.answer("Не получилось отправить заявку 😔 Попробуй чуть позже.", show_alert=True)
        return

    db.set_group_refs(app.id, thread_id, sent.message_id)
    await state.clear()
    await call.answer()
    await call.message.edit_text(
        f"🚀 <b>Заявка #{app.id} отправлена!</b>\n\n"
        "Команда SukaRise её рассмотрит и напишет тебе сюда или в личку. Спасибо!"
    )


@router.callback_query(F.data == "submit")
async def cb_submit_stale(call: CallbackQuery) -> None:
    await call.answer("Эта анкета устарела. Начни заново: /apply", show_alert=True)


@router.message()
async def fallback(message: Message) -> None:
    await message.answer("Чтобы подать заявку в тестеры — нажми кнопку ниже или /apply", reply_markup=start_kb())
