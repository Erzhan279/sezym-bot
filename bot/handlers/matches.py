from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot.database.db import Database
from bot.handlers.common import send_main_menu
from bot.keyboards.reply import BTN_MATCHES
from bot.utils.formatters import format_user_link

router = Router(name="matches")


@router.message(F.text == BTN_MATCHES)
async def show_matches(message: Message, state: FSMContext, db: Database) -> None:
    await state.clear()
    if not message.from_user:
        return

    matches = await db.get_matches(message.from_user.id, limit=25)
    if not matches:
        await send_main_menu(
            message,
            db,
            "Әзірге өзара лайк (жұп) жоқ 💔\nАнкеталарды қарап, лайк баса беріңіз!",
        )
        return

    lines = ["💕 <b>Сіздің жұптарыңыз (соңғы 25):</b>\n"]
    for idx, partner in enumerate(matches, start=1):
        lines.append(
            f"{idx}. {format_user_link(partner)}, {partner.age} — {partner.city}"
        )
    lines.append("\nСілтемені басып, тікелей чат аша аласыз 💬")

    await message.answer("\n".join(lines), parse_mode="HTML")
