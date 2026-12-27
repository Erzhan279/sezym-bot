from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand

from bot.config import load_config
from bot.database.db import Database
from bot.handlers import feed, likes, matches, profile, registration, start

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


async def _set_bot_commands(bot: Bot) -> None:
    commands = [
        BotCommand(command="start", description="Бастау / Старт"),
        BotCommand(command="lang", description="Тілді ауыстыру / Сменить язык"),
        BotCommand(command="register", description="Анкетаны қайта толтыру / Заполнить заново"),
        BotCommand(command="help", description="Ережелер / Правила"),
    ]
    await bot.set_my_commands(commands)


async def main() -> None:
    config = load_config()
    db = Database(config.db_path, report_hide_threshold=config.report_hide_threshold)
    await db.connect()

    bot = Bot(
        token=config.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())

    # Dependency injection for all handlers
    dp["db"] = db
    dp["config"] = config

    # Router registration order
    dp.include_routers(
        start.router,
        registration.router,
        profile.router,
        feed.router,
        likes.router,
        matches.router,
    )

    try:
        await _set_bot_commands(bot)
        me = await bot.get_me()
        logger.info("Bot started as @%s (id=%s)", me.username, me.id)
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await db.close()
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot stopped.")
