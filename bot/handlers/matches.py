from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot.database.db import Database
from bot.handlers.common import send_main_menu
from bot.utils.formatters import format_user_link
from bot.utils.i18n import all_texts, t

router = Router(name="matches")


@router.message(F.text.in_(all_texts("btn_matches")))
async def show_matches(message: Message, state: FSMContext, db: Database) -> None:
    await state.clear()
    if not message.from_user:
        return

    user_id = message.from_user.id
    lang = await db.get_lang(user_id)
    matches = await db.get_matches(user_id, limit=25)
    if not matches:
        await send_main_menu(
            message,
            db,
            t(lang, "matches_empty"),
            user_id=user_id,
            lang=lang,
        )
        return

    lines = [t(lang, "matches_title")]
    for idx, partner in enumerate(matches, start=1):
        lines.append(
            f"{idx}. {format_user_link(partner)}, {partner.age} — {partner.city}"
        )
    lines.append(t(lang, "matches_footer"))

    await message.answer("\n".join(lines), parse_mode="HTML")
