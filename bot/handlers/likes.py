from __future__ import annotations

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.database.db import Database
from bot.handlers.common import notify_mutual_match, send_main_menu
from bot.keyboards.inline import incoming_like_keyboard
from bot.utils.formatters import format_profile_caption, send_profile_card
from bot.utils.i18n import all_texts, t

router = Router(name="likes")


async def show_next_incoming_like(
    target: Message, db: Database, user_id: int
) -> None:
    lang = await db.get_lang(user_id)
    incoming = await db.get_next_incoming_like(user_id)
    if not incoming:
        await send_main_menu(
            target,
            db,
            t(lang, "likes_empty"),
            user_id=user_id,
            lang=lang,
        )
        return

    caption = t(lang, "likes_card_title") + format_profile_caption(
        incoming.from_profile,
        like_message=incoming.message,
        lang=lang,
    )
    await send_profile_card(
        target,
        incoming.from_profile,
        caption=caption,
        reply_markup=incoming_like_keyboard(incoming.from_profile.user_id, lang=lang),
        lang=lang,
    )


@router.message(lambda msg: bool(msg.text and any(msg.text.startswith(p) for p in all_texts("btn_likes"))))
async def likes_btn(message: Message, state: FSMContext, db: Database) -> None:
    await state.clear()
    if message.from_user:
        await show_next_incoming_like(message, db, message.from_user.id)


@router.callback_query(F.data == "likes:open")
async def cb_open_likes(
    callback: CallbackQuery, state: FSMContext, db: Database
) -> None:
    await state.clear()
    await callback.answer()
    if callback.message:
        await show_next_incoming_like(callback.message, db, callback.from_user.id)


@router.callback_query(F.data.startswith("inlike:"))
async def cb_handle_incoming_like(
    callback: CallbackQuery, bot: Bot, db: Database
) -> None:
    parts = (callback.data or "").split(":")
    if len(parts) != 3 or not parts[2].isdigit():
        await callback.answer()
        return

    action = parts[1]
    from_user_id = int(parts[2])
    my_id = callback.from_user.id

    me = await db.get_profile(my_id)
    admirer = await db.get_profile(from_user_id)
    lang = me.lang if me else await db.get_lang(my_id)
    if not me or not admirer:
        await callback.answer(t(lang, "profile_not_found"), show_alert=True)
        return

    if action == "accept":
        is_match = await db.add_reaction(my_id, from_user_id, "like")
        await callback.answer(t(lang, "likes_accepted_match" if is_match else "likes_accepted"))
        if is_match:
            await notify_mutual_match(bot, me, admirer)
    else:
        await db.add_reaction(my_id, from_user_id, "skip")
        await callback.answer(t(lang, "likes_skipped"))

    if callback.message:
        try:
            await callback.message.edit_reply_markup(reply_markup=None)
        except Exception:
            pass
        await show_next_incoming_like(callback.message, db, my_id)
