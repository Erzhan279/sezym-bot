from __future__ import annotations

import logging

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot.database.db import Database, Profile
from bot.keyboards.inline import (
    incoming_like_notify_keyboard,
    match_open_profile_keyboard,
)
from bot.keyboards.reply import main_menu_keyboard
from bot.utils.formatters import format_profile_caption, format_user_link
from bot.utils.i18n import DEFAULT_LANG, normalize_lang, t

logger = logging.getLogger(__name__)


async def get_user_lang(
    db: Database,
    user_id: int,
    state: FSMContext | None = None,
) -> str:
    profile = await db.get_profile(user_id)
    if profile:
        return normalize_lang(profile.lang)
    if state is not None:
        data = await state.get_data()
        if data.get("lang") in ("kk", "ru"):
            return str(data["lang"])
    return DEFAULT_LANG


async def send_main_menu(
    message: Message,
    db: Database,
    text: str | None = None,
    *,
    user_id: int | None = None,
    lang: str | None = None,
) -> None:
    uid = user_id or (message.from_user.id if message.from_user else message.chat.id)
    resolved_lang = normalize_lang(lang) if lang else await db.get_lang(uid)
    likes_count = await db.count_incoming_likes(uid)
    await message.answer(
        text if text is not None else t(resolved_lang, "main_menu"),
        reply_markup=main_menu_keyboard(likes_count, lang=resolved_lang),
    )


async def notify_incoming_like(
    bot: Bot,
    db: Database,
    to_user_id: int,
    *,
    has_message: bool = False,
) -> None:
    recipient_lang = await db.get_lang(to_user_id)
    text = t(recipient_lang, "notify_like_msg" if has_message else "notify_like")
    try:
        await bot.send_message(
            chat_id=to_user_id,
            text=text,
            reply_markup=incoming_like_notify_keyboard(lang=recipient_lang),
        )
    except TelegramAPIError as exc:
        logger.warning("Could not notify user %s about like: %s", to_user_id, exc)


async def notify_mutual_match(
    bot: Bot,
    user_a: Profile,
    user_b: Profile,
) -> None:
    """Send mutual match cards to both users in their own language."""
    pairs = ((user_a, user_b), (user_b, user_a))
    for receiver, partner in pairs:
        lang = normalize_lang(receiver.lang)
        caption = t(
            lang,
            "match_card",
            partner=format_user_link(partner),
            caption=format_profile_caption(partner, lang=lang),
        )
        kb = match_open_profile_keyboard(partner.user_id, partner.username, lang=lang)
        try:
            if partner.media_type == "video":
                await bot.send_video(
                    chat_id=receiver.user_id,
                    video=partner.media_file_id,
                    caption=caption,
                    parse_mode="HTML",
                    reply_markup=kb,
                )
            else:
                await bot.send_photo(
                    chat_id=receiver.user_id,
                    photo=partner.media_file_id,
                    caption=caption,
                    parse_mode="HTML",
                    reply_markup=kb,
                )
        except TelegramAPIError as exc:
            logger.warning("Could not send match card to %s: %s", receiver.user_id, exc)
            try:
                await bot.send_message(
                    chat_id=receiver.user_id,
                    text=caption,
                    parse_mode="HTML",
                    reply_markup=kb,
                )
            except TelegramAPIError:
                pass
