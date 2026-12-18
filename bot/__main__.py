import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand, BotCommandScopeAllPrivateChats

from .config import load_config
from .db import Database
from .handlers import admin, user


def build_dispatcher(config, db: Database) -> Dispatcher:
    dp = Dispatcher(storage=MemoryStorage())
    # Эти объекты попадают в хендлеры по имени аргумента (config, db)
    dp["config"] = config
    dp["db"] = db
    dp.include_routers(admin.router, user.router)
    return dp


async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    config = load_config()
    db = Database(config.db_path)

    bot = Bot(config.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = build_dispatcher(config, db)

    await bot.set_my_commands(
        [
            BotCommand(command="start", description="Главное меню"),
            BotCommand(command="apply", description="Подать заявку в тестеры"),
            BotCommand(command="cancel", description="Отменить заполнение"),
        ],
        scope=BotCommandScopeAllPrivateChats(),
    )
    if config.group_id is None:
        logging.warning("GROUP_ID не задан: добавь бота в группу, напиши там /chatid и впиши ID в .env")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
