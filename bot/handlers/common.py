from __future__ import annotations

import logging

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from aiogram.types import Message

from bot.database.db import Database, Profile
from bot.keyboards.inline import (
    incoming_like_notify_keyboard,
    match_open_profile_keyboard,
)
from bot.keyboards.reply import main_menu_keyboard
from bot.utils.formatters import format_profile_caption, format_user_link

logger = logging.getLogger(__name__)


async def send_main_menu(
    message: Message,
    db: Database,
    text: str = "Басты мәзір 👇",
) -> None:
    user_id = message.from_user.id if message.from_user else message.chat.id
    likes_count = await db.count_incoming_likes(user_id)
    await message.answer(
        text,
        reply_markup=main_menu_keyboard(likes_count),
    )


async def notify_incoming_like(
    bot: Bot,
    to_user_id: int,
    *,
    has_message: bool = False,
) -> None:
    if has_message:
        text = "💌 Сізге біреу хатпен лайк жіберді!\nКөру үшін батырманы басыңыз 👇"
    else:
        text = "❤️ Біреуге сіздің анкетаңыз ұнады!\nКім екенін көреміз бе?"
    try:
        await bot.send_message(
            chat_id=to_user_id,
            text=text,
            reply_markup=incoming_like_notify_keyboard(),
        )
    except TelegramAPIError as exc:
        logger.warning("Could not notify user %s about like: %s", to_user_id, exc)


async def notify_mutual_match(
    bot: Bot,
    user_a: Profile,
    user_b: Profile,
) -> None:
    """Send mutual match cards to both users."""
    pairs = ((user_a, user_b), (user_b, user_a))
    for receiver, partner in pairs:
        caption = (
            "🎉 <b>Өзара лайк! Құттықтаймыз!</b>\n"
            f"Жұбыңыз: {format_user_link(partner)}\n\n"
            f"{format_profile_caption(partner)}\n\n"
            "Алғашқы хабарламаны жазып, әңгіме бастаңыз 💬"
        )
        kb = match_open_profile_keyboard(partner.user_id, partner.username)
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
